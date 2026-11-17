"""Documents and legal units. S0 serves `contract/examples/`; the real corpus is S2 (task 2.7)."""

import json
import re
from functools import cached_property
from pathlib import Path
from typing import Any

from app.core.errors import not_found
from app.schemas.document import DocumentList, DocumentOutline, Unit
from app.services.examples import ContractExamples

MSG_UNIT_NOT_FOUND = "Không tìm thấy điều khoản."
MSG_DOCUMENT_NOT_FOUND = "Không tìm thấy văn bản hoặc văn bản không có toàn văn."
# Corpus levels kept in the outline (contract 8.16: no clauses or points).
_OUTLINE_LEVELS = {"chuong": "chapter", "muc": "section", "dieu": "article"}

_SEGMENT_LEVEL = [
    (re.compile(r"C(\d+)"), "chapter"),
    (re.compile(r"M(\d+)"), "section"),
    (re.compile(r"D(\d+)"), "article"),
    (re.compile(r"K(\d+)"), "clause"),
    (re.compile(r"P([a-zđ]+)"), "point"),
]


class MockDocumentService:
    def __init__(self, examples: ContractExamples, units_path: Path) -> None:
        self._examples = examples
        self._units_path = units_path
        self._units = self._collect_units()

    def list_documents(self) -> DocumentList:
        return DocumentList.model_validate(self._examples.get("documents"))

    def get_unit(self, unit_id: str) -> Unit:
        if self._corpus is not None:
            return self._corpus.get_unit(unit_id)
        unit = self._units.get(unit_id)
        if unit is None:
            raise not_found(MSG_UNIT_NOT_FOUND)
        return Unit.model_validate(unit)

    @cached_property
    def _corpus(self) -> "CorpusDocumentService | None":
        """Every unit of `data/corpus/` when present, so each article in the outline opens (it holds the example
        units too)."""
        return CorpusDocumentService(self._units_path.parent) if self._units_path.is_file() else None

    def get_outline(self, doc_id: str) -> DocumentOutline:
        documents = {d.doc_id: d for d in self.list_documents().items}
        outline = self._outlines.get(doc_id)
        if doc_id not in documents or not documents[doc_id].has_full_text or outline is None:
            raise not_found(MSG_DOCUMENT_NOT_FOUND)
        return outline

    @cached_property
    def _outlines(self) -> dict[str, DocumentOutline]:
        """From `data/corpus/units.jsonl` when present (PRD SA A.5), else the contract example only."""
        if not self._units_path.is_file():
            example = DocumentOutline.model_validate(self._examples.get("document_outline"))
            return {example.doc_id: example}
        return build_outlines(self._units_path)

    def _collect_units(self) -> dict[str, dict[str, Any]]:
        """`unit.json` plus a unit for every citation in the example answers, so citation chips open in mock."""
        units: dict[str, dict[str, Any]] = {}
        for name in self._examples.names():
            if name.startswith("assistant_message_"):
                for citation in self._examples.get(name)["citations"]:
                    unit = _unit_from_citation(citation)
                    if unit is not None:
                        units.setdefault(unit["id"], unit)
        unit = self._examples.get("unit")
        units[unit["id"]] = unit
        return units


def _unit_from_citation(citation: dict[str, Any]) -> dict[str, Any] | None:
    unit_id: str = citation["id"]
    doc_id, _, rest = unit_id.partition(".")
    last = rest.rsplit(".", 1)[-1] if rest else ""
    found = next(((m, level) for pattern, level in _SEGMENT_LEVEL if (m := pattern.fullmatch(last))), None)
    if found is None:
        return None
    match, level = found
    return {
        "id": unit_id,
        "doc_id": doc_id,
        "document_short_title": citation["document_short_title"],
        "level": level,
        "number": match.group(1),
        "location": citation["location"],
        "heading": "",
        "path": [],
        "text": citation["text"],
        "parent_id": unit_id.rsplit(".", 1)[0] if "." in rest else None,
        "children_ids": [],
        "status": citation["status"],
    }


def build_outlines(units_path: Path) -> dict[str, DocumentOutline]:
    """Chapter → section → article trees per document, children in document order (contract 8.16)."""
    with units_path.open(encoding="utf-8") as handle:
        rows = [row for line in handle if (row := json.loads(line))["level"] in _OUTLINE_LEVELS]
    rows.sort(key=lambda row: row["order"])
    nodes = {
        row["id"]: {
            "id": row["id"],
            "level": _OUTLINE_LEVELS[row["level"]],
            "number": row["number"],
            "heading": row["heading"],
            "children": [],
        }
        for row in rows
    }
    roots: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        parent = nodes.get(row["parent_id"]) if row["parent_id"] else None
        (parent["children"] if parent else roots.setdefault(row["doc_id"], [])).append(nodes[row["id"]])
    return {doc_id: DocumentOutline(doc_id=doc_id, items=items) for doc_id, items in roots.items()}  # type: ignore[arg-type]


