"""Attachments: upload, background reading, poll, text, edit, delete, expiry (PRD appendix E, contract v2.3.0).

The original file lives only in memory, from the upload until reading ends; only PII-masked text is stored (D38).
Reading runs in a worker thread behind its own semaphore (`OCR_MAX_PARALLEL`), never in the GPU queue.
"""

import asyncio
import hashlib
import logging
import random
import statistics
import time
import unicodedata
from collections.abc import Callable, Iterable, Sequence
from datetime import timedelta
from pathlib import PureWindowsPath
from typing import Any, NoReturn
from uuid import UUID, uuid4

from app.attachments.chunking import Chunk
from app.attachments.detectors import FileWarning
from app.attachments.extract import ExtractError, sniff
from app.attachments.reader import Reading, ReadLimits, read_file
from app.core.config import Settings
from app.core.errors import ApiError, ErrorCode, not_found
from app.core.privacy import mask_pii
from app.core.security import rate_limited
from app.repositories import Repository
from app.repositories.records import AttachmentRecord, ChunkRecord
from app.schemas.attachment import (
    MAX_FILENAME_CHARS,
    Attachment,
    AttachmentList,
    AttachmentText,
    AttachmentWarningCode,
)
from app.schemas.message import MAX_ATTACHMENTS_PER_MESSAGE
from app.services.conversation_service import utcnow
from app.services.examples import ContractExamples
from app.services.rate_limit import RateLimiter

logger = logging.getLogger(__name__)

# (file bytes, media type, file index, mock scenario) -> masked chunks + warnings
Reader = Callable[[bytes, str, int, str], Reading]

MEDIA_TYPES = ["image/jpeg", "image/png", "application/pdf"]
EXPIRY_SWEEP_SECONDS = 600  # PRD E.8: delete expired files every 10 minutes
MULTIPART_SLACK_BYTES = 64 * 1024  # multipart headers around the file, for the Content-Length pre-check
DEFAULT_FILENAME = "tệp"

ChunkTexts = list[tuple[str, str]]  # (chunk_id, masked text); a name, as `list` is a method of the service
MSG_UNAVAILABLE = "Tính năng tệp đính kèm hiện chưa được bật."
MSG_NOT_FOUND = "Không tìm thấy tệp đính kèm."
MSG_EXPIRED = "Tệp đính kèm đã quá {hours} giờ nên đã bị xoá. Vui lòng tải tệp lên lại."
MSG_TYPE = "Chỉ nhận ảnh JPEG, PNG hoặc tệp PDF."
MSG_TOO_LARGE = "Tệp đính kèm tối đa {limit} MB."
MSG_TOO_MANY = "Mỗi hội thoại chỉ được đính kèm tối đa {limit} tệp."
MSG_FAILED = "Không đọc được chữ trong tệp đính kèm. Hãy gỡ tệp này hoặc thử ảnh rõ hơn."
MSG_NOT_READY = "Tệp đính kèm chưa đọc xong. Vui lòng chờ trong giây lát."
MSG_RATE_LIMITED = "Bạn tải tệp quá nhanh. Vui lòng thử lại sau {seconds} giây."
MSG_NO_FILE = "Thiếu tệp (trường `file`)."
MSG_UNKNOWN_CHUNK = "Không có đoạn này trong tệp."


def attachments_meta(s: Settings) -> dict[str, Any]:
    """`Meta.attachments` (E.7.4): the feature is built, so an object; `enabled` follows ATTACHMENTS_ENABLED."""
    return {
        "enabled": s.attachments_enabled,
        "experimental": True,
        "max_per_message": MAX_ATTACHMENTS_PER_MESSAGE,
        "max_per_conversation": s.attach_max_per_conversation,
        "max_mb": s.attach_max_mb,
        "max_pages": s.attach_max_pages,
        "media_types": MEDIA_TYPES,
        "ttl_hours": s.attach_ttl_hours,
        "warn_confidence": s.ocr_warn_conf,
    }


def doc_check_meta(s: Settings) -> dict[str, Any]:
    """`Meta.doc_check` (E.7.4, D42): on only when both switches are on."""
    return {"enabled": s.doc_check_enabled and s.attachments_enabled, "experimental": True}


