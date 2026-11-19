# ruff: noqa: E501  -- ported from the research repo: long legal-text literals kept verbatim
"""Test S6 (12/11/2026) - sua 5 loi nhanh "Phan tich tinh huong" (Ch.20B). Xem docs/prd/S6_HUONG_DAN_CHO_CLAUDE_CODE.md.
Moi nhom test ung voi mot diem (1: nhan tieng Viet, 5: hop nhat hanh vi, 2: ngoai pham vi, 3: hieu luc + Quy dinh,
4: dinh kem ND330 D7.K1). Khong dung qa_test*; T02, T06, T19, T24 chi quan sat.
Port C2.4 (research a09a0c2): imports from app.engine; CaseQA(llm none) -> CaseEngine.answer_case(llm=None);
qa_dev from tests/parity; the probe-question test stays skipped (that set is not in the app repo)."""

import json
import re
from pathlib import Path

import pytest

from app.engine.case.case_facts import NHAN_VN, SCHEMA, extract_rules, facts_text, nhan_vn
from app.engine.case.irac import irac_khung, render_irac
from tests.unit.case.samples import CASES

QA_DEV = Path(__file__).resolve().parents[2] / "parity" / "qa_dev.jsonl"
GIA_TRI_ENUM = {v for k, vs in SCHEMA.items() if k != "co_thu_tien" for v in vs}
SNAKE = re.compile(r"\b[a-z]+(?:_[a-z]+)+\b")


def ma_lo(s):
    """Token snake_case thuoc tap gia tri SCHEMA xuat hien trong chuoi."""
    return {m for m in SNAKE.findall(s) if m in GIA_TRI_ENUM}


# ================================================================= Diem 1: nhan tieng Viet, khong lo ma enum
def test_d1_nhan_vn_phu_du_schema():
    thieu = sorted(v for v in GIA_TRI_ENUM if v not in NHAN_VN)
    assert not thieu, f"NHAN_VN thieu: {thieu}"
    assert all(not ma_lo(n) for n in NHAN_VN.values())
    assert nhan_vn(None) == "(chưa rõ)" and nhan_vn(True) == "có" and nhan_vn(False) == "không"


def _facts_mau():
    """Facts cua 16 tinh huong (dap an + trich bang quy tac) + facts tu tao phu MOI gia tri enum."""
    out = []
    for c in CASES:
        out.append({**extract_rules(c["cau_hoi"]), **c.get("facts", {})})
        out.append(extract_rules(c["cau_hoi"]))
    hv = SCHEMA["hanh_vi"]
    cot = [SCHEMA["vai_tro"], SCHEMA["linh_vuc"], SCHEMA["loai_du_lieu"], SCHEMA["dong_y"], SCHEMA["co_thu_tien"]]
    n = max(len(x) for x in cot + [hv])
    for i in range(n):
        out.append(
            {
                "vai_tro": cot[0][i % len(cot[0])],
                "linh_vuc": cot[1][i % len(cot[1])],
                "loai_du_lieu": cot[2][i % len(cot[2])],
                "dong_y": cot[3][i % len(cot[3])],
                "co_thu_tien": cot[4][i % len(cot[4])],
                "hanh_vi": [hv[i % len(hv)], hv[(i + 5) % len(hv)]],
                "su_kien": [],
                "thong_tin_con_thieu": [],
            }
        )
    out.append({**out[-1], "hanh_vi": list(hv)})
    out.append({"hanh_vi": []})  # facts rong / thieu truong
    return out


CTX = [{"id": "L91_2025.D9.K4"}, {"id": "ND330_2026.D49.K2"}]
TEXTS = {
    "L91_2025.D9.K4": "Luật 91 > Điều 9 > Khoản 4: Chủ thể dữ liệu có quyền rút lại sự đồng ý.",
    "ND330_2026.D49.K2": "NĐ 330 > Điều 49 > Khoản 2: Phạt tiền từ 20.000.000 đồng đến 30.000.000 đồng.",
}


