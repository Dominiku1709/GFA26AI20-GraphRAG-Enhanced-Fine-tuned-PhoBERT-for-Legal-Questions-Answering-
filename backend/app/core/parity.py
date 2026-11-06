"""Parity gates P1-P4 (PRD 12.2): compare the new engine's output with `reference_dev50.jsonl`, question by question.

Both sides use the reference line format:
`{qid, analysis, first_stage_top50: [[id, score], ...], context: [{id, nguon, ly_do}], answer, trang_thai,
citations_ids, check}`.
Every gate is exact equality, except P2, which accepts order differences between items whose scores differ by less
than `TIE_TOLERANCE`; those swaps are always listed in the report.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from app.core.integrity import PARITY_QUESTIONS, REFERENCE_FIELDS

Gate = Literal["P1", "P2", "P3", "P4"]
GATES: tuple[Gate, ...] = ("P1", "P2", "P3", "P4")
GATE_TITLES: dict[Gate, str] = {
    "P1": "analysis trùng hoàn toàn",
    "P2": "top-50 tầng 1 trùng id và thứ tự (cho phép đổi chỗ khi chênh điểm < 1e-5)",
    "P3": "context (id, thứ tự, nguồn, lý do) trùng hoàn toàn",
    "P4": "answer, trạng thái, mã trích dẫn, check trùng hoàn toàn",
}
TIE_TOLERANCE = 1e-5
CONTEXT_KEYS = ("id", "nguon", "ly_do")
ANSWER_FIELDS = ("answer", "trang_thai", "citations_ids", "check")


@dataclass(frozen=True)
class TieSwap:
    rank: int  # 1-based position in the top-50
    reference: tuple[str, float]
    candidate: tuple[str, float]


@dataclass
class QuestionResult:
    qid: str
    failures: dict[Gate, list[str]] = field(default_factory=dict)
    swaps: list[TieSwap] = field(default_factory=list)

    def passed(self, gate: Gate) -> bool:
        return gate not in self.failures


@dataclass
class ParityReport:
    results: list[QuestionResult]
    coverage_problems: list[str]  # missing / extra / duplicated qids, missing fields

    def passed_count(self, gate: Gate) -> int:
        return sum(result.passed(gate) for result in self.results)

    @property
    def ok(self) -> bool:
        return not self.coverage_problems and all(not result.failures for result in self.results)


def read_jsonl(path: Path) -> list[Any]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def compare_top50(
    reference: list[Any], candidate: list[Any], tol: float = TIE_TOLERANCE
) -> tuple[list[str], list[TieSwap]]:
    """P2. A swap is accepted only when every position keeps its score and each moved id keeps its own score,
    i.e. the ids traded places inside a group of (numerically) tied scores. An id that enters or leaves the top-50
    is accepted only when it ties with the last reference score (a tie at the cut-off)."""
    ref = [(str(i), float(s)) for i, s in reference]
    cand = [(str(i), float(s)) for i, s in candidate]
    problems: list[str] = []
    swaps: list[TieSwap] = []
    if len(ref) != len(cand):
        problems.append(f"độ dài khác nhau: tham chiếu {len(ref)}, mới {len(cand)}")
    for rank, (r, c) in enumerate(zip(ref, cand, strict=False), 1):
        if abs(r[1] - c[1]) >= tol:
            problems.append(f"hạng {rank}: điểm {r[1]!r} ({r[0]}) ≠ {c[1]!r} ({c[0]})")
        elif r[0] != c[0]:
            swaps.append(TieSwap(rank, r, c))
    ref_scores, cand_scores = dict(ref), dict(cand)
    for item in ref_scores.keys() & cand_scores.keys():
        if abs(ref_scores[item] - cand_scores[item]) >= tol:
            problems.append(f"{item}: điểm {ref_scores[item]!r} ≠ {cand_scores[item]!r}")
    if ref:
        cutoff = ref[-1][1]
        for item in sorted(ref_scores.keys() ^ cand_scores.keys()):
            side, score = ("tham chiếu", ref_scores[item]) if item in ref_scores else ("mới", cand_scores[item])
            if abs(score - cutoff) >= tol:
                problems.append(f"{item} chỉ có ở bản {side} (điểm {score!r}, không hoà với mục cuối {cutoff!r})")
    return list(dict.fromkeys(problems)), swaps


def _context_view(context: list[Any]) -> list[tuple[Any, ...]]:
    return [
        tuple(json.dumps(item.get(key), ensure_ascii=False, sort_keys=True) for key in CONTEXT_KEYS) for item in context
    ]


def compare_context(reference: list[Any], candidate: list[Any]) -> list[str]:
    """P3: same (id, nguon, ly_do) items in the same order."""
    ref, cand = _context_view(reference), _context_view(candidate)
    if ref == cand:
        return []
    problems = [f"độ dài khác nhau: tham chiếu {len(ref)}, mới {len(cand)}"] if len(ref) != len(cand) else []
    for position, (r, c) in enumerate(zip(ref, cand, strict=False), 1):
        if r != c:
            problems.append(
                f"vị trí {position}: tham chiếu {_short(dict(zip(CONTEXT_KEYS, r, strict=True)))} "
                f"≠ mới {_short(dict(zip(CONTEXT_KEYS, c, strict=True)))}"
            )
            break
    return problems


def compare_question(reference: dict[str, Any], candidate: dict[str, Any]) -> QuestionResult:
    result = QuestionResult(qid=str(reference["qid"]))
    if reference["analysis"] != candidate["analysis"]:
        result.failures["P1"] = _diff_fields(reference["analysis"], candidate["analysis"])
    problems, result.swaps = compare_top50(reference["first_stage_top50"], candidate["first_stage_top50"])
    if problems:
        result.failures["P2"] = problems
    if problems := compare_context(reference["context"], candidate["context"]):
        result.failures["P3"] = problems
    answer_problems = [
        _field_problem(name, reference[name], candidate[name])
        for name in ANSWER_FIELDS
        if reference[name] != candidate[name]
    ]
    if answer_problems:
        result.failures["P4"] = answer_problems
    return result


def compare_runs(
    reference: list[dict[str, Any]], candidate: list[dict[str, Any]], *, expected: int = PARITY_QUESTIONS
) -> ParityReport:
    coverage: list[str] = []
    if len(reference) != expected:
        coverage.append(f"bản tham chiếu có {len(reference)} câu, cần {expected}")
    for side, rows in (("tham chiếu", reference), ("mới", candidate)):
        qids = [row.get("qid") for row in rows]
        if duplicated := sorted({str(q) for q in qids if qids.count(q) > 1}):
            coverage.append(f"qid trùng ở bản {side}: {', '.join(duplicated)}")
        for row in rows:
            if lacking := sorted(REFERENCE_FIELDS - set(row)):
                coverage.append(f"bản {side}, qid {row.get('qid')}: thiếu trường {', '.join(lacking)}")
    by_qid = {row.get("qid"): row for row in candidate}
    reference_qids = {row.get("qid") for row in reference}
    if missing := [str(row.get("qid")) for row in reference if row.get("qid") not in by_qid]:
        coverage.append(f"bản mới thiếu {len(missing)} câu: {', '.join(missing)}")
    if extra := sorted(str(q) for q in by_qid.keys() - reference_qids):
        coverage.append(f"bản mới thừa {len(extra)} câu: {', '.join(extra)}")
    pairs = [(row, by_qid[row.get("qid")]) for row in reference if row.get("qid") in by_qid]
    results = [compare_question(ref, cand) for ref, cand in pairs if _complete(ref) and _complete(cand)]
    return ParityReport(results=results, coverage_problems=coverage)


def render_markdown(report: ParityReport, *, title: str, header: dict[str, str], total: int = PARITY_QUESTIONS) -> str:
    lines = [f"# {title}", ""]
    lines += [f"- {key}: {value}" for key, value in header.items()]
    lines += ["", "| Cổng | Điều kiện | Đạt |", "|---|---|---|"]
    lines += [f"| {gate} | {GATE_TITLES[gate]} | {report.passed_count(gate)}/{total} |" for gate in GATES]
    lines += ["", f"**Kết quả: {'ĐẠT' if report.ok else 'TRƯỢT'}**", ""]
    if report.coverage_problems:
        lines += ["## Lỗi đầu vào so sánh", "", *[f"- {problem}" for problem in report.coverage_problems], ""]
    swaps = [(result.qid, swap) for result in report.results for swap in result.swaps]
    lines += ["## P2 — đổi chỗ do hoà điểm", ""]
    if swaps:
        lines += ["| qid | Hạng | Tham chiếu (id, điểm) | Mới (id, điểm) |", "|---|---|---|---|"]
        lines += [
            f"| {qid} | {s.rank} | {s.reference[0]}, {s.reference[1]!r} | {s.candidate[0]}, {s.candidate[1]!r} |"
            for qid, s in swaps
        ]
    else:
        lines.append("Không có.")
    lines.append("")
    failed = [result for result in report.results if result.failures]
    lines += ["## Câu trượt", ""]
    if not failed:
        lines.append("Không có.")
    for result in failed:
        lines.append(f"### {result.qid}")
        for gate in GATES:
            lines += [f"- {gate}: {problem}" for problem in result.failures.get(gate, [])]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _complete(row: dict[str, Any]) -> bool:
    return set(row) >= REFERENCE_FIELDS


def _diff_fields(reference: Any, candidate: Any) -> list[str]:
    if isinstance(reference, dict) and isinstance(candidate, dict):
        keys = sorted(k for k in reference.keys() | candidate.keys() if reference.get(k) != candidate.get(k))
        return [_field_problem(k, reference.get(k), candidate.get(k)) for k in keys]
    return [f"tham chiếu {_short(reference)} ≠ mới {_short(candidate)}"]


def _field_problem(name: str, reference: Any, candidate: Any) -> str:
    if isinstance(reference, str) and isinstance(candidate, str):
        at = next(
            (i for i, (a, b) in enumerate(zip(reference, candidate, strict=False)) if a != b),
            min(len(reference), len(candidate)),
        )
        return f"`{name}` khác từ ký tự {at}: tham chiếu {_short(reference[at:])} ≠ mới {_short(candidate[at:])}"
    return f"`{name}`: tham chiếu {_short(reference)} ≠ mới {_short(candidate)}"


def _short(value: Any, limit: int = 160) -> str:
    text = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return text if len(text) <= limit else text[: limit - 1] + "…"
