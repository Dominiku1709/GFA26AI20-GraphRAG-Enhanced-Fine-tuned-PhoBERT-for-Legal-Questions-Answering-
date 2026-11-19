"""`scripts/export_answers.py` on the real database, inside a transaction that is rolled back (PRD D32)."""

from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID, uuid4

import pytest
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Conversation, Feedback, Message, User
from app.db.session import create_sync_engine
from scripts.export_answers import build_export, fetch
from tests.helpers import assert_matches, example_json

pytestmark = pytest.mark.integration

EXAMPLE = example_json("assistant_message_fallback_debug.json")
DAY = datetime(2026, 11, 18, 9, 0, tzinfo=UTC)


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_sync_engine(get_settings())
    with engine.connect() as conn:
        transaction = conn.begin()
        try:
            yield Session(bind=conn, join_transaction_mode="create_savepoint")
        finally:
            transaction.rollback()
    engine.dispose()


def ask(session: Session, user: User, question: str, *, generator: str = "llm", deleted: bool = False) -> UUID:
    conversation = Conversation(user_id=user.id, title="t", deleted_at=DAY if deleted else None)
    session.add(conversation)
    session.flush()
    asked = Message(conversation_id=conversation.id, role="user", content=question, created_at=DAY)
    session.add(asked)
    session.flush()
    debug: dict[str, Any] = EXAMPLE["debug"]
    answer = Message(
        conversation_id=conversation.id,
        role="assistant",
        reply_to=asked.id,
        state="completed",
        status=EXAMPLE["status"],
        generator=generator,
        content=EXAMPLE["content"],
        citations=EXAMPLE["citations"],
        check_result=debug["check"],
        context=debug["context"],
        analysis=debug["analysis"],
        first_draft=debug["first_draft"],
        tries=debug["tries"],
        fallback=debug["fallback"],
        as_of=date(2026, 11, 18),
        usage_model="ollama:qwen3.5:4b",
        prompt_tokens=1000,
        completion_tokens=100,
        llm_calls=2,
        ms_queue_wait=0.0,
        ms_retrieval=50.0,
        ms_total=4000.0,
        config_version="b4c24a0975c8",
        created_at=DAY,
        completed_at=DAY,
    )
    session.add(answer)
    session.flush()
    return answer.id


def test_export(session: Session) -> None:
    tag = uuid4().hex[:6]
    run_user, other = User(username=f"e2e.r.t{tag}.a", password_hash="h"), User(username=f"x{tag}", password_hash="h")
    session.add_all([run_user, other])
    session.flush()
    first = ask(session, run_user, "Câu một?")
    ask(session, run_user, "Câu hai?", generator="extractive")
    ask(session, run_user, "Đã xoá?", deleted=True)
    ask(session, other, "Người khác?")
    session.add(Feedback(message_id=first, score=-1, note="sai"))
    session.flush()

    results = fetch(session, user_prefix=f"e2e.r.t{tag}.", labels={str(first): "N001"})
    assert [(r["qid"], r["question"], r["generator"]) for r in results] == [
        ("N001", "Câu một?", "llm"),
        (None, "Câu hai?", "extractive"),
    ]  # deleted conversation and the other account are left out
    contract_part = {k: v for k, v in results[0].items() if k not in {"qid", "user", "question", "config_version"}}
    assert_matches(contract_part, "AssistantMessage")
    assert results[0]["debug"]["first_draft"] == EXAMPLE["debug"]["first_draft"]
    assert results[0]["feedback"]["score"] == -1 and results[0]["user"] == run_user.username

    assert fetch(session, user_prefix=f"e2e.r.t{tag}.", generator="extractive")[0]["question"] == "Câu hai?"
    assert fetch(session, user_prefix=f"e2e.r.t{tag}.", end=date(2026, 11, 17)) == []
    assert len(fetch(session, user_prefix=f"e2e.r.t{tag}.", start=date(2026, 11, 18), end=date(2026, 11, 18))) == 2

    data = build_export(get_settings(), results, {"user_prefix": f"e2e.r.t{tag}."})
    llm = data["summary"]["llm"]
    assert llm["count"] == 1 and llm["outcome"] == {EXAMPLE["status"]: 1} and llm["seconds"]["p50"] == 4.0
    assert llm["tokens"] == {"prompt": 1000, "completion": 100, "llm_calls": 2}
    assert llm["feedback"] == {"up": 0, "down": 1} and llm["config_versions"] == ["b4c24a0975c8"]
    assert data["export"]["count"] == 2 and data["export"]["config_matches_current"] is True
    assert data["backend"]["config_version"] == "b4c24a0975c8"