def test_d1_khung_du_phong_khong_lo_ma_enum():
    for f in _facts_mau():
        for ctx in (CTX, []):
            md = render_irac(irac_khung("Câu hỏi?", f, ctx, TEXTS))
            assert not ma_lo(md), (f, ma_lo(md))


def test_d1_facts_text_cho_prompt_khong_lo_ma_enum():
    for f in _facts_mau():
        s = facts_text(f)
        assert not ma_lo(s), (f, ma_lo(s))
        json.loads(s)  # van la JSON


def test_d1_facts_noi_bo_van_la_ma():
    f = extract_rules(CASES[0]["cau_hoi"])
    assert set(f["hanh_vi"]) <= set(SCHEMA["hanh_vi"]) and f["vai_tro"] in SCHEMA["vai_tro"]


# ================================================================= Diem 5: LLM khong them hanh vi khong co can cu
from app.engine.case.case_facts import co_bang_chung, extract  # noqa: E402

T11 = "Luật cấm mua bán dữ liệu cá nhân tuyệt đối đúng không? Bán thì bị phạt tối đa bao nhiêu?"
NHAT = (
    "Công ty tôi gửi dữ liệu khách hàng sang máy chủ ở Nhật Bản để phân tích, không báo trước cho khách. "
    "Như vậy có vi phạm không?"
)


class LLMGia:
    """LLM gia: tra facts JSON co dinh, dem so lan goi theo loai (facts / irac)."""

    def __init__(self, hanh_vi, irac=""):
        self.hv, self.irac, self.goi = hanh_vi, irac, {"facts": 0, "irac": 0}

    def generate(self, system, user, json_mode=False, max_tokens=800):
        if json_mode:
            self.goi["facts"] += 1
            return json.dumps(
                {
                    "vai_tro": "ben_kiem_soat",
                    "linh_vuc": "chung",
                    "loai_du_lieu": "co_ban",
                    "hanh_vi": self.hv,
                    "dong_y": "khong_ro",
                    "co_thu_tien": None,
                    "su_kien": [],
                    "cau_hoi_phap_ly": "",
                    "thong_tin_con_thieu": [],
                }
            )
        self.goi["irac"] += 1
        return self.irac

    def describe(self):
        return "gia"


def test_d5_t11_bo_hanh_vi_khong_can_cu():
    f = extract(T11, LLMGia(["mua_ban", "chuyen_xuyen_bien_gioi"]))
    assert "chuyen_xuyen_bien_gioi" not in f["hanh_vi"] and "mua_ban" in f["hanh_vi"]
    assert "bo_hanh_vi_khong_can_cu:chuyen_xuyen_bien_gioi" in f["loi_llm"]


def test_d5_llm_khong_thay_the_duoc_quy_tac():
    f = extract(T11, LLMGia(["chuyen_xuyen_bien_gioi"]))  # LLM bo sot mua_ban + them hanh vi sai
    assert {"mua_ban", "chia_se_cung_cap"} <= set(f["hanh_vi"]) and "chuyen_xuyen_bien_gioi" not in f["hanh_vi"]
    assert f["nguon"]["hanh_vi"] == "quy_tac"


def test_d5_giu_hanh_vi_llm_co_bang_chung():
    assert "chuyen_xuyen_bien_gioi" not in extract_rules(NHAT)["hanh_vi"]  # quy tac bo sot
    f = extract(NHAT, LLMGia(["chuyen_xuyen_bien_gioi"]))
    assert "chuyen_xuyen_bien_gioi" in f["hanh_vi"] and f["nguon"]["hanh_vi"] in ("llm", "quy_tac+llm")
    assert not any(e.startswith("bo_hanh_vi") for e in f["loi_llm"])


def test_d5_bang_chung_rong_hon_quy_tac_va_khong_khop_nham():
    from app.engine.case.case_facts import HANH_VI

    for c in CASES:  # moi hanh vi quy tac trich duoc deu co bang chung
        q = c["cau_hoi"]
        assert all(co_bang_chung(h, q) for h, rx in HANH_VI if rx.search(q.lower()))
    from app.engine.case.case_facts import BANG_CHUNG

    assert set(BANG_CHUNG) == set(SCHEMA["hanh_vi"])
    assert not co_bang_chung("chuyen_xuyen_bien_gioi", "Cửa hàng mỹ phẩm cập nhật số điện thoại khách.")


