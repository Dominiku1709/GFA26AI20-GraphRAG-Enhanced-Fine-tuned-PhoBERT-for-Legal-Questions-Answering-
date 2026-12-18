"""Answers of `mode = doc_check` (PRD E.5, D36): rule-based check of the attached files, plain-text content (E.5.3)."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.engine.doc_check.doc_check import Corpus, check

RESULT_WORDS = {
    "ok": "hợp lệ",
    "expired": "hết hiệu lực",
    "not_found": "không tồn tại",
    "out_of_corpus": "ngoài phạm vi dữ liệu",
    "unresolved": "chưa xác định được văn bản",
}
NUMBER_WORDS = {"match": "khớp", "mismatch": "không khớp", "not_checkable": "không đối chiếu được"}
MSG_NO_REFERENCE = "Không tìm thấy căn cứ được viện dẫn trong tệp."


@dataclass(frozen=True)
class DocCheckAnswer:
    status: str  # answered | refused (no reference in the files)
    content: str
    result: dict[str, Any]  # contract DocCheckResult


class DocCheckService:
    def __init__(self, corpus_dir: Path, doc_check_disclaimer: str, disclaimer: str) -> None:
        self._corpus = Corpus.load(corpus_dir)
        self._closing = [doc_check_disclaimer, disclaimer]

    def answer(self, chunks: Sequence[tuple[str, str]]) -> DocCheckAnswer:
        result = check(chunks, self._corpus)
        if not result["references"]:
            return DocCheckAnswer("refused", "\n".join([MSG_NO_REFERENCE, *self._closing]), result)
        return DocCheckAnswer("answered", "\n".join([*_lines(result), *self._closing]), result)


def _lines(result: dict[str, Any]) -> list[str]:
    s = result["summary"]
    head = (
        f"Đã kiểm tra {s['total']} căn cứ được viện dẫn trong tệp: {s['ok']} hợp lệ, {s['expired']} hết hiệu lực, "
        f"{s['not_found']} không tồn tại, {s['out_of_corpus']} ngoài phạm vi dữ liệu"
    )
    if s["unresolved"]:
        head += f", {s['unresolved']} chưa xác định được văn bản"
    lines = [head + "."]
    lines += [f"- {r['phrase']} → {RESULT_WORDS[r['result']]}{_code(_shown_unit(r))}" for r in result["references"]]
    if result["numbers"]:
        lines.append(f"Đối chiếu con số: {s['numbers_match']} khớp, {s['numbers_mismatch']} không khớp.")
        for n in result["numbers"]:
            target = n["reference_phrase"] or "không có căn cứ đi kèm"
            lines.append(f"- {n['value']} ↔ {target}: {NUMBER_WORDS[n['result']]}{_code(n['unit_id'])}")
    return lines


def _shown_unit(ref: dict[str, Any]) -> str | None:
    """A code in brackets must open (`/units/{id}`): the unit itself when it exists, else the evidence
    (the repealing clause of an expired document, the article that lacks the cited clause)."""
    if ref["result"] == "ok" and "." in (ref["unit_id"] or ""):
        return str(ref["unit_id"])
    return ref["evidence_unit_id"]


def _code(unit_id: str | None) -> str:
    return f" [{unit_id}]" if unit_id else ""
