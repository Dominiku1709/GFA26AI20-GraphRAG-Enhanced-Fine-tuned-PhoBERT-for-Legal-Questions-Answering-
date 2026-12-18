"""Document check engine (PRD E.5, E.10): vendored Ch.10 extractor, ranges, per-phrase documents, E.5.2 sample."""

import csv
import json
from typing import Any

import pytest

from app.core.config import get_settings
from app.engine.doc_check import refs
from app.engine.doc_check.doc_check import Corpus, check
from tests.helpers import example_json


@pytest.fixture(scope="module")
def corpus() -> Corpus:
    return Corpus.load(get_settings().data_dir / "corpus")


def run(corpus: Corpus, *texts: str) -> dict[str, Any]:
    return check([(f"F1.P1.C{i}", t) for i, t in enumerate(texts, start=1)], corpus)


def rows(result: dict[str, Any]) -> list[tuple[str, str, str | None]]:
    return [(r["phrase"], r["result"], r["unit_id"]) for r in result["references"]]


def test_vendored_extractor_rebuilds_the_graph_references() -> None:
    """The vendored file is the one that built data/graph (kg-v1.1): same reference edges, one for one."""
    data = get_settings().data_dir
    units = [json.loads(line) for line in (data / "corpus" / "units.jsonl").read_text(encoding="utf-8").splitlines()]
    docs = json.loads((data / "corpus" / "documents.json").read_text(encoding="utf-8"))
    found, _, _ = refs.extract(units, docs)
    kinds = {"THAM_CHIEU", "QUY_DINH_CHI_TIET", "THAM_CHIEU_VB", "UY_QUYEN"}
    with (data / "graph" / "edges.csv").open(encoding="utf-8-sig") as handle:
        graph = {(r["nguon"], r["dich"], r["loai"]) for r in csv.DictReader(handle) if r["loai"] in kinds}
    assert {(r["nguon"], r["dich"], r["loai"]) for r in found} == graph
    assert len(graph) == 946


def test_sample_b1_gives_the_six_rows_of_e52(corpus: Corpus) -> None:
    """Real OCR chunks of B1_qd_xu_phat_01 (contract example attachment_text.json, from the sample set)."""
    text = example_json("attachment_text.json")
    result = check([(c["chunk_id"], c["text"]) for p in text["pages"] for c in p["chunks"]], corpus)
    by_phrase = {r["phrase"]: r for r in result["references"]}
    expected = [
        ("Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15", "ok", "L91_2025"),
        ("Nghị định số 13/2023/NĐ-CP", "expired", "ND13_2023"),
        ("điểm a khoản 3 Điều 53 Nghị định số 330/2026/NĐ-CP", "ok", "ND330_2026.D53.K3.Pa"),
        ("khoản 9 Điều 53 Nghị định số 330/2026/NĐ-CP", "not_found", "ND330_2026.D53.K9"),
        ("khoản 6 Điều 7 Luật Bảo vệ dữ liệu cá nhân", "ok", "L91_2025.D7.K6"),
    ]
    for phrase, result_code, unit_id in expected:
        assert (by_phrase[phrase]["result"], by_phrase[phrase]["unit_id"]) == (result_code, unit_id)
    expired = by_phrase["Nghị định số 13/2023/NĐ-CP"]
    assert (expired["replaced_by"], expired["evidence_unit_id"]) == ("ND356_2025", "ND356_2025.D42.K2")
    assert "khoản 1, 2, 3, 4, 5" in by_phrase["khoản 9 Điều 53 Nghị định số 330/2026/NĐ-CP"]["message"]
    # the "Căn cứ Nghị định số 330/2026/NĐ-CP" line is a citation too: the only row beyond E.5.2
    assert by_phrase["Nghị định số 330/2026/NĐ-CP"]["result"] == "ok"
    assert len(result["references"]) == 6
    [number] = result["numbers"]
    assert number["value"] == "150.000.000 đồng"
    assert (number["result"], number["unit_id"]) == ("mismatch", "ND330_2026.D53.K3.Pa")
    assert number["expected"] == "từ 70.000.000 đồng đến 100.000.000 đồng"
    assert result["summary"] == {
        "total": 6,
        "ok": 4,
        "expired": 1,
        "not_found": 1,
        "out_of_corpus": 0,
        "unresolved": 0,
        "numbers_match": 0,
        "numbers_mismatch": 1,
    }


