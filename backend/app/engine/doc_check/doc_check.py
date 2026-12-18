"""Check the references cited in the text of attached files (PRD E.5.1). Input: chunks `(chunk_id, text)` already
masked, in file order. Output: a dict shaped like the contract's `DocCheckResult`. Rule-based only.

Each phrase finds its own document (number, then title); "Luật này" or a bare "Điều 5" is the file itself
(`unresolved`). Order of judgement: document repealed (`expired`, checked first: the history layer has metadata only)
→ unit in the corpus (`ok`) → document in the corpus without that unit (`not_found`) → document not in the corpus
(`out_of_corpus`, nothing concluded). `explicit_refs()` of the lookup engine is not used (E.4 point 2).
"""

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Any

from app.engine.doc_check import refs
from app.engine.doc_check.extra_refs import DOCUMENT, article_groups

FILE = "FILE"  # the document written in the file itself: never a corpus document
ARTICLE_HEADING = re.compile(r"(?:^|\n)[ \t]*$")  # what precedes "Điều 1." when it heads an article of the file

MONEY = r"(?:\d{1,3}(?:\.\d{3})+|\d+(?:,\d+)?)\s*(?:(?:nghìn|triệu|tỷ)\s+)?đồng"
MONEY_VALUE = re.compile(r"(?<![\d.,])" + MONEY)
MONEY_FRAME = re.compile(r"từ\s+(?P<a>" + MONEY + r")\s+đến\s+(?P<b>" + MONEY + r")")
# a time limit; "ngày 17 tháng 4 năm 2023" is a date, not a time limit
DURATION = re.compile(r"(?<!ngày )(?<!tháng )(?<![\d.,])(?P<n>\d+)\s+(?P<u>giờ|ngày làm việc|ngày|tháng|năm)(?!\s*\d)")
SENTENCE_END = re.compile(r"[.;!?](?=\s|$)|:(?=[ \t]*\n)")  # OCR often reads a final "." as ":"
MULTIPLIER = {"nghìn": 1_000, "triệu": 1_000_000, "tỷ": 1_000_000_000}
LEVEL_WORD = {"dieu": "Điều", "khoan": "khoản", "diem": "điểm"}


@dataclass(frozen=True)
class Corpus:
    documents: dict[str, dict[str, Any]]  # documents.json by doc_id
    units: dict[str, dict[str, Any]]  # units.jsonl by id

    @classmethod
    def load(cls, corpus_dir: Path) -> "Corpus":
        docs = json.loads((corpus_dir / "documents.json").read_text(encoding="utf-8"))
        with (corpus_dir / "units.jsonl").open(encoding="utf-8") as handle:
            units = [json.loads(line) for line in handle]
        return cls({d["doc_id"]: d for d in docs}, {u["id"]: u for u in sorted(units, key=lambda u: u["order"])})

    @cached_property
    def doc_by_number(self) -> dict[str, str]:
        return {d["number"]: i for i, d in self.documents.items() if d.get("number")}

    @cached_property
    def doc_by_title(self) -> dict[str, str]:
        return refs.title_aliases(self.documents.values())

    @cached_property
    def doc_year(self) -> dict[str, str]:
        return {i: i.rsplit("_", 1)[-1] for i in self.documents}

    @cached_property
    def children(self) -> dict[str, list[dict[str, Any]]]:
        out: dict[str, list[dict[str, Any]]] = {}
        for u in self.units.values():
            if u["parent_id"]:
                out.setdefault(u["parent_id"], []).append(u)
        return out

    def full_text(self, unit_id: str) -> str:
        """The unit and everything under it (a clause's money frames are usually in its points)."""
        return "\n".join(
            [self.units[unit_id]["text"], *(self.full_text(c["id"]) for c in self.children.get(unit_id, []))]
        )

    def repeal_unit(self, doc_id: str, replaced_by: str | None) -> str | None:
        """The clause that repeals `doc_id`, e.g. ND356_2025.D42.K2 for NĐ 13/2023."""
        number = self.documents[doc_id]["number"]
        for u in self.units.values():
            if number in u["text"] and "hết hiệu lực" in u["text"] and replaced_by in (None, u["doc_id"]):
                return str(u["id"])
        return None


