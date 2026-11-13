# -*- coding: utf-8 -*-
"""
ner_rules.py - Gan nhan thuc the bang tu dien + bieu thuc chinh quy (Chuong 11).
5 nhan: CHU_THE, CO_QUAN, KHAI_NIEM, THOI_HAN, MUC_PHAT. Nhan phang, khong long nhau, uu tien cum dai nhat.
Chay: python src/ner_rules.py        -> data/ner/silver.jsonl (moi dong 1 don vi + danh sach thuc the)
v2 (14/10/2026): tu dien cho 12 van ban (ban v1 = tai lieu, chi Luat 91: src/ner_rules_v1.py); MUC_PHAT co so tien.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from text_norm import normalize_text  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

# ten_chuan -> (nhan, [cac cach viet khac])
GAZETTEER = {
    "bên kiểm soát và xử lý dữ liệu cá nhân": ("CHU_THE", []),
    "bên kiểm soát dữ liệu cá nhân": ("CHU_THE", []),
    "bên xử lý dữ liệu cá nhân": ("CHU_THE", []),
    "bên thứ ba": ("CHU_THE", []),
    "chủ thể dữ liệu cá nhân": ("CHU_THE", []),
    "doanh nghiệp nhỏ": ("CHU_THE", []),
    "doanh nghiệp khởi nghiệp": ("CHU_THE", []),
    "doanh nghiệp siêu nhỏ": ("CHU_THE", []),
    "hộ kinh doanh": ("CHU_THE", []),
    "người lao động": ("CHU_THE", []),
    "trẻ em": ("CHU_THE", []),
    "cơ quan chuyên trách bảo vệ dữ liệu cá nhân": ("CO_QUAN", []),
    "chính phủ": ("CO_QUAN", []),
    "bộ công an": ("CO_QUAN", []),
    "bộ quốc phòng": ("CO_QUAN", []),
    "quốc hội": ("CO_QUAN", []),
    "cơ quan nhà nước có thẩm quyền": ("CO_QUAN", []),
    "dữ liệu cá nhân nhạy cảm": ("KHAI_NIEM", []),
    "dữ liệu cá nhân cơ bản": ("KHAI_NIEM", []),
    "khử nhận dạng dữ liệu cá nhân": ("KHAI_NIEM", ["khử nhận dạng"]),
    "đánh giá tác động xử lý dữ liệu cá nhân": ("KHAI_NIEM", []),
    "chuyển dữ liệu cá nhân xuyên biên giới": ("KHAI_NIEM", []),
    "dữ liệu sinh trắc học": ("KHAI_NIEM", []),
    "dữ liệu vị trí": ("KHAI_NIEM", []),
    "mã hóa dữ liệu cá nhân": ("KHAI_NIEM", ["mã hóa"]),
    "sự đồng ý": ("KHAI_NIEM", []),
    # --- v2 (14/10/2026, nhiem vu 11.1): bo sung cho Luat 116 va cac nghi dinh, thong tu ---
    "chủ quản hệ thống thông tin": ("CHU_THE", []),
    "nhà cung cấp dịch vụ": ("CHU_THE", []),
    "người sử dụng dịch vụ tại việt nam": ("CHU_THE", []),
    "người sử dụng dịch vụ": ("CHU_THE", []),
    "tổ chức, cá nhân sử dụng dịch vụ": ("CHU_THE", []),
    "doanh nghiệp nước ngoài": ("CHU_THE", []),
    "doanh nghiệp trong nước": ("CHU_THE", []),
    "doanh nghiệp viễn thông": ("CHU_THE", []),
    "người đại diện theo pháp luật": ("CHU_THE", []),
    "người nước ngoài": ("CHU_THE", []),
    "đơn vị chuyên trách về an ninh mạng": ("CHU_THE", []),
    "bộ phận chuyên trách về an ninh mạng": ("CHU_THE", []),
    "thủ tướng chính phủ": ("CO_QUAN", []),
    "ban cơ yếu chính phủ": ("CO_QUAN", []),
    "bộ ngoại giao": ("CO_QUAN", []),
    "bộ khoa học và công nghệ": ("CO_QUAN", []),
    "bộ tài chính": ("CO_QUAN", []),
    "ngân hàng nhà nước việt nam": ("CO_QUAN", []),
    "bộ trưởng bộ công an": ("CO_QUAN", []),
    "bộ trưởng bộ quốc phòng": ("CO_QUAN", []),
    "ủy ban nhân dân cấp tỉnh": ("CO_QUAN", []),
    "công an cấp tỉnh": ("CO_QUAN", []),
    "cục an ninh mạng": ("CO_QUAN", []),
    "lực lượng chuyên trách bảo vệ an ninh mạng": ("CO_QUAN", []),
    "cơ quan nhà nước": ("CO_QUAN", []),
    "sự cố an ninh mạng": ("KHAI_NIEM", []),
    "dịch vụ an ninh mạng": ("KHAI_NIEM", []),
    "sản phẩm an ninh mạng": ("KHAI_NIEM", []),
    "mật mã dân sự": ("KHAI_NIEM", []),
    "an ninh dữ liệu": ("KHAI_NIEM", []),
    "tài khoản số": ("KHAI_NIEM", []),
    "tấn công mạng": ("KHAI_NIEM", []),
    "an ninh thông tin mạng": ("KHAI_NIEM", []),
    "tình huống nguy hiểm về an ninh mạng": ("KHAI_NIEM", []),
    "hệ thống thông tin cơ yếu": ("KHAI_NIEM", []),
    "hệ thống thông tin quan trọng về an ninh quốc gia": ("KHAI_NIEM", []),
    "dịch vụ gia tăng trên không gian mạng": ("KHAI_NIEM", []),
    "dịch vụ trên mạng viễn thông": ("KHAI_NIEM", []),
    "phần mềm độc hại": ("KHAI_NIEM", []),
    "nhật ký hệ thống": ("KHAI_NIEM", []),
    "nguy cơ đe dọa an ninh mạng": ("KHAI_NIEM", []),
    "khủng bố mạng": ("KHAI_NIEM", []),
    "gián điệp mạng": ("KHAI_NIEM", []),
    "tội phạm mạng": ("KHAI_NIEM", []),
    "địa chỉ mạng": ("KHAI_NIEM", []),
    "không gian mạng quốc gia": ("KHAI_NIEM", []),
    "tình huống khẩn cấp trên không gian mạng": ("KHAI_NIEM", []),
    "đánh giá tác động chuyển dữ liệu cá nhân xuyên biên giới": ("KHAI_NIEM", []),
    "mua, bán dữ liệu cá nhân": ("KHAI_NIEM", []),
}
# Quy tac "khong gan cum qua chung" (muc 11.2): thuat ngu xuat hien o > 250 don vi (~6% corpus) KHONG dua vao tu dien:
# an ninh mạng (1.239), dữ liệu cá nhân (930), hệ thống thông tin (642), bảo vệ an ninh mạng (458), bảo vệ dữ liệu cá nhân (376),
# không gian mạng (310), xử lý dữ liệu cá nhân (294). Dem tu units.jsonl ngay 14/10/2026.
# "dữ liệu cá nhân", "xử lý dữ liệu cá nhân" co mat o hau het moi khoan -> KHONG gan nhan (khong phan biet duoc gi)

REGEX = [
    ("THOI_HAN", re.compile(r"\b\d+\s+(?:giờ|ngày làm việc|ngày|tháng|năm)\b(?!\s*\d)")),
    ("MUC_PHAT", re.compile(r"\b\d+\s*tỷ đồng|\b\d+\s+lần khoản thu|\b\d+(?:[.,]\d+)?%\s*(?:tổng\s+)?doanh thu|một phần hai"
                            r"|\b\d{1,3}(?:\.\d{3})+\s*đồng|\b\d+\s+lần mức tiền phạt")),   # v2: so tien (NĐ 330), "02 lần mức tiền phạt"
]


# Cach noi thuong gap trong CAU HOI nguoi dung -> ten chuan (chi dung khi mode="cau_hoi")
ALIAS_CAU_HOI = [
    ("CHU_THE", r"bên kiểm soát dữ liệu(?! cá nhân)", "bên kiểm soát dữ liệu cá nhân"),
    ("CHU_THE", r"bên xử lý dữ liệu(?! cá nhân)", "bên xử lý dữ liệu cá nhân"),
    ("CHU_THE", r"công ty khởi nghiệp|startup", "doanh nghiệp khởi nghiệp"),
    ("CHU_THE", r"công ty|doanh nghiệp|ngân hàng|mạng xã hội|nhà mạng", "tổ chức"),
    ("CHU_THE", r"(?<!thông tin )(?<!dữ liệu )\bcá nhân\b(?! dữ liệu)", "cá nhân"),
    ("CO_QUAN", r"cơ quan nhà nước", "cơ quan nhà nước"),
    ("KHAI_NIEM", r"chuyển dữ liệu(?: \w+){0,2} ra nước ngoài", "chuyển dữ liệu cá nhân xuyên biên giới"),
    ("KHAI_NIEM", r"đánh giá tác động xử lý dữ liệu(?! cá nhân)", "đánh giá tác động xử lý dữ liệu cá nhân"),
    ("KHAI_NIEM", r"(?<!sự )\bđồng ý\b|xin phép", "sự đồng ý"),
]


def _word_ok(text, s, e):
    before = text[s - 1] if s > 0 else " "
    after = text[e] if e < len(text) else " "
    return not before.isalnum() and not after.isalnum()


def tag(text, mode="van_ban"):
    """Tra ve danh sach {start, end, label, text, canon}; vi tri tinh tren chuoi da normalize_text.
    mode="cau_hoi" bat them cach noi thuong cua nguoi dung (ALIAS_CAU_HOI)."""
    low = text.lower()
    cands = []
    if mode == "cau_hoi":
        for label, pat, canon in ALIAS_CAU_HOI:
            for m in re.finditer(pat, low):
                cands.append((m.start(), m.end(), label, canon))
    for canon, (label, aliases) in GAZETTEER.items():
        for form in [canon] + aliases:
            for m in re.finditer(re.escape(form), low):
                if _word_ok(low, m.start(), m.end()):
                    cands.append((m.start(), m.end(), label, canon))
    for label, rx in REGEX:
        for m in rx.finditer(text):
            cands.append((m.start(), m.end(), label, m.group(0)))
    cands.sort(key=lambda c: (c[0], -(c[1] - c[0])))
    out, last_end = [], -1
    for s, e, label, canon in cands:          # tham lam: cum dai nhat, khong chong lan
        if s >= last_end:
            out.append({"start": s, "end": e, "label": label, "text": text[s:e], "canon": canon})
            last_end = e
    return out


def main():
    units = [json.loads(x) for x in (ROOT / "data" / "corpus" / "units.jsonl").read_text(encoding="utf-8").splitlines()]
    out_dir = ROOT / "data" / "ner"
    out_dir.mkdir(parents=True, exist_ok=True)
    cnt, n_units = Counter(), 0
    with open(out_dir / "silver.jsonl", "w", encoding="utf-8") as f:
        for u in units:
            if not u["text"]:
                continue
            text = normalize_text(u["text"])
            ents = tag(text)
            cnt.update(e["label"] for e in ents)
            n_units += bool(ents)
            f.write(json.dumps({"id": u["id"], "text": text, "entities": ents}, ensure_ascii=False) + "\n")
    print(f"Don vi co it nhat 1 thuc the: {n_units}")
    print("Theo nhan:", dict(cnt))


if __name__ == "__main__":
    main()