def build_reader(s: Settings, law_numbers: Iterable[str]) -> Reader:
    limits = ReadLimits(s.attach_max_pages, s.attach_max_scan_pages, s.ocr_warn_conf, s.tesseract_cmd)
    numbers = tuple(law_numbers)

    def read(data: bytes, media_type: str, index: int, scenario: str) -> Reading:
        return read_file(data, media_type, index, limits, numbers)  # type: ignore[arg-type]

    return read


def build_mock_reader(examples: ContractExamples, delay_min: float, delay_max: float) -> Reader:
    """`QA_MODE=mock` (PRD 10.1, DK1.6): no Tesseract; results of the real run in `contract/examples/attachment_*`.
    `attachment_warning` -> ID_DOCUMENT, `attachment_failed` -> unreadable file, anything else -> ready."""
    text = examples.get("attachment_text")

    def read(data: bytes, media_type: str, index: int, scenario: str) -> Reading:
        time.sleep(random.uniform(delay_min, max(delay_min, delay_max)))  # worker thread: mimic OCR time
        if scenario == "attachment_failed":
            raise ExtractError("mock scenario attachment_failed")
        result = examples.get("attachment_warning" if scenario == "attachment_warning" else "attachment_ready")
        warnings = [FileWarning(AttachmentWarningCode(w["code"]), w["page"], w["message"]) for w in result["warnings"]]
        chunks = [
            Chunk(f"F{index}.{c['chunk_id'].split('.', 1)[1]}", page["page"], n, c["text"], page["confidence"], None)
            for page in text["pages"]
            for n, c in enumerate(page["chunks"], start=1)
        ]
        return Reading(pages=result["pages"], confidence=result["confidence"], warnings=warnings, chunks=chunks)

    return read


def clean_filename(name: str | None) -> str:
    """Last path part only, NFC, no control characters, PII masked (an ID number in a name is still PII)."""
    base = PureWindowsPath(name or "").name  # splits on both "/" and "\"
    base = "".join(ch for ch in unicodedata.normalize("NFC", base) if ch.isprintable()).strip()
    return mask_pii(base)[:MAX_FILENAME_CHARS] or DEFAULT_FILENAME


def to_attachment(record: AttachmentRecord) -> Attachment:
    return Attachment.model_validate(
        {
            "id": record.id,
            "conversation_id": record.conversation_id,
            "index": record.idx,
            "filename": record.filename,
            "media_type": record.media_type,
            "size_bytes": record.size_bytes,
            "pages": record.pages,
            "status": record.status,
            "confidence": record.confidence,
            "warnings": record.warnings,
            "error": record.error,
            "created_at": record.created_at,
            "expires_at": record.expires_at,
        }
    )


def to_attachment_text(attachment_id: UUID, chunks: list[ChunkRecord]) -> AttachmentText:
    pages: dict[int, list[ChunkRecord]] = {}
    for chunk in chunks:
        pages.setdefault(chunk.page, []).append(chunk)
    items = []
    for page, page_chunks in sorted(pages.items()):
        # shortcut: page confidence = mean of its chunk confidences, not of its words; store it if it ever matters
        confidences = [c.confidence for c in page_chunks if c.confidence is not None]
        items.append(
            {
                "page": page,
                "confidence": statistics.mean(confidences) if confidences else None,
                "chunks": [{"chunk_id": c.chunk_id, "text": c.text, "edited": c.edited} for c in page_chunks],
            }
        )
    return AttachmentText.model_validate({"attachment_id": attachment_id, "pages": items})


def _limit_error(message: str, limit: int, kind: str) -> ApiError:
    return ApiError(ErrorCode.ATTACHMENT_LIMIT, message, 422, details={"limit": limit, "kind": kind})


def validation_error(loc: list[str], message: str) -> ApiError:
    details = {"fields": [{"loc": loc, "msg": message}]}
    return ApiError(ErrorCode.VALIDATION_ERROR, "Dữ liệu gửi lên không hợp lệ.", 422, details=details)


