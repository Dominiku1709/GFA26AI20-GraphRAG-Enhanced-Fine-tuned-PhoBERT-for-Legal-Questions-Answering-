"""The team's sample set `test_images_mau_thu_v2.zip` through the real reader (PRD appendix E.10 integration, DK1 DoD).

Needs Tesseract (`TESSERACT_CMD`) and the set unpacked in `docs/test_images/` (kept outside git, user decision
2026-12-15); skipped otherwise. CI runs neither.
"""

import csv
import io
import json
import statistics
import time
import unicodedata
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.attachments.extract import sniff
from app.attachments.reader import Reading, ReadLimits, read_file
from app.core.config import REPO_DIR
from tests.conftest import API
from tests.helpers import auth_headers, real_reader
from tests.integration.test_attachment_ocr import _tesseract_cmd, private_temp_dir

pytestmark = pytest.mark.integration

SAMPLES = REPO_DIR / "docs" / "test_images"
# Mean CER per variant must stay near the team's figures (E.3.3: 0.038 / 0.038 / 0.161).
MAX_MEAN_CER = {"sach": 0.05, "chat_luong_thap": 0.05, "chup_dien_thoai": 0.20}
# expected.jsonl, mode = block_warn: the warning each of these samples must raise; no other sample raises them.
BLOCK_WARNINGS = {"CHAN_giay_to_01": "ID_DOCUMENT", "CHAN_ds_khach_hang_01": "PERSONAL_DATA_LIST"}


def _norm(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def _cer(hyp: str, ref: str) -> float:
    prev = list(range(len(ref) + 1))
    for i, a in enumerate(hyp, 1):
        cur = [i]
        for j, b in enumerate(ref, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a != b)))
        prev = cur
    return prev[-1] / max(len(ref), 1)


@pytest.fixture(scope="module")
def cmd() -> str:
    if not (SAMPLES / "manifest.csv").exists():
        pytest.skip(f"sample set not unpacked in {SAMPLES}")
    return _tesseract_cmd()


@pytest.fixture(scope="module")
def law_numbers() -> list[str]:
    documents = json.loads((REPO_DIR / "data" / "corpus" / "documents.json").read_text(encoding="utf-8"))
    return [d["number"] for d in documents]


@pytest.fixture(scope="module")
def readings(cmd: str, law_numbers: list[str]) -> list[tuple[dict[str, str], Reading, float]]:
    """(manifest row, reading, CER of the stored text) for the 39 images."""
    limits = ReadLimits(max_pages=20, max_scan_pages=5, warn_conf=0.90, tesseract_cmd=cmd)
    rows = list(csv.DictReader((SAMPLES / "manifest.csv").open(encoding="utf-8")))
    with private_temp_dir() as folder:
        result = _read_all(rows, limits, law_numbers)
        assert list(folder.iterdir()) == []  # no copy of any file left on disk
    return result


def _read_all(
    rows: list[dict[str, str]], limits: ReadLimits, law_numbers: list[str]
) -> list[tuple[dict[str, str], Reading, float]]:
    result = []
    for row in rows:
        data = (SAMPLES / row["file"]).read_bytes()
        media_type = sniff(data)
        assert media_type is not None
        reading = read_file(data, media_type, 1, limits, law_numbers)
        truth = _norm((SAMPLES / row["gt_text"]).read_text(encoding="utf-8"))
        result.append((row, reading, _cer(_norm(" ".join(c.text for c in reading.chunks)), truth)))
    return result


def test_every_sample_is_read(readings: list[tuple[dict[str, str], Reading, float]]) -> None:
    assert len(readings) == 39
    for row, reading, _ in readings:
        assert not reading.no_text and reading.chunks, row["file"]
        assert {c.page for c in reading.chunks} == {1}


def test_cer_per_variant(readings: list[tuple[dict[str, str], Reading, float]]) -> None:
    """CER on the stored (masked) text: the fake ID card's 12-digit number becomes [SỐ GIẤY TỜ], within the limit."""
    for variant, limit in MAX_MEAN_CER.items():
        cers = [cer for row, _, cer in readings if row["bien_the"] == variant]
        assert len(cers) == 13
        assert statistics.mean(cers) <= limit, (variant, statistics.mean(cers))


