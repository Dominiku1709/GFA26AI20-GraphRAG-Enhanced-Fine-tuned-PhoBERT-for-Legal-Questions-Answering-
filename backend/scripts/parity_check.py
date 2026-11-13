"""Parity gates P1-P4 (PRD 12.2): compare a run of the new engine with `reference_dev50.jsonl`. Exit code 1 on failure.

The candidate file has the reference line format, one line per `qa_dev.jsonl` question. With `--run` it is produced
here by the ported engine under the reference conditions (extractive, today = 2026-11-03, PhoBERT on CPU) with the
chosen graph backend; the report also gives the retrieval latency of that backend.

Usage (in backend/; needs postgres with `passages` loaded, and neo4j for --backend neo4j):
  uv run python scripts/parity_check.py --run --candidate ../docs/parity/run-phase-a-neo4j.jsonl --phase A \
      --backend neo4j --out ../docs/parity/phase-a-neo4j.md
  uv run python scripts/parity_check.py --candidate run.jsonl --phase A --backend networkx   # compare only
"""

import argparse
import json
import statistics
import sys
from datetime import UTC, date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import BACKEND_DIR, get_settings  # noqa: E402
from app.core.integrity import sha256_file  # noqa: E402
from app.core.parity import compare_runs, read_jsonl, render_markdown  # noqa: E402

DEFAULT_REFERENCE = BACKEND_DIR / "tests" / "parity" / "reference_dev50.jsonl"
QA_DEV = BACKEND_DIR / "tests" / "parity" / "qa_dev.jsonl"
PARITY_TODAY = date(2026, 11, 3)  # PRD 12.2
CONTEXT_KEYS = ("id", "nguon", "ly_do")


def run_engine(backend: str, candidate: Path) -> list[float]:
    """Answer every qa_dev question with the ported engine; write the candidate file; return retrieval ms."""
    from app.db.session import create_sync_engine
    from app.engine.build_index import VectorIndex
    from app.engine.graph_api import Neo4jGraph, NxGraph
    from app.engine.pipeline import LegalQA, cau_hinh_phan_iv

    settings = get_settings()
    password = settings.neo4j_password.get_secret_value()
    graph = (
        NxGraph()
        if backend == "networkx"
        else Neo4jGraph(settings.neo4j_uri, settings.neo4j_user, password, settings.neo4j_database)
    )
    qa = LegalQA(cau_hinh_phan_iv(), graph=graph, vector_index=VectorIndex.load_pg(create_sync_engine(settings)))
    questions = read_jsonl(QA_DEV)
    retrieval_ms = []
    candidate.parent.mkdir(parents=True, exist_ok=True)
    with candidate.open("w", encoding="utf-8", newline="\n") as handle:
        for number, q in enumerate(questions, 1):
            out = qa.answer(q["question"], generator="extractive", today=PARITY_TODAY)
            top = qa.first_stage(out["analysis"]["text_truy_hoi"], 50)
            record = {
                "qid": q["qid"],
                "analysis": out["analysis"],
                "first_stage_top50": [[doc_id, float(score)] for doc_id, score in top],
                "context": [{key: c.get(key) for key in CONTEXT_KEYS} for c in out["context"]],
                "answer": out["answer"],
                "trang_thai": out["trang_thai"],
                "citations_ids": [c["id"] for c in out["citations"]],
                "check": out["check"],
            }
            handle.write(json.dumps(record, ensure_ascii=False, default=sorted) + "\n")
            retrieval_ms.append(out["ms"]["retrieval"])
            print(f"{number}/{len(questions)} {q['qid']}", flush=True)
    return retrieval_ms


def main() -> int:
    # Windows consoles default to cp1252, which cannot print the Vietnamese report.
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="So kết quả engine mới với tham chiếu parity (PRD 12.2).")
    parser.add_argument("--candidate", type=Path, required=True, help="kết quả engine mới (.jsonl, định dạng 12.2)")
    parser.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument("--phase", choices=["A", "B"], required=True, help="pha port (PRD 8.2)")
    parser.add_argument("--backend", choices=["neo4j", "networkx"], required=True, help="GRAPH_BACKEND của lần chạy")
    parser.add_argument("--out", type=Path, help="ghi báo cáo Markdown (vd ../docs/parity/phase-a-neo4j.md)")
    parser.add_argument("--run", action="store_true", help="chạy engine mới để tạo --candidate trước khi so")
    args = parser.parse_args()

    header = {}
    if args.run:
        ms = run_engine(args.backend, args.candidate)
        header["Truy hồi (ms, gồm mở rộng đồ thị)"] = (
            f"trung vị {statistics.median(ms):.1f}, p95 {statistics.quantiles(ms, n=20)[-1]:.1f}, "
            f"lớn nhất {max(ms):.1f} (n = {len(ms)})"
        )

    for path in (args.reference, args.candidate):
        if not path.is_file():
            print(f"THIẾU {path}")
            return 1
    report = compare_runs(read_jsonl(args.reference), read_jsonl(args.candidate))
    markdown = render_markdown(
        report,
        title=f"Parity — Pha {args.phase} — GRAPH_BACKEND={args.backend}",
        header={
            "Thời điểm": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "Tham chiếu": f"`{args.reference.name}` (sha256 `{sha256_file(args.reference)[:12]}`)",
            "Bản mới": f"`{args.candidate.name}` (sha256 `{sha256_file(args.candidate)[:12]}`)",
            **header,
        },
    )
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(markdown, encoding="utf-8", newline="\n")
        print(f"Đã ghi {args.out}")
    print(markdown)
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
