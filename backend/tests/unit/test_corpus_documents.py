"""Real corpus documents/units match the contract examples built from the same corpus (contract section 10)."""

import pytest

from app.core.config import get_settings
from app.services.document_service import CorpusDocumentService
from tests.helpers import example_json


@pytest.fixture(scope="module")
def service() -> CorpusDocumentService:
    return CorpusDocumentService(get_settings().data_dir / "corpus")


def test_documents_match_example(service: CorpusDocumentService) -> None:
    items = service.list_documents().model_dump(mode="json")["items"]
    assert len(items) == 16
    by_id = {d["doc_id"]: d for d in items}
    for expected in example_json("documents.json")["items"]:
        assert by_id[expected["doc_id"]] == expected
    assert sum(d["status"] == "in_force" for d in items) == 12


def test_unit_matches_example(service: CorpusDocumentService) -> None:
    expected = example_json("unit.json")
    assert service.get_unit(expected["id"]).model_dump(mode="json") == expected


def test_clause_with_points_joins_children(service: CorpusDocumentService) -> None:
    unit = service.get_unit("L116_2025.D1.K2")
    assert [c.root for c in unit.children_ids[:2]] == ["L116_2025.D1.K2.Pa", "L116_2025.D1.K2.Pb"]
    lines = unit.text.splitlines()
    assert lines[:2] == ["Luật này áp dụng đối với:", "a) Cơ quan, tổ chức, cá nhân Việt Nam;"]
    assert unit.location == "khoản 2 Điều 1 Luật ANM 2025"


def test_article_uses_full_text_and_outline(service: CorpusDocumentService) -> None:
    article = service.get_unit("ND332_2026.D9")
    assert article.text.startswith("Điều 9. Cấp giấy phép") and article.level.value == "article"
    assert service.get_outline("ND332_2026").model_dump(mode="json") == example_json("document_outline.json")


def test_not_found(service: CorpusDocumentService) -> None:
    from app.core.errors import ApiError

    for call in (lambda: service.get_unit("L91_2025.D999"), lambda: service.get_outline("ND142_2016")):
        with pytest.raises(ApiError):
            call()