# ================================================================= Diem 2: tu choi cau ngoai pham vi
from app.engine.case.case_facts import ngoai_pham_vi  # noqa: E402

THAM_DO = Path(__file__).resolve().parent / "cau_tham_do_tu_docx.jsonl"  # port: not in the app repo -> skipped
T27 = "Thủ tục ly hôn đơn phương gồm những bước nào?"


class _Qa:
    """Old CaseQA({"llm": "none", "che_do": "tinh_huong"}) on top of CaseEngine."""

    def __init__(self, engine):
        self.engine, self.cha, self.ids, self.cfg = engine, engine.cha, engine.qa.ids, engine.cfg

    def answer_case(self, question, llm=None):
        return self.engine.answer_case(question, llm=llm)


@pytest.fixture(scope="module")
def qa(engine):
    return _Qa(engine)


def test_d2_t27_tu_choi_khong_goi_llm_irac(qa):
    llm = LLMGia([], irac="VẤN ĐỀ: x")
    r = qa.answer_case(T27, llm=llm)
    assert r["nhan"] == "ngoai_pham_vi" and r["ly_do_tu_choi"] == "ngoai_pham_vi_quy_tac"
    assert llm.goi["irac"] == 0 and r["citations"] == [] and not r["fallback"] and r["check"]["tu_choi"]
    assert r["context"] and r["truy_van"] and "facts" in r  # van giu de go loi


def test_d2_khong_tu_choi_nham_tinh_huong_va_dev():
    """16 tinh huong + 50 cau dev. Du lieu co 2 cau DA GAN NHAN ngoai pham vi (C16 tranh chap dat dai, Q224 Luat giao dich
    dien tu, va 1 cau dev khac) -> khong thuoc tap "khong duoc tu choi"; C16 phai bi tu choi, Q224 duoc phep xu ly tiep (an toan)."""
    dev = [json.loads(x) for x in QA_DEV.read_text(encoding="utf-8").splitlines() if x]
    cau = [(c["id"], c["cau_hoi"]) for c in CASES if c["ket_luan"] != "ngoai_pham_vi"]
    cau += [(d["qid"], d["question"]) for d in dev if d["type"] != "ngoai_pham_vi"]
    assert len(cau) == 63  # 15 tinh huong + 48 cau dev
    nham = [i for i, q in cau if ngoai_pham_vi(q, extract_rules(q))]
    assert not nham, nham
    c16 = next(c["cau_hoi"] for c in CASES if c["id"] == "C16")
    assert ngoai_pham_vi(c16, extract_rules(c16))


def test_d2_khop_khong_dau():
    q = "Muon can cuoc cua nguoi khac de dang ky tai khoan thi bi phat khoang bao nhieu?"
    assert not ngoai_pham_vi(q, extract_rules(q))


@pytest.mark.skipif(not THAM_DO.exists(), reason="bo cau nam trong thu muc .gitignore (data/qa_tu_nhien/)")
def test_d2_khong_tu_choi_nham_cau_tham_do():
    cau = [json.loads(x) for x in THAM_DO.read_text(encoding="utf-8").splitlines() if x]
    nham = [c["id"] for c in cau if c["id"] != "T27" and ngoai_pham_vi(c["cau_hoi"], extract_rules(c["cau_hoi"]))]
    assert len(cau) == 27 and not nham, nham
    assert ngoai_pham_vi(T27, extract_rules(T27))


# ================================================================= Diem 3: luu y hieu luc + muc "Quy dinh" co noi dung
from app.engine.case.irac import REFUSAL_CASE, parse_irac, tu_choi_thuan, validate_irac  # noqa: E402
from app.engine.citation_check import CITE  # noqa: E402


