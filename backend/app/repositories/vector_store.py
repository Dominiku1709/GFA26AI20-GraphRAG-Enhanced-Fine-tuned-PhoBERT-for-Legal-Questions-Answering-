"""Exact dense search in PostgreSQL + pgvector: a drop-in for the frozen engine's `faiss.IndexFlatIP` (PRD 8.1, 9.1).

`search(x, k)` keeps the FAISS contract: `x` has shape (n, d); the result is `(scores, ordinals)`, both shape (n, k),
float32 / int64, where an ordinal is the position in `meta.json["ids"]`. Slots beyond the number of passages hold
-FLT_MAX / -1, as in FAISS. No validity filtering here: the engine filters (PRD 9.1).

Exact ties: FAISS `IndexFlatIP` puts the **higher** id first (checked on faiss-cpu 1.15.1 with 4,056 x 768 vectors,
k = 5 / 50 / 100: every tie run came out in descending id order), so ties are broken by `ordinal DESC`.
Blocking on purpose: the engine runs in a worker thread (PRD 8.1), so this uses a sync (psycopg) engine.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np
from sqlalchemy import Connection, Engine, Executable, Row, func, select

from app.db.models import EMBEDDING_DIM, Passage

EMPTY_SCORE = np.float32(-np.finfo(np.float32).max)
EMPTY_ORDINAL = -1


class PgVectorIndex:
    d = EMBEDDING_DIM

    def __init__(self, bind: Engine | Connection) -> None:
        self._bind = bind

    @property
    def ntotal(self) -> int:
        return self._execute(select(func.count()).select_from(Passage))[0][0]

    def search(self, x: Any, k: int) -> tuple[np.ndarray, np.ndarray]:
        queries = np.asarray(x, dtype=np.float32)
        if queries.ndim != 2 or queries.shape[1] != self.d:
            raise ValueError(f"query must have shape (n, {self.d}), got {queries.shape}")
        if k < 1:
            raise ValueError(f"k must be >= 1, got {k}")
        scores = np.full((len(queries), k), EMPTY_SCORE, dtype=np.float32)
        ordinals = np.full((len(queries), k), EMPTY_ORDINAL, dtype=np.int64)
        for row, query in enumerate(queries):
            hits = self._top_k(query, k)
            ordinals[row, : len(hits)] = [ordinal for ordinal, _ in hits]
            scores[row, : len(hits)] = [score for _, score in hits]
        return scores, ordinals

    def _top_k(self, query: np.ndarray, k: int) -> Sequence[Row[tuple[int, float]]]:
        return self._execute(top_k_statement(query, k))

    def _execute(self, statement: Executable) -> Sequence[Row[Any]]:
        if isinstance(self._bind, Connection):
            return self._bind.execute(statement).all()
        with self._bind.connect() as connection:
            return connection.execute(statement).all()


def top_k_statement(query: np.ndarray, k: int) -> Executable:
    """PRD 9.1: `-(embedding <#> q)` is the inner product (= cosine on L2-normalized vectors); exact scan, no ANN."""
    distance = Passage.embedding.max_inner_product(query)
    return select(Passage.ordinal, (-distance).label("score")).order_by(distance, Passage.ordinal.desc()).limit(k)
