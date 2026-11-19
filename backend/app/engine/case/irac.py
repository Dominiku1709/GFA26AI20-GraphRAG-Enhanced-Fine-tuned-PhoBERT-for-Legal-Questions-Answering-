# -*- coding: utf-8 -*-
"""
irac.py - BUOC 3: suy luan theo cau truc IRAC va kiem tra dau ra (Chuong 20B).

IRAC = Issue (Van de) - Rule (Quy dinh) - Application (Ap dung) - Conclusion (Ket luan): cach luat su phan tich mot vu viec.
Phan ap dung bat LLM doi chieu TUNG tinh tiet voi TUNG dieu kien cua quy dinh -> day la cho "suy luan" ma prompt Chuong 19
(toi da 6 cau, chi tom tat) khong yeu cau.

  build_prompt_irac(question, facts, ctx) : prompt (system, user)
  parse_irac(text)                         : tach 4 muc + NHAN; tach tung dong AP DUNG thanh (tinh_tiet, dieu_kien, ma, danh_gia)
  validate_irac(p, ctx_ids, g, texts)      : loi dinh dang F1-F4 + loi trich dan E1-E4 (dung lai citation_check Ch.19)
  irac_khung(...)                          : DU PHONG khong can LLM - khung IRAC dien san tu tinh tiet + nguyen van luat,
                                             KHONG tu ket luan (nhan 'khong_ket_luan')
  render_irac(p)                           : chuoi Markdown de hien thi
"""
import re
import sys
from pathlib import Path

# Pha A (PRD 8.7.2): package-relative imports instead of sys.path
from .case_facts import nhan_vn, nhan_vn_list  # noqa: E402
from ..citation_check import CITE, check  # noqa: E402

LABELS = ["vi_pham", "khong_vi_pham", "phai_thuc_hien", "can_them_thong_tin", "ngoai_pham_vi"]
VERDICTS = ["ĐÁP ỨNG", "KHÔNG ĐÁP ỨNG", "CHƯA RÕ"]
REFUSAL_CASE = "Không tìm thấy căn cứ trong các văn bản mà hệ thống đang có để phân tích tình huống này."

SYSTEM_IRAC = """Bạn là trợ lý phân tích tình huống pháp lý về bảo vệ dữ liệu cá nhân và an ninh mạng tại Việt Nam.
Bạn phân tích theo phương pháp IRAC. QUY TẮC BẮT BUỘC:
1. CHỈ dùng TÌNH TIẾT và các ĐOẠN LUẬT được cung cấp. Không dùng kiến thức bên ngoài, không bịa tình tiết.
2. Viết đúng 4 mục theo thứ tự, mỗi mục mở đầu bằng tiêu đề: VẤN ĐỀ: / QUY ĐỊNH: / ÁP DỤNG: / KẾT LUẬN: và cuối cùng một dòng NHÃN:
3. VẤN ĐỀ: 1-2 câu nêu câu hỏi pháp lý cần trả lời.
4. QUY ĐỊNH: mỗi dòng bắt đầu bằng "- ", nêu MỘT quy định sát nguyên văn, giữ nguyên ĐIỀU KIỆN, NGOẠI LỆ, CON SỐ; kết thúc bằng mã căn cứ trong ngoặc vuông, ví dụ [L91_2025.D9.K4.Pd]. Chỉ dùng mã có trong ĐOẠN LUẬT.
5. ÁP DỤNG: mỗi dòng đối chiếu MỘT tình tiết với MỘT điều kiện, đúng dạng:
   - Tình tiết: <tình tiết> → Điều kiện: <điều kiện của quy định> [mã] → ĐÁP ỨNG | KHÔNG ĐÁP ỨNG | CHƯA RÕ
   Tình tiết không có trong TÌNH TIẾT thì ghi CHƯA RÕ, không tự giả định.
   Phần "Điều kiện" chép sát nguyên văn ĐOẠN LUẬT, giữ nguyên các cụm "trừ trường hợp", "không được", "chỉ được"; không đổi sang cách nói phủ định khác (không viết "nếu không có ..." thay cho "trừ trường hợp có ...").
6. KẾT LUẬN: tối đa 3 câu, có mã căn cứ; khi nhắc lại quy định thì giữ nguyên cách diễn đạt của ĐOẠN LUẬT như mục 5. Nếu một điều kiện CHƯA RÕ làm thay đổi kết quả thì KHÔNG kết luận chắc chắn: nêu kết luận có điều kiện và viết "Cần hỏi thêm: <câu hỏi>".
7. NHÃN: đúng một giá trị trong: vi_pham | khong_vi_pham | phai_thuc_hien | can_them_thong_tin | ngoai_pham_vi
   (phai_thuc_hien = tình huống hỏi phải làm gì và luật đặt ra nghĩa vụ; can_them_thong_tin = kết quả phụ thuộc tình tiết chưa biết).
8. Nếu các ĐOẠN LUẬT không liên quan tới tình huống: VẤN ĐỀ nêu vấn đề, ba mục còn lại ghi đúng câu "{refusal}", NHÃN: ngoai_pham_vi.
9. Tiếng Việt, khách quan, không đưa lời khuyên ngoài nội dung văn bản.
10. Mức phạt tiền ở Mục 1 đến Mục 5 Chương II Nghị định 330/2026 là mức áp dụng đối với cá nhân (tổ chức bằng hai lần); ở Mục 6 là mức áp dụng đối với tổ chức (cá nhân bằng một phần hai) [ND330_2026.D7.K1], trừ khi điều khoản ghi rõ "đối với cá nhân" hoặc "đối với tổ chức". Không tự tính ra con số mới: chỉ viết, ví dụ, "cá nhân bằng một phần hai mức trên [ND330_2026.D7.K1]".""".format(refusal=REFUSAL_CASE)

