"""The 6 attachment warnings (PRD appendix E.3.5). They run on the text BEFORE PII masking and never block:
the user decides. Messages are shown as they are by the frontend.
"""

import re
import unicodedata
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from app.attachments.extract import Extraction, PageText
from app.core.privacy import EMAIL_MASK, PHONE_MASK, mask_pii
from app.schemas.attachment import AttachmentWarningCode as Code

MIN_TEXT_CHARS = 20
MIN_LIST_LINES = 3
MIN_ARTICLE_LINES = 3
MAX_HEADER_WORDS = 10  # a table header is short and has no commas; a sentence listing the same words is not one

MSG_ID_DOCUMENT = "Tệp có vẻ là giấy tờ tùy thân. Không cần gửi giấy tờ, hãy mô tả sự việc."
MSG_PERSONAL_DATA_LIST = "Tệp có vẻ là danh sách dữ liệu của nhiều người. Không cần gửi danh sách, hãy mô tả sự việc."
MSG_LAW_TEXT = "Văn bản này đã có trong hệ thống, bạn có thể hỏi trực tiếp."
MSG_LOW_CONFIDENCE = "Trang {page} đọc chưa rõ. Hãy mở phần chữ đã đọc để kiểm tra."
MSG_NO_TEXT = "Không đọc được chữ trong tệp."
MSG_TRUNCATED = "Tệp có {count} trang, chỉ đọc {limit} trang đầu."
MSG_SCAN_SKIPPED = "Chỉ đọc chữ {limit} trang scan đầu; các trang scan từ trang {page} không được đọc."

# Two conditions: the S2 sample (an app screen asking for an ID photo) says "căn cước" but has no ID number.
_ID_NUMBER = re.compile(r"số định danh|(?<!\d)\d{12}(?!\d)", re.IGNORECASE)
_ID_WORDS = re.compile(r"căn cước|cccd|hộ chiếu|giấy phép lái xe", re.IGNORECASE)
# Column names, matched without tone marks (OCR reads "Địa chỉ" as "Địa chí").
_CONTACT_COLUMNS = (re.compile(r"dien thoai|sdt"), re.compile(r"dia chi"), re.compile(r"e-?mail"))
# A phone number, also partly hidden ("09xx xxx 001"): 0 + 9-11 digits or x, single spaces / dots between.
_PHONE_LIKE = re.compile(r"(?<![\dx])0[\dx](?:[ .]?[\dx]){7,9}(?![\dx])", re.IGNORECASE)
_ARTICLE_LINE = re.compile(r"^\s*Điều\s+\d+\s*\.", re.MULTILINE)


@dataclass
class FileWarning:
    code: Code
    page: int | None
    message: str


def _has_contact(line: str) -> bool:
    masked = mask_pii(line)
    return masked != line and (PHONE_MASK in masked or EMAIL_MASK in masked)


def _is_id_document(text: str) -> bool:
    return bool(_ID_NUMBER.search(text) and _ID_WORDS.search(text))


def _plain(text: str) -> str:
    """Lowercase without tone marks, đ -> d."""
    decomposed = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def _is_personal_data_list(text: str) -> bool:
    """>= 3 lines with a phone / e-mail, or a table: short lines naming >= 2 contact columns plus >= 3 lines with
    a phone number, even a partly hidden one. Tesseract reads table cells as separate lines, so no cell layout."""
    lines = [line for line in text.splitlines() if line.strip()]
    if sum(_has_contact(line) for line in lines) >= MIN_LIST_LINES:
        return True
    headers = " | ".join(_plain(line) for line in lines if len(line.split()) <= MAX_HEADER_WORDS and "," not in line)
    columns = sum(bool(p.search(headers)) for p in _CONTACT_COLUMNS)
    return columns >= 2 and sum(bool(_PHONE_LIKE.search(line)) for line in lines) >= MIN_LIST_LINES


def _fold(text: str) -> str:
    return text.lower().replace("đ", "d")


def _is_law_text(text: str, law_numbers: Iterable[str]) -> bool:
    if len(_ARTICLE_LINE.findall(text)) < MIN_ARTICLE_LINES:
        return False
    folded = _fold(text)
    return any(_fold(number) in folded for number in law_numbers)


def _first_page(pages: list[PageText], test: Callable[[str], bool]) -> int | None:
    return next((p.page for p in pages if test(p.text)), None)


def detect(
    extraction: Extraction, *, max_pages: int, max_scan_pages: int, law_numbers: Iterable[str], warn_conf: float
) -> list[FileWarning]:
    """`law_numbers`: document numbers of the corpus (`91/2025/QH15`, ...), for LAW_TEXT."""
    pages = extraction.pages
    warnings: list[FileWarning] = []
    if (page := _first_page(pages, _is_id_document)) is not None:
        warnings.append(FileWarning(Code.ID_DOCUMENT, page, MSG_ID_DOCUMENT))
    if (page := _first_page(pages, _is_personal_data_list)) is not None:
        warnings.append(FileWarning(Code.PERSONAL_DATA_LIST, page, MSG_PERSONAL_DATA_LIST))
    full_text = "\n".join(p.text for p in pages)
    if _is_law_text(full_text, law_numbers):
        warnings.append(FileWarning(Code.LAW_TEXT, None, MSG_LAW_TEXT))
    for p in pages:
        if p.confidence is not None and p.confidence < warn_conf:
            warnings.append(FileWarning(Code.LOW_CONFIDENCE, p.page, MSG_LOW_CONFIDENCE.format(page=p.page)))
    if len("".join(full_text.split())) < MIN_TEXT_CHARS:
        warnings.append(FileWarning(Code.NO_TEXT, None, MSG_NO_TEXT))
    if extraction.page_count > max_pages:
        message = MSG_TRUNCATED.format(count=extraction.page_count, limit=max_pages)
        warnings.append(FileWarning(Code.TRUNCATED_PAGES, max_pages + 1, message))
    if extraction.scan_skipped_from is not None:
        page = extraction.scan_skipped_from
        message = MSG_SCAN_SKIPPED.format(limit=max_scan_pages, page=page)
        warnings.append(FileWarning(Code.TRUNCATED_PAGES, page, message))
    return warnings
