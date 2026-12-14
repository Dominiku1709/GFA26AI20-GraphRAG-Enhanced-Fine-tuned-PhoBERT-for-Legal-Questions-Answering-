"""Attachment reading without Tesseract (PRD appendix E.10, unit): magic bytes, preprocessing, line grouping,
chunking, warnings, masking."""

import cv2
import numpy as np
import pytest

from app.attachments import reader
from app.attachments.chunking import MAX_WORDS, chunk_page
from app.attachments.detectors import detect
from app.attachments.extract import (
    Extraction,
    PageText,
    Paragraph,
    paragraphs_from_data,
    preprocess_page,
    sniff,
    text_layer_paragraphs,
)
from app.core.privacy import ID_MASK, PHONE_MASK
from app.schemas.attachment import AttachmentWarningCode as Code

LAWS = ["91/2025/QH15", "13/2023/NĐ-CP"]


def _page(text: str, page: int = 1, confidence: float | None = 0.95) -> PageText:
    return PageText(page, confidence, [Paragraph(t, confidence) for t in text.split("\n\n")])


def _codes(text: str, **kwargs: object) -> list[Code]:
    extraction = kwargs.pop("extraction", None) or Extraction([_page(text)], 1)
    options = {"max_pages": 20, "max_scan_pages": 5, "law_numbers": LAWS, "warn_conf": 0.9} | kwargs
    return [w.code for w in detect(extraction, **options)]  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("head", "expected"),
    [
        (b"\xff\xd8\xff\xe0", "image/jpeg"),
        (b"\x89PNG\r\n\x1a\n", "image/png"),
        (b"%PDF-1.7", "application/pdf"),
        (b"PK\x03\x04", None),  # DOCX / ZIP
        (b"GIF89a", None),
        (b"", None),
    ],
)
def test_sniff_reads_content_not_name(head: bytes, expected: str | None) -> None:
    assert sniff(head + b"rest") == expected


def test_preprocess_finds_a_four_corner_frame() -> None:
    image = np.zeros((900, 700), np.uint8)
    corners = np.array([[120, 80], [600, 130], [560, 820], [90, 780]], np.int32)
    cv2.fillPoly(image, [corners], 255)
    out, framed = preprocess_page(image)
    assert framed
    assert out.shape[1] >= 1400  # narrow pages are scaled up


def test_preprocess_without_frame_keeps_the_page() -> None:
    image = np.zeros((600, 2000), np.uint8)  # dark, with small light blobs: no contour >= 30% of the image
    for x in range(100, 1900, 300):
        cv2.rectangle(image, (x, 200), (x + 120, 260), 255, -1)
    out, framed = preprocess_page(image)
    assert not framed
    assert out.shape == (600, 2000)


def test_paragraphs_from_tesseract_data() -> None:
    rows = [  # (block, par, line, text, conf, left, top)
        (1, 1, 1, "Căn", 96, 10, 10),
        (1, 1, 1, "cứ", 90, 60, 10),
        (1, 1, 2, "Điều", 80, 10, 40),
        (1, 1, 2, "", -1, 0, 0),
        (1, 2, 1, "Đoạn", 50, 10, 100),
        (1, 2, 1, "hai", -1, 70, 100),
    ]
    data = {
        "block_num": [r[0] for r in rows],
        "par_num": [r[1] for r in rows],
        "line_num": [r[2] for r in rows],
        "text": [r[3] for r in rows],
        "conf": [r[4] for r in rows],
        "left": [r[5] for r in rows],
        "top": [r[6] for r in rows],
        "width": [40] * len(rows),
        "height": [20] * len(rows),
    }
    paragraphs, confidence = paragraphs_from_data(data)
    assert [p.text for p in paragraphs] == ["Căn cứ\nĐiều", "Đoạn hai"]
    assert paragraphs[0].confidence == pytest.approx((0.96 + 0.90 + 0.80) / 3)
    assert paragraphs[0].bbox == [10, 10, 100, 60]
    assert paragraphs[1].confidence == 0.5  # conf -1 is "no value", not zero
    assert confidence == pytest.approx((0.96 + 0.90 + 0.80 + 0.50) / 4)


def test_text_layer_paragraphs_split_on_blank_lines() -> None:
    assert [p.text for p in text_layer_paragraphs("a b\nc\n\n\nd\r\n\r\ne ")] == ["a b\nc", "d", "e"]


def test_chunk_ids_and_short_paragraph_merge() -> None:
    long_enough = "một hai ba bốn năm sáu bảy tám"
    page = PageText(2, 0.9, [Paragraph("Tiêu đề", 0.8, [0, 0, 10, 10]), Paragraph(long_enough, 1.0, [0, 20, 50, 30])])
    chunks = chunk_page(3, page)
    assert [c.chunk_id for c in chunks] == ["F3.P2.C1"]
    assert chunks[0].text == f"Tiêu đề\n{long_enough}"
    assert chunks[0].confidence == pytest.approx(0.9)
    assert chunks[0].bbox == [0, 0, 50, 30]


def test_last_short_piece_joins_the_previous_one() -> None:
    page = _page("một hai ba bốn năm sáu bảy tám chín\n\nhết.")
    assert [c.text for c in chunk_page(1, page)] == ["một hai ba bốn năm sáu bảy tám chín\nhết."]


