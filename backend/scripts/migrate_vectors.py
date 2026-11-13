"""Move the dense index into PostgreSQL + pgvector (PRD S1 1.4): `faiss.index` + `meta.json` -> table `passages`.

Re-runnable: the table is replaced in one transaction. After loading it checks the row count and that
`PgVectorIndex` returns the same top-50 (ids + scores) as FAISS for sample queries taken from the index itself.

Usage (in backend/; needs `docker compose up -d postgres` and `alembic upgrade head`):
  uv run --group migrate python scripts/migrate_vectors.py
"""

import json
import sys
from pathlib import Path

import faiss  # migrate group only, never imported by the app
import numpy as np
from sqlalchemy.exc import OperationalError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings  # noqa: E402
from app.db.session import create_sync_engine  # noqa: E402
from app.repositories.vector_store import PgVectorIndex, passage_rows, replace_passages  # noqa: E402

TOLERANCE = 1e-5  # PRD 12.2 P2
SAMPLE_QUERIES = 20


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    settings = get_settings()
    index_dir = settings.artifacts_dir / "index" / settings.dense_model_name
    meta = json.loads((index_dir / "meta.json").read_text(encoding="utf-8"))
    flat = faiss.read_index(str(index_dir / "faiss.index"))
    if not isinstance(flat, faiss.IndexFlatIP):
        print(f"LỖI: cần IndexFlatIP (exact, inner product), gặp {type(flat).__name__}")
        return 1
    vectors = flat.reconstruct_n(0, flat.ntotal)
    documents = json.loads((settings.data_dir / "corpus" / "documents.json").read_text(encoding="utf-8"))
    try:
        rows = passage_rows(meta["ids"], meta["status"], vectors, {d["doc_id"] for d in documents})
    except ValueError as exc:
        print(f"LỖI đầu vào: {exc}")
        return 1
    print(f"Đọc {len(rows)} đoạn, {vectors.shape[1]} chiều, từ {index_dir}")

    engine = create_sync_engine(settings)
    try:
        with engine.begin() as connection:
            replace_passages(connection, rows)
        with engine.connect() as connection:
            index = PgVectorIndex(connection)
            ok = check(index, flat, vectors)
    except OperationalError as exc:
        print(
            f"LỖI: không kết nối được PostgreSQL ({settings.postgres_host}:{settings.postgres_port}). "
            f"Bật Docker rồi chạy `docker compose up -d postgres` và `alembic upgrade head`. ({exc.orig})"
        )
        return 1
    finally:
        engine.dispose()
    print("KẾT QUẢ:", "ĐẠT" if ok else "LỆCH — xem các dòng LỖI ở trên")
    return 0 if ok else 1


def check(index: PgVectorIndex, flat: "faiss.IndexFlatIP", vectors: np.ndarray) -> bool:
    ok = True
    if index.ntotal != flat.ntotal:
        print(f"LỖI: passages có {index.ntotal} dòng, FAISS có {flat.ntotal}")
        ok = False
    queries = vectors[np.linspace(0, len(vectors) - 1, SAMPLE_QUERIES).astype(int)]
    pg_scores, pg_ids = index.search(queries, 50)
    fa_scores, fa_ids = flat.search(queries, 50)
    if not np.allclose(pg_scores, fa_scores, atol=TOLERANCE):
        print(f"LỖI: điểm lệch tối đa {np.abs(pg_scores - fa_scores).max():.2e} (> {TOLERANCE})")
        ok = False
    swapped = pg_ids != fa_ids
    if np.any(np.abs(pg_scores[swapped] - fa_scores[swapped]) >= TOLERANCE):
        print("LỖI: top-50 khác FAISS ở chỗ không phải hoà điểm")
        ok = False
    print(
        f"Kiểm {SAMPLE_QUERIES} câu truy vấn mẫu: top-50 trùng FAISS ở {int((~swapped).sum())}/{swapped.size} vị trí"
        f" (khác do hoà điểm < {TOLERANCE}: {int(swapped.sum())}); lệch điểm tối đa "
        f"{np.abs(pg_scores - fa_scores).max():.2e}"
    )
    return ok


if __name__ == "__main__":
    sys.exit(main())
