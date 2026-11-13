# -*- coding: utf-8 -*-
"""
query_preprocess.py - Hieu cau hoi truoc khi truy hoi (Chuong 17).
analyze(question) -> dict:
  text_norm   : cau hoi da chuan hoa (text_norm) + mo rong viet tat (dung cho refs, doc_hint, NER, qtype)
  text_truy_hoi: cau hoi chi chuan hoa, KHONG mo rong viet tat - dau vao tang 1 (17.1, 15/10/2026), de khop dung
                cach chay luoi RRF o NB5 va RQ1 o NB3 (ca hai dung cau hoi goc)
  refs        : ma don vi neu nguoi dung NHAC THANG dieu khoan ("khoản 1 Điều 23 Luật BVDLCN")
  doc_hint    : van ban duoc nhac toi (theo ten/viet tat/so hieu)
  entities    : thuc the (ner_rules, che do cau hoi)
  as_of       : ngay ap dung (YYYY-MM-DD) neu cau hoi co moc thoi gian; mac dinh = hom nay
  qtype       : loai cau hoi du doan (10 loai cua Chuong 8) - bang tu khoa
  no_diacritics: True neu cau hoi gan nhu khong dau (canh bao; khong tu phuc hoi dau)
"""
import datetime as dt
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ner_rules import tag  # noqa: E402
from text_norm import normalize_text  # noqa: E402

ABBR = {  # viet tat thuong gap -> day du (khop ca tu, khong phan biet hoa thuong)
    "dlcn": "dữ liệu cá nhân", "bvdlcn": "bảo vệ dữ liệu cá nhân", "anm": "an ninh mạng",
    "nđ": "nghị định", "nđ-cp": "nghị định", "cccd": "căn cước công dân", "cty": "công ty", "dn": "doanh nghiệp",
    # 17.1 (15/10/2026), lay tu cau dev QA va cau hoi huan luyen (khong tu test):
    "app": "ứng dụng", "online": "trực tuyến", "sđt": "số điện thoại", "sdt": "số điện thoại", "ko": "không",
}
ABBR_HOA = {  # chi khop dung chu HOA (vi "ai" thuong la dai tu "ai")
    "AI": "trí tuệ nhân tạo", "UBND": "Ủy ban nhân dân", "CMND": "chứng minh nhân dân", "BCA": "Bộ Công an",
    "BQP": "Bộ Quốc phòng",
}
DOC_HINTS = [  # (bieu thuc, doc_id) - du 12 van ban cua corpus-v1.0 + van ban cu hay bi hoi (RQ4). Thu tu quan trong.
    (r"luật (bảo vệ dữ liệu cá nhân|bvdlcn)|luật (số )?91", "L91_2025"),
    (r"luật an ninh mạng (năm )?2018|luật (số )?24/2018", "L24_2018"),
    (r"luật an toàn thông tin mạng|luật (số )?86/2015", "L86_2015"),
    (r"luật an ninh mạng|luật (số )?116", "L116_2025"),
    (r"nghị định (số )?13(/2023)?\b|nđ 13\b", "ND13_2023"),
    (r"nghị định (số )?356|nđ 356", "ND356_2025"),
    (r"nghị định (số )?330|nđ 330", "ND330_2026"),
    (r"nghị định (số )?333|nđ 333", "ND333_2026"),
    (r"nghị định (số )?331|nđ 331", "ND331_2026"),
    (r"nghị định (số )?332|nđ 332", "ND332_2026"),
    (r"nghị định (số )?329|nđ 329", "ND329_2026"),
    (r"nghị định (số )?341|nđ 341", "ND341_2026"),
    (r"nghị định (số )?343|nđ 343", "ND343_2026"),
    (r"nghị định (số )?142(/2016)?\b|nđ 142\b", "ND142_2016"),
    (r"nghị định (số )?327|nđ 327", "ND327_2026"),
    (r"thông tư (số )?47|tt 47", "TT47_2026"),
]
QTYPE_RULES = [  # thu tu quan trong: luat dau tien khop se thang. Ban 15/10/2026 (17.2): bo sung tu tap DEV, xem docs/ch17/
    ("hieu_luc", r"hiệu lực|có còn áp dụng|bắt đầu áp dụng|từ khi nào|từ ngày nào|còn hiệu lực"
                 r"|(luật|nghị định|quy định|giấy phép|tiêu chuẩn)[^,.?]{0,20} (cũ|mới)\b|cấp đổi|chuyển sang (mức|quy định)"),
    ("so_sanh", r"khác nhau|khác gì|khác với|so với|phân biệt|(nặng|nhẹ|cao|thấp|nhiều|ít) hơn"),
    ("thoi_han_con_so", r"bao lâu|trong vòng|thời hạn|(mấy|bao nhiêu) (ngày|giờ|tháng|năm|lần|phần trăm|người)|tối thiểu|tối đa|bao nhiêu tiền"),
    ("che_tai", r"phạt|xử phạt|chế tài|bị xử lý"),
    ("dinh_nghia", r"là gì|thế nào là|được gọi là|định nghĩa|còn là .* nữa không|bao gồm những|gồm những (gì|nội dung)"
                   r"|thuộc loại|(được xem|được coi) là|có phải (là )?khái niệm"),
    ("hanh_vi_cam", r"bị cấm|nghiêm cấm|có được( .*)? không|được phép .* không|có vi phạm"),
    ("dieu_kien", r"trường hợp nào|khi nào|nếu .* thì|có cần .* không|có bị coi|có bắt buộc|bị giới hạn|cần (có )?(giấy phép|điều kiện)"),
    ("quyen_nghia_vu", r"có quyền|phải làm gì|nghĩa vụ|trách nhiệm|có phải .* không|có được|(bộ|cơ quan|đơn vị) nào"
                       r"|ai (có quyền|phải|đứng ra)|những cách nào"),
]


