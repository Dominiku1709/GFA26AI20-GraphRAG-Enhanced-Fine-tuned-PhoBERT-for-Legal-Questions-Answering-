"""Reference phrases the vendored Ch.10 extractor (`refs.py`, never edited) does not read (PRD E.2.2, DK2.1):
- ranges "Điều 11 đến Điều 16" and lists "các Điều 11, 12 và 13" (the extractor reads only the first article);
- a document cited by title and number, "Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15" (its `REF_DOC` needs
  "Luật số ..." right after the document type, as written inside the corpus).
"""

import re
from dataclasses import dataclass

# Same text as the `scope` group of refs.REF, so a range resolves to its document exactly like a single article.
SCOPE = r"(?P<scope>\s+(?:của\s+)?(?:Luật|Nghị định|Bộ luật)\s+(?:này|số\s+[\w/\-Đ]+|[^,.;]{0,60}))?"
RANGE = re.compile(r"(?:[Cc]ác\s+|[Tt]ừ\s+)?[Đđ]iều\s+(?P<a>\d+)\s+(?:đến|tới)\s+(?:[Đđ]iều\s+)?(?P<b>\d+)" + SCOPE)
LIST = re.compile(
    r"(?:[Cc]ác\s+)?[Đđ]iều\s+(?P<first>\d+)(?P<rest>(?:\s*,\s*\d+)*\s*(?:,\s*)?(?:và|hoặc)\s+\d+)(?!\d)" + SCOPE
)
DOCUMENT = re.compile(
    r"(?:Bộ luật|Luật|Nghị định|Thông tư|Nghị quyết)(?:\s+[^\d\s,.;:][^\d,.;:]{0,80}?)?"
    r"\s+số\s+(?P<num>\d+/\d{4}/[\wĐđ\-]+)"
)
MAX_RANGE = 50  # "Điều 1 đến Điều 900" is an OCR error, not a citation


@dataclass(frozen=True)
class ArticleGroup:
    start: int
    end: int
    phrase: str
    articles: list[str]
    scope: str


def article_groups(text: str) -> list[ArticleGroup]:
    """Ranges and lists of articles, left to right, not overlapping."""
    found: list[ArticleGroup] = []
    for m in RANGE.finditer(text):
        a, b = int(m.group("a")), int(m.group("b"))
        if a < b <= a + MAX_RANGE:
            found.append(_group(m, [str(n) for n in range(a, b + 1)]))
    for m in LIST.finditer(text):
        if not any(g.start <= m.start() < g.end for g in found):
            found.append(_group(m, [m.group("first"), *re.findall(r"\d+", m.group("rest"))]))
    return sorted(found, key=lambda g: g.start)


def _group(m: re.Match[str], articles: list[str]) -> ArticleGroup:
    return ArticleGroup(m.start(), m.end(), " ".join(m.group(0).split()), articles, (m.group("scope") or "").strip())