def test_range_gives_six_targets(corpus: Corpus) -> None:
    result = run(corpus, "Thực hiện theo Điều 11 đến Điều 16 Luật Bảo vệ dữ liệu cá nhân.")
    assert [r["unit_id"] for r in result["references"]] == [f"L91_2025.D{n}" for n in range(11, 17)]
    assert {r["result"] for r in result["references"]} == {"ok"}


def test_list_of_articles(corpus: Corpus) -> None:
    result = run(corpus, "Áp dụng các Điều 11, 12 và 13 Luật Bảo vệ dữ liệu cá nhân.")
    assert [r["unit_id"] for r in result["references"]] == ["L91_2025.D11", "L91_2025.D12", "L91_2025.D13"]


def test_each_phrase_finds_its_own_document(corpus: Corpus) -> None:
    """A NĐ 330 phrase after a NĐ 13 phrase is not given NĐ 13."""
    result = run(
        corpus,
        "Theo khoản 2 Điều 5 Nghị định số 13/2023/NĐ-CP và điểm b khoản 1 Điều 9 Nghị định số 330/2026/NĐ-CP.",
    )
    assert [(r["result"], r["unit_id"]) for r in result["references"]] == [
        ("expired", "ND13_2023.D5.K2"),
        ("ok", "ND330_2026.D9.K1.Pb"),
    ]


def test_this_law_heading_and_other_documents(corpus: Corpus) -> None:
    result = run(
        corpus,
        "Điều 1. Phạm vi\nCăn cứ khoản 2 Điều 3 của Luật này.",
        "Vi phạm Điều 8 Bộ luật Dân sự năm 2015. Căn cứ Luật Đất đai số 31/2024/QH15.",
    )
    assert [(r["phrase"], r["result"]) for r in result["references"]] == [
        ("khoản 2 Điều 3 của Luật này", "unresolved"),  # the file itself; "Điều 1." is its own heading
        ("Điều 8 Bộ luật Dân sự năm 2015", "out_of_corpus"),
        ("Luật Đất đai số 31/2024/QH15", "out_of_corpus"),
    ]
    assert all(r["unit_id"] is None and r["document_id"] is None for r in result["references"])


@pytest.mark.parametrize(
    ("value", "result"),
    [("80.000.000 đồng", "match"), ("70 triệu đồng", "match"), ("150.000.000 đồng", "mismatch")],
)
def test_money_against_a_frame(corpus: Corpus, value: str, result: str) -> None:
    out = run(corpus, f"Phạt tiền {value} theo điểm a khoản 3 Điều 53 Nghị định số 330/2026/NĐ-CP.")
    assert [n["result"] for n in out["numbers"]] == [result]


def test_time_limit_and_dates(corpus: Corpus) -> None:
    out = run(
        corpus,
        "Ngày 17 tháng 4 năm 2023, phải thông báo trong 72 giờ theo khoản 1 Điều 23 Luật Bảo vệ dữ liệu cá nhân.",
    )
    assert [(n["value"], n["result"], n["unit_id"]) for n in out["numbers"]] == [("72 giờ", "match", "L91_2025.D23.K1")]


def test_values_need_a_reference_nearby(corpus: Corpus) -> None:
    out = run(corpus, "Phí dịch vụ 500.000 đồng.", "Hết.")
    assert out["references"] == [] and out["numbers"] == []
    assert out["summary"]["total"] == 0


def test_repeated_citation_is_listed_once(corpus: Corpus) -> None:
    out = run(corpus, "Căn cứ Nghị định số 13/2023/NĐ-CP.", "Theo Nghị định số 13/2023/NĐ-CP.")
    assert rows(out) == [("Nghị định số 13/2023/NĐ-CP", "expired", "ND13_2023")]
