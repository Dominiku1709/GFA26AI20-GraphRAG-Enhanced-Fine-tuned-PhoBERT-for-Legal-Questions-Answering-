"""Question flow (PRD 5.2, contract section 4).

The pending assistant message is stored before `message.created`; processing runs in its own task so a client
disconnect never stops it, and the stored message is the source of truth for recovery (`GET .../messages/{id}`).
Every question goes through the queue (PRD 11.2): one LLM call at a time on the demo GPU.
"""

import asyncio
import logging
import time
from dataclasses import dataclass
from datetime import date
from typing import Protocol
from uuid import UUID, uuid4

from pydantic import BaseModel

from app.core.config import Settings
from app.core.errors import ApiError, ErrorCode, not_found
from app.core.privacy import mask_pii
from app.repositories import Repository
from app.repositories.records import ConversationRecord, MessageRecord
from app.schemas.events import SseDone, SseError, SseMessageCreated, SseStatus, Stage
from app.schemas.message import AssistantMessage, SendMessageRequest, UserMessage
from app.services.conversation_service import MSG_CONVERSATION_NOT_FOUND, utcnow
from app.services.engine_result import EngineAnswer, StageCallback
from app.services.mappers import to_assistant_message, to_user_message
from app.services.queue import ETA_HISTORY_SIZE, QaQueue, QueueFull, Ticket

logger = logging.getLogger(__name__)

TITLE_CHARS = 60
ENGINE_RETRY_AFTER_SECONDS = 10
MSG_BUSY = "Hệ thống đang bận, vui lòng thử lại sau ít phút."
MSG_ENGINE_NOT_READY = "Hệ thống đang khởi động, vui lòng thử lại sau."
MSG_PROCESSING_FAILED = "Đã xảy ra lỗi khi xử lý câu hỏi. Vui lòng thử lại."

SseEvent = tuple[str, BaseModel]


class AnswerEngine(Protocol):
    """`MockEngine` (QA_MODE=mock) or `LookupEngine` (real). Stage callbacks arrive on the event loop thread."""

    @property
    def ready(self) -> bool: ...

    async def answer(
        self, question: str, *, generator: str, scenario: str, today: date, on_stage: StageCallback
    ) -> EngineAnswer: ...


@dataclass
class Submission:
    user_message: UserMessage
    assistant_message_id: UUID
    events: asyncio.Queue[SseEvent]  # message.created, status*, then answer + done or error
    result: asyncio.Task[AssistantMessage]


