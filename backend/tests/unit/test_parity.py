"""Parity gates P1-P4 on made-up runs (PRD 12.2, 12.3): no real reference data is needed."""

import copy
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from app.core.config import BACKEND_DIR
from app.core.parity import compare_question, compare_runs, compare_top50, render_markdown

TOP = [["A.D1", 0.9], ["B.D1", 0.8], ["C.D1", 0.7], ["D.D1", 0.7], ["E.D1", 0.5]]


def row(qid: str = "dev-01", **changes: Any) -> dict[str, Any]:
    base = {
        "qid": qid,
        "analysis": {"as_of": "2026-11-03", "doc_hint": None, "terms": ["dữ liệu", "cá nhân"]},
        "first_stage_top50": copy.deepcopy(TOP),
        "context": [
            {"id": "A.D1", "nguon": "tang1", "ly_do": None, "text": "…"},
            {"id": "X.D9", "nguon": "do_thi", "ly_do": {"hat_giong": "A.D1", "chieu": "ra", "qua": "dan_chieu"}},
        ],
        "answer": "Theo khoản 1 Điều 23 [A.D1], phải thông báo trong 72 giờ.",
        "trang_thai": "tra_loi",
        "citations_ids": ["A.D1"],
        "check": {"dat": True, "loi": [], "canh_bao": [], "trich_dan": ["A.D1"]},
    }
    base.update(changes)
    return base


def failed_gates(reference: dict[str, Any], candidate: dict[str, Any]) -> set[str]:
    return set(compare_question(reference, candidate).failures)


def test_identical_run_passes_every_gate() -> None:
    report = compare_runs([row("q1"), row("q2")], [row("q2"), row("q1")], expected=2)
    assert report.ok
    assert [report.passed_count(gate) for gate in ("P1", "P2", "P3", "P4")] == [2, 2, 2, 2]


def test_p1_analysis_difference_names_the_field() -> None:
    candidate = row(analysis={"as_of": "2026-11-06", "doc_hint": None, "terms": ["dữ liệu", "cá nhân"]})
    result = compare_question(row(), candidate)
    assert set(result.failures) == {"P1"}
    assert "`as_of`" in result.failures["P1"][0]


def test_p2_tie_swap_is_accepted_and_listed() -> None:
    candidate = copy.deepcopy(TOP)
    candidate[2], candidate[3] = ["D.D1", 0.700000004], ["C.D1", 0.7]
    problems, swaps = compare_top50(TOP, candidate)
    assert problems == []
    assert [(s.rank, s.reference[0], s.candidate[0]) for s in swaps] == [(3, "C.D1", "D.D1"), (4, "D.D1", "C.D1")]


def test_p2_swap_between_different_scores_fails() -> None:
    candidate = copy.deepcopy(TOP)
    candidate[0], candidate[1] = candidate[1], candidate[0]
    problems, _ = compare_top50(TOP, candidate)
    assert problems and "hạng 1" in problems[0]


def test_p2_score_drift_beyond_tolerance_fails() -> None:
    candidate = copy.deepcopy(TOP)
    candidate[1][1] = 0.8 + 1.5e-5
    problems, swaps = compare_top50(TOP, candidate)
    assert problems and not swaps


def test_p2_tie_at_cutoff_may_enter_the_list() -> None:
    reference = [["A.D1", 0.9], ["B.D1", 0.5]]
    assert compare_top50(reference, [["A.D1", 0.9], ["Z.D1", 0.5]])[0] == []  # Z ties with the last item
    problems, _ = compare_top50(
        [["A.D1", 0.9], ["B.D1", 0.5], ["C.D1", 0.5]], [["A.D1", 0.9], ["C.D1", 0.5], ["Z.D1", 0.5]]
    )
    assert problems == []


def test_p2_id_replaced_without_tie_fails() -> None:
    candidate = copy.deepcopy(TOP)
    candidate[1] = ["Z.D1", 0.8]  # same score at that rank, but B.D1 (0.8) vanished and 0.8 is not the cut-off
    problems, _ = compare_top50(TOP, candidate)
    assert any("B.D1 chỉ có ở bản tham chiếu" in p for p in problems)
    assert any("Z.D1 chỉ có ở bản mới" in p for p in problems)