@dataclass
class _Ref:
    chunk_id: str
    start: int
    phrase: str
    result: str
    unit_id: str | None = None
    document_id: str | None = None
    evidence_unit_id: str | None = None
    replaced_by: str | None = None
    message: str = ""
    checkable_text: str = field(default="", repr=False)  # full text of an existing unit, for the number check

    def as_dict(self) -> dict[str, Any]:
        keys = ("phrase", "chunk_id", "unit_id", "document_id", "result", "evidence_unit_id", "replaced_by", "message")
        return {k: getattr(self, k) for k in keys}


def check(chunks: Sequence[tuple[str, str]], corpus: Corpus) -> dict[str, Any]:
    references: list[_Ref] = []
    numbers: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str | None, str]] = set()
    earlier: dict[str, list[_Ref]] = {}  # file "F1" -> references read so far, for a value without one nearby
    for chunk_id, text in chunks:
        found = _references(chunk_id, text, corpus)
        file = chunk_id.split(".", 1)[0]
        for ref in found:
            key = (file, ref.phrase, ref.unit_id or ref.document_id, ref.result)
            if key not in seen:  # the same citation repeated in one file says nothing new
                seen.add(key)
                references.append(ref)
        if found:  # values only count next to a reference (same sentence or chunk, E.5.1)
            numbers += _numbers(chunk_id, text, found, earlier.get(file, []), corpus)
        earlier.setdefault(file, []).extend(found)
    count = {r: sum(ref.result == r for ref in references) for r in ("ok", "expired", "not_found")}
    return {
        "references": [r.as_dict() for r in references],
        "numbers": numbers,
        "summary": {
            "total": len(references),
            **count,
            "out_of_corpus": sum(r.result == "out_of_corpus" for r in references),
            "unresolved": sum(r.result == "unresolved" for r in references),
            "numbers_match": sum(n["result"] == "match" for n in numbers),
            "numbers_mismatch": sum(n["result"] == "mismatch" for n in numbers),
        },
    }


# ---------------------------------------------------------------------------- references
def _references(chunk_id: str, text: str, corpus: Corpus) -> list[_Ref]:
    out: list[_Ref] = []
    taken: list[tuple[int, int]] = []

    def resolve(scope: str) -> str | None:
        return refs.resolve_scope(scope, FILE, corpus.doc_by_number, corpus.doc_by_title, corpus.doc_year)

    for group in article_groups(text):
        taken.append((group.start, group.end))
        doc = resolve(group.scope)
        targets = [] if doc in (None, FILE) else [f"{doc}.D{n}" for n in group.articles]
        out += _judged(chunk_id, group.start, group.phrase, doc, targets, corpus)

    matches = list(refs.REF.finditer(text))
    for m, scope in zip(matches, refs.scopes_of(matches, text), strict=True):
        if any(s <= m.start() < e for s, e in taken):
            continue
        taken.append((m.start(), m.end()))
        if _is_heading(m, text):
            continue
        phrase = " ".join(m.group(0).split())
        found = refs.targets_from_match(
            m, FILE, None, None, corpus.doc_by_number, corpus.doc_by_title, scope, corpus.doc_year
        )
        if found and m.group("k") and not found[0][0].startswith(("NGOAI:", FILE)):
            base = found[0][0].split(".K")[0]
            for ks, ps in refs.segs_truoc(text, m):  # "điểm a khoản 2, khoản 4 Điều 9 ..." as the extractor reads it
                points = [(f"{base}.K{ks[0]}.P{refs.pid(p)}", "diem") for p in ps]
                found += (
                    points + [(f"{base}.K{k}", "khoan") for k in ks[1:]]
                    if ps
                    else [(f"{base}.K{k}", "khoan") for k in ks]
                )
        doc = None if found and found[0][0].startswith("NGOAI:") else resolve(scope or "")
        targets = [t for t, _ in found if not t.startswith(("NGOAI:", FILE))]
        out += _judged(chunk_id, m.start(), phrase, doc, targets, corpus)

    for m in DOCUMENT.finditer(text):
        if any(s <= m.start() < e or s < m.end() <= e for s, e in taken):  # the scope of a reference above
            continue
        doc = corpus.doc_by_number.get(m.group("num"))
        out += _judged(chunk_id, m.start(), " ".join(m.group(0).split()), doc, [doc] if doc else [], corpus)
    return sorted(out, key=lambda r: r.start)