def test_long_paragraph_splits_at_sentences() -> None:
    sentence = " ".join(["từ"] * 50) + "."
    chunks = chunk_page(1, _page(" ".join([sentence] * 5)))
    assert [len(c.text.split()) for c in chunks] == [100, 100, 50]
    assert [c.chunk_id for c in chunks] == ["F1.P1.C1", "F1.P1.C2", "F1.P1.C3"]


def test_sentence_longer_than_the_limit_is_cut() -> None:
    chunks = chunk_page(1, _page(" ".join(["chữ"] * (MAX_WORDS * 2 + 5))))
    assert [len(c.text.split()) for c in chunks] == [MAX_WORDS, MAX_WORDS + 5]  # the 5-word tail joins


def test_id_document_needs_number_and_word() -> None:
    assert Code.ID_DOCUMENT in _codes("CĂN CƯỚC CÔNG DÂN\nSố / No.: 001203004567")
    assert Code.ID_DOCUMENT in _codes("Hộ chiếu\nSố định danh cá nhân: ...")
    # sample S2: an app screen asking the user to photograph an ID card, no ID number
    assert Code.ID_DOCUMENT not in _codes("Vui lòng chụp ảnh mặt trước căn cước công dân để xác minh tài khoản")
    assert Code.ID_DOCUMENT not in _codes("Mã giao dịch 001203004567 đã hoàn tất")


def test_personal_data_list() -> None:
    rows = "\n".join(f"Khách {i}: 09123456{i:02d}" for i in range(3))
    assert Code.PERSONAL_DATA_LIST in _codes(rows)
    # a table read cell by cell, numbers partly hidden, OCR slips ("Địa chí", "J09...")
    cells = "STT\nHọ tên\nSố điện thoại\nĐịa chí\nKhách Một\n09xx xxx 001\nJ09xxxxx002\nSố 03 đường A 09xx xxx 003"
    assert Code.PERSONAL_DATA_LIST in _codes(cells)
    assert Code.PERSONAL_DATA_LIST not in _codes("Liên hệ: 0912345678\nHotline 1900 1234")
    # sample L5 page 2: a contract clause naming the same columns is not a table header
    clause = "7.1. Người lao động đồng ý để Công ty thu thập họ tên, số điện thoại, địa chỉ, số tài\nkhoản ngân hàng"
    assert Code.PERSONAL_DATA_LIST not in _codes(f"{clause}\n7.2. a\n7.3. b\nĐiều 8. c")
    assert Code.PERSONAL_DATA_LIST not in _codes("Điện thoại\nĐịa chỉ\nSố 1 đường A")  # header, no numbers
    wrapped = "thu thập họ tên, số điện thoại, địa chỉ\n" + "\n".join(f"Mã {i}: 09xx xxx 00{i}" for i in range(3))
    assert Code.PERSONAL_DATA_LIST not in _codes(wrapped)  # short, but a list with commas


def test_law_text_needs_articles_and_a_corpus_number() -> None:
    articles = "\n".join(f"Điều {i}. Nội dung" for i in range(1, 4))
    assert Code.LAW_TEXT in _codes(f"Nghị định 13/2023/ND-CP\n{articles}")  # OCR may read Đ as D
    assert Code.LAW_TEXT not in _codes(f"Nghị định 99/2099/NĐ-CP\n{articles}")
    assert Code.LAW_TEXT not in _codes("Luật 91/2025/QH15\nĐiều 1. a\nĐiều 2. b")


def test_low_confidence_is_per_page_and_text_layer_never_warns() -> None:
    extraction = Extraction([_page("x" * 30, 1, 0.95), _page("x" * 30, 2, 0.6), _page("x" * 30, 3, None)], 3)
    warnings = detect(extraction, max_pages=20, max_scan_pages=5, law_numbers=LAWS, warn_conf=0.9)
    assert [(w.code, w.page) for w in warnings] == [(Code.LOW_CONFIDENCE, 2)]


def test_no_text_and_truncated_pages() -> None:
    assert _codes("  a b  ") == [Code.NO_TEXT]
    extraction = Extraction([_page("x" * 30)], 35, scan_skipped_from=7)
    warnings = detect(extraction, max_pages=20, max_scan_pages=5, law_numbers=LAWS, warn_conf=0.9)
    assert [(w.code, w.page) for w in warnings] == [(Code.TRUNCATED_PAGES, 21), (Code.TRUNCATED_PAGES, 7)]
    assert warnings[0].message == "Tệp có 35 trang, chỉ đọc 20 trang đầu."


def test_read_file_masks_after_detecting(monkeypatch: pytest.MonkeyPatch) -> None:
    text = "CĂN CƯỚC CÔNG DÂN số 001203004567, điện thoại 0912345678, theo khoản 2 Điều 9 Luật 91/2025/QH15."
    monkeypatch.setattr(reader, "extract", lambda *a, **k: Extraction([_page(text, 1, 0.8)], 1))
    limits = reader.ReadLimits(max_pages=20, max_scan_pages=5, warn_conf=0.9, tesseract_cmd="")
    reading = reader.read_file(b"", "image/png", 2, limits, LAWS)
    assert [w.code for w in reading.warnings] == [Code.ID_DOCUMENT, Code.LOW_CONFIDENCE]
    [chunk] = reading.chunks
    assert chunk.chunk_id == "F2.P1.C1"
    assert ID_MASK in chunk.text and PHONE_MASK in chunk.text
    assert "001203004567" not in chunk.text and "0912345678" not in chunk.text
    assert "91/2025/QH15" in chunk.text  # document numbers survive masking
    assert (reading.pages, reading.confidence, reading.no_text) == (1, 0.8, False)
