# -*- coding: utf-8 -*-
"""
graph_retrieval.py - Truy hoi co mo rong theo do thi (GraphRAG) (Chuong 18).
  1. Hat giong: top-k cua truy hoi tang 1 (BM25 / bi-encoder / RRF) + don vi nguoi dung nhac thang (Ch.17)
  2. Mo rong: tu moi hat giong trong top-s, di theo THAM_CHIEU (va QUY_DINH_CHI_TIET) 1 buoc;
     neu dich la Dieu khong co noi dung rieng (vd "Điều 19") thi lay cac Khoan cua no
  3. Hop nhat: RRF(danh sach tang 1, danh sach mo rong) - don vi mo rong xep theo hang cua hat giong sinh ra no
  4. Loc hieu luc
Moi don vi mo rong mang "ly_do" (hat giong nao, di qua canh nao, cum chu goc) de Chuong 19 giai thich.
"""
import sys
from pathlib import Path

from .retrievers import rrf  # noqa: E402

DEFAULT = {"k_first": 50, "n_seed": 5, "loai": ("THAM_CHIEU", "QUY_DINH_CHI_TIET"), "chieu_vao": False,
           "rrf_k": 60, "top": 50, "only_valid": True,
           # Bien the muc 18.4 (Ch18 dot 2, 14/10/2026) - mac dinh TAT => ket qua cu khong doi
           "buoc": 1,              # 2 = di them 1 buoc dan chieu tu cac don vi buoc 1
           "anh_em": None,         # None | "hat_giong" | "dich" | "ca_hai": don vi cung cha (gan nhat truoc)
           "uy_quyen": False,      # buoc an qua uy quyen: van ban nhan uy quyen -> doan xep cao nhat o tang 1
           "khai_niem": False}     # khai niem trong cau hoi (Ch.17) -> don vi DINH_NGHIA khai niem do

_DIEM = "a b c d dd e g h i k l m n o p q r s t u v x y".split()


def _khoa(seg):
    """Khoa sap xep tu nhien cho 1 doan ma: D12 > D2, K10 > K9, diem theo bang chu cai tieng Viet."""
    if seg.startswith("P") and seg[1:] in _DIEM:
        return (seg[0], _DIEM.index(seg[1:]))
    so = "".join(c for c in seg[1:] if c.isdigit())
    return (seg[0], int(so) if so else 0, seg)


def _con(t, passage_ids):
    """Cac don vi con truc tiep cua t (Dieu khong co noi dung rieng -> cac Khoan)."""
    return sorted((u for u in passage_ids if u.startswith(t + ".") and u.count(".") == t.count(".") + 1),
                  key=lambda u: _khoa(u.rsplit(".", 1)[1]))


def _don_vi(t, passage_ids):
    """Dich dan chieu -> don vi passage. Giu NGUYEN thu tu sap xep chuoi nhu phien ban dau (de cac so da bao cao khong doi)."""
    return [t] if t in passage_ids else sorted(u for u in passage_ids if u.startswith(t + ".") and u.count(".") == t.count(".") + 1)


def anh_em(uid, passage_ids):
    """Don vi cung cha voi uid (cung Khoan voi mot Diem, cung Dieu voi mot Khoan), gan uid nhat truoc."""
    if uid.count(".") < 2:                     # Dieu (hoac cao hon): khong lay anh em
        return []
    cha = uid.rsplit(".", 1)[0]
    ds = [u for u in _con(cha, passage_ids)]
    if uid not in ds:
        return [u for u in ds]
    i = ds.index(uid)
    return sorted((u for u in ds if u != uid), key=lambda u: (abs(ds.index(u) - i), ds.index(u)))


def _to_tien(uid):
    p = uid.split(".")
    return [".".join(p[:i]) for i in range(len(p), 1, -1)]


