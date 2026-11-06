"""Documents and legal units. S0 serves `contract/examples/`; the real corpus is S2 (task 2.7)."""

import re
from typing import Any

from app.core.errors import not_found
from app.schemas.document import DocumentList, Unit
from app.services.examples import ContractExamples

MSG_UNIT_NOT_FOUND = "Không tìm thấy điều khoản."

_SEGMENT_LEVEL = [
    (re.compile(r"C(\d+)"), "chapter"),
    (re.compile(r"M(\d+)"), "section"),
    (re.compile(r"D(\d+)"), "article"),
    (re.compile(r"K(\d+)"), "clause"),
    (re.compile(r"P([a-zđ]+)"), "point"),
]


class MockDocumentService:
    def __init__(self, examples: ContractExamples) -> None:
        self._examples = examples
        self._units = self._collect_units()

    def list_documents(self) -> DocumentList:
        return DocumentList.model_validate(self._examples.get("documents"))

    def get_unit(self, unit_id: str) -> Unit:
        unit = self._units.get(unit_id)
        if unit is None:
            raise not_found(MSG_UNIT_NOT_FOUND)
        return Unit.model_validate(unit)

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
