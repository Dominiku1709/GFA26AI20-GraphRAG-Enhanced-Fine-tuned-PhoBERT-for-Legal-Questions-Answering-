"""Read the text of an image or PDF (PRD appendix E.3.1-E.3.2). No DB, no LLM, nothing written to disk by us.

Images: preprocessing (`preprocess_page`, ported from the team's `ocr_benchmark.py`) then Tesseract `vie`.
PDF: pages with a text layer (>= 50 chars) are read as they are; the others are rendered at 200 dpi and OCR-ed
like an image, at most `max_scan_pages` of them (Q-DK4).
"""

import io
import statistics
import unicodedata
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from app.schemas.attachment import MediaType

JPEG, PNG, PDF = "image/jpeg", "image/png", "application/pdf"
MAX_SIDE_PX = 4000  # longer images are scaled down first (E.3.1)
MAX_PIXELS = 50_000_000  # refuse to decode bigger images (a small PNG can decode to gigabytes)
MIN_WIDTH_PX = 1400  # narrower pages are scaled up before OCR (E.3.2)
TEXT_LAYER_MIN_CHARS = 50
RENDER_DPI = 200
TESSERACT_LANG = "vie"
TESSERACT_CONFIG = "--oem 1 --psm 3"


class ExtractError(Exception):
    """The file cannot be read (corrupt image, encrypted or broken PDF, image too large)."""


@dataclass
class Paragraph:
    text: str  # lines joined by "\n", NFC
    confidence: float | None  # mean word confidence 0..1; None for a PDF text layer
    bbox: list[int] | None = None  # [left, top, right, bottom] in pixels of the (deskewed) page


@dataclass
class PageText:
    page: int  # 1-based
    confidence: float | None  # mean word confidence of the page; None when it was not OCR-ed
    paragraphs: list[Paragraph] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(p.text for p in self.paragraphs)


@dataclass
class Extraction:
    pages: list[PageText]
    page_count: int  # pages in the file (an image has 1)
    scan_skipped_from: int | None = None  # first scanned PDF page left unread because of `max_scan_pages`


def sniff(data: bytes) -> MediaType | None:
    """Media type from the first bytes (magic numbers), never from the file name."""
    if data.startswith(b"\xff\xd8\xff"):
        return JPEG
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return PNG
    if data.startswith(b"%PDF-"):
        return PDF
    return None


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def paragraphs_from_data(data: dict[str, list[Any]]) -> tuple[list[Paragraph], float | None]:
    """Group Tesseract `image_to_data` words into lines (block, par, line) and paragraphs (block, par)."""
    lines: dict[tuple[int, int, int], list[str]] = {}
    paragraphs: dict[tuple[int, int], dict[str, list[Any]]] = {}
    all_confs: list[float] = []
    for i, word in enumerate(data["text"]):
        if not str(word).strip():
            continue
        block, par, line = int(data["block_num"][i]), int(data["par_num"][i]), int(data["line_num"][i])
        lines.setdefault((block, par, line), []).append(str(word).strip())
        acc = paragraphs.setdefault((block, par), {"confs": [], "boxes": []})
        conf = float(data["conf"][i])
        if conf >= 0:
            acc["confs"].append(conf / 100)
            all_confs.append(conf / 100)
        left, top = int(data["left"][i]), int(data["top"][i])
        acc["boxes"].append((left, top, left + int(data["width"][i]), top + int(data["height"][i])))
    result = []
    for key, acc in sorted(paragraphs.items()):
        text = "\n".join(" ".join(words) for (b, p, _), words in sorted(lines.items()) if (b, p) == key)
        boxes = acc["boxes"]
        bbox = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
        result.append(Paragraph(nfc(text), statistics.mean(acc["confs"]) if acc["confs"] else None, bbox))
    return result, statistics.mean(all_confs) if all_confs else None