@pytest.fixture(scope="module")
def g_vt():
    from app.engine.citation_check import unit_texts
    from app.engine.graph_api import NxGraph
    from app.engine.passages import load_units

    return NxGraph(), unit_texts(load_units())  # port: corpus and graph from Settings


def test_d3_luu_y_hieu_luc_dat_truoc_irac(qa):
    r = qa.answer_case("Theo Luật An ninh mạng 2018, công ty để lộ dữ liệu khách hàng thì phải làm gì?")
    assert r["luu_y_hieu_luc"].startswith("Lưu ý:") and "hết hiệu lực" in r["luu_y_hieu_luc"]
    assert r["answer"].startswith(r["luu_y_hieu_luc"])
    r2 = qa.answer_case(CASES[0]["cau_hoi"])
    assert r2["luu_y_hieu_luc"] == "" and r2["answer"].startswith("**Vấn đề.**")


def test_d3_khung_du_phong_quy_dinh_co_noi_dung(qa):
    """Ngu canh THAT cua 16 tinh huong (khong LLM -> khung du phong): moi dong Quy dinh >= 30 ky tu ngoai ma."""
    n = 0
    for c in CASES:
        r = qa.answer_case(c["cau_hoi"])
        if r["nhan"] == "ngoai_pham_vi":
            continue
        for line in r["irac"]["quy_dinh"]:
            assert len(CITE.sub("", line).replace("[]", "").strip()) >= 30, (c["id"], line)
            n += 1
    assert n >= 30


T25_RA = f"""VẤN ĐỀ: Doanh nghiệp để lộ thông tin cá nhân của khách hàng phải làm gì?
QUY ĐỊNH:
- [ND330_2026.D4.K1]
- [L91_2025.D23.K1]
ÁP DỤNG:
- Tình tiết: Doanh nghiệp để lộ thông tin → Điều kiện: phải thông báo cho cơ quan chuyên trách bảo vệ dữ liệu cá nhân chậm nhất là 72 giờ [L91_2025.D23.K1] → CHƯA RÕ
KẾT LUẬN: {REFUSAL_CASE} [ND330_2026.D4.K1]. Cần hỏi thêm: Thông tin bị lộ có nhạy cảm không?
NHÃN: ngoai_pham_vi"""


def test_d3_f3_dong_chi_co_ma(g_vt):
    p = parse_irac(
        "VẤN ĐỀ: x\nQUY ĐỊNH:\n- [L91_2025.D23.K1]\nÁP DỤNG:\n- Tình tiết: a → Điều kiện: b [L91_2025.D23.K1]"
        " → CHƯA RÕ\nKẾT LUẬN: c [L91_2025.D23.K1].\nNHÃN: can_them_thong_tin"
    )
    rep = validate_irac(p, {"L91_2025.D23.K1"}, *g_vt)
    assert ("F3", 1, "[L91_2025.D23.K1]") in rep["dinh_dang"] and not rep["dat"]


def test_d3_t25_tu_choi_lan_lon_khong_duoc_mien_kiem_tra(g_vt):
    p = parse_irac(T25_RA)
    assert not tu_choi_thuan(p)
    rep = validate_irac(p, {"ND330_2026.D4.K1", "L91_2025.D23.K1"}, *g_vt)
    assert not rep["tu_choi"] and not rep["dat"] and sum(f[0] == "F3" for f in rep["dinh_dang"]) == 2


def test_d3_tu_choi_thuan_van_hop_le():
    p = parse_irac(
        f"VẤN ĐỀ: Thủ tục ly hôn?\nQUY ĐỊNH:\n- {REFUSAL_CASE} [ND333_2026.D13.K4.Pe]\nÁP DỤNG:\n- {REFUSAL_CASE}\n"
        f"KẾT LUẬN: {REFUSAL_CASE}\nNHÃN: ngoai_pham_vi"
    )
    assert tu_choi_thuan(p) and validate_irac(p, set(), None, {})["dat"]
    k = irac_khung("Câu hỏi?", {}, [], {})
    assert tu_choi_thuan(k)