def expand(seeds, g, passage_ids, cfg, first=(), entities=()):
    """Tra ve list (id, ly_do). Thu tu: [khai niem] -> dan chieu 1 buoc theo hat giong -> [buoc 2] -> [uy quyen] -> [anh em].
    Khi moi bien the tat, ket qua trung phien ban truoc (chi dan chieu 1 buoc)."""
    cfg = {**DEFAULT, **cfg}
    out, seen = [], set(seeds)

    def them(u, why):
        if u not in seen:
            seen.add(u)
            out.append((u, why))

    if cfg["khai_niem"]:
        for en in entities:
            if en.get("label") != "KHAI_NIEM":
                continue
            kn = "KN:" + en["canon"]
            for d in g.mentions(kn, "DINH_NGHIA") if kn in getattr(g, "G", {}) else []:
                for u in _don_vi(d, passage_ids):
                    them(u, {"hat_giong": None, "chieu": "khai_niem", "qua": kn})

    def buoc_dan_chieu(nguon, nhan):
        moi = []
        for s in nguon:
            targets = [(t, "ra") for t in g.refs(s, "out", cfg["loai"])]
            if cfg["chieu_vao"]:
                targets += [(t, "vao") for t in g.refs(s, "in", cfg["loai"])]
            for t, chieu in targets:
                for u in _don_vi(t, passage_ids):
                    if u not in seen:
                        them(u, {"hat_giong": s, "chieu": chieu if nhan == 1 else f"{chieu}_buoc2", "qua": t})
                        moi.append((u, t))
        return moi

    b1 = buoc_dan_chieu(seeds, 1)
    if cfg["buoc"] >= 2:
        buoc_dan_chieu([u for u, _ in b1], 2)

    if cfg["uy_quyen"]:
        for s in seeds:
            if not g.refs(s, "out", ("UY_QUYEN",)):
                continue
            # uu tien van ban co canh QUY_DINH_CHI_TIET toi chinh s (hoac to tien cua s); khong co thi delegation_docs
            vb = {x.split(".")[0] for a in _to_tien(s) for x in g.refs(a, "in", ("QUY_DINH_CHI_TIET",))}
            if not vb:
                vb = {d for d, _ in g.delegation_docs(s, only_valid=cfg["only_valid"])}
            for d in first:
                if d.split(".")[0] in vb and d not in seen:
                    them(d, {"hat_giong": s, "chieu": "uy_quyen", "qua": "|".join(sorted(vb))})
                    break

    if cfg["anh_em"]:
        neo = []
        if cfg["anh_em"] in ("hat_giong", "ca_hai"):
            neo += [(s, s) for s in seeds]
        if cfg["anh_em"] in ("dich", "ca_hai"):
            neo += [(t, s) for s in seeds for t in g.refs(s, "out", cfg["loai"]) if t in passage_ids]
        for a, s in neo:
            for u in anh_em(a, passage_ids)[:2]:          # toi da 2 anh em gan nhat moi neo
                them(u, {"hat_giong": s, "chieu": "anh_em", "qua": a})
    return out


def graph_retrieve(question, first_stage, g, passage_ids, status=None, refs=(), cfg=None):
    """first_stage: ham q -> [(id, diem)]; g: graph_api (NxGraph/Neo4jGraph); passage_ids: set ma passage.
    status: {id: trang_thai} de loc hieu luc; refs: ma nguoi dung nhac thang (Chuong 17)."""
    cfg = {**DEFAULT, **(cfg or {})}
    first = [(d, s) for d, s in first_stage(question, cfg["k_first"])]
    direct = [r for r in refs if r in passage_ids]
    seeds = direct + [d for d, _ in first if d not in direct][: cfg["n_seed"]]
    ex = expand(seeds, g, passage_ids, cfg)
    lists = [first, [(u, 0.0) for u, _ in ex]]
    if direct:
        lists.insert(0, [(r, 1.0) for r in direct])
    fused = rrf(lists, k=cfg["rrf_k"], top=cfg["top"] * 2)
    why = {u: r for u, r in ex}
    out = []
    for d, sc in fused:
        if cfg["only_valid"] and status and status.get(d) == "het_hieu_luc":
            continue
        out.append({"id": d, "diem": sc, "ly_do": why.get(d)})
        if len(out) == cfg["top"]:
            break
    return out


def build_context(question, first_stage, g, passage_ids, status=None, refs=(), m=5, e=3, n_seed=3, cfg=None, entities=(),
                  on_stage=None):
    """Che do 'dinh kem' (khuyen nghi): GIU NGUYEN thu hang tang 1 cho m passage dau, roi DINH KEM toi da e
    passage mo rong tu n_seed hat giong dau. Tong ngan sach ngu canh = m + e passage.
    entities: thuc the cua cau hoi (Ch.17), chi dung khi cfg khai_niem = True.
    Tra ve list {id, nguon: 'tang1'|'do_thi', ly_do}."""
    cfg = {**DEFAULT, **(cfg or {})}
    first = [d for d, _ in first_stage(question, cfg["k_first"])
             if not (status and cfg["only_valid"] and status.get(d) == "het_hieu_luc")]
    direct = [r for r in refs if r in passage_ids]
    top = (direct + [d for d in first if d not in direct])[:m]
    if on_stage:                                    # Pha A (PRD 8.3): progress event before graph expansion
        on_stage("expanding_graph")
    ex = [(u, r) for u, r in expand(top[:n_seed], g, passage_ids, cfg, first=[d for d in first if d not in top],
                                    entities=entities)
          if u not in top and not (status and cfg["only_valid"] and status.get(u) == "het_hieu_luc")][:e]
    return [{"id": d, "nguon": "tang1", "ly_do": None} for d in top] + \
           [{"id": u, "nguon": "do_thi", "ly_do": r} for u, r in ex]
