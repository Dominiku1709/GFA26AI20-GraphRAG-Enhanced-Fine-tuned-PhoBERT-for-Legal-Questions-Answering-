# -*- coding: utf-8 -*-
"""
passages.py - Tao tap "doan truy hoi" (passage) tu units.jsonl (Chuong 13).
Hai cach chia:
  don_vi    : moi Khoan, Diem, va Dieu co noi dung rieng la mot passage (mac dinh cua du an)
  khoan_gop : moi Khoan (gop ca cac Diem cua no) la mot passage; Diem khong dung rieng
"""
import json
from pathlib import Path

from app.core.config import get_settings


def load_units(path=None):
    path = path or get_settings().data_dir / "corpus" / "units.jsonl"   # Pha A: path from Settings
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines()]


def build_passages(units, mode="don_vi", only_valid=False):
    """Tra ve list {id, text, doc_id, status}. text = text_with_context (Chuong 7)."""
    out = []
    kids = {}
    for u in units:
        kids.setdefault(u["parent_id"], []).append(u)
    for u in units:
        if only_valid and u.get("status") == "het_hieu_luc":
            continue
        if mode == "don_vi":
            if u["level"] in ("khoan", "diem") or (u["level"] == "dieu" and u["text"]):
                out.append({"id": u["id"], "text": u["text_with_context"], "doc_id": u["doc_id"],
                            "status": u.get("status")})
        elif mode == "khoan_gop":
            if u["level"] == "khoan" or (u["level"] == "dieu" and u["text"] and not any(
                    k["level"] == "khoan" for k in kids.get(u["id"], []))):
                extra = " ".join(k["text"] for k in sorted(kids.get(u["id"], []), key=lambda k: k["order"])
                                 if k["level"] == "diem")
                out.append({"id": u["id"], "text": (u["text_with_context"] + " " + extra).strip(),
                            "doc_id": u["doc_id"], "status": u.get("status")})
        else:
            raise ValueError(mode)
    return out