# ================================================================= Diem 4: dinh kem ND330 D7.K1 (muc phat ca nhan / to chuc)
from app.engine.case.case_query import dinh_kem_muc_phat, thuoc_chuong_phat  # noqa: E402


def _ctx(*ids):
    return [{"id": i, "nguon": "tang1", "truy_van": "cau_goc", "ly_do": None} for i in ids]


def test_d4_dinh_kem_khi_co_chuong_ii_nd330(qa):
    out = dinh_kem_muc_phat(_ctx("L91_2025.D9.K4", "ND330_2026.D49.K2"), qa.cha, qa.ids)
    assert out[-1] == {"id": "ND330_2026.D7.K1", "nguon": "dinh_kem", "truy_van": "quy_tac_muc_phat", "ly_do": None}
    assert len(out) == 3
    assert thuoc_chuong_phat("ND330_2026.D53.K3.Pa", qa.cha)  # Diem: di qua Khoan, Dieu -> Muc
    assert thuoc_chuong_phat("ND330_2026.D13.K1", qa.cha)  # Muc 1-5 (an ninh mang)


def test_d4_khong_dinh_kem_khi_khong_co_hoac_da_co(qa):
    for ids in [
        ("L91_2025.D9.K4", "L91_2025.D23.K1"),
        ("ND330_2026.D4.K1", "ND330_2026.D81.K3"),
        ("ND330_2026.D49.K2", "ND330_2026.D7.K1"),
    ]:
        assert dinh_kem_muc_phat(_ctx(*ids), qa.cha, qa.ids) == _ctx(*ids)


def test_d4_duong_ong_dinh_kem_va_cho_phep_trich(qa):
    r = qa.answer_case(CASES[0]["cau_hoi"])  # C01: ban du lieu, hoi muc phat
    ids = [c["id"] for c in r["context"]]
    assert any(thuoc_chuong_phat(i, qa.cha) for i in ids[:-1])  # C01 keo ND330 D49.K2 (Muc 6)
    assert ids[-1] == "ND330_2026.D7.K1" and r["context"][-1]["nguon"] == "dinh_kem" and ids.count(ids[-1]) == 1
    assert sum(c["nguon"] != "dinh_kem" for c in r["context"]) <= qa.cfg["m_case"] + qa.cfg["e_case"]


def test_d4_cau_mot_phan_hai_khong_bi_e4(g_vt):
    from app.engine.citation_check import check

    s = "Cá nhân vi phạm bị phạt bằng một phần hai mức trên [ND330_2026.D7.K1]."
    rep = check(s, {"ND330_2026.D7.K1"}, *g_vt)
    assert not any(e[0] == "E4" for e in rep["loi"]), rep["loi"]
    p = parse_irac(
        "VẤN ĐỀ: Mức phạt?\nQUY ĐỊNH:\n- Mục 6 Chương II quy định mức phạt tiền áp dụng đối với tổ chức; cá "
        "nhân bằng một phần hai [ND330_2026.D7.K1]\nÁP DỤNG:\n- Tình tiết: cá nhân vi phạm → Điều kiện: mức "
        "phạt tiền được áp dụng với cá nhân bằng một phần hai lần mức phạt tiền áp dụng đối với tổ chức "
        f"[ND330_2026.D7.K1] → ĐÁP ỨNG\nKẾT LUẬN: {s}\nNHÃN: phai_thuc_hien"
    )
    rep = validate_irac(p, {"ND330_2026.D7.K1"}, *g_vt)
    assert not any(e[0] == "E4" for e in rep["loi"]), rep["loi"]


def test_d4_prompt_irac_co_quy_tac_muc_phat():
    import hashlib

    from app.engine.case.irac import SYSTEM_IRAC

    assert "[ND330_2026.D7.K1]" in SYSTEM_IRAC and "một phần hai" in SYSTEM_IRAC
    assert hashlib.sha1(SYSTEM_IRAC.encode("utf-8")).hexdigest()[:12] != "232b4aa72927"