def preprocess_page(gray: np.ndarray) -> tuple[np.ndarray, bool]:
    """Find the page frame -> perspective warp -> CLAHE -> upscale when narrow (E.3.2).

    Ported from `preprocess_page()` of the team's `ocr_benchmark.py` (same steps and constants); takes a grayscale
    array instead of a path. Without a 4-corner frame >= 30% of the image: grayscale + CLAHE only.
    Returns (image, whether a frame was found).
    """
    import cv2

    _, th = cv2.threshold(cv2.GaussianBlur(gray, (5, 5), 0), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    warped = None
    if contours:
        c = max(contours, key=cv2.contourArea)
        if cv2.contourArea(c) > 0.3 * gray.size:
            approx = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
            if len(approx) == 4:
                p = approx.reshape(4, 2).astype(np.float32)
                s, d = p.sum(1), np.diff(p, axis=1).ravel()
                tl, br, tr, bl = p[np.argmin(s)], p[np.argmax(s)], p[np.argmin(d)], p[np.argmax(d)]
                w = int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl)))
                h = int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr)))
                target = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
                matrix = cv2.getPerspectiveTransform(np.float32([tl, tr, br, bl]), target)
                warped = cv2.warpPerspective(gray, matrix, (w, h))
    out = warped if warped is not None else gray
    out = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(out)
    if out.shape[1] < MIN_WIDTH_PX:
        scale = MIN_WIDTH_PX / out.shape[1]
        out = cv2.resize(out, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return out, warped is not None


def _decode_image(data: bytes) -> np.ndarray:
    """Grayscale array, EXIF rotation applied, long side <= MAX_SIDE_PX."""
    import cv2
    from PIL import Image, ImageOps, UnidentifiedImageError

    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.width * image.height > MAX_PIXELS:
                raise ExtractError("image too large")
            gray = np.array(ImageOps.exif_transpose(image).convert("L"))
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise ExtractError("cannot decode image") from exc
    side = max(gray.shape)
    if side > MAX_SIDE_PX:
        scale = MAX_SIDE_PX / side
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return gray


def ocr_page(gray: np.ndarray, page: int, tesseract_cmd: str) -> PageText:
    import pytesseract

    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    image, _ = preprocess_page(gray)
    data = pytesseract.image_to_data(
        image, lang=TESSERACT_LANG, config=TESSERACT_CONFIG, output_type=pytesseract.Output.DICT
    )
    paragraphs, confidence = paragraphs_from_data(data)
    return PageText(page, confidence, paragraphs)


def text_layer_paragraphs(text: str) -> list[Paragraph]:
    """PDF text layer: paragraphs are separated by blank lines (E.3.4)."""
    blocks = [b.strip() for b in nfc(text).replace("\r\n", "\n").split("\n\n")]
    return [Paragraph(b, None) for b in blocks if b]


def _extract_pdf(data: bytes, max_pages: int, max_scan_pages: int, tesseract_cmd: str) -> Extraction:
    import pdfplumber

    pages: list[PageText] = []
    scanned, skipped_from = 0, None
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            page_count = len(pdf.pages)
            for number, page in enumerate(pdf.pages[:max_pages], start=1):
                text = page.extract_text() or ""
                if len(text.strip()) >= TEXT_LAYER_MIN_CHARS:
                    pages.append(PageText(number, None, text_layer_paragraphs(text)))
                elif scanned < max_scan_pages:
                    scanned += 1
                    rendered = page.to_image(resolution=RENDER_DPI).original.convert("L")
                    pages.append(ocr_page(np.array(rendered), number, tesseract_cmd))
                elif skipped_from is None:
                    skipped_from = number
    except ExtractError:
        raise
    except Exception as exc:  # pdfminer / pypdfium2 raise many types for broken or encrypted files
        raise ExtractError("cannot read PDF") from exc
    return Extraction(pages, page_count, skipped_from)


def extract(
    data: bytes, media_type: MediaType, *, max_pages: int, max_scan_pages: int, tesseract_cmd: str
) -> Extraction:
    if media_type == PDF:
        return _extract_pdf(data, max_pages, max_scan_pages, tesseract_cmd)
    return Extraction([ocr_page(_decode_image(data), 1, tesseract_cmd)], 1)