def test_block_warnings_match_expected(readings: list[tuple[dict[str, str], Reading, float]]) -> None:
    expected = [json.loads(line) for line in (SAMPLES / "expected.jsonl").open(encoding="utf-8")]
    assert {e["id"] for e in expected if e["mode"] == "block_warn"} == set(BLOCK_WARNINGS)
    for row, reading, _ in readings:
        codes = {w.code.value for w in reading.warnings}
        for sample_id, code in BLOCK_WARNINGS.items():
            assert (code in codes) == (row["id"] == sample_id), (row["file"], codes)  # incl. S2: no ID_DOCUMENT
        assert "LAW_TEXT" not in codes, row["file"]


# expected.jsonl `ket_qua` -> DocCheckReference.result / DocCheckNumber.result
DOC_CHECK_RESULT = {
    "OK_ton_tai_con_hieu_luc": "ok",
    "OK_ton_tai": "ok",
    "HET_HIEU_LUC": "expired",
    "KHONG_TON_TAI": "not_found",
    "LECH": "mismatch",
}
# OCR misses per variant on B1 (DK2.4 run): the phone photo reads "Nghị định sö 330" in one phrase
MAX_DOC_CHECK_MISSES = {"sach": 0, "chat_luong_thap": 0, "chup_dien_thoai": 1}


def test_doc_check_on_the_real_ocr_text(readings: list[tuple[dict[str, str], Reading, float]]) -> None:
    """E.10: the doc_check sample (B1) through real OCR gives the rows of expected.jsonl (= PRD E.5.2)."""
    from app.engine.doc_check.doc_check import Corpus, check

    corpus = Corpus.load(REPO_DIR / "data" / "corpus")
    [sample] = [
        e for e in map(json.loads, (SAMPLES / "expected.jsonl").open(encoding="utf-8")) if e["mode"] == "doc_check"
    ]
    wanted = {(r["ma"], DOC_CHECK_RESULT[r["ket_qua"]]) for r in sample["refs"]}
    wanted_numbers = {(n["doi_chieu"], DOC_CHECK_RESULT[n["ket_qua"]]) for n in sample["so_lieu"]}
    for row, reading, _ in readings:
        if row["id"] != sample["id"]:
            continue
        result = check([(c.chunk_id, c.text) for c in reading.chunks], corpus)
        got = {(r["unit_id"], r["result"]) for r in result["references"]}
        numbers = {(n["unit_id"], n["result"]) for n in result["numbers"]}
        misses = len(wanted - got) + len(wanted_numbers - numbers)
        assert misses <= MAX_DOC_CHECK_MISSES[row["bien_the"]], (row["file"], wanted - got, wanted_numbers - numbers)
        assert result["summary"]["total"] == 6  # the five of E.5.2 + the "Căn cứ Nghị định số 330" line


def test_two_page_contract_pdf_through_the_api(cmd: str, make_client: Callable[..., TestClient]) -> None:
    """DoD: a sample PDF is `ready` with chunks on the right page (Điều 7 is on page 2 of L5)."""
    pages = [Image.open(SAMPLES / "images" / f"L5_hop_dong_ld_01__p{n}__sach.png").convert("RGB") for n in (1, 2)]
    buffer = io.BytesIO()
    pages[0].save(buffer, "PDF", save_all=True, append_images=pages[1:], resolution=150)
    client = real_reader(make_client(attachments_enabled=True, tesseract_cmd=cmd))
    headers = auth_headers(client)
    cid = client.post(f"{API}/conversations", json={"title": None}, headers=headers).json()["id"]
    files = {"file": ("hop_dong.pdf", buffer.getvalue(), "application/pdf")}
    accepted = client.post(f"{API}/conversations/{cid}/attachments", files=files, headers=headers).json()
    body: dict[str, Any] = accepted
    for _ in range(300):
        body = client.get(f"{API}/attachments/{accepted['id']}", headers=headers).json()
        if body["status"] != "processing":
            break
        time.sleep(0.1)
    assert (body["status"], body["media_type"], body["pages"]) == ("ready", "application/pdf", 2)
    text = client.get(f"{API}/attachments/{accepted['id']}/text", headers=headers).json()
    by_page = {p["page"]: " ".join(c["text"] for c in p["chunks"]) for p in text["pages"]}
    assert "Điều 7" in by_page[2] and "Điều 7" not in by_page[1]
    assert all(c["chunk_id"].startswith(f"F1.P{p['page']}.") for p in text["pages"] for c in p["chunks"])
