"""Real Tesseract on a rendered page (PRD appendix E.10, integration: needs Tesseract + `vie`; CI does not run it).

A smoke test of the plumbing only. Accuracy is measured on the team's sample set (`test_images_mau_thu_v2.zip`).
"""

import io
import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont

from app.attachments.extract import extract
from app.attachments.reader import ReadLimits, read_file
from app.core.config import get_settings

pytestmark = pytest.mark.integration

LINES = ["Căn cứ khoản 2 Điều 9 Nghị định 13/2023/NĐ-CP,", "bên bán phải xoá dữ liệu trong 72 giờ."]
FONT_CANDIDATES = ["arial.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]


def _tesseract_cmd() -> str:
    cmd = get_settings().tesseract_cmd
    if not (cmd and Path(cmd).exists()) and shutil.which("tesseract") is None:
        pytest.skip("Tesseract not installed (set TESSERACT_CMD)")
    return cmd


def _page() -> Image.Image:
    for name in FONT_CANDIDATES:
        try:
            font = ImageFont.truetype(name, 40)
            break
        except OSError:
            continue
    else:
        pytest.skip("no TrueType font with Vietnamese glyphs")
    image = Image.new("L", (1600, 400), 255)
    draw = ImageDraw.Draw(image)
    for i, line in enumerate(LINES):
        draw.text((60, 80 + 70 * i), line, fill=0, font=font)
    return image


def _limits(cmd: str) -> ReadLimits:
    return ReadLimits(max_pages=20, max_scan_pages=5, warn_conf=0.9, tesseract_cmd=cmd)


def test_png_is_read_and_masked() -> None:
    cmd = _tesseract_cmd()
    buffer = io.BytesIO()
    _page().save(buffer, "PNG")
    reading = read_file(buffer.getvalue(), "image/png", 1, _limits(cmd), [])
    text = "\n".join(c.text for c in reading.chunks)
    assert "13/2023" in text and "Điều 9" in text
    assert reading.chunks[0].chunk_id == "F1.P1.C1"
    assert reading.confidence is not None and reading.confidence > 0.5


def test_scanned_pdf_pages_are_ocr_ed_up_to_the_limit() -> None:
    cmd = _tesseract_cmd()
    buffer = io.BytesIO()
    page = _page()
    page.save(buffer, "PDF", save_all=True, append_images=[page, page], resolution=200)  # 3 pages, no text layer
    extraction = extract(buffer.getvalue(), "application/pdf", max_pages=20, max_scan_pages=2, tesseract_cmd=cmd)
    assert extraction.page_count == 3
    assert [p.page for p in extraction.pages] == [1, 2]
    assert extraction.scan_skipped_from == 3
    assert "13/2023" in extraction.pages[0].text


@contextmanager
def private_temp_dir() -> Iterator[Path]:
    """Point Python's temp folder (used by pytesseract) at an empty folder of our own, so files written by other
    programs into the shared Windows temp folder cannot make the check fail."""
    with tempfile.TemporaryDirectory() as folder:
        saved, tempfile.tempdir = tempfile.tempdir, folder
        try:
            yield Path(folder)
        finally:
            tempfile.tempdir = saved


def test_no_file_is_left_in_the_temp_folder() -> None:
    cmd = _tesseract_cmd()
    buffer = io.BytesIO()
    _page().save(buffer, "PNG")
    with private_temp_dir() as folder:
        read_file(buffer.getvalue(), "image/png", 1, _limits(cmd), [])
        assert list(folder.iterdir()) == []
