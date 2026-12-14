"""Cut a page into chunks with ids `F{file}.P{page}.C{chunk}` (PRD appendix E.3.4).

Unit = paragraph (Tesseract `par_num`; PDF text layer: blank lines). Paragraphs over 120 words are split at
sentence ends (a sentence still over 120 words is cut every 120 words); pieces under 8 words join the next one
(the last one joins the previous).
"""

import re
import statistics
from dataclasses import dataclass

from app.attachments.extract import PageText

MAX_WORDS = 120
MIN_WORDS = 8
_SENTENCE_END = re.compile(r"(?<=[.!?;])\s+")


@dataclass
class Chunk:
    chunk_id: str
    page: int
    ord: int  # 1-based position on the page
    text: str
    confidence: float | None
    bbox: list[int] | None


@dataclass
class _Piece:
    text: str
    confidences: list[float]
    bbox: list[int] | None

    @property
    def words(self) -> int:
        return len(self.text.split())


def chunk_id(file_index: int, page: int, ord_: int) -> str:
    return f"F{file_index}.P{page}.C{ord_}"


def _split_long(text: str) -> list[str]:
    if len(text.split()) <= MAX_WORDS:
        return [text]
    sentences: list[str] = []
    for sentence in _SENTENCE_END.split(text):
        words = sentence.split()
        sentences.extend(" ".join(words[i : i + MAX_WORDS]) for i in range(0, len(words), MAX_WORDS))
    parts: list[str] = []
    for sentence in sentences:
        if parts and len(parts[-1].split()) + len(sentence.split()) <= MAX_WORDS:
            parts[-1] = f"{parts[-1]} {sentence}"
        else:
            parts.append(sentence)
    return parts


def _union(a: list[int] | None, b: list[int] | None) -> list[int] | None:
    if a is None or b is None:
        return a or b
    return [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]


def _join(a: _Piece, b: _Piece) -> _Piece:
    return _Piece(f"{a.text}\n{b.text}", a.confidences + b.confidences, _union(a.bbox, b.bbox))


def _merge_short(pieces: list[_Piece]) -> list[_Piece]:
    merged: list[_Piece] = []
    carry: _Piece | None = None
    for piece in pieces:
        piece = _join(carry, piece) if carry else piece
        carry = None
        if piece.words < MIN_WORDS:
            carry = piece
        else:
            merged.append(piece)
    if carry is not None:
        if merged:
            merged[-1] = _join(merged[-1], carry)
        else:
            merged.append(carry)
    return merged


def chunk_page(file_index: int, page: PageText) -> list[Chunk]:
    pieces = [
        _Piece(part, [p.confidence] if p.confidence is not None else [], p.bbox)
        for p in page.paragraphs
        for part in _split_long(p.text)
    ]
    return [
        Chunk(
            chunk_id(file_index, page.page, n),
            page.page,
            n,
            piece.text,
            statistics.mean(piece.confidences) if piece.confidences else None,
            piece.bbox,
        )
        for n, piece in enumerate(_merge_short(pieces), start=1)
    ]
