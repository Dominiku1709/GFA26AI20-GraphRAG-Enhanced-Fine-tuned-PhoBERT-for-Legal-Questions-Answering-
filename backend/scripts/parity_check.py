"""Parity gates P1-P4 (PRD 12.2): compare a run of the new engine with `reference_dev50.jsonl`. Exit code 1 on failure.

The candidate file has the reference line format, one line per `qa_dev.jsonl` question. Producing it by running the
ported engine (extractive, today = 2026-11-03, CPU) is added with the Pha A port (S1 1.6-1.7).

Usage (in backend/):
  uv run python scripts/parity_check.py --candidate run.jsonl --phase A --backend neo4j \
      --out ../docs/parity/phase-a-neo4j.md
"""

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import BACKEND_DIR  # noqa: E402
from app.core.integrity import sha256_file  # noqa: E402
from app.core.parity import compare_runs, read_jsonl, render_markdown  # noqa: E402

DEFAULT_REFERENCE = BACKEND_DIR / "tests" / "parity" / "reference_dev50.jsonl"


def main() -> int:
    # Windows consoles default to cp1252, which cannot print the Vietnamese report.
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="So kết quả engine mới với tham chiếu parity (PRD 12.2).")
    parser.add_argument("--candidate", type=Path, required=True, help="kết quả engine mới (.jsonl, định dạng 12.2)")
    parser.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument("--phase", choices=["A", "B"], required=True, help="pha port (PRD 8.2)")
    parser.add_argument("--backend", choices=["neo4j", "networkx"], required=True, help="GRAPH_BACKEND của lần chạy")
    parser.add_argument("--out", type=Path, help="ghi báo cáo Markdown (vd ../docs/parity/phase-a-neo4j.md)")
    args = parser.parse_args()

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
