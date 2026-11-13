# -*- coding: utf-8 -*-
"""
citation_check.py - Kiem tra cau tra loi co trich dan (Chuong 19, RQ3).
Voi moi cau (cau van) cua cau tra loi:
  E1 ma khong ton tai trong do thi                              (loi: LLM bia ma)
  E2 ma khong nam trong ngu canh da dua LLM (cap cha cua doan trong ngu canh thi duoc)  (loi: LLM "nho" ra ma)
  E3 ma thuoc van ban khong co hieu luc tai ngay ap dung (het hieu luc hoac chua co hieu luc)  (loi)
  E4 con so (thoi han, muc tien, ty le, so lan, do tuoi) trong cau khong co trong doan duoc trich  (loi)
  E5 phu dinh bi dao: cau noi "không X Y" ma doan trich chi co "X Y", hoac nguoc lai               (loi)
  E6 noi dung gan nhu khong co trong doan duoc trich: do ho tro tu vung < NGUONG_E6 (0.35)  (loi: bia noi dung, gan ma that)
  E7 chu the / co quan duoc nhac trong cau KHONG xuat hien trong doan duoc trich             (loi: doi chu the)
  W1 cau khang dinh khong co trich dan (tru cau <= 4 tu nhu "Có.", "Không.")    (canh bao)
  W2 do ho tro tu vung thap (NGUONG_E6 <= ho tro < 0.5)          (canh bao)
  W3 doan trich co ngoai le ("trừ trường hợp"...) nhung ca cau tra loi khong nhac ngoai le nao   (canh bao)
"dat" = khong co loi E*. Canh bao W* duoc ghi lai, khong lam truot.

Van ban dung de doi chieu cho moi ma = loi dan cua cac cap cha + noi dung cua chinh no + noi dung cac cap con
(xem unit_texts) - vi trich "Khoản 2" thi noi dung nam o cac Điểm cua no, va dieu kien thuong nam o loi dan cap cha.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from answer_gen import DISCLAIMER, REFUSAL  # noqa: E402
from text_norm import normalize_text  # noqa: E402

CITE = re.compile(r"\[([A-Za-z0-9_]+(?:\.[A-Za-z0-9]+)+)\]")
# K1 (19.3, 20/10/2026): Qwen co luc viet nhieu ma trong mot ngoac "[A; B]" (Q179 dev) -> truoc day khong nhan ra ma nao.
NGOAC = re.compile(r"\[([^\[\]]{3,400})\]")
MA = re.compile(r"^[A-Za-z0-9_]+(?:\.[A-Za-z0-9]+)+$")
# K2: cau tu choi Qwen tu viet (khong dung cau chuan REFUSAL), vd "Khong tim thay can cu ... ve viec mua bao hiem ..."
TU_CHOI_TU_VIET = re.compile(r"^(không tìm thấy căn cứ|không có quy định|không có căn cứ)")
# K3: che tai hinh su / tu ma doan duoc trich khong co (Q098 dev: "bi truy cuu trach nhiem hinh su" bia them)
CHE_TAI = ("trách nhiệm hình sự", "truy cứu", "phạt tù", "tù có thời hạn", "tù chung thân", "tử hình")


def ma_trich(s):
    """Moi ma trich dan trong chuoi, ke ca dang nhieu ma trong mot ngoac: [A][B], [A; B], [A, B]."""
    out = []
    for grp in NGOAC.findall(s):
        toks = [t for t in re.split(r"[;,\s]+", grp.strip()) if t]
        if toks and all(MA.match(t) for t in toks):
            out += toks
    return out


def bo_ma(s):
    """Xoa cac ngoac chua ma trich dan."""
    return NGOAC.sub(lambda m: " " if ma_trich(m.group(0)) else m.group(0), s)
STOP = set("là và của các có được thì cho theo trong không những một này khi đối với tại hoặc từ phải bị đã sẽ".split())
NEG = ("không", "chưa", "chẳng", "cấm")
MODAL_1 = ("bị", "được")                 # "không bị phạt tiền" -> xet ca "phạt tiền"
KHONG_GHEP = re.compile(r"\bkhông (gian|khí|quân|ảnh|phận|lưu|trung|thời hạn)\b")
NGOAI_LE = re.compile(r"trừ trường hợp|trừ khi|ngoại trừ|không áp dụng đối với|trừ các trường hợp")
NHAC_NGOAI_LE = re.compile(r"\btrừ\b|ngoại trừ|không áp dụng|trường hợp|ngoại lệ")

NGUONG_E6 = 0.35        # hieu chinh tren tap dev: ha xuong neu ty le du phong cua LLM that qua cao (xem BAO_CAO_PHUONG_PHAP 7.2)
# Chu the / co quan cu the (bo cac tu chung "cá nhân", "tổ chức", "cơ quan", "doanh nghiệp" - qua pho bien, de bao nham)
CHU_THE = sorted(["bên kiểm soát và xử lý", "bên kiểm soát", "bên xử lý", "bên thứ ba", "chủ thể dữ liệu", "bộ công an",
                  "bộ quốc phòng", "bộ thông tin và truyền thông", "bộ khoa học và công nghệ", "bộ tài chính", "bộ ngoại giao",
                  "thủ tướng chính phủ", "chính phủ", "ủy ban nhân dân", "cơ quan chuyên trách", "lực lượng chuyên trách",
                  "lực lượng dự bị", "lực lượng thường trực", "ban cơ yếu chính phủ", "quốc hội", "tòa án", "viện kiểm sát",
                  "trẻ em", "người lao động", "người sử dụng lao động", "người đại diện theo pháp luật", "người chết",
                  "người bị tuyên bố mất tích", "doanh nghiệp nhỏ", "doanh nghiệp siêu nhỏ", "doanh nghiệp khởi nghiệp",
                  "hộ kinh doanh", "doanh nghiệp viễn thông", "doanh nghiệp nước ngoài"], key=len, reverse=True)
CHU_THE_RX = re.compile(r"\b(" + "|".join(re.escape(x) for x in CHU_THE) + r")\b")


def actors(s):
    """Chu the / co quan trong chuoi (khop dai nhat truoc, khong chong lan)."""
    return {m.group(1) for m in CHU_THE_RX.finditer(normalize_text(bo_ma(s), lower=True))}


# con so co don vi -> gia tri chuan (de "5 triệu đồng" khop "5.000.000 đồng")
_SO = r"\d{1,3}(?:\.\d{3})+|\d+(?:,\d+)?"
NUM = [
    ("tien", re.compile(rf"({_SO})\s*(tỷ|triệu)?\s*đồng\b")),
    ("thoi_han", re.compile(r"\b(\d+)\s+(giờ|ngày làm việc|ngày|tháng|năm)\b(?!\s*\d)")),
    ("ty_le", re.compile(rf"\b({_SO})\s*%")),
    ("lan", re.compile(r"\b(\d+)\s+lần\b")),
    ("tuoi", re.compile(r"\b(\d+)\s+tuổi\b")),
    ("phan_hai", re.compile(r"(một phần hai)")),
]


def _val(x):
    return float(x.replace(".", "").replace(",", ".")) if re.fullmatch(_SO, x) else x


def numbers(s):
    """-> list (gia_tri_chuan, chuoi_goc)."""
    s = normalize_text(s, lower=True)
    out = []
    for kind, rx in NUM:
        for m in rx.finditer(s):
            if kind == "tien":
                v = _val(m.group(1)) * {"tỷ": 1e9, "triệu": 1e6}.get(m.group(2), 1)
                out.append((("tien", v), m.group(0)))
            elif kind == "phan_hai":
                out.append((("ty_le", 50.0), m.group(0)))
            elif kind == "thoi_han":
                out.append((("thoi_han", _val(m.group(1)), m.group(2)), m.group(0)))
            else:
                out.append(((kind, _val(m.group(1))), m.group(0)))
    return out


def words(s):
    return re.findall(r"\w+", normalize_text(bo_ma(s), lower=True))


def support(sent, cited_texts):
    w = {x for x in words(sent) if x not in STOP and len(x) > 1}
    t = set(words(" ".join(cited_texts)))
    return len(w & t) / len(w) if w else 1.0


def clauses(s):
    """Tach thanh cac menh de (theo dau cau) -> list cac list tu. Phu dinh chi xet trong cung menh de."""
    s = normalize_text(bo_ma(s), lower=True)
    s = KHONG_GHEP.sub(r"không_\1", s)                  # "không gian", "không quân"... khong phai phu dinh
    return [re.findall(r"\w+", c) for c in re.split(r"[,;:.()!?\[\]\n]|\s-\s", s) if c.strip()]


def _occ(cls, xy, win=4):
    """Dem so lan cum 2 tu xy xuat hien (co phu dinh trong `win` tu dung truoc / khong co)."""
    neg = plain = 0
    a, b = xy
    for w in cls:
        for j in range(len(w) - 1):
            if w[j] == a and w[j + 1] == b:
                if any(x in NEG for x in w[max(0, j - win):j]):
                    neg += 1
                else:
                    plain += 1
    return neg, plain


def negation_flips(sent, cited_text):
    """Tra ve list cum bi dao phu dinh. Xet trong cung menh de; 'X Y' = 2 tu sau tu phu dinh (bo qua 1 tro dong tu
    bị/được neu co, vd "không bị phạt tiền" -> xet ca "bị phạt" va "phạt tiền").
    (a) cau THEM phu dinh: cau co "không ... X Y", doan trich co "X Y" nhung KHONG lan nao co phu dinh trong 4 tu dung truoc
    (b) cau BO phu dinh : doan trich co phu dinh dung truoc "X Y" (trong 3 tu) va moi lan "X Y" deu bi phu dinh;
                          cau co "X Y" ma khong co phu dinh dung truoc."""
    cs, cc = clauses(sent), clauses(cited_text)
    flips = []
    for w in cs:
        for i in range(len(w) - 2):
            if w[i] in NEG:
                cands = [(w[i + 1], w[i + 2])]
                if w[i + 1] in MODAL_1 and i + 3 < len(w):
                    cands.append((w[i + 2], w[i + 3]))
                for xy in cands:
                    neg, plain = _occ(cc, xy)
                    if plain and not neg:
                        flips.append(f"thêm '{w[i]} {xy[0]} {xy[1]}'")
                        break
    for w in cc:
        for i in range(len(w) - 2):
            if w[i] in NEG:
                for j in range(i + 1, min(i + 4, len(w) - 1)):
                    xy = (w[j], w[j + 1])
                    if xy[0] in MODAL_1 or xy[0] in ("phải", "có", "cần"):
                        continue
                    neg, plain = _occ(cc, xy)
                    s_neg, s_plain = _occ(cs, xy)
                    if neg and not plain and s_plain and not s_neg:
                        flips.append(f"bỏ '{w[i]} … {xy[0]} {xy[1]}'")
    return sorted(set(flips))


def unit_texts(units):
    """{id: van ban doi chieu} = ten Dieu + loi dan cac cap cha + noi dung chinh no + noi dung moi cap con (theo thu tu)."""
    by_id = {u["id"]: u for u in units}
    kids = {}
    for u in sorted(units, key=lambda u: u.get("order") or 0):
        kids.setdefault(u.get("parent_id"), []).append(u["id"])

    def own(u):
        h = u.get("heading") if u.get("level") == "dieu" else ""        # ten Dieu mang nghia ("Hành vi bị nghiêm cấm")
        return "\n".join(x for x in (h, u.get("text") or u.get("lead") or "") if x)

    def down(uid):                                   # "\n" = ranh gioi menh de (khong de phu dinh "tran" sang doan sau)
        return "\n".join(x for x in [own(by_id[uid])] + [down(k) for k in kids.get(uid, [])] if x)

    def up(uid):
        out, p = [], by_id[uid].get("parent_id")
        while p in by_id:
            x = own(by_id[p]) if by_id[p].get("level") == "dieu" else (by_id[p].get("lead") or "")
            if x:
                out.append(x)
            p = by_id[p].get("parent_id")
        return "\n".join(reversed(out))

    return {uid: (up(uid) + "\n" + down(uid)).strip() for uid in by_id}


def in_context(cid, context_ids):
    """Ma co trong ngu canh, hoac la cap CHA cua mot doan trong ngu canh (vd trich "khoản 1 Điều 23" khi LLM thay điểm a
    cua no). Trich cap CON ma LLM khong duoc thay (vd thay Khoản, trich Điểm) van la E2."""
    return cid in context_ids or any(c.startswith(cid + ".") for c in context_ids)


def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZĐÀ-Ỹ])", text.strip())
    return [p for p in parts if p.strip()]


def check(answer, context_ids, g, texts, hieu_luc=None, cau_hoi=None):
    """g: graph_api; texts: {id: van ban doi chieu} (nen dung unit_texts). context_ids=None -> bo qua E2 (baseline B0).
    hieu_luc: ham ma -> True/False "co hieu luc tai ngay ap dung" (pipeline truyen vao theo as_of). Khong truyen ->
    dung trang thai tinh trong do thi (status == het_hieu_luc).
    cau_hoi: (K4) chu the xuat hien trong cau hoi khong bi tinh E7 (cau tra loi nhac lai chu cua nguoi hoi)."""
    mot_phan = tu_viet = False
    # NB9 20/10/2026: Qwen hay viet vai cau CO trich dan roi them cau tu choi o cuoi (8/11 "tu choi" cua 4B), hoac tu viet
    # cau tu choi khac cau chuan (K2). Ban cu coi ca cau tra loi la tu choi va BO QUA kiem tra. Nay: bo cac cau tu choi
    # (chuan hoac tu viet, khong co ma); neu khong con ma trich dan nao -> tu choi; con ma -> "tu choi mot phan", kiem tra phan con lai.
    giu, co_tu_choi = [], False
    for s0 in sentences(answer.replace(REFUSAL, " " + REFUSAL + " ")):
        low = normalize_text(s0, lower=True).strip()
        if REFUSAL in s0 and not ma_trich(s0.replace(REFUSAL, "")):
            co_tu_choi = True
            continue
        if TU_CHOI_TU_VIET.match(low) and not ma_trich(s0):
            co_tu_choi = tu_viet = True
            continue
        giu.append(s0)
    if co_tu_choi:
        con_lai = " ".join(giu)
        if not ma_trich(con_lai):
            return {"tu_choi": True, "tu_choi_mot_phan": False, "tu_choi_tu_viet": tu_viet, "loi": [], "canh_bao": [],
                    "trich_dan": [], "dat": True}
        answer, mot_phan = con_lai, True
    q_actors = actors(cau_hoi) if cau_hoi else set()
    errs, warns, cited_all = [], [], []
    for i, s in enumerate(sentences(answer), start=1):
        ids = ma_trich(s)
        cited_all += ids
        if not ids:
            short = len(words(s)) <= 4                       # "Có." / "Không." / "Theo các quy định:" dung rieng
            if not short and DISCLAIMER not in s:
                warns.append(("W1", i, "cau khong co trich dan", s[:60]))
            continue
        valid_texts = []
        for cid in ids:
            info = g.check_citation(cid)
            if not info["ton_tai"]:
                errs.append(("E1", i, cid, "ma khong ton tai"))
                continue
            if context_ids is not None and not in_context(cid, context_ids):
                errs.append(("E2", i, cid, "ma khong co trong ngu canh"))
            if info["status"] == "het_hieu_luc" or (hieu_luc is not None and not hieu_luc(cid)):
                errs.append(("E3", i, cid, "van ban khong co hieu luc tai ngay ap dung"))
            valid_texts.append(texts.get(cid, ""))
        if valid_texts:
            cited = " ".join(valid_texts)
            have = {v for v, _ in numbers(cited)}
            for v, surface in numbers(s):
                if v not in have:
                    errs.append(("E4", i, surface, "con so khong co trong doan duoc trich"))
            for f in negation_flips(s, cited):
                errs.append(("E5", i, f, "phu dinh lech so voi doan duoc trich"))
            cited_low = normalize_text(cited, lower=True)
            for a in sorted(actors(s) - q_actors):
                if a not in cited_low:
                    errs.append(("E7", i, a, "chu the/co quan khong co trong doan duoc trich"))
            s_low = normalize_text(bo_ma(s), lower=True)
            for ct in CHE_TAI:
                if ct in s_low and ct not in cited_low:
                    errs.append(("E8", i, ct, "che tai khong co trong doan duoc trich"))
            sp = support(s, valid_texts)
            if sp < NGUONG_E6:
                errs.append(("E6", i, round(sp, 2), "noi dung gan nhu khong co trong doan duoc trich"))
            elif sp < 0.5:
                warns.append(("W2", i, round(sp, 2), "ho tro tu vung thap"))
    if tu_viet:
        warns.append(("W4", 0, "cau tu choi tu viet", "khong dung cau tu choi chuan"))
    body = normalize_text(bo_ma(answer), lower=True)
    for cid in sorted(set(cited_all)):
        own = texts.get(cid, "")
        if NGOAI_LE.search(normalize_text(own, lower=True)) and not NHAC_NGOAI_LE.search(body):
            warns.append(("W3", 0, cid, "doan trich co ngoai le nhung cau tra loi khong nhac"))
            break
    return {"tu_choi": False, "tu_choi_mot_phan": mot_phan, "tu_choi_tu_viet": tu_viet, "loi": errs, "canh_bao": warns, "trich_dan": sorted(set(cited_all)),
            "dat": not errs}


def citation_prf(cited, gold):
    """Do chinh xac trich dan so voi can cu dap an (trung = bang hoac con chau)."""
    cov = lambda a, b: a == b or a.startswith(b + ".")
    tp_p = sum(any(cov(c, g) for g in gold) for c in cited)
    tp_r = sum(any(cov(c, g) for c in cited) for g in gold)
    p = tp_p / len(cited) if cited else 0.0
    r = tp_r / len(gold) if gold else 0.0
    return p, r