class AttachmentService:
    def __init__(self, settings: Settings, repo: Repository, reader: Reader, upload_limiter: RateLimiter) -> None:
        self._settings = settings
        self._repo = repo
        self._reader = reader
        self._limiter = upload_limiter
        self._semaphore = asyncio.Semaphore(settings.ocr_max_parallel)
        self._tasks: set[asyncio.Task[None]] = set()
        self._sweeper: asyncio.Task[None] | None = None

    @property
    def max_bytes(self) -> int:
        return self._settings.attach_max_mb * 1024 * 1024

    # ------------------------------------------------------------------ lifecycle
    async def start(self) -> None:
        self._sweeper = asyncio.create_task(self._sweep_forever())

    async def aclose(self) -> None:
        tasks = [*self._tasks, *([self._sweeper] if self._sweeper else [])]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _sweep_forever(self) -> None:
        while True:
            try:
                if count := await self._repo.delete_expired_attachments(utcnow()):
                    logger.info("Deleted %d expired attachments", count)
            except Exception:  # the next sweep retries; access past expires_at is refused anyway (410)
                logger.exception("Expired attachment sweep failed")
            await asyncio.sleep(EXPIRY_SWEEP_SECONDS)

    # ------------------------------------------------------------------ checks
    def require_enabled(self) -> None:
        if not self._settings.attachments_enabled:
            raise ApiError(ErrorCode.MODE_UNAVAILABLE, MSG_UNAVAILABLE, 409)

    async def _conversation(self, user_id: UUID, conversation_id: UUID) -> None:
        if await self._repo.get_conversation(user_id, conversation_id) is None:
            raise not_found("Không tìm thấy hội thoại.")

    def _expired(self) -> NoReturn:
        message = MSG_EXPIRED.format(hours=self._settings.attach_ttl_hours)
        raise ApiError(ErrorCode.ATTACHMENT_EXPIRED, message, 410)

    async def _live(self, user_id: UUID, attachment_id: UUID) -> AttachmentRecord:
        self.require_enabled()
        record = await self._repo.get_attachment(user_id, attachment_id)
        if record is None:
            raise not_found(MSG_NOT_FOUND)
        if record.expires_at <= utcnow():  # even before the sweep has deleted it (E.8)
            self._expired()
        return record

    # ------------------------------------------------------------------ upload
    async def before_upload(self, user_id: UUID, conversation_id: UUID, content_length: str | None) -> None:
        """Checks that need no body: feature on (409), conversation (404), rate limit (429), declared size (422)."""
        self.require_enabled()
        await self._conversation(user_id, conversation_id)
        if (retry_after := await self._limiter.hit(f"upload:{user_id}")) is not None:
            raise rate_limited(retry_after, MSG_RATE_LIMITED.format(seconds=retry_after))
        if content_length and content_length.isdigit() and int(content_length) > self.max_bytes + MULTIPART_SLACK_BYTES:
            self._too_large()

    def _too_large(self) -> NoReturn:
        limit = self._settings.attach_max_mb
        raise _limit_error(MSG_TOO_LARGE.format(limit=limit), limit, "size_mb")

    async def upload(
        self, user_id: UUID, conversation_id: UUID, filename: str | None, data: bytes, scenario: str = ""
    ) -> Attachment:
        """`data` holds at most `max_bytes + 1` bytes (the caller stops reading there). `scenario`: mock only."""
        if len(data) > self.max_bytes:
            self._too_large()
        media_type = sniff(data)
        if media_type is None:
            raise ApiError(ErrorCode.ATTACHMENT_TYPE, MSG_TYPE, 415)
        now = utcnow()
        record = AttachmentRecord(
            id=uuid4(),
            conversation_id=conversation_id,
            user_id=user_id,
            idx=0,
            filename=clean_filename(filename),
            media_type=media_type,
            size_bytes=len(data),
            sha256=hashlib.sha256(data).hexdigest(),  # shortcut: kept, not used to detect re-uploads yet (E.8)
            created_at=now,
            expires_at=now + timedelta(hours=self._settings.attach_ttl_hours),
        )
        limit = self._settings.attach_max_per_conversation
        if await self._repo.add_attachment(record, limit) is None:
            raise _limit_error(MSG_TOO_MANY.format(limit=limit), limit, "per_conversation")
        task = asyncio.create_task(self._read(record, data, scenario))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return to_attachment(record)

    async def _read(self, record: AttachmentRecord, data: bytes, scenario: str) -> None:
        """Logs ids, counts and times only, never text (E.8)."""
        started = time.perf_counter()
        chunks: list[ChunkRecord] = []
        try:
            async with self._semaphore:
                reading = await asyncio.to_thread(self._reader, data, record.media_type, record.idx, scenario)
            record.pages, record.confidence = reading.pages, reading.confidence
            record.warnings = [{"code": w.code.value, "page": w.page, "message": w.message} for w in reading.warnings]
            if reading.no_text:
                record.status = "failed"
                record.error = {"code": ErrorCode.ATTACHMENT_FAILED.value, "message": MSG_FAILED}
            else:
                record.status = "ready"
                chunks = [ChunkRecord(c.chunk_id, c.page, c.ord, c.text, c.confidence, c.bbox) for c in reading.chunks]
        except Exception as exc:
            if isinstance(exc, ExtractError):
                logger.info("Attachment %s cannot be read (%s)", record.id, exc)
            else:
                logger.exception("Reading attachment %s failed", record.id)
            record.status = "failed"
            record.error = {"code": ErrorCode.ATTACHMENT_FAILED.value, "message": MSG_FAILED}
        finally:
            del data  # the only reference to the original file (D38)
        try:
            stored = await self._repo.finish_attachment(record, chunks)
        except Exception:
            logger.exception("Storing attachment %s failed", record.id)
            return
        logger.info(
            "Attachment %s %s: %s pages, %d chars, %.0f ms, warnings %s%s",
            record.id,
            record.status,
            record.pages,
            sum(len(c.text) for c in chunks),
            (time.perf_counter() - started) * 1000,
            [w["code"] for w in record.warnings],
            "" if stored else " (deleted meanwhile)",
        )

    # ------------------------------------------------------------------ read / edit / delete
    async def list(self, user_id: UUID, conversation_id: UUID) -> AttachmentList:
        self.require_enabled()
        await self._conversation(user_id, conversation_id)
        records = await self._repo.list_attachments(conversation_id, utcnow())
        return AttachmentList(items=[to_attachment(r) for r in records])

    async def get(self, user_id: UUID, attachment_id: UUID) -> Attachment:
        return to_attachment(await self._live(user_id, attachment_id))

    async def chunks_for_question(
        self, user_id: UUID, conversation_id: UUID, attachment_ids: Sequence[UUID]
    ) -> ChunkTexts:
        """Contract rule 23: each file is this user's and this conversation's (404), unexpired (410) and read
        (409 / 422). Returns the masked text of all files as `(chunk_id, text)`, file by file."""
        chunks: ChunkTexts = []
        for attachment_id in dict.fromkeys(attachment_ids):
            record = await self._live(user_id, attachment_id)
            if record.conversation_id != conversation_id:
                raise not_found(MSG_NOT_FOUND)
            if record.status == "processing":
                raise ApiError(ErrorCode.ATTACHMENT_NOT_READY, MSG_NOT_READY, 409)
            if record.status == "failed":
                raise ApiError(ErrorCode.ATTACHMENT_FAILED, MSG_FAILED, 422)
            chunks += [(c.chunk_id, c.text) for c in await self._repo.list_chunks(attachment_id)]
        return chunks

    async def delete(self, user_id: UUID, attachment_id: UUID) -> None:
        await self._live(user_id, attachment_id)
        await self._repo.delete_attachment(attachment_id)

    async def text(self, user_id: UUID, attachment_id: UUID) -> AttachmentText:
        await self._live(user_id, attachment_id)
        return to_attachment_text(attachment_id, await self._repo.list_chunks(attachment_id))

    async def update_text(self, user_id: UUID, attachment_id: UUID, chunk_id: str, text: str) -> AttachmentText:
        """The corrected text is masked again before it is stored (contract 5.6)."""
        await self._live(user_id, attachment_id)
        masked = mask_pii(unicodedata.normalize("NFC", text))
        if not await self._repo.update_chunk(attachment_id, chunk_id, masked):
            raise validation_error(["body", "chunk_id"], MSG_UNKNOWN_CHUNK)
        return to_attachment_text(attachment_id, await self._repo.list_chunks(attachment_id))