def expand_abbr(s):
    def rep(m):
        return ABBR.get(m.group(0).lower(), m.group(0))
    s = re.sub(r"(?i)\b(" + "|".join(re.escape(k) for k in ABBR) + r")\b", rep, s)
    return re.sub(r"\b(" + "|".join(ABBR_HOA) + r")\b", lambda m: ABBR_HOA[m.group(0)], s)


def explicit_refs(s, doc_default="L91_2025"):
    """'khoản 1 Điều 23' -> L91_2025.D23.K1 (van ban mac dinh neu khong noi ro)."""
    out = []
    for m in re.finditer(r"(?:điểm\s+([a-zđ])\s+)?(?:khoản\s+(\d+)\s+)?điều\s+(\d+)", s.lower()):
        p, k, d = m.groups()
        uid = f"{doc_default}.D{d}" + (f".K{k}" if k else "") + (f".P{'dd' if p == 'đ' else p}" if p and k else "")
        out.append(uid)
    return out


NGAY = r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})|(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})"
# Ngay/nam la NGAY SU VIEC (khong phai ngay ap dung) khi dung sau cac cum nay - 17.3, 15/10/2026
SU_VIEC = r"(trước|sinh|từ trước|chưa xong trước|đã có trước|mất tích vào|xảy ra vào|có từ)\s+(ngày\s+|năm\s+|là\s+)?$"
TEN_VB = r"(luật|nghị định|thông tư|quyết định)[^,.?;]{0,40}\s(năm\s+)?$"


def _ngay(m):
    g = [x for x in m.groups() if x]
    d, mo, y = map(int, g)
    return dt.date(y, mo, d)


def as_of_date(s, today=None):
    """Ngay ap dung cua tinh huong (YYYY-MM-DD). Mac dinh hom nay.
    - 'từ ngày X', 'kể từ ngày X', 'vào ngày X', 'ngày X thì ...' -> X ; 'sau ngày X' -> X + 1 ngay
    - 'năm YYYY' o dau cau hoac 'trong/vào năm YYYY' -> nam da qua: 31/12; nam nay: hom nay; nam toi: 01/01
    - BO QUA ngay su viec ('nộp trước ngày X', 'ngày sinh', 'mất tích vào năm Y', 'từ trước năm Y') va nam trong ten
      van ban ('Luật ... năm 2018'): dat as_of theo ngay do se loc mat van ban dang ap dung (17.3)."""
    today = today or dt.date.today()
    low = s.lower()
    for m in re.finditer(NGAY, low):
        truoc = low[:m.start()]
        if re.search(r"ngày sinh|sinh ngày", truoc[-25:]) or re.search(SU_VIEC, truoc):
            continue
        d = _ngay(m)
        return (d + dt.timedelta(days=1) if re.search(r"sau\s+ngày\s+$", truoc) else d).isoformat()
    for m in re.finditer(r"năm\s+(\d{4})", low):
        truoc = low[:m.start()]
        if re.search(r"\d\s+(tháng\s+\d+\s+)?$", truoc) or re.search(SU_VIEC, truoc) or re.search(TEN_VB, truoc):
            continue
        if not (truoc.strip() == "" or re.search(r"(trong|vào)\s+$", truoc)):
            continue
        y = int(m.group(1))
        return dt.date(y, 12, 31).isoformat() if y < today.year else today.isoformat() if y == today.year else dt.date(y, 1, 1).isoformat()
    return today.isoformat()


def no_diacritics(s):
    letters = [c for c in s if c.isalpha()]
    marked = [c for c in letters if unicodedata.normalize("NFD", c) != c or c in "đĐ"]
    return len(letters) >= 15 and len(marked) / len(letters) < 0.05


def classify(s):
    low = s.lower()
    for t, pat in QTYPE_RULES:
        if re.search(pat, low):
            return t
    return "khac"


def analyze(question, today=None, doc_default="L91_2025"):
    q = normalize_text(question)
    qx = expand_abbr(q)
    doc_hint = next((d for pat, d in DOC_HINTS if re.search(pat, qx.lower())), None)
    return {
        "question": question, "text_norm": qx,
        "text_truy_hoi": q,     # dua vao tang 1 (BM25 + bi-encoder): KHONG mo rong viet tat, giong luc chon cau hinh o NB5
        "refs": explicit_refs(qx, doc_hint or doc_default),
        "doc_hint": doc_hint,
        "entities": [{"label": e["label"], "text": e["text"], "canon": e["canon"]} for e in tag(qx, mode="cau_hoi")],
        "as_of": as_of_date(qx, today), "qtype": classify(qx), "no_diacritics": no_diacritics(question),
    }


if __name__ == "__main__":
    import json
    for s in sys.argv[1:]:
        print(json.dumps(analyze(s), ensure_ascii=False, indent=1))
