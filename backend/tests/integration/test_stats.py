"""`/admin/stats` and `/admin/feedback` SQL against hand counts (S3 DoD). Rows live in 2001, so the dev data of
the shared database never falls inside the period; everything is rolled back afterwards."""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.config import get_settings
from app.db.session import create_engine
from app.repositories.postgres import PostgresRepository
from app.repositories.records import MessageRecord
from app.repositories.stats import StatsRepository
from app.services.stats_service import StatsService
from tests.helpers import assert_matches

pytestmark = pytest.mark.integration

T0 = datetime(2001, 1, 10, 9, 0, tzinfo=UTC)
FIRST, GRAPH = {"source": "first_stage"}, {"source": "graph"}


@dataclass
class Fixture:
    repo: PostgresRepository
    stats: StatsService
    ids: dict[str, UUID]
    conversation_id: UUID
    user_id: UUID


def cite(unit: str, source: dict[str, str]) -> dict[str, Any]:
    return {"id": unit, **source}


def issues(errors: list[str], warnings: list[str]) -> dict[str, Any]:
    return {"errors": [{"code": c} for c in errors], "warnings": [{"code": c} for c in warnings]}


ANSWERS: dict[str, dict[str, Any]] = {
    "answered": dict(
        state="completed", status="answered", generator="llm", context=[FIRST, GRAPH],
        citations=[cite("L91_2025.D2.K4", GRAPH)], check_result=issues(["E6"], ["W1"]),
        prompt_tokens=1000, completion_tokens=100, llm_calls=1, ms_total=1000, ms_retrieval=20, ms_queue_wait=0,
    ),
    "fallback": dict(
        state="completed", status="fallback", generator="llm", context=[FIRST], partial_refusal=True,
        citations=[cite("L91_2025.D23.K1", FIRST), cite("L91_2025.D23.K2", FIRST)], check_result=issues([], ["W1"]),
        prompt_tokens=2000, completion_tokens=200, llm_calls=2, ms_total=3000, ms_retrieval=40, ms_queue_wait=500,
    ),
    "refused": dict(
        state="completed", status="refused", generator="extractive", context=[], check_result=issues([], []),
        prompt_tokens=0, completion_tokens=0, llm_calls=0, ms_total=100, ms_retrieval=10, ms_queue_wait=0,
    ),
    "cached": dict(
        state="completed", status="answered", generator="llm", context=[GRAPH], cache_hit=True,
        check_result=issues([], []), prompt_tokens=0, completion_tokens=0, llm_calls=0, ms_total=5, ms_retrieval=0,
        ms_queue_wait=0,
    ),
    "failed": dict(state="failed", error={"code": "INTERNAL", "message": "x"}),
    "pending": dict(state="pending"),
    # small talk: only `questions.chitchat` counts it (PRD appendix D)
    "chitchat": dict(state="completed", status="chitchat", ms_total=3, ms_retrieval=0, ms_queue_wait=0),
}  # fmt: skip


@pytest.fixture
async def fx() -> AsyncIterator[Fixture]:
    engine = create_engine(get_settings())
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            try:
                sessions = async_sessionmaker(
                    bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
                )
                repo = PostgresRepository(sessions)
                user = await repo.create_user(f"stats.{uuid4().hex[:8]}", "h", T0)
                assert user is not None
                conversation = await repo.create_conversation(user.id, "t", T0)
                ids = {}
                rows = [*ANSWERS.items(), ("outside", {**ANSWERS["answered"]})]
                for minute, (name, values) in enumerate(rows):
                    at = T0 + timedelta(minutes=minute) if name != "outside" else datetime(2001, 2, 15, tzinfo=UTC)
                    question = await repo.add_message(
                        MessageRecord(uuid4(), conversation.id, "user", f"câu hỏi {name}", at)
                    )
                    answer = MessageRecord(
                        uuid4(), conversation.id, "assistant", f"trả lời {name}", at, reply_to=question.id, **values
                    )
                    answer.completed_at = at + timedelta(seconds=5) if values["state"] == "completed" else None
                    ids[name] = (await repo.add_message(answer)).id
                await repo.upsert_feedback(ids["answered"], 1, None, T0 + timedelta(hours=1))
                await repo.upsert_feedback(ids["fallback"], -1, "khó đọc", T0 + timedelta(hours=2))
                yield Fixture(repo, StatsService(StatsRepository(sessions)), ids, conversation.id, user.id)
            finally:
                await transaction.rollback()
    finally:
        await engine.dispose()