class QaService:
    def __init__(
        self, settings: Settings, repo: Repository, engine: AnswerEngine, config_version: str | None = None
    ) -> None:
        self._settings = settings
        self._repo = repo
        self._engine = engine
        self._config_version = config_version
        self._queue = QaQueue(settings.qa_max_concurrency, settings.qa_max_queue, settings.qa_max_wait_seconds)
        self._tasks: set[asyncio.Task[AssistantMessage]] = set()
        self._queue_step = (settings.mock_delay_min + settings.mock_delay_max) / 4

    async def start(self) -> None:
        """Seed the ETA with the latest stored answers (oldest first, so the newest ends up first)."""
        for total_ms in reversed(await self._repo.recent_totals_ms(ETA_HISTORY_SIZE)):
            self._queue.record(total_ms)

    async def submit(
        self, user_id: UUID, conversation_id: UUID, request: SendMessageRequest, scenario: str
    ) -> Submission:
        conversation = await self._repo.get_conversation(user_id, conversation_id)
        if conversation is None:
            raise not_found(MSG_CONVERSATION_NOT_FOUND)
        if not self._engine.ready:
            raise ApiError(
                ErrorCode.ENGINE_NOT_READY,
                MSG_ENGINE_NOT_READY,
                503,
                headers={"Retry-After": str(ENGINE_RETRY_AFTER_SECONDS)},
            )
        if scenario == "busy":
            raise _busy_error(self._settings.qa_max_queue, max(1, self._queue.eta_seconds(1)))
        try:
            ticket = self._queue.enter()  # before anything is stored: a full queue answers 503, not a stream
        except QueueFull as full:
            raise _busy_error(full.waiting, full.retry_after) from None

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
                )
            )
        except BaseException:
            self._queue.leave(ticket)
            raise

        events: asyncio.Queue[SseEvent] = asyncio.Queue()
        user_message = to_user_message(user)
        events.put_nowait(
            ("message.created", SseMessageCreated(user_message=user_message, assistant_message_id=assistant.id))
        )
        task = asyncio.create_task(self._process(conversation, assistant, request, scenario, events, ticket))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return Submission(user_message=user_message, assistant_message_id=assistant.id, events=events, result=task)

    async def aclose(self) -> None:
        for task in list(self._tasks):
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)

    async def _simulate_queue(self, events: asyncio.Queue[SseEvent]) -> None:
        """Mock `queued` scenario: two positions, then a free worker (same shape as sse_answered.txt)."""
        for position in (2, 1):
            events.put_nowait(_queued(position, self._queue.eta_seconds(position)))
            await asyncio.sleep(self._queue_step)

    async def _process(
        self,
        conversation: ConversationRecord,
        assistant: MessageRecord,
        request: SendMessageRequest,
        scenario: str,
        events: asyncio.Queue[SseEvent],
        ticket: Ticket,
    ) -> AssistantMessage:
        def on_stage(stage: str) -> None:
            events.put_nowait(("status", SseStatus(stage=Stage(stage), queue_position=None, eta_seconds=None)))

        queued_at = time.perf_counter()
        try:
            try:
                if scenario == "queued":
                    await self._simulate_queue(events)
                await self._queue.wait(ticket, lambda position, eta: events.put_nowait(_queued(position, eta)))
                started = time.perf_counter()
                answer = await self._engine.answer(
                    request.content,
                    generator=request.generator.value,
                    scenario=scenario,
                    today=date.today(),
                    on_stage=on_stage,
                )
                finished = time.perf_counter()
            finally:
                self._queue.leave(ticket)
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

        _fill_answer(assistant, answer)
        assistant.config_version = self._config_version
        assistant.ms_queue_wait = round((started - queued_at) * 1000, 1)
        assistant.ms_total = round((finished - started) * 1000, 1)
        assistant.completed_at = utcnow()
        await self._finish(conversation, assistant)
        self._queue.record(assistant.ms_total)
        message = to_assistant_message(assistant, None, include_debug=request.debug)
        assert message.timings_ms is not None
        events.put_nowait(("answer", message))
        events.put_nowait(("done", SseDone(assistant_message_id=assistant.id, timings_ms=message.timings_ms)))
        return message

    async def _finish(self, conversation: ConversationRecord, assistant: MessageRecord) -> None:
        await self._repo.save_message(assistant)
        conversation.updated_at = assistant.completed_at or utcnow()
        await self._repo.save_conversation(conversation)


def _queued(position: int, eta_seconds: int) -> SseEvent:
    return "status", SseStatus(stage=Stage.queued, queue_position=position, eta_seconds=eta_seconds)


def _busy_error(waiting: int, retry_after: int) -> ApiError:
    return ApiError(
        ErrorCode.BUSY,
        MSG_BUSY,
        503,
        details={"queue_size": waiting},
        headers={"Retry-After": str(retry_after)},
    )


def _fill_answer(record: MessageRecord, answer: EngineAnswer) -> None:
    """Free text that may echo the question is masked like the question itself (PRD 11.1)."""
    record.state = "completed"
    record.status = answer.status
    record.generator = answer.generator
    record.content = mask_pii(answer.content)
    record.citations = answer.citations
    record.check_result = answer.check
    record.context = answer.context
    record.analysis = {
        **answer.analysis,
        "normalized_question": mask_pii(answer.analysis["normalized_question"]),
        "retrieval_query": mask_pii(answer.analysis["retrieval_query"]),
    }
    record.first_draft = (
        {**answer.first_draft, "content": mask_pii(answer.first_draft["content"])} if answer.first_draft else None
    )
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
