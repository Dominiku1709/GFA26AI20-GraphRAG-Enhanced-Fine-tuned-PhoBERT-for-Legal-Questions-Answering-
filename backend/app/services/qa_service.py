"""Question flow (PRD 5.2, contract section 4).

The pending assistant message is stored before `message.created`; processing runs in its own task so a client
disconnect never stops it, and the stored message is the source of truth for recovery (`GET .../messages/{id}`).
Every question goes through the queue (PRD 11.2): one LLM call at a time on the demo GPU. Small talk (PRD appendix D)
skips cache, queue and engine; so does the document check (`doc_check`, PRD appendix E.5, D36: no LLM).
"""

import asyncio
import dataclasses
import logging
import time
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Protocol
from uuid import UUID, uuid4

from pydantic import BaseModel

from app.core.config import Settings
from app.core.errors import ApiError, ErrorCode, not_found
from app.core.privacy import mask_pii
from app.core.security import rate_limited
from app.repositories import Repository
from app.repositories.records import ConversationRecord, MessageRecord
from app.schemas.case import AnswerMode
from app.schemas.events import SseDone, SseError, SseMessageCreated, SseStatus, Stage
from app.schemas.message import (
    MAX_ATTACHMENTS_PER_MESSAGE,
    AssistantMessage,
    Generator,
    SendMessageRequest,
    UserMessage,
)
from app.services.attachment_service import AttachmentService
from app.services.cache_service import AnswerCache, CacheUnavailable
from app.services.case_mapper import mask_case
from app.services.conversation_service import MSG_CONVERSATION_NOT_FOUND, utcnow
from app.services.doc_check_service import DocCheckService
from app.services.engine_result import EngineAnswer, StageCallback
from app.services.mappers import to_assistant_message, to_user_message
from app.services.queue import ETA_HISTORY_SIZE, QaQueue, QueueFull, Ticket
from app.services.rate_limit import RateLimiter
from app.services.small_talk import SmallTalk

logger = logging.getLogger(__name__)

TITLE_CHARS = 60
ENGINE_RETRY_AFTER_SECONDS = 10
MSG_BUSY = "Hệ thống đang bận, vui lòng thử lại sau ít phút."
MSG_ENGINE_NOT_READY = "Hệ thống đang khởi động, vui lòng thử lại sau."
MSG_MODE_UNAVAILABLE = "Chế độ phân tích tình huống hiện chưa được bật."
MSG_DOC_CHECK_UNAVAILABLE = "Chế độ kiểm tra văn bản hiện chưa được bật."
MSG_ATTACHMENT_NOT_ALLOWED = "Chế độ này không nhận tệp đính kèm. Hãy gỡ tệp hoặc chọn chế độ Kiểm tra văn bản."
MSG_ATTACHMENT_REQUIRED = "Chế độ Kiểm tra văn bản cần ít nhất một tệp đính kèm."
MSG_ATTACHMENT_LIMIT = "Mỗi tin nhắn chỉ được đính kèm tối đa {limit} tệp."
MSG_PROCESSING_FAILED = "Đã xảy ra lỗi khi xử lý câu hỏi. Vui lòng thử lại."
MSG_CACHE_UNAVAILABLE = "Bộ nhớ đệm tạm thời không hoạt động; câu trả lời vẫn được tạo mới như bình thường."
CASE = AnswerMode.case_analysis.value
DOC_CHECK = AnswerMode.doc_check.value

SseEvent = tuple[str, BaseModel]


class AnswerEngine(Protocol):
    """`MockEngine` (QA_MODE=mock) or `LookupEngine` (real). Stage callbacks arrive on the event loop thread."""

    @property
    def ready(self) -> bool: ...

    @property
    def supports_case(self) -> bool: ...

    async def answer(
        self, question: str, *, generator: str, scenario: str, today: date, on_stage: StageCallback, mode: str
    ) -> EngineAnswer: ...


@dataclass
class Submission:
    user_message: UserMessage
    assistant_message_id: UUID
    events: asyncio.Queue[SseEvent]  # message.created, status*, then answer + done or error
    result: asyncio.Task[AssistantMessage]