FORMAT_HINT = """ĐỊNH DẠNG (chỉ minh hoạ cách trình bày, KHÔNG phải nội dung):
VẤN ĐỀ: ...
QUY ĐỊNH:
- ... [MÃ_1]
- ... [MÃ_2]
ÁP DỤNG:
- Tình tiết: ... → Điều kiện: ... [MÃ_1] → KHÔNG ĐÁP ỨNG
- Tình tiết: ... → Điều kiện: ... [MÃ_2] → CHƯA RÕ
KẾT LUẬN: ... [MÃ_1]. Cần hỏi thêm: ...?
NHÃN: ..."""


def context_block(ctx, texts, kids=None):
    """Moi passage: [ma] (ly do) + noi dung; Khoan co Diem con thi in kem tung Diem voi ma rieng de LLM trich chinh xac."""
    out = []
    for c in ctx:
        note = f" (được dẫn chiếu từ {c['ly_do']['hat_giong']})" if c.get("ly_do") else ""
        block = f"[{c['id']}]{note}\n{texts[c['id']]}"
        for k in (kids or {}).get(c["id"], []):
            block += f"\n  [{k['id']}] {k['text']}"
        out.append(block)
    return "\n\n".join(out)


def build_prompt_irac(question, facts_json, ctx, texts, kids=None, as_of=None):
    time_note = f"\nNgày áp dụng: {as_of}. Chỉ dùng quy định có hiệu lực vào ngày này." if as_of else ""
    user = (f"TÌNH TIẾT (đã trích từ câu hỏi):\n{facts_json}\n\nĐOẠN LUẬT:\n\n{context_block(ctx, texts, kids)}\n\n"
            f"CÂU HỎI: {question}{time_note}\n\n{FORMAT_HINT}\n\nPHÂN TÍCH:")
    return SYSTEM_IRAC, user


# ---------------------------------------------------------------- phan tich dau ra
HEAD = re.compile(r"^\s*(?:#+\s*|\*\*)?\s*(VẤN ĐỀ|QUY ĐỊNH|ÁP DỤNG|KẾT LUẬN|NHÃN)\s*(?:\*\*)?\s*:\s*(?:\*\*)?", re.M | re.I)
KEYS = {"VẤN ĐỀ": "van_de", "QUY ĐỊNH": "quy_dinh", "ÁP DỤNG": "ap_dung", "KẾT LUẬN": "ket_luan", "NHÃN": "nhan"}
AP_LINE = re.compile(r"Tình tiết\s*:\s*(.+?)\s*(?:→|->)\s*Điều kiện\s*:\s*(.+?)\s*(?:→|->)\s*(ĐÁP ỨNG|KHÔNG ĐÁP ỨNG|CHƯA RÕ)",
                     re.I)


