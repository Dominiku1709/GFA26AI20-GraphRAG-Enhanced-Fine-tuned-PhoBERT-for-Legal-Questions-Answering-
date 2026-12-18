"""Read-only SQL for the admin pages (PRD 2.0 S3 3.3; contract `/admin/feedback`, `/admin/stats`, rule 8.10).

Statistics cover the assistant messages created in [start, end) (UTC); pending ones are not counted yet.
* questions / generator / graph / check_issues: completed (+ failed for `total`) answers, cache hits included.
* tokens: answers with at least one LLM call. latency_ms and llm_calls_avg: completed answers not served from cache.
* small talk (`status = chitchat`, PRD appendix D): only `chitchat` counts it; every other number leaves it out.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker

_PERIOD = "m.role = 'assistant' AND m.created_at >= :start AND m.created_at < :end"

_SUMMARY = text(f"""
SELECT
    count(*) FILTER (WHERE m.state IN ('completed', 'failed'))                       AS total,
    count(*) FILTER (WHERE m.state = 'completed' AND m.status = 'answered')           AS answered,
    count(*) FILTER (WHERE m.state = 'completed' AND m.status = 'fallback')           AS fallback,
    count(*) FILTER (WHERE m.state = 'completed' AND m.status = 'refused')            AS refused,
    count(*) FILTER (WHERE m.state = 'failed')                                        AS failed,
    count(*) FILTER (WHERE m.state = 'completed' AND m.partial_refusal)               AS partial_refusal,
    count(*) FILTER (WHERE m.state = 'completed' AND m.cache_hit)                     AS cache_hits,
    count(*) FILTER (WHERE m.state = 'completed' AND m.generator = 'llm')             AS llm,
    count(*) FILTER (WHERE m.state = 'completed' AND m.generator = 'extractive')      AS extractive,
    count(f.score) FILTER (WHERE f.score = 1)                                         AS up,
    count(f.score) FILTER (WHERE f.score = -1)                                        AS down,
    count(*) FILTER (WHERE m.state = 'completed'
                     AND CASE jsonb_typeof(m.context) WHEN 'array' THEN jsonb_array_length(m.context) ELSE 0 END > 0)
                                                                                      AS with_context,
    count(*) FILTER (WHERE m.state = 'completed' AND jsonb_path_exists(m.context, '$[*] ? (@.source == "graph")'))
                                                                                      AS graph_context,
    count(*) FILTER (WHERE m.state = 'completed' AND jsonb_path_exists(m.citations, '$[*] ? (@.source == "graph")'))
                                                                                      AS graph_citing,
    avg(m.prompt_tokens) FILTER (WHERE m.llm_calls > 0)                               AS prompt_avg,
    percentile_cont(0.95) WITHIN GROUP (ORDER BY m.prompt_tokens) FILTER (WHERE m.llm_calls > 0)
                                                                                      AS prompt_p95,
    avg(m.completion_tokens) FILTER (WHERE m.llm_calls > 0)                           AS completion_avg,
    percentile_cont(0.5) WITHIN GROUP (ORDER BY m.ms_total) FILTER (WHERE m.state = 'completed' AND NOT m.cache_hit)
                                                                                      AS total_p50,
    percentile_cont(0.95) WITHIN GROUP (ORDER BY m.ms_total) FILTER (WHERE m.state = 'completed' AND NOT m.cache_hit)
                                                                                      AS total_p95,
    percentile_cont(0.5) WITHIN GROUP (ORDER BY m.ms_retrieval)
        FILTER (WHERE m.state = 'completed' AND NOT m.cache_hit)                      AS retrieval_p50,
    percentile_cont(0.95) WITHIN GROUP (ORDER BY m.ms_retrieval)
        FILTER (WHERE m.state = 'completed' AND NOT m.cache_hit)                      AS retrieval_p95,
    percentile_cont(0.95) WITHIN GROUP (ORDER BY m.ms_queue_wait)
        FILTER (WHERE m.state = 'completed' AND NOT m.cache_hit)                      AS queue_wait_p95,
    avg(m.llm_calls) FILTER (WHERE m.state = 'completed' AND NOT m.cache_hit)         AS llm_calls_avg
FROM messages m
LEFT JOIN feedback f ON f.message_id = m.id
WHERE {_PERIOD} AND m.status IS DISTINCT FROM 'chitchat'
""")

_CHITCHAT = text(f"SELECT count(*) FROM messages m WHERE {_PERIOD} AND m.status = 'chitchat'")

_CHECK_ISSUES = text(f"""
SELECT issue ->> 'code' AS code, count(*) AS n
FROM messages m,
     jsonb_array_elements(coalesce(m.check_result -> 'errors', '[]') || coalesce(m.check_result -> 'warnings', '[]'))
         AS issue
WHERE {_PERIOD} AND m.state = 'completed'
GROUP BY 1
ORDER BY 1
""")

_FEEDBACK = """
SELECT f.message_id, m.conversation_id, f.score, f.note, coalesce(q.content, '') AS question, m.content AS answer,
       m.status, m.generator, jsonb_path_query_array(m.citations, '$[*].id') AS cited_ids,
       m.completed_at AS answered_at, f.updated_at AS feedback_at
FROM feedback f
JOIN messages m ON m.id = f.message_id
JOIN conversations c ON c.id = m.conversation_id
LEFT JOIN messages q ON q.id = m.reply_to
WHERE c.deleted_at IS NULL AND m.state = 'completed' {filters}
ORDER BY f.updated_at DESC, f.message_id DESC
LIMIT :limit
"""


class StatsRepository:
    def __init__(self, sessions: async_sessionmaker[Any]) -> None:
        self._sessions = sessions

    async def summary(self, start: datetime, end: datetime) -> tuple[dict[str, Any], dict[str, int]]:
        """(one row of counters / averages / percentiles, {issue code: count})."""
        params = {"start": start, "end": end}
        async with self._sessions() as session:
            row = dict((await session.execute(_SUMMARY, params)).mappings().one())
            row["chitchat"] = (await session.execute(_CHITCHAT, params)).scalar_one()
            issues = (await session.execute(_CHECK_ISSUES, params)).all()
        return row, {code: n for code, n in issues}

    async def feedback(
        self, score: int | None, limit: int, after: tuple[datetime, UUID] | None
    ) -> list[dict[str, Any]]:
        """Newest feedback first; feedback on soft-deleted conversations is hidden like the conversation itself."""
        filters, params = "", dict[str, Any](limit=limit)
        if score is not None:
            filters += " AND f.score = :score"
            params["score"] = score
        if after is not None:
            filters += " AND (f.updated_at, f.message_id) < (:after_at, :after_id)"
            params.update(after_at=after[0], after_id=after[1])
        async with self._sessions() as session:
            rows = await session.execute(text(_FEEDBACK.format(filters=filters)), params)
            return [dict(row) for row in rows.mappings()]
