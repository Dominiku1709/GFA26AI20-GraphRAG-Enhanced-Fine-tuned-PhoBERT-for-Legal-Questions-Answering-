# -*- coding: utf-8 -*-
"""
extract_refs.py - Trich xuat tham chieu va uy quyen tu units.jsonl (Chuong 10).
Dau ra: data/graph/refs.csv (moi dong mot tham chieu) va data/graph/unresolved.csv.
Chay: python src/extract_refs.py
v2 (14/10/2026): sua sau danh gia tren van ban kiem tra (docs/ch10/danh_gia.md); ban v1: src/extract_refs_v1.py
v3 (16/10/2026): hai kieu luat hoc tu bo trich kg-v1.0 cua Phuc (docs/ch10/so_sanh_kg_v1_0.md) + loi pham vi Dieu 1 nghi
dinh; ban v2: src/extract_refs_v2.py. Test: tests/test_extract_refs_vong3.py. Khong nhin NĐ 331, 332 khi sua (nhom kiem tra D).
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data" / "corpus"
OUT = ROOT / "data" / "graph"

LETTERS = "abcdđeghiklmnopqrstuvxy"
NUM_LIST = r"\d+(?:\s*,\s*(?:khoản\s+)?\d+)*(?:\s+và\s+(?:khoản\s+)?\d+)?"          # v2: "khoản 2, khoản 3"
LET_LIST = r"[a-zđ](?!\w)(?:\s*,\s*(?:điểm\s+)?[a-zđ](?!\w))*(?:\s+và\s+(?:điểm\s+)?[a-zđ](?!\w))?"   # v2: "điểm a, điểm c"; v3: chu cai don (khong an chu "k" cua "khoản")
# Mot "cum tham chieu": [điểm ...] [khoản ...] Điều (này|N) [của Luật này | của <van ban khac>]
REF = re.compile(
    r"(?:[Đđ]iểm\s+(?P<p>" + LET_LIST + r")\s*,?\s+)?"                    # v3: "điểm a, b, e, khoản 1"; chu hoa dau cau
    r"(?:(?:[Cc]ác\s+)?(?:khoản|Khoản)\s+(?P<k>" + NUM_LIST + r")\s*,?\s+)?"          # v3: "khoản 2, Điều 9 Luật ..."
    r"Điều\s+(?P<d>này|\d+[a-z]?)"
    r"(?P<scope>\s+(?:của\s+)?(?:Luật|Nghị định|Bộ luật)\s+(?:này|số\s+[\w/\-Đ]+|[^,.;]{0,60}))?")
# v3: doan dung TRUOC mot cum day du, cung Dieu va pham vi: "điểm a, e khoản 2, điểm b khoản 4 Điều này"
SEG_TRUOC = re.compile(r"(?:[Đđ]iểm\s+(?P<p>" + LET_LIST + r")\s*,?\s+)?(?:khoản|Khoản)\s+(?P<k>" + NUM_LIST + r")\s*(?:,\s*và|,|và|hoặc)\s*$")
LUAT_SAU = re.compile(r"(?:Luật|Bộ luật)\s+[^,.;:]{0,60}")                # v3: ten luat dung sau danh sach (Dieu 1 nghi dinh)
REF_KHOAN_NAY = re.compile(r"(?:điểm\s+(?P<p>" + LET_LIST + r")\s+)?khoản\s+này\b")
REF_DOC = re.compile(r"(?:Luật|Nghị định|Thông tư|Nghị quyết)\s+số\s+(?P<num>\d+/\d{4}/[\wĐđ\-]+)")
BO = (r"(?:Công an|Quốc phòng|Ngoại giao|Tài chính|Tư pháp|Nội vụ|Y tế|Công Thương|Xây dựng|Khoa học và Công nghệ|"
      r"Thông tin và Truyền thông|Giáo dục và Đào tạo|Nông nghiệp và Môi trường|Dân tộc và Tôn giáo)")
# v2 (14/10/2026): ten Bo theo danh sach (truoc day [\w\s]{2,40}? nuot ca dong tu); them "Bộ X chịu trách nhiệm hướng dẫn"
DELEG = re.compile(r"(?P<ai>Thủ tướng Chính phủ|Chính phủ|Bộ trưởng Bộ " + BO + r"|Bộ " + BO + r")\s+"
                   r"(?P<viec>quy định chi tiết|quy định|ban hành|hướng dẫn|chịu trách nhiệm hướng dẫn)")
DANH_MUC = re.compile(r"danh mục do (?P<ai>Thủ tướng Chính phủ|Chính phủ) (?:ban hành|quyết định)")   # v2: + quyết định
SUA_DOI = re.compile(r"\b(?:Thay thế|Bãi bỏ|Sửa đổi|bổ sung)\b", re.I)
VB_KHAC = re.compile(r"(?:của|tại)\s+((?:Luật|Bộ luật|Nghị định)[^;:]*?số\s+\d+/\d{4}/[\w\-Đ]+)")
THEO_QD = re.compile(r"theo quy định của (?P<ai>Chính phủ|Thủ tướng Chính phủ)")


def split_nums(s):
    return re.findall(r"\d+", s or "")


def split_lets(s):
    return re.findall(r"\b[a-zđ]\b", s or "")


def pid(letter):
    return "dd" if letter == "đ" else letter


def ctx_ids(u):
    """Tra ve (doc, dieu, khoan) cua don vi nguon, de giai 'Điều này', 'khoản này'."""
    m = re.match(r"^(?P<doc>[^.]+)(?:\.C[IVXLC]+(?:\.M\d+)?)?(?:\.D(?P<d>[\w]+))?(?:\.K(?P<k>\d+))?", u["id"])
    return m.group("doc"), m.group("d"), m.group("k")


def title_aliases(docs):
    """Ten van ban (chu thuong) -> doc_id. Them ten ngan cua LUAT (bo phan 'số ...'), vd 'luật an ninh mạng',
    vi nghi dinh thuong viet 'Điều 26 Luật Bảo vệ dữ liệu cá nhân' khong kem so hieu. Chi lay van ban lop chinh."""
    out = {}
    for d in docs:
        if not d.get("title") or d.get("layer", "chinh") != "chinh":
            continue
        out[d["title"].lower()] = d["doc_id"]
        if d.get("type") == "Luật":
            out[re.sub(r"\s+số\s+.*$", "", d["title"]).lower()] = d["doc_id"]
    return out


def resolve_scope(scope, doc, doc_by_number, doc_by_title, doc_year=None):
    """'của Luật này' -> van ban hien tai; 'Nghị định số 13/2023/NĐ-CP' -> theo so hieu;
    'Luật Bảo vệ dữ liệu cá nhân' -> theo ten; khong xac dinh duoc -> None."""
    if not scope or re.search(r"\bnày\b", scope):
        return doc
    num = re.search(r"số\s+([\w/\-Đ]+)", scope)
    if num:
        return doc_by_number.get(num.group(1))
    low = scope.lower()
    hits = [(t, d) for t, d in doc_by_title.items() if t in low]
    if not hits:
        return None
    t, d = max(hits, key=lambda h: len(h[0]))                        # ten dai nhat khop truoc
    years = set(re.findall(r"\b(19\d{2}|20\d{2})\b", low))
    if doc_year and years and doc_year.get(d) not in years:            # 'Luật An ninh mạng năm 2018' != L116_2025
        return None
    return d


def targets_from_match(m, doc, cur_d, cur_k, doc_by_number, doc_by_title, scope=None, doc_year=None):
    d = m.group("d")
    scope = (m.group("scope") or "").strip() if scope is None else scope
    tdoc = resolve_scope(scope, doc, doc_by_number, doc_by_title, doc_year)
    if tdoc is None:
        return [("NGOAI:" + scope, "ngoai_corpus")]
    dnum = cur_d if d == "này" else d
    if dnum is None:
        return []
    ks, ps = split_nums(m.group("k")), split_lets(m.group("p"))
    base = f"{tdoc}.D{dnum}"
    if not ks:
        return [(base, "dieu")]
    if not ps:
        return [(f"{base}.K{k}", "khoan") for k in ks]
    # v3: "điểm a, c khoản 1, khoản 2" -> diem chi thuoc khoan dung ngay sau no; cac khoan con lai lay ca khoan
    return [(f"{base}.K{ks[0]}.P{pid(p)}", "diem") for p in ps] + [(f"{base}.K{k}", "khoan") for k in ks[1:]]


def segs_truoc(text, m):
    """v3: cac doan 'điểm X khoản N' / 'khoản N' dung lien truoc cum m (ngan bang dau phay, 'và', 'hoặc'),
    dung chung Dieu va pham vi voi m. Tra ve list (ks, ps)."""
    out, pre = [], text[:m.start()]
    while True:
        s = SEG_TRUOC.search(pre)
        if not s:
            return out
        out.append((split_nums(s.group("k")), split_lets(s.group("p"))))
        pre = pre[:s.start()]


def scopes_of(matches, text):
    """Pham vi (van ban) cua tung cum tham chieu. Cum KHONG co pham vi rieng ma dung ngay truoc mot cum khac
    (chi cach nhau dau phay / 'và') thi dung chung pham vi cua cum sau:
    'khoản 5 Điều 9, khoản 6 Điều 10 và Điều 12 của Luật An ninh mạng' -> ca ba thuoc Luat An ninh mang."""
    sc = [(m.group("scope") or "").strip() for m in matches]
    for i in range(len(matches) - 2, -1, -1):
        gap = text[matches[i].end():matches[i + 1].start()]
        if not sc[i] and sc[i + 1] and matches[i].group("d") != "này" and \
                re.fullmatch(r"\s*(,|;|và|hoặc|,\s*và|;\s*và|,\s*hoặc)\s*", gap):  # v2: dau ';'; v3: "hoặc"
            sc[i] = sc[i + 1]
    return sc


def extract(units, docs):
    """Tra ve (canh, chua_giai_quyet, so_tham_chieu_noi_bo). Tach rieng de viet test."""
    doc_by_number = {d.get("number"): d["doc_id"] for d in docs if d.get("number")}
    # ten van ban (chu thuong) -> doc_id; chi lay van ban lop chinh de tranh nham ban cu cung ten
    doc_by_title = title_aliases(docs)
    doc_year = {d["doc_id"]: d["doc_id"].rsplit("_", 1)[-1] for d in docs}
    ids = {u["id"] for u in units}
    text_of = {u["id"]: u.get("text", "") for u in units}
    parent = {u["id"]: u["parent_id"] for u in units}

    def ancestors(i):
        out = set()
        while i in parent and parent[i]:
            i = parent[i]
            out.add(i)
        return out

    rows, unresolved, internal = [], [], 0
    for u in units:
        if u["level"] not in ("dieu", "khoan", "diem"):
            continue
        text = u["text"]
        doc, cur_d, cur_k = ctx_ids(u)
        ms = list(REF.finditer(text))
        sc_list = scopes_of(ms, text)
        # v2: dieu khoan SUA DOI luat khac (vd L116 Dieu 43): cum khong co pham vi rieng thuoc van ban dang bi sua,
        # nêu o chinh don vi hoac o cau dan cua don vi cha ("... của Luật X số N/YYYY/QHxx như sau:")
        cha = text_of.get(u.get("parent_id"), "")
        if SUA_DOI.search(text + " " + cha):
            vb = VB_KHAC.search(text) or VB_KHAC.search(cha)
            if vb:
                sc_list = [s if s else vb.group(1) for s in sc_list]
        # v3: cau dan cua don vi cha "... quy định chi tiết ... của Luật X, gồm:" -> pham vi + loai cho don vi con
        cha_qdct = re.search(r"quy định chi tiết", cha) and cha.rstrip().endswith(":")
        cha_luat = LUAT_SAU.search(cha.split("quy định chi tiết", 1)[-1]) if cha_qdct else None
        for m, scope in zip(ms, sc_list):
            before = re.split(r"[.:]", text[:m.start()])[-1]           # v2: ca cau (danh sach dai noi bang ';')
            if not scope and m.group("d") != "này":
                if cha_luat:
                    scope = cha_luat.group(0)
                elif re.search(r"quy định chi tiết", before):            # v3: ten luat dung sau danh sach, cung cau
                    sau = LUAT_SAU.search(re.split(r"[.;]", text[m.end():])[0])
                    if sau:
                        scope = sau.group(0)
            dich = targets_from_match(m, doc, cur_d, cur_k, doc_by_number, doc_by_title, scope, doc_year)
            if m.group("k") and dich and not dich[0][0].startswith("NGOAI:"):
                for ks, ps in segs_truoc(text, m):
                    goc = dich[0][0].split(".K")[0]
                    dich = dich + ([(f"{goc}.K{ks[0]}.P{pid(p)}", "diem") for p in ps] + [(f"{goc}.K{k}", "khoan") for k in ks[1:]]
                                   if ps else [(f"{goc}.K{k}", "khoan") for k in ks])
            for tgt, gran in dich:
                loai = "THAM_CHIEU"
                if not tgt.startswith("NGOAI:") and not tgt.startswith(doc + ".") and \
                        (re.search(r"(quy định chi tiết|hướng dẫn)", before) or cha_qdct):
                    loai = "QUY_DINH_CHI_TIET"
                row = {"nguon": u["id"], "dich": tgt, "loai": loai, "cap_dich": gran,
                       "cum_goc": m.group(0).strip()}
                if tgt.startswith("NGOAI:"):
                    unresolved.append({**row, "ly_do": "van ban ngoai corpus"})
                elif tgt not in ids:
                    unresolved.append({**row, "ly_do": "khong ton tai trong corpus"})
                elif tgt == u["id"] or tgt in ancestors(u["id"]):
                    internal += 1          # "Điều này" tro ve chinh Dieu chua no: da co canh THUOC
                else:
                    rows.append(row)
        for m in REF_KHOAN_NAY.finditer(text):
            if cur_k and m.group("p"):
                for p in split_lets(m.group("p")):
                    tgt = f"{doc}.D{cur_d}.K{cur_k}.P{pid(p)}"
                    if tgt in ids and tgt != u["id"]:
                        rows.append({"nguon": u["id"], "dich": tgt, "loai": "THAM_CHIEU",
                                     "cap_dich": "diem", "cum_goc": m.group(0)})
            else:
                internal += 1
        for m in REF_DOC.finditer(text):
            tdoc = doc_by_number.get(m.group("num"))
            row = {"nguon": u["id"], "dich": tdoc or ("NGOAI:" + m.group("num")), "loai": "THAM_CHIEU_VB",
                   "cap_dich": "van_ban", "cum_goc": m.group(0)}
            (rows if tdoc else unresolved).append(row if tdoc else {**row, "ly_do": "van ban ngoai corpus"})
        for m in list(DELEG.finditer(text)) + list(DANH_MUC.finditer(text)) + list(THEO_QD.finditer(text)):
            if text[max(0, m.start() - 4):m.start()] == "của ":       # v2: "Nghị định số ... của Chính phủ quy định chi tiết" la mo ta van ban
                continue
            rows.append({"nguon": u["id"], "dich": "CQ:" + m.group("ai"), "loai": "UY_QUYEN",
                         "cap_dich": "co_quan", "cum_goc": m.group(0)})
    seen, uniq = set(), []
    for r in rows:
        key = (r["nguon"], r["dich"], r["loai"])
        if key not in seen:
            seen.add(key)
            uniq.append(r)
    return uniq, unresolved, internal


def main():
    units = [json.loads(x) for x in (CORPUS / "units.jsonl").read_text(encoding="utf-8").splitlines()]
    docs = json.loads((CORPUS / "documents.json").read_text(encoding="utf-8"))
    uniq, unresolved, internal = extract(units, docs)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data, extra in (("refs.csv", uniq, []), ("unresolved.csv", unresolved, ["ly_do"])):
        with open(OUT / name, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["nguon", "dich", "loai", "cap_dich", "cum_goc"] + extra)
            w.writeheader()
            w.writerows(data)
    by_type = {}
    for r in uniq:
        by_type[r["loai"]] = by_type.get(r["loai"], 0) + 1
    print(f"Canh: {len(uniq)} {by_type} | tham chieu noi bo bo qua: {internal} | chua giai quyet: {len(unresolved)}")


if __name__ == "__main__":
    main()