def _is_heading(m: re.Match[str], text: str) -> bool:
    """ "Điều 1. Xử phạt ..." at the start of a line is an article of the file, not a citation."""
    bare = not (m.group("k") or m.group("p") or m.group("scope"))
    return bare and text[m.end() : m.end() + 1] == "." and bool(ARTICLE_HEADING.search(text[: m.start()]))


def _judged(chunk_id: str, start: int, phrase: str, doc: str | None, targets: list[str], corpus: Corpus) -> list[_Ref]:
    if doc == FILE or (doc is not None and not targets):  # "Điều này", "Luật này", a bare "Điều 5"
        msg = "Không xác định được văn bản được viện dẫn (có thể là chính văn bản trong tệp)."
        return [_Ref(chunk_id, start, phrase, "unresolved", message=msg)]
    if doc is None:
        msg = "Văn bản này không có trong dữ liệu của hệ thống nên không kết luận được."
        return [_Ref(chunk_id, start, phrase, "out_of_corpus", message=msg)]
    return [_judge(chunk_id, start, phrase, doc, target, corpus) for target in targets]


def _judge(chunk_id: str, start: int, phrase: str, doc: str, target: str, corpus: Corpus) -> _Ref:
    meta = corpus.documents[doc]
    short = meta["short_title"]
    ref = _Ref(chunk_id, start, phrase, "ok", unit_id=target, document_id=doc)
    if meta["status"] == "het_hieu_luc" or meta["layer"] == "lich_su":
        ref.result = "expired"
        ref.replaced_by = meta["replaced_by"][0] if meta["replaced_by"] else None
        ref.evidence_unit_id = corpus.repeal_unit(doc, ref.replaced_by)
        until = f" từ ngày {_vn_date(meta['effective_to'])}" if meta.get("effective_to") else ""
        by = f", được thay bằng {corpus.documents[ref.replaced_by]['short_title']}" if ref.replaced_by else ""
        ref.message = f"{short} đã hết hiệu lực{until}{by}."
    elif target == doc:
        ref.message = f"{short} có trong dữ liệu và đang còn hiệu lực."
    elif target in corpus.units:
        ref.checkable_text = corpus.full_text(target)
        ref.message = _cap(f"{_label(target)} {short} có trong dữ liệu.")
    else:
        ref.result = "not_found"
        parent = target
        while "." in parent and parent not in corpus.units:
            parent = parent.rsplit(".", 1)[0]
        ref.message = f"{short} không có {_label(target)}."
        if parent in corpus.units:
            ref.evidence_unit_id = parent
            kids = corpus.children.get(parent, [])
            if kids:
                words = {LEVEL_WORD.get(k["level"], k["level"]) for k in kids}
                have = ", ".join(str(k["number"]) for k in kids)
                ref.message += " " + _cap(f"{_label(parent)} chỉ có {'/'.join(sorted(words))} {have}.")
    return ref


def _label(unit_id: str) -> str:
    """ND330_2026.D53.K9 -> "khoản 9 Điều 53"."""
    words = {"D": "Điều", "K": "khoản", "P": "điểm"}
    parts = []
    for seg in unit_id.split(".")[1:]:
        if seg[:1] in words:
            value = "đ" if seg == "Pdd" else seg[1:]
            parts.append(f"{words[seg[0]]} {value}")
    return " ".join(reversed(parts)) or unit_id


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _vn_date(iso: str) -> str:
    y, m, d = iso.split("-")
    return f"{d}/{m}/{y}"


