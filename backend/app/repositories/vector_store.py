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
from sqlalchemy import Connection, Engine, Executable, Row, delete, func, insert, select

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

    def meta(self) -> dict[str, list[str]]:
        """`meta.json` of the FAISS index rebuilt from the table: `ids` / `status` in ordinal order."""
        rows = self._execute(select(Passage.id, Passage.status).order_by(Passage.ordinal))
        return {"ids": [r.id for r in rows], "status": [r.status for r in rows]}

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


def passage_rows(
    ids: Sequence[str], status: Sequence[str], vectors: np.ndarray, doc_ids: set[str]
) -> list[dict[str, Any]]:
    """`passages` rows from FAISS `meta.json` (`ids`, `status`) + the index vectors; ordinal = position in `ids`.

    Raises ValueError when the inputs do not line up, so a broken index never reaches the database.
    """
    if vectors.ndim != 2 or vectors.shape[1] != EMBEDDING_DIM:
        raise ValueError(f"vectors must have shape (n, {EMBEDDING_DIM}), got {vectors.shape}")
    if not len(ids) == len(status) == len(vectors):
        raise ValueError(f"length mismatch: {len(ids)} ids, {len(status)} status, {len(vectors)} vectors")
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate ids in meta.json")
    unknown = {pid.split(".")[0] for pid in ids} - doc_ids
    if unknown:
        raise ValueError(f"ids of unknown documents: {sorted(unknown)}")
    norms = np.linalg.norm(vectors, axis=1)
    if not np.allclose(norms, 1.0, atol=1e-4):  # inner product = cosine only on L2-normalized vectors (PRD 9.1)
        raise ValueError(f"vectors are not L2-normalized (norm {norms.min():.6f}..{norms.max():.6f})")
    return [
        {"id": pid, "ordinal": i, "doc_id": pid.split(".")[0], "status": st, "embedding": vec}
        for i, (pid, st, vec) in enumerate(zip(ids, status, vectors, strict=True))
    ]


def replace_passages(connection: Connection, rows: Sequence[dict[str, Any]]) -> None:
    """Swap the whole table in the caller's transaction, so a re-run never leaves a half-loaded index."""
    connection.execute(delete(Passage))
    connection.execute(insert(Passage), list(rows))