def test_p2_length_difference_fails() -> None:
    assert compare_top50(TOP, TOP[:4])[0][0].startswith("độ dài khác nhau")


def test_p3_order_and_reason_must_match_exactly() -> None:
    reference = row()
    assert failed_gates(reference, row(context=list(reversed(reference["context"])))) == {"P3"}
    other_reason = copy.deepcopy(reference["context"])
    other_reason[1]["ly_do"]["chieu"] = "vao"
    assert failed_gates(reference, row(context=other_reason)) == {"P3"}


def test_p3_ignores_fields_outside_id_source_reason() -> None:
    context = copy.deepcopy(row()["context"])
    context[0]["text"] = "nội dung khác"
    assert failed_gates(row(), row(context=context)) == set()


def test_p4_points_at_first_different_character() -> None:
    reference = row()
    result = compare_question(reference, row(answer=reference["answer"].replace("72", "24")))
    assert set(result.failures) == {"P4"}
    assert "`answer` khác từ ký tự" in result.failures["P4"][0]


@pytest.mark.parametrize(
    "field, value", [("trang_thai", "du_phong"), ("citations_ids", ["A.D1", "B.D1"]), ("check", {"dat": False})]
)
def test_p4_status_citations_and_check(field: str, value: Any) -> None:
    assert failed_gates(row(), row(**{field: value})) == {"P4"}


def test_coverage_problems() -> None:
    broken = row("q3")
    del broken["check"]
    report = compare_runs([row("q1"), row("q2"), row("q3")], [row("q1"), row("q1"), row("q9"), broken], expected=4)
    problems = "\n".join(report.coverage_problems)
    assert not report.ok
    for expected in (
        "có 3 câu, cần 4",
        "qid trùng ở bản mới: q1",
        "thiếu trường check",
        "thiếu 1 câu: q2",
        "thừa 1 câu: q9",
    ):
        assert expected in problems
    assert [r.qid for r in report.results] == ["q1"]


def test_markdown_report() -> None:
    swapped = row("q2", first_stage_top50=[TOP[0], TOP[1], TOP[3], TOP[2], TOP[4]])
    report = compare_runs([row("q1"), row("q2")], [row("q1", trang_thai="tu_choi"), swapped], expected=2)
    markdown = render_markdown(report, title="Parity — Pha A — GRAPH_BACKEND=neo4j", header={"Ngày": "x"}, total=2)
    assert "| P2 | top-50" in markdown and "| 2/2 |" in markdown and "| 1/2 |" in markdown
    assert "**Kết quả: TRƯỢT**" in markdown
    assert "| q2 | 3 | C.D1, 0.7 | D.D1, 0.7 |" in markdown
    assert "### q1\n- P4: `trang_thai`" in markdown


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> Path:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return path


@pytest.mark.parametrize("break_one, exit_code", [(False, 0), (True, 1)])
def test_script_writes_report_and_sets_exit_code(tmp_path: Path, break_one: bool, exit_code: int) -> None:
    rows = [row(f"dev-{i:02d}") for i in range(1, 51)]
    reference = write_jsonl(tmp_path / "reference.jsonl", rows)
    if break_one:
        rows[7] = row("dev-08", answer="khác")
    candidate = write_jsonl(tmp_path / "run.jsonl", rows)
    out = tmp_path / "report" / "phase-a-neo4j.md"
    completed = subprocess.run(
        [
            sys.executable,
            "scripts/parity_check.py",
            "--reference",
            str(reference),
            "--candidate",
            str(candidate),
            "--phase",
            "A",
            "--backend",
            "neo4j",
            "--out",
            str(out),
        ],
        cwd=BACKEND_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert completed.returncode == exit_code, completed.stdout + completed.stderr
    text = out.read_text(encoding="utf-8")
    assert ("**Kết quả: ĐẠT**" in text) is not break_one
    assert ("### dev-08" in text) is break_one
