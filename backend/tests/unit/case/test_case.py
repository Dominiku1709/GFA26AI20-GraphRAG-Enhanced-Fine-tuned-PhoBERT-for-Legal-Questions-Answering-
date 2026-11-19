# ruff: noqa: E501  -- ported from the research repo: long legal-text literals kept verbatim
"""Test Chuong 20B: dinh tuyen, trich tinh tiet, truy van theo van de, IRAC, adapter LLM (server gia lap), duong ong.
Ban tich hop vao repo nhom (09/11/2026): test backend OllamaLLM/OpenAICompatLLM cua 20B thay bang test adapter TeamLLM
(boc call() cua nhom); them test hoi quy: nhanh tra cuu cua CaseQA GIONG HET LegalQA (he P).
Port C2.4 (research a09a0c2): imports from app.engine; CaseQA -> CaseEngine with a fresh MockLLM per question;
the two routing tests became one test that the shared LegalQA answers the same before and after a case question."""

import json
import threading
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app.engine.case.case_facts import extract, extract_rules, is_case, validate_facts
from app.engine.case.case_query import build_queries, context_recall
from app.engine.case.irac import parse_irac
from app.engine.llm_backends import LLMError, MockLLM, TeamLLM, call, get_llm, parse_json
from tests.unit.case.samples import MOCK_LLM, case_question, mock_llm

BAN_DU_LIEU = (
    "Công ty bán lẻ của tôi đã bán danh sách số điện thoại khách hàng cho một công ty bảo hiểm đối tác với giá "
    "50 triệu đồng, không hỏi ý kiến khách hàng. Công ty có vi phạm không và có thể bị phạt tối đa bao nhiêu?"
)


def test_dinh_tuyen():
    assert is_case(BAN_DU_LIEU)
    assert not is_case("Dữ liệu cá nhân nhạy cảm là gì?")
    assert not is_case("Bị lộ dữ liệu khách hàng thì phải báo cho ai trong bao lâu?")


def test_trich_tinh_tiet_quy_tac():
    f = extract_rules(BAN_DU_LIEU)
    assert f["vai_tro"] == "ben_kiem_soat" and f["dong_y"] == "khong" and f["co_thu_tien"] is True
    assert {"mua_ban", "chia_se_cung_cap"} <= set(f["hanh_vi"])


def test_kiem_tra_schema_va_hop_nhat():
    facts, errs = validate_facts(
        {
            "vai_tro": "ben_kiem_soat",
            "linh_vuc": "nhan_su",
            "loai_du_lieu": "co_ban",
            "hanh_vi": ["giam_sat", "theo_doi"],
            "dong_y": "không",
            "co_thu_tien": "null",
        }
    )
    assert "linh_vuc" not in facts and "dong_y" not in facts and facts["hanh_vi"] == ["giam_sat"]
    assert facts["co_thu_tien"] is None and len(errs) == 3
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1} and parse_json('Đây là JSON: {"a": 2} nhé') == {"a": 2}


def test_truy_van_theo_van_de():
    labs = [lab for lab, _ in build_queries(extract_rules(BAN_DU_LIEU), BAN_DU_LIEU)]
    assert labs[0] == "cau_goc" and "hanh_vi:mua_ban" in labs and "che_tai:mua_ban" in labs and "dong_y:khong" in labs
    kids = {"L.D1.K1": [{"id": "L.D1.K1.Pa"}, {"id": "L.D1.K1.Pb"}]}
    assert context_recall(["L.D1.K1"], ["L.D1.K1.Pb"]) == 0.0
    assert context_recall(["L.D1.K1"], ["L.D1.K1.Pb"], kids) == 1.0


def test_tach_irac():
    p = parse_irac(
        "**VẤN ĐỀ:** A?\nQUY ĐỊNH:\n- Quy định X [L91_2025.D9.K4.Pd]\nÁP DỤNG:\n"
        "- Tình tiết: khách im lặng → Điều kiện: im lặng không là đồng ý [L91_2025.D9.K4.Pd] → KHÔNG ĐÁP ỨNG\n"
        "- Tình tiết: chưa biết → Điều kiện: Y [L91_2025.D28.K3] -> CHƯA RÕ\n"
        "KẾT LUẬN: Vi phạm [L91_2025.D9.K4.Pd]. Cần hỏi thêm: Khách có đồng ý bằng cách khác không?\nNHÃN: vi_pham"
    )
    assert p["thieu_muc"] == [] and p["nhan"] == "vi_pham" and len(p["quy_dinh"]) == 1
    assert [i["danh_gia"] for i in p["ap_dung_items"]] == ["KHÔNG ĐÁP ỨNG", "CHƯA RÕ"]
    assert p["hoi_lai"] == ["Khách có đồng ý bằng cách khác không?"]
    assert parse_irac("Công ty vi phạm.\nNHÃN: vi_pham")["thieu_muc"] == ["van_de", "quy_dinh", "ap_dung", "ket_luan"]


