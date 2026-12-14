"""Storage records -> contract schemas."""

from datetime import datetime

from app.repositories.records import ConversationRecord, FeedbackRecord, MessageRecord
from app.schemas.conversation import Conversation
from app.schemas.feedback import Feedback
from app.schemas.message import AssistantMessage, DebugInfo, Message, Timings, Usage, UserMessage


def to_conversation(record: ConversationRecord, message_count: int, last_message_at: datetime | None) -> Conversation:
    return Conversation.model_validate(
        {
            "id": record.id,
            "title": record.title,
            "message_count": message_count,
            "created_at": record.created_at,
            "updated_at": record.updated_at,
            "last_message_at": last_message_at,
        }
    )


def to_feedback(record: FeedbackRecord) -> Feedback:
    return Feedback.model_validate(
        {"message_id": record.message_id, "score": record.score, "note": record.note, "updated_at": record.updated_at}
    )


def to_user_message(record: MessageRecord) -> UserMessage:
    return UserMessage(
        id=record.id,
        conversation_id=record.conversation_id,
        role="user",
        content=record.content or "",
        created_at=record.created_at,
    )


def to_assistant_message(
    record: MessageRecord, feedback: FeedbackRecord | None, *, include_debug: bool
) -> AssistantMessage:
    completed = record.state == "completed"
    usage = (
        Usage(
            model=record.usage_model,
            prompt_tokens=record.prompt_tokens or 0,
            completion_tokens=record.completion_tokens or 0,
            llm_calls=record.llm_calls or 0,
        )
        if completed and record.usage_model is not None
        else None
    )
    timings = (
        Timings(queue_wait=record.ms_queue_wait or 0.0, retrieval=record.ms_retrieval or 0.0, total=record.ms_total)
        if completed and record.ms_total is not None
        else None
    )
    debug = None
    case = record.mode == "case_analysis"  # its check lives in case_analysis.check (contract v2.2.0)
    if include_debug and completed and record.analysis is not None and (case or record.check_result is not None):
        debug = DebugInfo.model_validate(
            {
                "analysis": record.analysis,
                "context": record.context or [],
                "check": record.check_result,
                "first_draft": record.first_draft,
                "tries": record.tries or 0,
                "fallback": bool(record.fallback),
            }
        )
    assert record.reply_to is not None
    return AssistantMessage.model_validate(
        {
            "mode": record.mode or "lookup",
            "case_analysis": record.case_analysis if completed else None,
            "id": record.id,
            "conversation_id": record.conversation_id,
            "role": "assistant",
            "reply_to": record.reply_to,
            "state": record.state,
            "status": record.status if completed else None,
            "generator": record.generator,
            "content": record.content if completed else None,
            "effective_note": record.effective_note,
            "partial_refusal": record.partial_refusal,
            "as_of": record.as_of,
            "citations": record.citations if completed else [],
            "system_warnings": record.system_warnings,
            "cache_hit": record.cache_hit,
            "usage": usage,
            "timings_ms": timings,
            "feedback": to_feedback(feedback) if feedback else None,
            "error": record.error if record.state == "failed" else None,
            "debug": debug,
            "created_at": record.created_at,
            "completed_at": record.completed_at,
            "attachment_ids": [],  # shortcut: no attachment can be sent before DK2; store them on the message then
            "doc_check": None,
        }
    )


def to_message(record: MessageRecord, feedback: FeedbackRecord | None, *, include_debug: bool) -> Message:
    if record.role == "user":
        return Message(to_user_message(record))
    return Message(to_assistant_message(record, feedback, include_debug=include_debug))