def _bullets(s):
    lines = [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", x).strip() for x in s.splitlines()]
    return [x for x in lines if x]


def parse_irac(text):
    p = {"van_de": "", "quy_dinh": [], "ap_dung": [], "ket_luan": "", "nhan": "", "thieu_muc": []}
    marks = list(HEAD.finditer(text or ""))
    for i, m in enumerate(marks):
        key = KEYS[m.group(1).upper()]
        body = text[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(text)].strip()
        if key in ("quy_dinh", "ap_dung"):
            p[key] = _bullets(body)
        elif key == "nhan":
            p[key] = re.sub(r"[^a-z_]", "", body.split()[0].lower()) if body.split() else ""
        else:
            p[key] = " ".join(body.split())
    p["thieu_muc"] = [k for k in ("van_de", "quy_dinh", "ap_dung", "ket_luan", "nhan") if not p[k]]
    items = []
    for line in p["ap_dung"]:
        m = AP_LINE.search(line)
        items.append({"dong": line, "tinh_tiet": m.group(1) if m else None, "dieu_kien": m.group(2) if m else None,
                      "ma": CITE.findall(line), "danh_gia": m.group(3).upper() if m else None})
    p["ap_dung_items"] = items
    hoi = re.search(r"Cần hỏi thêm\s*:\s*(.+)", p["ket_luan"], re.I)
    p["hoi_lai"] = [s.strip() for s in re.split(r"(?<=\?)\s+", hoi.group(1)) if s.strip()] if hoi else []
    return p


# Ma loi chi kiem MA CAN CU (dung cho khung du phong: noi dung la nguyen van luat do he thong ghep, khong phai LLM viet)
CODE_ONLY = ("E1", "E2", "E3")


def ap_dung_body(it):
    """Phan cua 1 dong AP DUNG dua vao check() - PHUONG AN A (nhom chot 09/11/2026).
    Dong dung dang "Tinh tiet: X -> Dieu kien: Y [ma] -> DANH GIA": chi kiem "Y [ma]". Phan Tinh tiet la loi ke cua
    NGUOI DUNG (vd "phong kham tu", "cong ty bao hiem"), khong nam trong van ban luat -> neu kiem ca dong thi E6 (do ho tro
    tu vung) va E7 (chu the) bao loi nham. Moi ma xuat hien o BAT KY dau trong dong deu duoc gan vao phan kiem tra, nen
    E1/E2/E3 van bat duoc ma bia / ngoai ngu canh / het hieu luc.
    Dong sai dang (da bao F4) -> kiem CA dong nhu ban goc (than trong).
    GIOI HAN da biet: khong phat hien LLM bia tinh tiet (phuong an B - chua lam)."""
    if not it.get("dieu_kien"):
        return re.sub(r"\s*(?:→|->)\s*(ĐÁP ỨNG|KHÔNG ĐÁP ỨNG|CHƯA RÕ)\s*$", "", it["dong"], flags=re.I), "ca_dong"
    body = it["dieu_kien"]
    thieu = [m for m in it.get("ma") or CITE.findall(it["dong"]) if m not in CITE.findall(body)]
    return (body + "".join(f" [{m}]" for m in thieu)).strip(), "dieu_kien"


def _chu_ngoai_ma(line):
    """So chu cai trong dong sau khi bo ma can cu [..]."""
    return len(re.findall(r"[^\W\d_]", CITE.sub("", line).replace("[]", "")))


def tu_choi_thuan(p):
    """S6 diem 3: chi coi la TU CHOI khi dau ra la tu choi THUAN theo quy tac 8 cua SYSTEM_IRAC: KET LUAN co cau tu choi
    va MOI dong QUY DINH (bo ma, dau cau) chinh la cau tu choi. Dau ra LAN LON (vd T25: 5 dong Quy dinh chi co ma +
    Ap dung phan tich that + Ket luan chen cau tu choi) KHONG con duoc mien kiem tra -> F3/E... -> sinh lai / du phong."""
    if REFUSAL_CASE not in p["ket_luan"] or not p["quy_dinh"]:
        return False
    chuan = lambda s: re.sub(r"[\s.]+$", "", CITE.sub("", s).replace("[]", "").strip())
    return all(chuan(x) == chuan(REFUSAL_CASE) for x in p["quy_dinh"])


def validate_irac(p, context_ids, g, texts):
    """F1 thieu muc | F2 nhan khong hop le | F4 dong AP DUNG sai dang/khong co danh gia
    F3 dong QUY DINH khong co ma, HOAC (S6) sau khi bo ma con < 15 chu cai (dong "chi co ma", vd "- [L91_2025.D23.K1]"):
       quy tac 4 cua prompt yeu cau neu quy dinh sat nguyen van -> dong chi co ma la sai dinh dang.
    S6: mien kiem tra chi khi tu choi THUAN (tu_choi_thuan); truoc S6 chi can cau tu choi xuat hien o Ket luan.
    E1-E8 / W1-W4 = check() cua nhom (Ch.19, KHONG sua), chay tren: tung dong QUY DINH; phan "Dieu kien" cua tung dong
    AP DUNG (ap_dung_body, phuong an A); KET LUAN.
    Khung du phong (p["khung"] = True, do irac_khung tao): chi giu E1-E3 - noi dung la nguyen van luat, khong phai LLM viet.
    Canh bao KL1 (ban 20B goi la K1 - doi ten de khong trung K1 cua muc 19.3): ket luan chac chan (vi_pham/khong_vi_pham)
    trong khi moi dong ap dung deu CHUA RO."""
    fmt, errs, warns, cited = [], [], [], []
    refusal = tu_choi_thuan(p)
    for k in p["thieu_muc"]:
        fmt.append(("F1", k, "thieu muc"))
    if p["nhan"] and p["nhan"] not in LABELS + ["khong_ket_luan"]:      # khong_ket_luan: chi khung du phong dung
        fmt.append(("F2", p["nhan"], "nhan khong hop le"))
    if not refusal:
        for i, line in enumerate(p["quy_dinh"], 1):
            if not CITE.findall(line) or _chu_ngoai_ma(line) < 15:
                fmt.append(("F3", i, line[:60]))
        for i, it in enumerate(p["ap_dung_items"], 1):
            if not it["danh_gia"]:
                fmt.append(("F4", i, it["dong"][:60]))
        khung = bool(p.get("khung"))
        lines = [("quy_dinh", x) for x in p["quy_dinh"]]
        lines += [("ap_dung", ap_dung_body(it)[0]) for it in p["ap_dung_items"]]
        lines += [("ket_luan", p["ket_luan"])]
        for sec, body in lines:
            rep = check(body, context_ids, g, texts)
            errs += [(e[0], sec, e[2], e[3]) for e in rep["loi"] if not khung or e[0] in CODE_ONLY]
            if not khung:
                warns += [(w[0], sec, w[2], w[3]) for w in rep["canh_bao"] if sec != "ket_luan" or w[0] != "W1"]
            cited += rep["trich_dan"]
        verdicts = [it["danh_gia"] for it in p["ap_dung_items"] if it["danh_gia"]]
        if p["nhan"] in ("vi_pham", "khong_vi_pham") and verdicts and all(v == "CHƯA RÕ" for v in verdicts):
            warns.append(("KL1", "ket_luan", p["nhan"], "ket luan chac chan nhung moi dieu kien deu CHUA RO"))
    return {"dinh_dang": fmt, "loi": errs, "canh_bao": warns, "trich_dan": sorted(set(cited)),
            "tu_choi": refusal, "dat": not fmt and not errs}


# ---------------------------------------------------------------- du phong khong can LLM
# S6 diem 1: bang VN rieng da bo -> dung case_facts.NHAN_VN (nhan_vn / nhan_vn_list), khong lo ma enum ra cau tra loi.


def _short(t, n=260):
    t = t.split(" > ")[-1]
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " ..."


def irac_khung(question, facts, ctx, texts, n=3):
    """Du phong khi LLM khong co hoac dau ra khong qua kiem tra: trinh bay tinh tiet + nguyen van can cu theo khung IRAC,
    KHONG tu ket luan. Nguoi doc van thay ro can doi chieu dieu gi."""
    if not ctx:
        return {"van_de": question, "quy_dinh": [REFUSAL_CASE], "ap_dung": [REFUSAL_CASE], "ket_luan": REFUSAL_CASE,
                "nhan": "ngoai_pham_vi", "thieu_muc": [], "ap_dung_items": [], "hoi_lai": [], "khung": True}
    hv = nhan_vn_list(facts.get("hanh_vi"))
    qd = [f"{_short(texts[c['id']])} [{c['id']}]" for c in ctx[:n]]
    ad = [f"Tình tiết: hành vi {hv}; sự đồng ý: {nhan_vn(facts.get('dong_y', 'khong_ro'))} → "
          f"Điều kiện: cần đối chiếu với [{c['id']}] → CHƯA RÕ" for c in ctx[:n]]
    hoi = facts.get("thong_tin_con_thieu") or []
    kl = ("Hệ thống chưa tự kết luận được cho tình huống này; các quy định trên là căn cứ cần đối chiếu."
          + (" Cần hỏi thêm: " + " ".join(hoi) if hoi else ""))
    return {"van_de": f"Hành vi ({hv}) của {nhan_vn(facts.get('vai_tro', 'khong_ro'))} có phù hợp quy định "
                      f"về bảo vệ dữ liệu cá nhân không?",
            "quy_dinh": qd, "ap_dung": ad, "ket_luan": kl, "nhan": "khong_ket_luan", "thieu_muc": [],
            "ap_dung_items": [{"dong": x, "tinh_tiet": None, "dieu_kien": None, "danh_gia": "CHƯA RÕ",
                               "ma": CITE.findall(x)} for x in ad], "hoi_lai": hoi, "khung": True}


def render_irac(p):
    md = [f"**Vấn đề.** {p['van_de']}", "", "**Quy định**"] + [f"- {x}" for x in p["quy_dinh"]]
    md += ["", "**Áp dụng**"] + [f"- {x}" for x in p["ap_dung"]] + ["", f"**Kết luận.** {p['ket_luan']}"]
    return "\n".join(md)