class _Fake(BaseHTTPRequestHandler):
    seen = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _Fake.seen.append((self.path, body, self.headers.get("Authorization")))
        if self.path == "/api/chat":
            out = {
                "model": body["model"],
                "message": {"role": "assistant", "content": "<think>nghĩ...</think>Hà Nội"},
                "prompt_eval_count": 12,
                "eval_count": 3,
                "done_reason": "stop",
            }
        else:
            out = {"choices": [{"message": {"role": "assistant", "content": '{"ok": true}'}}]}
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


@pytest.fixture()
def server():
    srv = HTTPServer(("127.0.0.1", 0), _Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    _Fake.seen.clear()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


def test_adapter_ollama_giu_tham_so_nhom(server, monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", server)
    llm = TeamLLM("ollama:qwen3.5:4b")
    assert llm.generate("sys", "Thủ đô?", json_mode=True, max_tokens=50) == "Hà Nội"  # bo <think>
    path, body, _ = _Fake.seen[-1]
    assert path == "/api/chat" and body["format"] == "json" and body["think"] is False and body["stream"] is False
    o = body["options"]
    assert (
        o["presence_penalty"] == 0.0 and o["repeat_penalty"] == 1.0 and o["temperature"] == 0 and o["num_predict"] == 50
    )
    assert llm.usage["in_tok"] == 12 and llm.usage["out_tok"] == 3 and len(llm.usage["lan_goi"]) == 1


def test_call_cu_khong_doi(server, monkeypatch):
    """Nhanh tra cuu (Ch.19-21) goi call() khong co json_mode -> KHONG gui 'format' (hanh vi da chot)."""
    monkeypatch.setenv("OLLAMA_HOST", server)
    r = call("ollama:qwen3.5:4b", "sys", "u", 600)
    assert r["text"] == "Hà Nội" and "format" not in _Fake.seen[-1][1]


def test_adapter_loi_ket_noi_thanh_LLMError(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:9")  # cong khong co may chu
    monkeypatch.setenv("OLLAMA_TIMEOUT", "2")
    with pytest.raises(LLMError):
        TeamLLM("ollama:qwen3.5:4b").generate("s", "u")


def test_get_llm():
    assert get_llm("none") is None and get_llm(None) is None
    # port: get_llm("mock") reads the research path data/cases/ (MockLLM is test-only in the app, PRD 8.7.3)
    m = get_llm({"model": "ollama:qwen2.5:7b-instruct", "pilot": True})
    assert m.pilot and m.describe() == "ollama:qwen2.5:7b-instruct (pilot)"
    with pytest.raises(ValueError):
        get_llm("qwen3.5:4b")  # thieu "<cong>:"


def test_mock_sinh_lai_lan_2():
    m = MockLLM(MOCK_LLM)
    sys_irac = "... VẤN ĐỀ ..."
    a1 = m.generate(sys_irac, "CÂU HỎI: Hệ thống bị tin tặc tấn công")
    a2 = m.generate(sys_irac, "CÂU HỎI: Hệ thống bị tin tặc tấn công")
    assert "48 giờ" in a1 and "72 giờ" in a2
    assert m.generate(sys_irac, "câu không có trong giả lập") == ""


class _Qa:
    """Old CaseQA({"llm": "mock"}).answer(question) on top of CaseEngine."""

    def __init__(self, engine):
        self.engine = engine

    def answer(self, question):
        return self.engine.answer_case(question, llm=mock_llm())


@pytest.fixture(scope="module")
def qa(engine):
    return _Qa(engine)


_q = case_question


def test_duong_ong_dat_ngay(qa):
    r = qa.answer(_q("C02"))
    assert r["che_do"] == "tinh_huong" and r["nhan"] == "vi_pham" and r["tries"] == 1 and not r["fallback"]
    assert "L91_2025.D9.K4.Pd" in r["check"]["trich_dan"]


def test_duong_ong_bat_sai_so_va_sinh_lai(qa):
    """Repo nhom (12 van ban): lan 1 (gia lap "48 giờ") bi bat E4 -> sinh lai. Lan 2 cua gia lap trich D23.K3.Pa, nhung
    tren corpus 12 van ban tang 1 BM25 khong keo D23.K3 vao ngu canh -> E2 -> du phong. Ban 20B (chi Luat 91) thi lan 2
    dat. Day la khac biet do corpus (cau tra loi gia lap viet cho ngu canh cua 20B), khong phai loi tich hop."""
    r = qa.answer(_q("C03"))
    assert r["tries"] == 2 and "48 giờ" not in r["answer"]
    last = r["check"].get("lan_cuoi_llm") or r["check"]
    assert all(e[0] != "E4" for e in last["loi"])  # lan 2 da sua con so


def test_duong_ong_hoi_lai_va_du_phong(qa):
    r = qa.answer(_q("C10"))
    assert r["nhan"] == "can_them_thong_tin" and r["hoi_lai"]
    assert any(c["id"].startswith("L91_2025.D19.K1") for c in r["citations"])  # ngoai le keo tu do thi
    r = qa.answer(_q("C05"))
    assert r["fallback"] and r["nhan"] == "khong_ket_luan" and r["tries"] == 2
    assert r["facts"]["nguon"]["linh_vuc"] == "quy_tac"  # LLM tra gia tri ngoai tap


def test_tra_cuu_giong_het_legalqa(qa, engine):
    """Hoi quy: CaseQA khong duoc lam doi nhanh tra cuu (ban goc 20B ghi de _generate -> crash / doi cau tra loi).
    Port: no routing (D23); the LegalQA shared with CaseEngine answers the same before and after a case question."""
    base, today = engine.qa, date(2026, 11, 9)
    qs = ("Bị lộ dữ liệu khách hàng thì phải báo cho ai trong bao lâu?", "Dữ liệu cá nhân nhạy cảm là gì?")
    before = [base.answer(q, generator="extractive", today=today) for q in qs]
    qa.answer(_q("C10"))
    after = [base.answer(q, generator="extractive", today=today) for q in qs]
    for a, b in zip(before, after, strict=True):
        assert a["answer"] == b["answer"] and a["context"] == b["context"] and a["trang_thai"] == b["trang_thai"]


def test_extract_khong_llm():
    f = extract(BAN_DU_LIEU, None)
    assert set(f["nguon"].values()) == {"quy_tac"} and f["loi_llm"] == []


# ------------------------------------------------- S2 (09/11/2026): kiem tra IRAC phuong an A - chi kiem phan "Dieu kien"
from app.engine.case.irac import ap_dung_body, irac_khung, validate_irac  # noqa: E402
from app.engine.citation_check import check, unit_texts  # noqa: E402
from app.engine.graph_api import NxGraph  # noqa: E402
from app.engine.passages import load_units  # noqa: E402

_VT, _G = unit_texts(load_units()), NxGraph()  # port: corpus and graph from Settings
_CTX = {"L91_2025.D26.K2", "L91_2025.D23.K1"}
_DK26 = (
    "cơ quan, tổ chức, cá nhân hoạt động trong lĩnh vực sức khỏe không cung cấp dữ liệu cá nhân cho tổ chức "
    "cung cấp dịch vụ bảo hiểm nhân thọ, trừ trường hợp có yêu cầu bằng văn bản của chủ thể dữ liệu cá nhân"
)
_TT = "Phòng khám tư Minh An gửi toàn bộ hồ sơ khám bệnh của bệnh nhân cho Công ty bảo hiểm nhân thọ Phú Hưng"


def _irac(ap_lines, nhan="vi_pham"):
    return (
        "VẤN ĐỀ: Phòng khám có được cung cấp hồ sơ cho công ty bảo hiểm không?\n"
        f"QUY ĐỊNH:\n- {_DK26} [L91_2025.D26.K2]\nÁP DỤNG:\n"
        + "\n".join(f"- {x}" for x in ap_lines)
        + f"\nKẾT LUẬN: Phòng khám không được cung cấp dữ liệu cá nhân cho tổ chức cung cấp dịch vụ bảo hiểm nhân thọ, "
        f"trừ trường hợp có yêu cầu bằng văn bản của chủ thể dữ liệu cá nhân [L91_2025.D26.K2].\nNHÃN: {nhan}"
    )


_TT_DAI = (
    "Phòng khám tư Minh An ở quận 3 mỗi tháng gửi danh sách bệnh nhân, chẩn đoán, đơn thuốc và kết quả xét nghiệm "
    "qua email cho nhân viên kinh doanh của đối tác"
)


def test_s2_tinh_tiet_khong_bi_bao_loi_nham():
    """2 kieu bao nham khi kiem CA dong (do tren corpus that): Tinh tiet dai + Dieu kien ngan -> E6; Tinh tiet nhac
    co quan khong co trong doan luat -> E7. Phuong an A: ca hai deu dat."""
    for tt, dk, loi in (
        (_TT_DAI, "không cung cấp cho bên bảo hiểm nhân thọ", "E6"),
        ("Phòng khám gửi hồ sơ theo đề nghị miệng của cán bộ Bộ Công an", _DK26, "E7"),
    ):
        line = f"Tình tiết: {tt} → Điều kiện: {dk} [L91_2025.D26.K2] → KHÔNG ĐÁP ỨNG"
        cu = check(line.rsplit(" → ", 1)[0], _CTX, _G, _VT)  # cach cu: kiem ca dong
        assert loi in {e[0] for e in cu["loi"]}, (loi, cu["loi"])
        p = parse_irac(_irac([line]))
        assert ap_dung_body(p["ap_dung_items"][0])[1] == "dieu_kien"
        rep = validate_irac(p, _CTX, _G, _VT)
        assert rep["dat"], rep


def test_s2_gioi_han_E5_dien_dat_lai():
    """GIOI HAN DA BIET (chua xu ly - can nhom quyet): E5 (phu dinh) bao loi khi LLM dien dat lai "trừ trường hợp có yêu
    cầu bằng văn bản" thanh "không có yêu cầu bằng văn bản" - y nghia tuong duong. Phuong an A khong giai quyet duoc vi
    nam ngay trong phan Dieu kien. Test nay ghi lai hanh vi hien tai; neu sua thi cap nhat."""
    dk = "không cung cấp cho tổ chức bảo hiểm nhân thọ nếu không có yêu cầu bằng văn bản của chủ thể dữ liệu"
    p = parse_irac(_irac([f"Tình tiết: {_TT} → Điều kiện: {dk} [L91_2025.D26.K2] → KHÔNG ĐÁP ỨNG"]))
    assert any(e[0] == "E5" and e[1] == "ap_dung" for e in validate_irac(p, _CTX, _G, _VT)["loi"])


def test_s2_van_bat_sai_so_trong_dieu_kien():
    dk = _DK26 + ", phải thông báo trong 48 giờ"
    p = parse_irac(_irac([f"Tình tiết: {_TT} → Điều kiện: {dk} [L91_2025.D26.K2] → KHÔNG ĐÁP ỨNG"]))
    assert any(e[0] == "E4" and e[1] == "ap_dung" for e in validate_irac(p, _CTX, _G, _VT)["loi"])


def test_s2_ma_nam_o_tinh_tiet_van_bi_kiem():
    for ma, loi in (("L91_2025.D99.K1", "E1"), ("L91_2025.D9.K4", "E2")):  # ma bia / ma ngoai ngu canh
        p = parse_irac(_irac([f"Tình tiết: {_TT} [{ma}] → Điều kiện: {_DK26} [L91_2025.D26.K2] → KHÔNG ĐÁP ỨNG"]))
        assert any(e[0] == loi and e[2] == ma for e in validate_irac(p, _CTX, _G, _VT)["loi"]), ma


def test_s2_dong_sai_dang_kiem_ca_dong():
    p = parse_irac(_irac([f"{_TT}, không đúng điều kiện [L91_2025.D26.K2]"]))
    rep = validate_irac(p, _CTX, _G, _VT)
    assert any(f[0] == "F4" for f in rep["dinh_dang"]) and not rep["dat"]
    assert ap_dung_body(p["ap_dung_items"][0])[1] == "ca_dong"


def test_s2_khung_du_phong_dat_va_llm_khong_gia_mao_duoc():
    ctx = [{"id": "L91_2025.D26.K2"}, {"id": "L91_2025.D23.K1"}]
    facts = {"vai_tro": "ben_kiem_soat", "hanh_vi": ["chia_se_cung_cap"], "dong_y": "khong_ro"}
    k = irac_khung("Phòng khám tư cung cấp hồ sơ cho công ty bảo hiểm?", facts, ctx, _VT)
    rep = validate_irac(k, _CTX, _G, _VT)
    assert rep["dat"] and not rep["loi"], rep  # truoc S2: E6 o dong AP DUNG
    k2 = dict(k, quy_dinh=k["quy_dinh"] + ["Mã bịa [L91_2025.D99.K1]"])
    assert any(e[0] == "E1" for e in validate_irac(k2, _CTX, _G, _VT)["loi"])  # khung van kiem ma
    assert "khung" not in parse_irac(_irac([f"Tình tiết: x → Điều kiện: {_DK26} [L91_2025.D26.K2] → CHƯA RÕ"]))


def test_s2_canh_bao_kl1():
    p = parse_irac(_irac([f"Tình tiết: chưa rõ → Điều kiện: {_DK26} [L91_2025.D26.K2] → CHƯA RÕ"]))
    w = validate_irac(p, _CTX, _G, _VT)["canh_bao"]
    assert any(x[0] == "KL1" for x in w) and not any(x[0] == "K1" for x in w)


def test_s2_duong_ong_du_phong_qua_kiem_tra(qa):
    r = qa.answer(_q("C03"))  # C03 tren corpus 12 van ban -> du phong (xem test o tren)
    assert r["fallback"] and r["check"]["dat"], r["check"]
