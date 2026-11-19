"""Exact answer cache in Redis (PRD 9.3): `qa:{mode}:{version}:{generator}:{sha256(normalized_question)}`, 7 days.

The engine also reads the raw question (citation check, extractive answer) and the application date, so two
questions with the same normalized text can still get different answers. A hit is therefore used only when the
stored (masked) question and `as_of` equal the new ones; anything else is a miss and the entry is overwritten.
Everything stored is already PII-masked, including the text the key is hashed from.
"""

import dataclasses
import hashlib
import json
import logging
from collections.abc import Callable, Mapping
from datetime import date
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.privacy import mask_pii
from app.services.engine_result import EngineAnswer

logger = logging.getLogger(__name__)

QuestionKey = Callable[[str, date], tuple[str, str]]  # (question, today) -> (normalized question, as_of ISO date)


class CacheUnavailable(Exception):
    """Redis could not be read: answer without the cache and say so (`CACHE_UNAVAILABLE`)."""


class AnswerCache:
    def __init__(self, redis: Redis, ttl_seconds: int, versions: Mapping[str, str], question_key: QuestionKey) -> None:
        self._redis = redis
        self._ttl = ttl_seconds
        self._versions = versions  # mode -> config_version / case_config_version
        self._question_key = question_key

    def _locate(self, mode: str, generator: str, question: str, today: date) -> tuple[str, str]:
        normalized, as_of = self._question_key(question, today)
        digest = hashlib.sha256(mask_pii(normalized).encode("utf-8")).hexdigest()
        return f"qa:{mode}:{self._versions[mode]}:{generator}:{digest}", as_of

    async def get(self, mode: str, generator: str, question: str, today: date) -> EngineAnswer | None:
        key, as_of = self._locate(mode, generator, question, today)
        try:
            raw = await self._redis.get(key)
        except (RedisError, OSError) as exc:
            raise CacheUnavailable(type(exc).__name__) from exc
        if raw is None:
            return None
        entry = json.loads(raw)
        if entry["question"] != mask_pii(question) or entry["as_of"] != as_of:
            return None
        answer = entry["answer"]
        return EngineAnswer(**{**answer, "as_of": date.fromisoformat(answer["as_of"])})

    async def put(self, mode: str, generator: str, question: str, today: date, answer: EngineAnswer) -> None:
        """`answer` must already be masked. Failures are logged and ignored: the answer is stored in the DB anyway."""
        key, as_of = self._locate(mode, generator, question, today)
        entry: dict[str, Any] = {
            "question": mask_pii(question),
            "as_of": as_of,
            "answer": {**dataclasses.asdict(answer), "as_of": answer.as_of.isoformat()},
        }
        try:
            await self._redis.set(key, json.dumps(entry, ensure_ascii=False), ex=self._ttl)
        except (RedisError, OSError) as exc:
            logger.warning("Answer cache write failed (%s)", type(exc).__name__)