class QaService:
    def __init__(
        self,
        settings: Settings,
        repo: Repository,
        engine: AnswerEngine,
        question_limiters: Mapping[str, RateLimiter],  # per mode (PRD D29)
        small_talk: SmallTalk,
        config_versions: Mapping[str, str] | None = None,  # mode -> config_version / case_config_version
        cache: AnswerCache | None = None,
        attachments: AttachmentService | None = None,
        doc_check: DocCheckService | None = None,
    ) -> None:
        self._settings = settings
        self._repo = repo
        self._engine = engine
        self._limiters = question_limiters
        self._small_talk = small_talk
        self._config_versions = config_versions or {}
        self._cache = cache
        self._attachments = attachments
        self._doc_check = doc_check
        self._queue = QaQueue(
            settings.qa_max_concurrency,
            settings.qa_max_queue,
            settings.qa_max_wait_seconds,
            default_seconds={CASE: settings.case_default_eta_seconds},
        )
        self._tasks: set[asyncio.Task[AssistantMessage]] = set()
        self._queue_step = (settings.mock_delay_min + settings.mock_delay_max) / 4

    @property
    def case_enabled(self) -> bool:
        """D30: switched on by configuration and supported by the engine."""
        return self._settings.case_analysis_enabled and self._engine.supports_case

    @property
    def doc_check_enabled(self) -> bool:
        """D42: both switches on, and the server has the document check."""
        s = self._settings
        return s.doc_check_enabled and s.attachments_enabled and None not in (self._attachments, self._doc_check)

    async def start(self) -> None:
        """Seed the ETA of each mode with its latest stored answers (oldest first, so the newest ends up first)."""
        for mode in (AnswerMode.lookup, AnswerMode.case_analysis):  # doc_check never waits in the queue (D36)
            for total_ms in reversed(await self._repo.recent_totals_ms(ETA_HISTORY_SIZE, mode.value)):
                self._queue.record(total_ms, mode.value)

    async def submit(
        self, user_id: UUID, conversation_id: UUID, request: SendMessageRequest, scenario: str
    ) -> Submission:
        conversation = await self._repo.get_conversation(user_id, conversation_id)
        if conversation is None:
            raise not_found(MSG_CONVERSATION_NOT_FOUND)
        mode = request.mode.value
        if mode == CASE and not self.case_enabled:  # contract 8.18
            raise ApiError(ErrorCode.MODE_UNAVAILABLE, MSG_MODE_UNAVAILABLE, 409)
        doc_check = mode == DOC_CHECK
        if doc_check and not self.doc_check_enabled:  # D42
            raise ApiError(ErrorCode.MODE_UNAVAILABLE, MSG_DOC_CHECK_UNAVAILABLE, 409)
        if request.attachment_ids and not doc_check:  # D37, contract rule 23: only doc_check takes attachments
            raise ApiError(ErrorCode.ATTACHMENT_NOT_ALLOWED, MSG_ATTACHMENT_NOT_ALLOWED, 422)
        chunks = await self._attachment_chunks(user_id, conversation_id, request) if doc_check else None
        if not self._engine.ready:
            raise ApiError(
                ErrorCode.ENGINE_NOT_READY,
                MSG_ENGINE_NOT_READY,
                503,
                headers={"Retry-After": str(ENGINE_RETRY_AFTER_SECONDS)},
            )
        counter = AnswerMode.lookup.value if doc_check else mode  # contract rule 26: doc_check counts as lookup
        retry_after = await self._limiters[counter].hit(f"{counter}:{user_id}")
        if retry_after is not None:
            raise rate_limited(retry_after, f"Bạn gửi câu hỏi quá nhanh. Vui lòng thử lại sau {retry_after} giây.")
        small_talk = None if doc_check else self._small_talk.reply(request.content)
        if scenario == "busy" and small_talk is None and not doc_check:
            eta = max(1, self._queue.eta_seconds(1, mode))
            raise _busy_error(
                self._settings.qa_max_queue, eta, self._queue.eta_seconds(self._settings.qa_max_queue, mode)
            )
        today = date.today()
        lookup_started = time.perf_counter()
        skip = small_talk is not None or doc_check  # D41: an answer from files is never cached; no GPU queue
        cached, cache_down = (None, False) if skip else await self._cached(request, today)
        ticket: Ticket | None = None
        if cached is None and not skip:
            try:
                ticket = self._queue.enter(mode)  # before anything is stored: a full queue answers 503, not a stream
            except QueueFull as full:
                raise _busy_error(full.waiting, full.retry_after, full.eta_seconds) from None

        try:
            now = utcnow()
            content = mask_pii(request.content)  # PRD 11.1: masked before it is stored or echoed back
            user = await self._repo.add_message(
                MessageRecord(
                    id=uuid4(),
                    conversation_id=conversation_id,
                    role="user",
                    content=content,
                    created_at=now,
                    attachment_ids=list(request.attachment_ids),
                )
            )
            if conversation.title is None:
                conversation.title = content.strip()[:TITLE_CHARS]
            conversation.updated_at = now
            await self._repo.save_conversation(conversation)
            assistant = await self._repo.add_message(
                MessageRecord(
                    id=uuid4(),
                    conversation_id=conversation_id,
                    role="assistant",
                    content=None,
                    created_at=utcnow(),
                    reply_to=user.id,
                    state="pending",
                    mode=request.mode.value,  # contract: known from `pending` on
                    attachment_ids=list(request.attachment_ids),
                )
            )
        except BaseException:
            if ticket is not None:
                self._queue.leave(ticket)
            raise

        events: asyncio.Queue[SseEvent] = asyncio.Queue()
        user_message = to_user_message(user)
        events.put_nowait(
            ("message.created", SseMessageCreated(user_message=user_message, assistant_message_id=assistant.id))
        )
        job = _Job(request, scenario, today, ticket, cached, cache_down, lookup_started, small_talk, chunks)
        task = asyncio.create_task(self._process(conversation, assistant, job, events))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return Submission(user_message=user_message, assistant_message_id=assistant.id, events=events, result=task)

    async def aclose(self) -> None:
        for task in list(self._tasks):
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)

    async def _attachment_chunks(
        self, user_id: UUID, conversation_id: UUID, request: SendMessageRequest
    ) -> list[tuple[str, str]]:
        """Contract rule 23, before the stream opens: at least one file, at most 5, each one usable."""
        ids = request.attachment_ids
        if not ids:
            raise ApiError(ErrorCode.ATTACHMENT_REQUIRED, MSG_ATTACHMENT_REQUIRED, 422)
        if len(ids) > MAX_ATTACHMENTS_PER_MESSAGE:
            limit = MAX_ATTACHMENTS_PER_MESSAGE
            details = {"limit": limit, "kind": "per_message"}
            raise ApiError(ErrorCode.ATTACHMENT_LIMIT, MSG_ATTACHMENT_LIMIT.format(limit=limit), 422, details=details)
        assert self._attachments is not None  # doc_check_enabled
        return await self._attachments.chunks_for_question(user_id, conversation_id, ids)

    async def _cached(self, request: SendMessageRequest, today: date) -> tuple[EngineAnswer | None, bool]:
        """(cached answer or None, whether Redis could not be read)."""
        if self._cache is None:
            return None, False
        try:
            return await self._cache.get(request.mode.value, request.generator.value, request.content, today), False
        except CacheUnavailable as exc:
            logger.warning("Answer cache unavailable (%s); answering without it", exc)
            return None, True

    async def _simulate_queue(self, events: asyncio.Queue[SseEvent]) -> None:
        """Mock `queued` scenario: two positions, then a free worker (same shape as sse_answered.txt)."""
        for position in (2, 1):
            events.put_nowait(_queued(position, self._queue.eta_seconds(position)))
            await asyncio.sleep(self._queue_step)

    async def _process(
        self,
        conversation: ConversationRecord,
        assistant: MessageRecord,
        job: "_Job",
        events: asyncio.Queue[SseEvent],
    ) -> AssistantMessage:
        if job.small_talk is not None:  # fixed reply: nothing retrieved, generated or cached; not part of the ETA
            assistant.state, assistant.status, assistant.content = "completed", "chitchat", job.small_talk
            assistant.ms_retrieval = 0.0
            started = job.lookup_started
            return await self._complete(conversation, assistant, job, events, started, started, time.perf_counter())
        if job.chunks is not None:
            return await self._check_document(conversation, assistant, job, events)
        if job.cached is not None:  # cache hit: no queue, no engine (PRD 5.2); total = cache read + storing
            started = job.lookup_started
            _fill_answer(assistant, job.cached)
            assistant.cache_hit = True
            # nothing was retrieved or generated for this message (admin stats skip cache hits for tokens/latency)
            assistant.prompt_tokens = assistant.completion_tokens = assistant.llm_calls = 0
            assistant.ms_retrieval = 0.0
            return await self._complete(conversation, assistant, job, events, started, started, time.perf_counter())
        assert job.ticket is not None

        def on_stage(stage: str) -> None:
            events.put_nowait(("status", SseStatus(stage=Stage(stage), queue_position=None, eta_seconds=None)))

        queued_at = time.perf_counter()
        try:
            try:
                if job.scenario == "queued":
                    await self._simulate_queue(events)
                await self._queue.wait(job.ticket, lambda position, eta: events.put_nowait(_queued(position, eta)))
                started = time.perf_counter()
                answer = await self._engine.answer(
                    job.request.content,
                    generator=job.request.generator.value,
                    scenario=job.scenario,
                    today=job.today,
                    on_stage=on_stage,
                    mode=job.request.mode.value,
                )
                finished = time.perf_counter()
            finally:
                self._queue.leave(job.ticket)
        except Exception:
            return await self._failed(conversation, assistant, events)

        answer = _masked(answer)
        if job.cache_down:
            answer.system_warnings = [
                *answer.system_warnings,
                {"code": "CACHE_UNAVAILABLE", "message": MSG_CACHE_UNAVAILABLE},
            ]
        _fill_answer(assistant, answer)
        message = await self._complete(conversation, assistant, job, events, queued_at, started, finished)
        mode = job.request.mode.value
        self._queue.record(assistant.ms_total or 0.0, mode)
        # PRD 9.3: never cache a degraded answer (an LLM failure of a case answer carries a warning too)
        if self._cache is not None and not answer.system_warnings:
            await self._cache.put(mode, job.request.generator.value, job.request.content, job.today, answer)
        return message

    async def _check_document(
        self,
        conversation: ConversationRecord,
        assistant: MessageRecord,
        job: "_Job",
        events: asyncio.Queue[SseEvent],
    ) -> AssistantMessage:
        """D36: rule-based, no LLM, no queue, no cache; `generator` is always extractive (E.5.1)."""
        assert self._doc_check is not None and job.chunks is not None
        events.put_nowait(("status", SseStatus(stage=Stage.checking_references, queue_position=None, eta_seconds=None)))
        started = time.perf_counter()
        try:
            answer = await asyncio.to_thread(self._doc_check.answer, job.chunks)
        except Exception:
            return await self._failed(conversation, assistant, events)
        finished = time.perf_counter()
        assistant.state, assistant.status, assistant.content = "completed", answer.status, answer.content
        assistant.generator = Generator.extractive.value
        assistant.doc_check = answer.result
        assistant.usage_model = Generator.extractive.value
        assistant.prompt_tokens = assistant.completion_tokens = assistant.llm_calls = 0
        assistant.ms_retrieval = round((finished - started) * 1000, 1)
        return await self._complete(conversation, assistant, job, events, started, started, finished)

    async def _failed(
        self, conversation: ConversationRecord, assistant: MessageRecord, events: asyncio.Queue[SseEvent]
    ) -> AssistantMessage:
        # no question or file text in the log (PRD 11.1)
        logger.exception("Question processing failed (assistant_message_id=%s)", assistant.id)
        assistant.state = "failed"
        assistant.error = {"code": ErrorCode.INTERNAL.value, "message": MSG_PROCESSING_FAILED}
        await self._finish(conversation, assistant)
        events.put_nowait(
            (
                "error",
                SseError(assistant_message_id=assistant.id, code=ErrorCode.INTERNAL, message=MSG_PROCESSING_FAILED),
            )
        )
        return to_assistant_message(assistant, None, include_debug=False)

    async def _complete(
        self,
        conversation: ConversationRecord,
        assistant: MessageRecord,
        job: "_Job",
        events: asyncio.Queue[SseEvent],
        queued_at: float,
        started: float,
        finished: float,
    ) -> AssistantMessage:
        assistant.config_version = self._config_versions.get(assistant.mode or AnswerMode.lookup.value)
        assistant.ms_queue_wait = round((started - queued_at) * 1000, 1)
        assistant.ms_total = round((finished - started) * 1000, 1)
        assistant.completed_at = utcnow()
        await self._finish(conversation, assistant)
        message = to_assistant_message(assistant, None, include_debug=job.request.debug)
        assert message.timings_ms is not None
        events.put_nowait(("answer", message))
        events.put_nowait(("done", SseDone(assistant_message_id=assistant.id, timings_ms=message.timings_ms)))
        return message

    async def _finish(self, conversation: ConversationRecord, assistant: MessageRecord) -> None:
        await self._repo.save_message(assistant)
        conversation.updated_at = assistant.completed_at or utcnow()
        await self._repo.save_conversation(conversation)


