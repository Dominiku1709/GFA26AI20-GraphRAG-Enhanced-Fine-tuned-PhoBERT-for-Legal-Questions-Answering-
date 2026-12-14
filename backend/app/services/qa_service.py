"""Question flow (PRD 5.2, contract section 4).

The pending assistant message is stored before `message.created`; processing runs in its own task so a client
disconnect never stops it, and the stored message is the source of truth for recovery (`GET .../messages/{id}`).
Every question goes through the queue (PRD 11.2): one LLM call at a time on the demo GPU. Small talk (PRD appendix D)
skips cache, queue and engine.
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
from app.schemas.message import AssistantMessage, SendMessageRequest, UserMessage
from app.services.cache_service import AnswerCache, CacheUnavailable
from app.services.case_mapper import mask_case
from app.services.conversation_service import MSG_CONVERSATION_NOT_FOUND, utcnow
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
    ) -> None:
        self._settings = settings
        self._repo = repo
        self._engine = engine
        self._limiters = question_limiters
        self._small_talk = small_talk
        self._config_versions = config_versions or {}
        self._cache = cache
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

    async def start(self) -> None:
        """Seed the ETA of each mode with its latest stored answers (oldest first, so the newest ends up first)."""
        for mode in AnswerMode:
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
        if mode == DOC_CHECK:  # contract v2.3.0: switched off until the document check exists (DK2)
            raise ApiError(ErrorCode.MODE_UNAVAILABLE, MSG_DOC_CHECK_UNAVAILABLE, 409)
        if request.attachment_ids:  # D37, contract 8.23: only doc_check takes attachments
            raise ApiError(ErrorCode.ATTACHMENT_NOT_ALLOWED, MSG_ATTACHMENT_NOT_ALLOWED, 422)
        if not self._engine.ready:
            raise ApiError(
                ErrorCode.ENGINE_NOT_READY,
                MSG_ENGINE_NOT_READY,
                503,
                headers={"Retry-After": str(ENGINE_RETRY_AFTER_SECONDS)},
            )
        retry_after = await self._limiters[mode].hit(f"{mode}:{user_id}")
        if retry_after is not None:
            raise rate_limited(retry_after, f"Bạn gửi câu hỏi quá nhanh. Vui lòng thử lại sau {retry_after} giây.")
        small_talk = self._small_talk.reply(request.content)
        if scenario == "busy" and small_talk is None:
            eta = max(1, self._queue.eta_seconds(1, mode))
            raise _busy_error(
                self._settings.qa_max_queue, eta, self._queue.eta_seconds(self._settings.qa_max_queue, mode)
            )
        today = date.today()
        lookup_started = time.perf_counter()
        cached, cache_down = (None, False) if small_talk is not None else await self._cached(request, today)
        ticket: Ticket | None = None
        if cached is None and small_talk is None:
            try:
                ticket = self._queue.enter(mode)  # before anything is stored: a full queue answers 503, not a stream
            except QueueFull as full:
                raise _busy_error(full.waiting, full.retry_after, full.eta_seconds) from None

        try:
            now = utcnow()
            content = mask_pii(request.content)  # PRD 11.1: masked before it is stored or echoed back
            user = await self._repo.add_message(
                MessageRecord(id=uuid4(), conversation_id=conversation_id, role="user", content=content, created_at=now)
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
        job = _Job(request, scenario, today, ticket, cached, cache_down, lookup_started, small_talk)
        task = asyncio.create_task(self._process(conversation, assistant, job, events))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return Submission(user_message=user_message, assistant_message_id=assistant.id, events=events, result=task)

    async def aclose(self) -> None:
        for task in list(self._tasks):
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)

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
            # no question text in the log (PRD 11.1)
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
