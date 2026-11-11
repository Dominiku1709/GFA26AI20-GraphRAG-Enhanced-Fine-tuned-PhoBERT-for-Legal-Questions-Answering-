"""Outline tree built from corpus rows (contract 8.16)."""

import json
from pathlib import Path

from app.services.document_service import build_outlines


def unit(uid: str, level: str, order: int, parent: str | None) -> dict:
    return {
        "id": uid,
        "doc_id": uid.split(".")[0],
        "level": level,
        "number": uid.rsplit(".", 1)[-1][1:],
        "parent_id": parent,
        "order": order,
        "heading": f"Tiêu đề {uid}",
    }


def test_tree_levels_order_and_roots(tmp_path: Path) -> None:
    rows = [
        unit("A.CI", "chuong", 1, None),
        unit("A.CI.M2", "muc", 5, "A.CI"),
        unit("A.CI.M1", "muc", 2, "A.CI"),
        unit("A.D1", "dieu", 3, "A.CI.M1"),
        unit("A.D1.K1", "khoan", 4, "A.D1"),  # clauses and points are left out
        unit("B.D1", "dieu", 1, None),  # a document without chapters: articles are the roots
        unit("B.D2", "dieu", 2, None),
    ]
    path = tmp_path / "units.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    outlines = build_outlines(path)
    chapter = outlines["A"].items[0]
    assert (chapter.level, [s.id.root for s in chapter.children]) == ("chapter", ["A.CI.M1", "A.CI.M2"])
    article = chapter.children[0].children[0]
    assert (article.id.root, article.level, article.number, article.children) == ("A.D1", "article", "1", [])
    assert [n.id.root for n in outlines["B"].items] == ["B.D1", "B.D2"]
