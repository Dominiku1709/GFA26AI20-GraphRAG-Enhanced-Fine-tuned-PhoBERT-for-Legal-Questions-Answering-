"""Conversations, message history and feedback for one user."""

from datetime import UTC, datetime
from uuid import UUID

from app.core.errors import ApiError, ErrorCode, not_found
from app.core.privacy import mask_optional, mask_pii
from app.repositories import Repository
from app.repositories.records import ConversationRecord, MessageRecord
from app.schemas.conversation import Conversation, ConversationPage
from app.schemas.feedback import Feedback, FeedbackRequest
from app.schemas.message import Message, MessagePage
from app.services.mappers import to_conversation, to_feedback, to_message
from app.services.pagination import decode_cursor, encode_cursor, invalid_cursor

MSG_CONVERSATION_NOT_FOUND = "Không tìm thấy hội thoại."
MSG_MESSAGE_NOT_FOUND = "Không tìm thấy tin nhắn."
MSG_ANSWER_NOT_COMPLETED = "Câu trả lời chưa hoàn tất, chưa thể đánh giá."


def utcnow() -> datetime:
    return datetime.now(UTC)


class ConversationService:
    def __init__(self, repo: Repository) -> None:
        self._repo = repo

    async def _conversation(self, user_id: UUID, conversation_id: UUID) -> ConversationRecord:
        record = await self._repo.get_conversation(user_id, conversation_id)
        if record is None:
            raise not_found(MSG_CONVERSATION_NOT_FOUND)
        return record

    async def _to_schema(self, record: ConversationRecord) -> Conversation:
        count, last_at = await self._repo.message_stats(record.id)
        return to_conversation(record, count, last_at)

    async def require_conversation(self, user_id: UUID, conversation_id: UUID) -> ConversationRecord:
        return await self._conversation(user_id, conversation_id)

    async def create(self, user_id: UUID, title: str | None) -> Conversation:
        record = await self._repo.create_conversation(user_id, mask_optional(title), utcnow())
        return await self._to_schema(record)

    async def list(self, user_id: UUID, limit: int, cursor: str | None) -> ConversationPage:
        after = None
        if cursor is not None:
            payload = decode_cursor(cursor)
            try:
                after = (datetime.fromisoformat(payload["u"]), UUID(payload["i"]))
            except (KeyError, TypeError, ValueError) as exc:
                raise invalid_cursor() from exc
        records = await self._repo.list_conversations(user_id, limit + 1, after)
        page, more = records[:limit], len(records) > limit
        next_cursor = encode_cursor({"u": page[-1].updated_at.isoformat(), "i": str(page[-1].id)}) if more else None
        return ConversationPage(items=[await self._to_schema(r) for r in page], next_cursor=next_cursor)

    async def get(self, user_id: UUID, conversation_id: UUID) -> Conversation:
        return await self._to_schema(await self._conversation(user_id, conversation_id))

    async def rename(self, user_id: UUID, conversation_id: UUID, title: str) -> Conversation:
        record = await self._conversation(user_id, conversation_id)
        record.title = mask_pii(title)
        record.updated_at = utcnow()
        await self._repo.save_conversation(record)
        return await self._to_schema(record)

    async def delete(self, user_id: UUID, conversation_id: UUID) -> None:
        record = await self._conversation(user_id, conversation_id)
        record.deleted_at = utcnow()
        await self._repo.save_conversation(record)
        await self._repo.delete_conversation_attachments(conversation_id)  # soft delete: no CASCADE (D38)

    # ------------------------------------------------------------------ messages
    async def list_messages(
        self, user_id: UUID, conversation_id: UUID, limit: int, cursor: str | None, *, include_debug: bool
    ) -> MessagePage:
        """First page = newest `limit` messages, oldest first inside the page; `next_cursor` = older page."""
        await self._conversation(user_id, conversation_id)
        before_seq = None
        if cursor is not None:
            before_seq = decode_cursor(cursor).get("s")
            if not isinstance(before_seq, int):
                raise invalid_cursor()
        records = await self._repo.list_messages(conversation_id, limit + 1, before_seq)
        page, more = records[:limit], len(records) > limit
        page.reverse()
        items = [await self._message(r, include_debug=include_debug) for r in page]
        return MessagePage(items=items, next_cursor=encode_cursor({"s": page[0].seq}) if more else None)

    async def get_message(
        self, user_id: UUID, conversation_id: UUID, message_id: UUID, *, include_debug: bool
    ) -> Message:
        await self._conversation(user_id, conversation_id)
        record = await self._repo.get_message(message_id)
        if record is None or record.conversation_id != conversation_id:
            raise not_found(MSG_MESSAGE_NOT_FOUND)
        return await self._message(record, include_debug=include_debug)

    async def _message(self, record: MessageRecord, *, include_debug: bool) -> Message:
        feedback = await self._repo.get_feedback(record.id) if record.role == "assistant" else None
        return to_message(record, feedback, include_debug=include_debug)

    # ------------------------------------------------------------------ feedback
    async def _answer_of_user(self, user_id: UUID, message_id: UUID) -> MessageRecord:
        record = await self._repo.get_message(message_id)
        if record is None or record.role != "assistant":
            raise not_found(MSG_MESSAGE_NOT_FOUND)
        if await self._repo.get_conversation(user_id, record.conversation_id) is None:
            raise not_found(MSG_MESSAGE_NOT_FOUND)
        return record

    async def put_feedback(self, user_id: UUID, message_id: UUID, request: FeedbackRequest) -> Feedback:
        record = await self._answer_of_user(user_id, message_id)
        if record.state != "completed":
            raise ApiError(ErrorCode.INVALID_STATE, MSG_ANSWER_NOT_COMPLETED, 409)
        feedback = await self._repo.upsert_feedback(message_id, request.score, mask_optional(request.note), utcnow())
        return to_feedback(feedback)

    async def delete_feedback(self, user_id: UUID, message_id: UUID) -> None:
        await self._answer_of_user(user_id, message_id)
        await self._repo.delete_feedback(message_id)
