"""One file -> masked chunks + warnings (PRD appendix E.3.1 steps 2-5).

Order matters: warnings run on the text before masking (they need the raw ID / phone numbers), then each chunk
is masked with the same `mask_pii` as questions. Only masked text leaves this function.
"""

import statistics
from collections.abc import Iterable
from dataclasses import dataclass

from app.attachments.chunking import Chunk, chunk_page
from app.attachments.detectors import FileWarning, detect
from app.attachments.extract import extract
from app.core.privacy import mask_pii
from app.schemas.attachment import AttachmentWarningCode, MediaType


@dataclass(frozen=True)
class ReadLimits:
    max_pages: int
    max_scan_pages: int
    warn_conf: float
    tesseract_cmd: str


@dataclass
class Reading:
    pages: int  # pages read
    confidence: float | None  # mean of the OCR-ed pages; None when nothing was OCR-ed
    warnings: list[FileWarning]
    chunks: list[Chunk]  # PII masked

    @property
    def no_text(self) -> bool:
        return any(w.code == AttachmentWarningCode.NO_TEXT for w in self.warnings)


def read_file(
    data: bytes, media_type: MediaType, file_index: int, limits: ReadLimits, law_numbers: Iterable[str]
) -> Reading:
    """Raises `ExtractError` for a file that cannot be decoded."""
    extraction = extract(
        data,
        media_type,
        max_pages=limits.max_pages,
        max_scan_pages=limits.max_scan_pages,
        tesseract_cmd=limits.tesseract_cmd,
    )
    warnings = detect(
        extraction,
        max_pages=limits.max_pages,
        max_scan_pages=limits.max_scan_pages,
        law_numbers=law_numbers,
        warn_conf=limits.warn_conf,
    )
    chunks = [chunk for page in extraction.pages for chunk in chunk_page(file_index, page)]
    for chunk in chunks:
        chunk.text = mask_pii(chunk.text)
    confidences = [p.confidence for p in extraction.pages if p.confidence is not None]
    return Reading(
        pages=max(len(extraction.pages), 1),
        confidence=statistics.mean(confidences) if confidences else None,
        warnings=warnings,
        chunks=chunks,
    )