# ---------------------------------------------------------------------------- numbers
def _numbers(chunk_id: str, text: str, here: list[_Ref], earlier: list[_Ref], corpus: Corpus) -> list[dict[str, Any]]:
    out = []
    sentences = _sentences(text)
    values = [(m.start(), m.group(0), "money") for m in MONEY_VALUE.finditer(text)]
    values += [(m.start(), m.group(0), "duration") for m in DURATION.finditer(text)]
    for pos, raw, kind in sorted(values):
        value = " ".join(raw.split())
        sentence = next(((s, e) for s, e in sentences if s <= pos < e), (pos, pos))
        same_sentence = [r for r in here if sentence[0] <= r.start < sentence[1]]
        nearby = sorted(same_sentence or here, key=lambda r: abs(r.start - pos))
        usable = [r for r in nearby if any(_values(r.checkable_text, kind))]
        if not usable and not same_sentence:  # e.g. the fine on the line after the article it applies
            usable = [r for r in reversed(earlier) if any(_values(r.checkable_text, kind))][:1]
        row = {"value": value, "chunk_id": chunk_id, "reference_phrase": None, "unit_id": None, "expected": None}
        if not usable:
            phrase = nearby[0].phrase if nearby else None
            msg = "Căn cứ đi kèm không có con số để đối chiếu." if phrase else "Không có căn cứ đi kèm để đối chiếu."
            out.append({**row, "reference_phrase": phrase, "result": "not_checkable", "message": msg})
            continue
        ref = usable[0]
        assert ref.unit_id is not None and ref.document_id is not None
        frames, singles = _values(ref.checkable_text, kind)
        if frames:
            ok = any(_amount(a) <= _amount(value) <= _amount(b) for a, b, _ in frames) if kind == "money" else False
            expected = "; ".join(f for _, _, f in frames)
        else:
            ok = _norm(value, kind) in {_norm(s, kind) for s in singles}
            expected = ", ".join(dict.fromkeys(singles))
        where = f"{_label(ref.unit_id)} {corpus.documents[ref.document_id]['short_title']}"
        msg = f"Khớp với {where}: {expected}." if ok else f"Không khớp: {where} quy định {expected}."
        out.append(
            {
                **row,
                "reference_phrase": ref.phrase,
                "unit_id": ref.unit_id,
                "expected": expected,
                "result": "match" if ok else "mismatch",
                "message": msg,
            }
        )
    return out


def _sentences(text: str) -> list[tuple[int, int]]:
    spans, start = [], 0
    for m in SENTENCE_END.finditer(text):
        spans.append((start, m.end()))
        start = m.end()
    return [*spans, (start, len(text))]


def _values(text: str, kind: str) -> tuple[list[tuple[str, str, str]], list[str]]:
    """(frames "từ X đến Y" as (X, Y, whole), single values) of one kind in a unit's text."""
    if not text:
        return [], []
    if kind == "money":
        frames = [(m.group("a"), m.group("b"), " ".join(m.group(0).split())) for m in MONEY_FRAME.finditer(text)]
        inside = [(m.start(), m.end()) for m in MONEY_FRAME.finditer(text)]
        singles = [m.group(0) for m in MONEY_VALUE.finditer(text) if not any(s <= m.start() < e for s, e in inside)]
        return frames, [" ".join(s.split()) for s in singles]
    return [], [" ".join(m.group(0).split()) for m in DURATION.finditer(text)]


def _amount(money: str) -> float:
    m = re.match(r"(?P<n>[\d.,]+)\s*(?:(?P<x>nghìn|triệu|tỷ)\s+)?đồng", money)
    assert m is not None
    n = m.group("n")
    number = float(n.replace(".", "")) if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", n) else float(n.replace(",", "."))
    return number * MULTIPLIER.get(m.group("x") or "", 1)


def _norm(value: str, kind: str) -> float | str:
    return _amount(value) if kind == "money" else " ".join(value.split())
