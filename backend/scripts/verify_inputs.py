"""Check the inputs of PRD section 3 before S1 work (PRD 8.6). Exit code 1 when anything is missing or changed.

Usage (in backend/):
  uv run python scripts/verify_inputs.py            # full check (sha256)
  uv run python scripts/verify_inputs.py --write    # first time: create artifacts/manifest.json, then check
  uv run python scripts/verify_inputs.py --quick    # existence + size only (what the app does at startup)
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import BACKEND_DIR, REPO_DIR, get_settings  # noqa: E402
from app.core.integrity import (  # noqa: E402
    CASE_COMMIT_SUBJECT,
    CheckResult,
    find_forbidden_test_files,
    quick_check,
    verify_artifacts,
    verify_case_samples,
    verify_data,
    verify_engine_vendored,
    verify_parity_inputs,
    write_manifest,
)

LABELS = {"ok": "OK      ", "missing": "THIẾU   ", "mismatch": "LỆCH    ", "error": "LỖI     "}


def report(title: str, results: list[CheckResult]) -> bool:
    print(f"\n== {title}")
    for result in results:
        print(f"  {LABELS[result.status]} {result.item}" + (f" — {result.detail}" if result.detail else ""))
    return all(r.ok for r in results)


def main() -> int:
    # Windows consoles default to cp1252, which cannot print the Vietnamese labels.
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Kiểm đầu vào của nhóm (PRD mục 3).")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="tạo artifacts/manifest.json từ artifacts hiện có")
    mode.add_argument("--quick", action="store_true", help="chỉ kiểm tồn tại + kích thước")
    args = parser.parse_args()
    settings = get_settings()
    encoder = settings.dense_model_name

    if args.quick:
        problems = quick_check(settings.data_dir, settings.artifacts_dir, encoder)
        ok = report("Kiểm nhanh", problems or [CheckResult("ok", "tất cả đầu vào bắt buộc")])
    else:
        sections = [("Dữ liệu (data/CHECKSUMS.sha256)", verify_data(settings.data_dir))]
        if args.write:
            sections.append(("Ghi manifest artifacts", write_manifest(settings.artifacts_dir, encoder)))
        sections += [
            ("Artifacts (artifacts/manifest.json)", verify_artifacts(settings.artifacts_dir, encoder)),
            ("Đầu vào parity", verify_parity_inputs(BACKEND_DIR / "tests" / "parity")),
            ("Mã nguồn engine vendored", verify_engine_vendored(REPO_DIR, BACKEND_DIR / "app" / "engine")),
            (
                "Nhánh tình huống vendored",
                verify_engine_vendored(REPO_DIR, BACKEND_DIR / "app" / "engine" / "case", CASE_COMMIT_SUBJECT, "case")
                + verify_case_samples(BACKEND_DIR / "tests" / "case"),
            ),
            ("Không có qa_test*", find_forbidden_test_files(REPO_DIR) or [CheckResult("ok", "không tìm thấy")]),
        ]
        ok = all([report(title, results) for title, results in sections])

    print("\nKẾT QUẢ:", "ĐỦ đầu vào" if ok else "THIẾU / LỆCH đầu vào — dừng, báo nhóm (PRD mục 3)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