async def test_stats_match_hand_counts(fx: Fixture) -> None:
    await fx.repo.upsert_feedback(fx.ids["chitchat"], 1, None, T0 + timedelta(hours=3))  # not counted either
    stats = (await fx.stats.stats(date(2001, 1, 1), date(2001, 1, 31), date(2001, 1, 31))).model_dump(
        mode="json", by_alias=True
    )
    assert_matches(stats, "AdminStats")
    assert stats["period"] == {"from": "2001-01-01", "to": "2001-01-31"}
    assert stats["questions"] == {
        "total": 5, "answered": 2, "fallback": 1, "refused": 1, "failed": 1, "partial_refusal": 1, "cache_hits": 1,
        "chitchat": 1,
    }  # fmt: skip
    assert stats["generator"] == {"llm": 3, "extractive": 1}
    assert stats["feedback"] == {"up": 1, "down": 1}
    # 3 completed answers with a non-empty context; 2 of them saw a graph passage, 1 cited one
    assert stats["graph"] == {
        "answers_with_graph_context": 2,
        "answers_citing_graph": 1,
        "graph_context_rate": 0.6667,
        "graph_citation_rate": 0.3333,
    }
    # answers with an LLM call: prompt [1000, 2000] -> p95 = 1000 + 0.95 * 1000
    assert stats["tokens"] == {"prompt_avg": 1500.0, "prompt_p95": 1950.0, "completion_avg": 150.0}
    # non-cached completed: total [100, 1000, 3000], retrieval [10, 20, 40], queue [0, 0, 500]
    assert stats["latency_ms"] == {
        "total_p50": 1000.0, "total_p95": 2800.0, "retrieval_p50": 20.0, "retrieval_p95": 38.0,
        "queue_wait_p95": 450.0,
    }  # fmt: skip
    assert stats["llm_calls_avg"] == 1.0
    assert stats["check_issues"] == {"E6": 1, "W1": 2}


async def test_empty_period_gives_zeros_and_nulls(fx: Fixture) -> None:
    stats = (await fx.stats.stats(date(2000, 1, 1), date(2000, 1, 31), date(2001, 1, 31))).model_dump(
        mode="json", by_alias=True
    )
    assert stats["questions"]["total"] == 0
    assert stats["graph"]["graph_context_rate"] is None and stats["graph"]["graph_citation_rate"] is None
    assert set(stats["tokens"].values()) == {None} and set(stats["latency_ms"].values()) == {None}
    assert stats["llm_calls_avg"] is None and stats["check_issues"] == {}


async def test_feedback_page(fx: Fixture) -> None:
    everything = (await fx.stats.feedback_page(None, 100, None)).items  # the dev database may hold newer feedback
    mine = [i.message_id for i in everything if i.message_id in fx.ids.values()]
    assert mine == [fx.ids["fallback"], fx.ids["answered"]]  # newest feedback first
    position = [i.message_id for i in everything].index(fx.ids["fallback"])

    first = await fx.stats.feedback_page(None, position + 1, None)
    payload = first.model_dump(mode="json")
    assert_matches(payload, "AdminFeedbackPage")
    item = payload["items"][-1]
    assert (item["question"], item["answer"], item["note"]) == ("câu hỏi fallback", "trả lời fallback", "khó đọc")
    assert (item["score"], item["status"], item["generator"]) == (-1, "fallback", "llm")
    assert item["cited_ids"] == ["L91_2025.D23.K1", "L91_2025.D23.K2"]
    assert first.next_cursor is not None
    rest = await fx.stats.feedback_page(None, 1, first.next_cursor)
    assert [i.message_id for i in rest.items] == [fx.ids["answered"]]
    liked = (await fx.stats.feedback_page(1, 100, None)).items
    assert fx.ids["answered"] in {i.message_id for i in liked} and all(i.score == 1 for i in liked)

    conversation = await fx.repo.get_conversation(fx.user_id, fx.conversation_id)
    assert conversation is not None
    conversation.deleted_at = T0 + timedelta(days=1)
    await fx.repo.save_conversation(conversation)
    page = await fx.stats.feedback_page(None, 100, None)
    assert not set(fx.ids.values()) & {i.message_id for i in page.items}  # hidden with the deleted conversation