@dataclass
class _Job:
    request: SendMessageRequest
    scenario: str
    today: date
    ticket: Ticket | None  # None on a cache hit and for small talk
    cached: EngineAnswer | None
    cache_down: bool
    lookup_started: float  # perf_counter before the cache read
    small_talk: str | None  # fixed reply (PRD appendix D), else None
    chunks: list[tuple[str, str]] | None = None  # doc_check: masked text of the attached files


def _queued(position: int, eta_seconds: int) -> SseEvent:
    return "status", SseStatus(stage=Stage.queued, queue_position=position, eta_seconds=eta_seconds)


def _busy_error(waiting: int, retry_after: int, eta_seconds: int) -> ApiError:
    return ApiError(
        ErrorCode.BUSY,
        MSG_BUSY,
        503,
        details={"queue_size": waiting, "eta_seconds": eta_seconds},  # contract v2.2.0 (D28)
        headers={"Retry-After": str(retry_after)},
    )


def _masked(answer: EngineAnswer) -> EngineAnswer:
    """Free text that may echo the question is masked like the question itself (PRD 11.1), before DB and cache."""
    return dataclasses.replace(
        answer,
        content=mask_pii(answer.content),
        analysis={
            **answer.analysis,
            "normalized_question": mask_pii(answer.analysis["normalized_question"]),
            "retrieval_query": mask_pii(answer.analysis["retrieval_query"]),
        },
        first_draft=(
            {**answer.first_draft, "content": mask_pii(answer.first_draft["content"])} if answer.first_draft else None
        ),
        case_analysis=mask_case(answer.case_analysis, mask_pii) if answer.case_analysis else None,
    )


def _fill_answer(record: MessageRecord, answer: EngineAnswer) -> None:
    """`answer` is already masked (a fresh one goes through `_masked`, a cached one was masked before storing)."""
    record.state = "completed"
    record.status = answer.status
    record.generator = answer.generator
    record.content = answer.content
    record.citations = answer.citations
    record.check_result = answer.check
    record.context = answer.context
    record.analysis = answer.analysis
    record.first_draft = answer.first_draft
    record.system_warnings = answer.system_warnings
    record.effective_note = answer.effective_note
    record.partial_refusal = answer.partial_refusal
    record.as_of = answer.as_of
    record.tries = answer.tries
    record.fallback = answer.fallback
    record.cache_hit = False
    record.usage_model = answer.usage["model"]
    record.prompt_tokens = answer.usage["prompt_tokens"]
    record.completion_tokens = answer.usage["completion_tokens"]
    record.llm_calls = answer.usage["llm_calls"]
    record.ms_retrieval = answer.retrieval_ms
    record.case_analysis = answer.case_analysis
    record.ms_facts = answer.facts_ms
