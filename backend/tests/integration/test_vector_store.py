"""PgVectorIndex on real pgvector against faiss.IndexFlatIP on the same vectors (PRD 9.1, risk "float pgvector vs
FAISS"). Run: pytest -m integration (faiss comes from the `migrate` group: `uv sync --all-groups`).

The passages table is emptied inside a transaction that is rolled back, so real data is untouched.
"""

from collections.abc import Iterator

import numpy as np
import pytest
from sqlalchemy import Connection, delete, insert

from app.core.config import get_settings
from app.db.models import EMBEDDING_DIM, Passage
from app.db.session import create_sync_engine
from app.repositories.vector_store import PgVectorIndex

faiss = pytest.importorskip("faiss")

pytestmark = pytest.mark.integration

ROWS = 4056  # same size as the real corpus (PRD 8.5)
TIE_TOLERANCE = 1e-5  # PRD 12.2 P2


@pytest.fixture
def conn() -> Iterator[Connection]:
    engine = create_sync_engine(get_settings())
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            try:
                yield connection
            finally:
                transaction.rollback()
    finally:
        engine.dispose()


def corpus(rng: np.random.Generator) -> np.ndarray:
    vectors = rng.standard_normal((ROWS, EMBEDDING_DIM)).astype(np.float32)
    for group in range(20):  # duplicated passages => exact ties, the case where the tie-break order matters
        ids = rng.choice(ROWS, size=3, replace=False)
        vectors[ids] = vectors[group]
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def load(conn: Connection, vectors: np.ndarray) -> None:
    conn.execute(delete(Passage))
    rows = [
        {"id": f"T.D{i}", "ordinal": i, "doc_id": "T", "status": "con_hieu_luc", "embedding": v}
        for i, v in enumerate(vectors)
    ]
    conn.execute(insert(Passage), rows)


def test_matches_faiss_flat_ip(conn: Connection) -> None:
    rng = np.random.default_rng(42)
    vectors = corpus(rng)
    load(conn, vectors)
    flat = faiss.IndexFlatIP(EMBEDDING_DIM)
    flat.add(vectors)
    index = PgVectorIndex(conn)
    assert index.ntotal == ROWS

    queries = np.vstack([vectors[:20], corpus(rng)[:10]])  # queries that hit the tie groups + unrelated ones
    for k in (5, 50):
        pg_scores, pg_ids = index.search(queries, k)
        faiss_scores, faiss_ids = flat.search(queries, k)
        np.testing.assert_allclose(pg_scores, faiss_scores, atol=TIE_TOLERANCE)
        swapped = pg_ids != faiss_ids
        # any order difference must be between near-equal scores (PRD 12.2 P2); exact ties must not differ at all
        assert np.all(np.abs(pg_scores[swapped] - faiss_scores[swapped]) < TIE_TOLERANCE)
        assert pg_ids[:20].tolist() == faiss_ids[:20].tolist()


def test_pads_when_k_exceeds_rows(conn: Connection) -> None:
    vectors = corpus(np.random.default_rng(0))[:3]
    load(conn, vectors)
    scores, ids = PgVectorIndex(conn).search(vectors[:1], 5)
    faiss_index = faiss.IndexFlatIP(EMBEDDING_DIM)
    faiss_index.add(vectors)
    faiss_scores, faiss_ids = faiss_index.search(vectors[:1], 5)
    assert ids.tolist() == faiss_ids.tolist()
    np.testing.assert_allclose(scores, faiss_scores, atol=TIE_TOLERANCE)