# ---------------------------------------------------------------------- real corpus (S2 2.7)
DOCUMENT_TYPE = {"Luật": "law", "Nghị quyết": "resolution", "Nghị định": "decree", "Thông tư": "circular"}
DOCUMENT_LAYER = {"chinh": "core", "tuy_chon": "supplementary", "lich_su": "historical"}
IN_FORCE = {"con_hieu_luc": "in_force", "het_hieu_luc": "expired"}
UNIT_LEVEL = {"chuong": "chapter", "muc": "section", "dieu": "article", "khoan": "clause", "diem": "point"}


class CorpusDocumentService:
    """`data/corpus/documents.json` + `units.jsonl`, loaded once (contract 8.7, 8.16)."""

    def __init__(self, corpus_dir: Path) -> None:
        from app.engine.pipeline import vi_tri  # same location strings as the citations

        self._vi_tri = vi_tri
        documents = json.loads((corpus_dir / "documents.json").read_text(encoding="utf-8"))
        with (corpus_dir / "units.jsonl").open(encoding="utf-8") as handle:
            rows = sorted((json.loads(line) for line in handle), key=lambda row: row["order"])
        self._rows = {row["id"]: row for row in rows}
        self._children: dict[str, list[dict[str, Any]]] = {}
        for row in rows:
            if row["parent_id"]:
                self._children.setdefault(row["parent_id"], []).append(row)
        with_text = {row["doc_id"] for row in rows}
        self._short = {d["doc_id"]: d["short_title"] for d in documents}
        self._documents = DocumentList.model_validate(
            {"items": [_document(d, d["doc_id"] in with_text) for d in documents]}
        )
        self._outlines = build_outlines(corpus_dir / "units.jsonl")

    def list_documents(self) -> DocumentList:
        return self._documents

    def get_unit(self, unit_id: str) -> Unit:
        row = self._rows.get(unit_id)
        if row is None:
            raise not_found(MSG_UNIT_NOT_FOUND)
        return Unit.model_validate(
            {
                "id": row["id"],
                "doc_id": row["doc_id"],
                "document_short_title": self._short[row["doc_id"]],
                "level": UNIT_LEVEL[row["level"]],
                "number": row["number"],
                "location": self._vi_tri(row["id"], self._short),
                "heading": row["heading"],
                "path": row["path"],
                "text": self._text(row),
                "parent_id": row["parent_id"],
                "children_ids": [child["id"] for child in self._children.get(row["id"], [])],
                "status": IN_FORCE[row["status"]],
            }
        )

    def get_outline(self, doc_id: str) -> DocumentOutline:
        documents = {d.doc_id: d for d in self._documents.items}
        outline = self._outlines.get(doc_id)
        if doc_id not in documents or not documents[doc_id].has_full_text or outline is None:
            raise not_found(MSG_DOCUMENT_NOT_FOUND)
        return outline

    def _text(self, row: dict[str, Any]) -> str:
        """Contract 8.7: an article/clause with children = lead-in + its children (`full_text` when present)."""
        if row.get("full_text"):
            return row["full_text"]
        children = self._children.get(row["id"], [])
        if row["level"] not in ("dieu", "khoan") or not children:
            return row["text"]
        lines = [row["lead"] or row["text"]]
        lines += [f"{child['number']}) {self._text(child)}" for child in children if child["level"] == "diem"]
        lines += [f"{child['number']}. {self._text(child)}" for child in children if child["level"] == "khoan"]
        return "\n".join(line for line in lines if line)


def _document(d: dict[str, Any], has_full_text: bool) -> dict[str, Any]:
    return {
        "doc_id": d["doc_id"],
        "title": d["title"],
        "short_title": d["short_title"],
        "number": d["number"],
        "type": DOCUMENT_TYPE[d["type"]],
        "issuer": d["issuer"],
        "issued_date": d["issued"],
        "effective_from": d["effective_from"],
        "effective_to": d["effective_to"],
        "status": IN_FORCE[d["status"]],
        "layer": DOCUMENT_LAYER[d["layer"]],
        "has_full_text": has_full_text,
        "source_url": d["source_url"],
    }
