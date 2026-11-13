"""PgVectorIndex without a database (PRD 12.1): SQL shape, FAISS-compatible input checks and output arrays."""

import numpy as np
import pytest
from sqlalchemy.dialects import postgresql

from app.db.models import EMBEDDING_DIM
from app.repositories.vector_store import EMPTY_ORDINAL, EMPTY_SCORE, PgVectorIndex, passage_rows, top_k_statement


class FakeIndex(PgVectorIndex):
    """Brute force in numpy with the same ordering rule as the SQL: score desc, then ordinal desc."""

    def __init__(self, vectors: np.ndarray) -> None:
        super().__init__(bind=None)  # type: ignore[arg-type]
        self.vectors = vectors

    def _top_k(self, query: np.ndarray, k: int) -> list[tuple[int, float]]:
        scores = self.vectors @ query
        order = sorted(range(len(scores)), key=lambda i: (-scores[i], -i))
        return [(i, float(scores[i])) for i in order[:k]]


def unit_vectors(*rows: list[float]) -> np.ndarray:
    matrix = np.zeros((len(rows), EMBEDDING_DIM), dtype=np.float32)
    for i, row in enumerate(rows):
        matrix[i, : len(row)] = row
    return matrix / np.linalg.norm(matrix, axis=1, keepdims=True)


def test_statement_is_exact_inner_product_with_faiss_tie_break() -> None:
    sql = str(top_k_statement(np.zeros(EMBEDDING_DIM, dtype=np.float32), 50).compile(dialect=postgresql.dialect()))
    assert " ".join(sql.split()) == (
        "SELECT passages.ordinal, -(passages.embedding <#> %(embedding_1)s) AS score FROM passages "
        "ORDER BY passages.embedding <#> %(embedding_1)s, passages.ordinal DESC LIMIT %(param_1)s::INTEGER"
    )  # exact scan, no validity filter: the engine filters (PRD 9.1)


def test_search_shapes_dtypes_and_tie_order() -> None:
    index = FakeIndex(unit_vectors([1, 0], [0.6, 0.8], [1, 0], [0, 1]))
    scores, ordinals = index.search(unit_vectors([1, 0]), 3)
    assert scores.shape == ordinals.shape == (1, 3)
    assert scores.dtype == np.float32 and ordinals.dtype == np.int64
    assert ordinals.tolist() == [[2, 0, 1]]  # exact tie between 0 and 2: higher ordinal first, like FAISS
    assert scores[0].tolist() == pytest.approx([1.0, 1.0, 0.6], abs=1e-6)


def test_search_pads_like_faiss_when_k_exceeds_rows() -> None:
    scores, ordinals = FakeIndex(unit_vectors([1, 0], [0, 1])).search(unit_vectors([1, 0], [0, 1]), 4)
    assert ordinals.tolist() == [[0, 1, EMPTY_ORDINAL, EMPTY_ORDINAL], [1, 0, EMPTY_ORDINAL, EMPTY_ORDINAL]]
    assert scores[0, 2] == scores[1, 3] == EMPTY_SCORE == np.float32(-3.4028235e38)


@pytest.mark.parametrize("shape", [(EMBEDDING_DIM,), (1, 10), (1, 2, EMBEDDING_DIM)])
def test_search_rejects_wrong_shape(shape: tuple[int, ...]) -> None:
    with pytest.raises(ValueError, match="shape"):
        FakeIndex(unit_vectors([1])).search(np.zeros(shape, dtype=np.float32), 1)


def test_search_rejects_bad_k() -> None:
    with pytest.raises(ValueError, match="k must be"):
        FakeIndex(unit_vectors([1])).search(unit_vectors([1]), 0)


def test_passage_rows_ordinal_and_doc_id() -> None:
    rows = passage_rows(
        ["L91_2025.D1", "ND13_2023.D2.K1"], ["con_hieu_luc"] * 2, unit_vectors([1], [0, 1]), {"L91_2025", "ND13_2023"}
    )
    assert [(r["id"], r["ordinal"], r["doc_id"]) for r in rows] == [
        ("L91_2025.D1", 0, "L91_2025"),
        ("ND13_2023.D2.K1", 1, "ND13_2023"),
    ]


@pytest.mark.parametrize(
    ("ids", "status", "vectors", "message"),
    [
        (["A.D1"], ["s", "s"], unit_vectors([1]), "length mismatch"),
        (["A.D1", "A.D1"], ["s", "s"], unit_vectors([1], [1]), "duplicate"),
        (["B.D1"], ["s"], unit_vectors([1]), "unknown documents"),
        (["A.D1"], ["s"], unit_vectors([1]) * 2, "not L2-normalized"),
        (["A.D1"], ["s"], np.ones((1, 10), dtype=np.float32), "shape"),
    ],
)
def test_passage_rows_rejects_bad_input(ids: list, status: list, vectors: np.ndarray, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        passage_rows(ids, status, vectors, {"A"})
