# -*- coding: utf-8 -*-
"""
case_facts.py - BUOC 1: trich tinh tiet cua mot tinh huong thanh JSON co cau truc (Chuong 20B).

  SCHEMA               : 6 truong co tap gia tri dong (enum) + 3 truong tu do
  is_case(q)           : cau hoi la TINH HUONG (ke su viec, hoi dung/sai) hay TRA CUU (hoi mot quy dinh)?
  extract_rules(q)     : trich bang quy tac tu khoa - chay khong can LLM, dung lam baseline va du phong
  extract_llm(q, llm)  : trich bang LLM (json_mode) -> kiem tra schema -> tra ve (facts, loi)
  extract(q, llm)      : hop nhat: truong enum nao LLM tra hop le thi lay LLM, nguoc lai lay quy tac; ghi nguon tung truong.
                         S6: hanh_vi = quy tac U (hanh vi LLM co bang chung trong cau hoi, BANG_CHUNG); hanh vi LLM bi
                         loai ghi vao loi_llm "bo_hanh_vi_khong_can_cu:<ma>"
  NHAN_VN, nhan_vn()   : S6 - nhan tieng Viet cho moi gia tri SCHEMA (khong lo ma enum ra giao dien / prompt)

Vi sao can buoc nay: "Cong ty toi ban danh sach SDT cho doi tac 50 trieu, khong hoi khach" chua 4 tinh tiet quyet dinh
ket qua (ai lam, du lieu loai gi, hanh vi gi, co dong y khong, co thu tien khong). Neu dua nguyen cau vao truy hoi,
BM25 chi bat duoc tu "khach hang", "doi tac"... va bo sot dieu ve MUA BAN. Tinh tiet co cau truc giup (1) sinh truy van
dung cho tung van de (Buoc 2) va (2) buoc LLM doi chieu TUNG tinh tiet voi TUNG dieu kien (Buoc 3).
"""
import json
import re
import sys
from pathlib import Path

# Pha A (PRD 8.7.2): package-relative imports instead of sys.path
from ..llm_backends import LLMError, parse_json  # noqa: E402
from ..text_norm import normalize_text  # noqa: E402

SCHEMA = {
    "vai_tro": ["ben_kiem_soat", "ben_xu_ly", "ben_thu_ba", "co_quan_nha_nuoc", "chu_the_du_lieu", "khong_ro"],
    "linh_vuc": ["chung", "quang_cao", "lao_dong", "tuyen_dung", "suc_khoe_bao_hiem", "tai_chinh_ngan_hang",
                 "mang_xa_hoi", "dien_toan_dam_may", "tre_em", "khac"],
    "loai_du_lieu": ["co_ban", "nhay_cam", "tre_em", "sinh_trac_hoc", "vi_tri", "khong_ro"],
    "hanh_vi": ["thu_thap", "chia_se_cung_cap", "mua_ban", "chuyen_xuyen_bien_gioi", "lo_lot", "quang_cao", "xoa_huy",
                "tu_choi_yeu_cau", "giam_sat", "luu_tru", "rut_lai_dong_y", "cham_diem_tin_dung", "xac_thuc_giay_to",
                "cong_khai"],
    "dong_y": ["co", "khong", "im_lang", "rut_lai", "khong_ro"],
    "co_thu_tien": [True, False, None],
}
ENUM_FIELDS = ["vai_tro", "linh_vuc", "loai_du_lieu", "dong_y", "co_thu_tien"]

# S6 diem 1: BANG NHAN TIENG VIET DUY NHAT cho moi gia tri SCHEMA (irac.py, app.py, facts_text dung chung).
# Ma enum chi dung NOI BO (validate, log, truy van); KHONG hien cho nguoi dung va KHONG dua vao prompt IRAC.
# Gia tri trung giua cac truong (quang_cao, tre_em, khong_ro) dung chung mot nhan doc duoc o moi truong.
NHAN_VN = {
    # vai_tro
    "ben_kiem_soat": "bên kiểm soát dữ liệu", "ben_xu_ly": "bên xử lý dữ liệu", "ben_thu_ba": "bên thứ ba",
    "co_quan_nha_nuoc": "cơ quan nhà nước", "chu_the_du_lieu": "chủ thể dữ liệu", "khong_ro": "(chưa rõ)",
    # linh_vuc
    "chung": "chung", "quang_cao": "dùng dữ liệu để quảng cáo", "lao_dong": "lao động", "tuyen_dung": "tuyển dụng",
    "suc_khoe_bao_hiem": "sức khỏe, bảo hiểm", "tai_chinh_ngan_hang": "tài chính, ngân hàng",
    "mang_xa_hoi": "mạng xã hội", "dien_toan_dam_may": "điện toán đám mây", "tre_em": "trẻ em", "khac": "khác",
    # loai_du_lieu
    "co_ban": "dữ liệu cá nhân cơ bản", "nhay_cam": "dữ liệu cá nhân nhạy cảm", "sinh_trac_hoc": "dữ liệu sinh trắc học",
    "vi_tri": "dữ liệu vị trí",
    # hanh_vi
    "thu_thap": "thu thập dữ liệu", "chia_se_cung_cap": "chia sẻ/cung cấp cho bên khác", "mua_ban": "mua bán dữ liệu",
    "chuyen_xuyen_bien_gioi": "chuyển dữ liệu ra nước ngoài", "lo_lot": "để lộ, rò rỉ dữ liệu",
    "xoa_huy": "xóa, hủy dữ liệu", "tu_choi_yeu_cau": "từ chối yêu cầu của chủ thể dữ liệu",
    "giam_sat": "theo dõi, giám sát", "luu_tru": "lưu trữ dữ liệu", "rut_lai_dong_y": "rút lại sự đồng ý",
    "cham_diem_tin_dung": "chấm điểm tín dụng", "xac_thuc_giay_to": "dùng giấy tờ tùy thân để xác thực",
    "cong_khai": "công khai dữ liệu",
    # dong_y
    "co": "có", "khong": "không", "im_lang": "im lặng/không phản hồi", "rut_lai": "đã rút lại",
}
_NHAN_BOOL = {True: "có", False: "không", None: "(chưa rõ)"}       # co_thu_tien


def nhan_vn(v):
    """Ma enum -> nhan tieng Viet. Gia tri la -> thay '_' bang khoang trang (khong bao gio lo ma snake_case)."""
    if v is None or isinstance(v, bool):
        return _NHAN_BOOL[v]
    return NHAN_VN.get(v, str(v).replace("_", " "))


def nhan_vn_list(vs, rong="(chưa xác định)"):
    return ", ".join(nhan_vn(v) for v in (vs or [])) or rong
FREE_FIELDS = ["su_kien", "cau_hoi_phap_ly", "thong_tin_con_thieu"]

# ---------------------------------------------------------------- nhan dien cau hoi tinh huong
CASE_ASK = re.compile(r"có vi phạm|có được không|có đúng|có sai|như vậy có|làm vậy có|vậy có được|phải làm gì|"
                      r"có bị phạt|bị phạt .* bao nhiêu|có hợp pháp|đúng luật|đúng quy định|nên kiện|có phải .* không\?$")
NARRATIVE = re.compile(r"\b(tôi|chúng tôi|em|mình)\b|công ty .* (đã|vẫn|bị|cài|lưu|gửi|dùng|chia sẻ|bán)|"
                       r"\b(đã|vẫn|nhưng|sau đó|coi như|bắt)\b")


def is_case(question):
    """Quy tac: hoi dung/sai/phai lam gi + co ke su viec (>= 15 tu, hoac >= 2 dau hieu ke chuyen), hoac rat dai (>= 30 tu)."""
    q = normalize_text(question, lower=True)
    n = len(q.split())
    ask = bool(CASE_ASK.search(q))
    story = len(NARRATIVE.findall(q))
    return (ask and (n >= 15 or story >= 2)) or n >= 30


# ---------------------------------------------------------------- trich bang quy tac
R = lambda p: re.compile(p)
RULES = {
    "vai_tro": [("ben_xu_ly", R(r"bên xử lý|nhận (dữ liệu|xử lý) theo hợp đồng|được thuê xử lý|gia công dữ liệu")),
                ("co_quan_nha_nuoc", R(r"^(ủy ban|ubnd|cơ quan nhà nước|sở |bộ )")),
                ("ben_kiem_soat", R(r"công ty|doanh nghiệp|ngân hàng|ứng dụng|\bapp\b|shop|cửa hàng|phòng khám|bệnh viện|"
                                    r"mạng xã hội|startup|hộ kinh doanh|trường|nhà trường|cơ sở"))],
    "linh_vuc": [("tuyen_dung", R(r"ứng viên|tuyển dụng|phỏng vấn|\bcv\b")),
                 ("lao_dong", R(r"nhân viên|người lao động|nhân sự")),
                 ("suc_khoe_bao_hiem", R(r"khám bệnh|bệnh án|bệnh nhân|phòng khám|bệnh viện|sức khỏe|bảo hiểm")),
                 ("tai_chinh_ngan_hang", R(r"ngân hàng|tín dụng|tài khoản ngân hàng|ví điện tử")),
                 ("mang_xa_hoi", R(r"mạng xã hội|facebook|tiktok|zalo")),
                 ("tre_em", R(r"trẻ em|học sinh|con tôi|dưới \d+ tuổi")),
                 ("quang_cao", R(r"quảng cáo|tiếp thị|marketing")),
                 ("dien_toan_dam_may", R(r"đám mây|cloud|máy chủ .*(nước ngoài|singapore|mỹ)"))],
    "loai_du_lieu": [("sinh_trac_hoc", R(r"vân tay|khuôn mặt|mống mắt|sinh trắc")),
                     ("tre_em", R(r"trẻ em|học sinh|dưới \d+ tuổi")),
                     ("vi_tri", R(r"vị trí|định vị|gps")),
                     ("nhay_cam", R(r"sức khỏe|khám bệnh|bệnh án|bệnh nhân|tín dụng|tài khoản ngân hàng|tôn giáo|chính trị|"
                                    r"tiền án|xu hướng tính dục")),
                     ("co_ban", R(r"họ tên|số điện thoại|địa chỉ|email|dữ liệu|thông tin|hồ sơ|\bcv\b|căn cước"))],
    "dong_y": [("im_lang", R(r"không trả lời|không phản hồi|im lặng|coi như .*đồng ý")),
               ("rut_lai", R(r"rút lại")),
               ("khong", R(r"không hỏi|chưa hỏi|không xin phép|không thông báo|chưa được .*đồng ý|không đồng ý|"
                           r"không có thỏa thuận|yêu cầu ngừng|tự ý")),
               ("co", R(r"đã đồng ý|được .* đồng ý|có sự đồng ý"))],
}
HANH_VI = [
    ("mua_ban", R(r"\bđã bán\b|\bbán (danh sách|dữ liệu|thông tin)|mua bán|mua lại dữ liệu|với giá")),
    ("chia_se_cung_cap", R(r"chia sẻ|cung cấp .*cho|chuyển .*cho (một |các )?(công ty|đối tác|bên)|\bbán (danh sách|dữ liệu)")),
    ("chuyen_xuyen_bien_gioi", R(r"nước ngoài|singapore|xuyên biên giới|ra nước|máy chủ .*đặt (tại|ở)")),
    ("lo_lot", R(r"\blộ\b|rò rỉ|tin tặc|hacker|bị tấn công|mất dữ liệu")),
    ("quang_cao", R(r"quảng cáo|tiếp thị")),
    ("xoa_huy", R(r"\bxóa\b|\bhủy\b")),
    ("tu_choi_yeu_cau", R(r"từ chối")),
    ("giam_sat", R(r"theo dõi|giám sát|camera|ghi lại thao tác|định vị")),
    ("thu_thap", R(r"thu thập|tải .*lên|yêu cầu cung cấp|bắt (người dùng|khách)")),
    ("luu_tru", R(r"\blưu\b|giữ lại")),
    ("rut_lai_dong_y", R(r"rút lại")),
    ("cham_diem_tin_dung", R(r"chấm điểm|xếp hạng tín dụng")),
    ("xac_thuc_giay_to", R(r"(căn cước|cccd|cmnd|giấy tờ tùy thân).*xác thực|xác thực.*(căn cước|cccd|giấy tờ)")),
    ("cong_khai", R(r"công khai|đăng (lên|tải)")),
]
# S6 diem 5: BANG CHUNG cho hanh vi do LLM tra. RONG HON HANH_VI (quy tac) de LLM van co ich voi cach dien dat ma quy tac
# bo sot, nhung hanh vi LLM tra ma cau hoi KHONG co dau hieu nao thi bi loai (vd T11 hoi mua ban -> LLM them
# chuyen_xuyen_bien_gioi). Tu khoa la tu vung chung, KHONG viet theo tung cau (R5); khong chon tu T02/T06/T19/T24 (R6).
_NUOC_NGOAI = (r"nước ngoài|nước khác|xuyên biên giới|ra nước|ngoài lãnh thổ|ngoài việt nam|quốc tế|hải ngoại|"
               r"máy chủ .*(ở|tại|đặt)|(nước|ở|tại|sang|bên) (mỹ|úc|anh|pháp|đức|nga|lào)\b|"
               r"\b(hoa kỳ|nhật bản|hàn quốc|trung quốc|singapore|thái lan|ấn độ|vương quốc anh|châu âu|eu|hồng kông|"
               r"đài loan|malaysia|indonesia|campuchia|canada|tokyo|seoul|bắc kinh|thượng hải|new york|london|paris|"
               r"sydney|bangkok)\b")
BANG_CHUNG = {
    "thu_thap": r"thu thập|thu lại|lấy (thông tin|dữ liệu|số)|yêu cầu .*cung cấp|bắt .*(cung cấp|khai|nộp|chụp)|đăng ký|"
                r"điền|khai báo|nộp|chụp|quét|ghi âm|ghi hình|tích điểm|lưu (lại )?số|xin (thông tin|số)",
    "chia_se_cung_cap": r"chia sẻ|cung cấp|chuyển (giao|cho|sang)|gửi .*cho|\bbán\b|trao đổi|đưa (cho|sang)|tiết lộ|"
                        r"bên thứ ba|đối tác|công ty khác",
    "mua_ban": r"\bmua\b|\bbán\b|mua bán|với giá|thu tiền|trả tiền|đổi lấy",
    "chuyen_xuyen_bien_gioi": _NUOC_NGOAI,
    "lo_lot": r"\blộ\b|rò rỉ|tin tặc|hacker|tấn công|\bhack|mất (dữ liệu|thông tin)|đánh cắp|xâm nhập|lọt ra|phát tán|"
              r"rơi vào tay|sự cố",
    "quang_cao": r"quảng cáo|tiếp thị|marketing|khuyến mãi|spam|chào hàng|telesale|gửi tin nhắn",
    "xoa_huy": r"\bxóa\b|\bxoá\b|\bhủy\b|\bhuỷ\b|tiêu hủy|loại bỏ",
    "tu_choi_yeu_cau": r"từ chối|không (chịu|thực hiện|đáp ứng|trả lời|phản hồi)|phớt lờ|lờ đi|làm ngơ",
    "giam_sat": r"theo dõi|giám sát|camera|ghi lại|định vị|\bgps\b|ghi âm|ghi hình|chụp màn hình|kiểm tra (điện thoại|"
                r"email|máy tính|tin nhắn)",
    "luu_tru": r"\blưu\b|lưu trữ|giữ lại|\bgiữ\b|cất giữ|kho dữ liệu|máy chủ|đám mây|\bcloud\b",
    "rut_lai_dong_y": r"rút lại|thu hồi .*đồng ý|hủy đồng ý|không (muốn|đồng ý) nữa|hủy đăng ký|ngừng nhận",
    "cham_diem_tin_dung": r"chấm điểm|xếp hạng tín dụng|điểm tín dụng|đánh giá tín dụng|cho vay|khoản vay",
    "xac_thuc_giay_to": r"căn cước|\bcccd\b|\bcmnd\b|giấy tờ tùy thân|hộ chiếu|xác thực|\bekyc\b|định danh",
    "cong_khai": r"công khai|\bđăng\b|chia sẻ lên|niêm yết|dán lên|livestream|phát trực tiếp|lên mạng|bảng tin",
}
BANG_CHUNG = {h: R(f"(?:{BANG_CHUNG[h]})|(?:{rx.pattern})") for h, rx in HANH_VI}     # luon rong hon quy tac


def co_bang_chung(hanh_vi, question):
    """Cau hoi (da chuan hoa) co dau hieu cua hanh vi nay khong."""
    rx = BANG_CHUNG.get(hanh_vi)
    return bool(rx and rx.search(normalize_text(question, lower=True)))


PAY_YES = R(r"với giá|\d+ ?(triệu|tỷ|nghìn|đồng)|thu phí|thu tiền|\bđã bán\b|\bbán (danh sách|dữ liệu)")
PAY_NO = R(r"miễn phí|không thu (phí|tiền)")
NEED_CONSENT = {"thu_thap", "chia_se_cung_cap", "quang_cao", "cong_khai", "cham_diem_tin_dung", "giam_sat"}


def _first(field, q, default):
    return next((v for v, rx in RULES[field] if rx.search(q)), default)


def extract_rules(question):
    q = normalize_text(question, lower=True)
    hv = [v for v, rx in HANH_VI if rx.search(q)]
    pay = True if PAY_YES.search(q) else (False if PAY_NO.search(q) else None)
    any_data = bool(re.search(r"dữ liệu|thông tin|hồ sơ|số điện thoại|họ tên|\bcv\b|căn cước|quảng cáo", q))
    facts = {
        "vai_tro": _first("vai_tro", q, "khong_ro"),
        "linh_vuc": _first("linh_vuc", q, "chung" if any_data else "khac"),
        "loai_du_lieu": _first("loai_du_lieu", q, "khong_ro"),
        "hanh_vi": hv,
        "dong_y": _first("dong_y", q, "khong_ro"),
        "co_thu_tien": pay,
        "su_kien": [s.strip() for s in re.split(r"(?<=[.;])\s+|,\s+(?=nhưng|và|sau đó)", question.strip()) if s.strip()][:6],
        "cau_hoi_phap_ly": "",
        "thong_tin_con_thieu": [],
    }
    if not any_data and not hv:
        facts["vai_tro"] = "khong_ro"
    if facts["dong_y"] == "khong_ro" and NEED_CONSENT & set(hv):
        facts["thong_tin_con_thieu"].append("Chủ thể dữ liệu đã đồng ý cho việc xử lý này chưa (đồng ý bằng hình thức nào)?")
    if "chia_se_cung_cap" in hv and not re.search(r"bên xử lý|hợp đồng", q):
        facts["thong_tin_con_thieu"].append("Bên nhận dữ liệu có vai trò gì (bên xử lý theo hợp đồng hay bên thứ ba)?")
    return facts


# ---------------------------------------------------------------- S6 diem 2: cau hoi ngoai pham vi
def _pham_vi_regex():
    """Thuat ngu thuoc pham vi he thong (BVDLCN + an ninh mang). NGUON:
      (1) ner_rules.GAZETTEER: moi ten chuan + cach viet khac co nhan KHAI_NIEM (khai niem cua engine, Ch.11);
      (2) cac thuat ngu NER co y KHONG gan vi qua chung (ghi chu duoi GAZETTEER trong ner_rules.py: an ninh mang,
          du lieu ca nhan, he thong thong tin, khong gian mang...) - qua chung de gan nhan nhung DUNG de nhan pham vi;
      (3) tu vung chung cua nguoi hoi ve du lieu / mang (danh sach _CHUNG ben duoi, theo dac ta S6 muc 4.2).
    Khong lay nhan CHU_THE/CO_QUAN (vd "tre em", "nguoi lao dong", "chinh phu") vi xuat hien ca o cau ngoai pham vi."""
    from ..ner_rules import GAZETTEER
    terms = set()
    for ten, (nhan, khac) in GAZETTEER.items():
        if nhan == "KHAI_NIEM":
            terms |= {ten, *khac}
    terms |= {"an ninh mạng", "dữ liệu cá nhân", "hệ thống thông tin", "bảo vệ an ninh mạng", "bảo vệ dữ liệu cá nhân",
              "không gian mạng", "xử lý dữ liệu cá nhân"}
    pat = "|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True))
    return R(rf"{pat}|{_CHUNG}")


_CHUNG = (r"dữ liệu|thông tin|quyền riêng tư|riêng tư|bảo mật|an toàn thông tin|an ninh|mạng xã hội|internet|"
          r"trực tuyến|\bonline\b|tài khoản|mật khẩu|website|trang web|\bweb\b|ứng dụng|\bapp\b|phần mềm|email|"
          r"thư điện tử|số điện thoại|\bsđt\b|căn cước|\bcccd\b|\bcmnd\b|giấy tờ tùy thân|hộ chiếu|camera|sinh trắc|"
          r"vân tay|khuôn mặt|tin nhắn|lừa đảo|tin tặc|hacker|\bhack|mã độc|virus|máy chủ|đám mây|\bcloud\b|định vị|"
          r"\bgps\b|cookie|viễn thông|nhà mạng|\bsim\b|mật mã|chữ ký số|xác thực|tên miền|livestream|facebook|zalo|"
          r"tiktok|youtube|google|hồ sơ|danh sách khách|bvdlcn|91/2025|116/2025|13/2023|24/2018|86/2015|"
          r"lên mạng|trên mạng|qua mạng|nền tảng|tin giả|tin bịa đặt|bí mật|sự cố|"
          r"xử phạt|mức phạt|bị phạt|phạt tiền|vi phạm hành chính|nghị định")


def bo_dau(s):
    """Bo dau tieng Viet (d -> d) - nguoi dung hay go khong dau: 'du lieu nguoi dung', 'can cuoc'."""
    import unicodedata
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


PHAM_VI = _pham_vi_regex()
PHAM_VI_KHONG_DAU = re.compile(bo_dau(PHAM_VI.pattern))


def ngoai_pham_vi(question, facts_rules):
    """True khi CA HAI: (a) quy tac (extract_rules, KHONG dung gia tri LLM) khong trich duoc hanh vi nao, va (b) cau hoi
    khong chua thuat ngu nao thuoc pham vi (PHAM_VI, so ca ban co dau va ban bo dau). Uu tien KHONG tu choi nham: chi mot
    dau hieu la du de xu ly tiep."""
    if facts_rules.get("hanh_vi"):
        return False
    q = normalize_text(question, lower=True)
    return not (PHAM_VI.search(q) or PHAM_VI_KHONG_DAU.search(bo_dau(q)))


# ---------------------------------------------------------------- trich bang LLM
SYSTEM_FACTS = """Bạn là trợ lý pháp lý. Nhiệm vụ: đọc một TÌNH HUỐNG về dữ liệu cá nhân và trích các tình tiết thành JSON.
QUY TẮC:
1. Chỉ ghi những gì tình huống NÓI RÕ. Không suy đoán. Tình tiết không được nêu thì ghi "khong_ro" (hoặc null với co_thu_tien).
2. Các trường có tập giá trị cố định, chỉ được chọn trong danh sách:
   vai_tro (vai trò của bên có hành vi đang bị hỏi): {vai_tro}
   linh_vuc: {linh_vuc}
   loai_du_lieu: {loai_du_lieu}
   hanh_vi (danh sách, có thể nhiều giá trị): {hanh_vi}
   dong_y (sự đồng ý của chủ thể dữ liệu): {dong_y}
   co_thu_tien: true | false | null
3. su_kien: danh sách các sự kiện ngắn theo thứ tự thời gian, chép sát lời người hỏi.
4. cau_hoi_phap_ly: một câu hỏi pháp lý cốt lõi mà người hỏi muốn biết.
5. thong_tin_con_thieu: các tình tiết CHƯA được nêu nhưng có thể làm thay đổi kết luận (tối đa 3).
6. Chỉ in ra JSON, không giải thích.""".format(**{k: " | ".join(map(str, v)) for k, v in SCHEMA.items() if k != "co_thu_tien"})

FEWSHOT_Q = ("Trường học đăng danh sách học sinh kèm điểm thi và số điện thoại phụ huynh lên trang Facebook của trường. "
             "Nhà trường có vi phạm không?")
FEWSHOT_A = {"vai_tro": "ben_kiem_soat", "linh_vuc": "tre_em", "loai_du_lieu": "tre_em", "hanh_vi": ["cong_khai"],
             "dong_y": "khong_ro", "co_thu_tien": None,
             "su_kien": ["Trường đăng danh sách học sinh kèm điểm thi", "kèm số điện thoại phụ huynh", "đăng trên trang Facebook của trường"],
             "cau_hoi_phap_ly": "Nhà trường công khai dữ liệu cá nhân của học sinh và phụ huynh như vậy có hợp pháp không?",
             "thong_tin_con_thieu": ["Phụ huynh và học sinh đã đồng ý cho việc công khai chưa?"]}


def user_facts(question):
    return (f"VÍ DỤ\nTÌNH HUỐNG: {FEWSHOT_Q}\nJSON: {json.dumps(FEWSHOT_A, ensure_ascii=False)}\n\n"
            f"TÌNH HUỐNG: {question}\nJSON:")


def validate_facts(d):
    """Tra ve (facts_sach, loi). Truong sai/thieu -> bo qua (de hop nhat lay tu quy tac) va ghi loi."""
    errs, out = [], {}
    if not isinstance(d, dict):
        return {}, ["khong phai JSON object"]
    for k in ENUM_FIELDS:
        v = d.get(k, "__thieu__")
        if isinstance(v, str):
            v = v.strip().lower()
            v = {"null": None, "true": True, "false": False}.get(v, v)
        if v == "__thieu__":
            errs.append(f"thieu {k}")
        elif v in SCHEMA[k]:
            out[k] = v
        else:
            errs.append(f"{k}={v!r} ngoai tap gia tri")
    hv = d.get("hanh_vi")
    if isinstance(hv, str):
        hv = [hv]
    if isinstance(hv, list):
        good = [h for h in hv if h in SCHEMA["hanh_vi"]]
        bad = [h for h in hv if h not in SCHEMA["hanh_vi"]]
        if bad:
            errs.append(f"hanh_vi ngoai tap gia tri: {bad}")
        out["hanh_vi"] = list(dict.fromkeys(good))
    else:
        errs.append("thieu hanh_vi")
    for k in FREE_FIELDS:
        v = d.get(k)
        if k == "cau_hoi_phap_ly":
            out[k] = v if isinstance(v, str) else ""
        else:
            out[k] = [str(x) for x in v][:6] if isinstance(v, list) else []
    return out, errs


def extract_llm(question, llm, max_tokens=500):
    try:
        raw = llm.generate(SYSTEM_FACTS, user_facts(question), json_mode=True, max_tokens=max_tokens)
    except LLMError as e:
        return {}, [f"loi goi LLM: {e}"], ""
    d = parse_json(raw)
    if d is None:
        return {}, ["khong doc duoc JSON"], raw
    facts, errs = validate_facts(d)
    return facts, errs, raw


def extract(question, llm=None):
    """Hop nhat quy tac + LLM. Tra ve facts kem 'nguon' {truong: 'llm'|'quy_tac'} va 'loi_llm'."""
    rules = extract_rules(question)
    if llm is None:
        return {**rules, "nguon": {k: "quy_tac" for k in rules}, "loi_llm": []}
    got, errs, _ = extract_llm(question, llm)
    facts, src = {}, {}
    for k in rules:
        if k == "hanh_vi":
            continue
        use_llm = k in got and (got[k] not in ([], "") or k in ENUM_FIELDS)
        facts[k] = got[k] if use_llm else rules[k]
        src[k] = "llm" if use_llm else "quy_tac"
    # S6 diem 5: hanh_vi = (quy tac) U (LLM CO BANG CHUNG trong cau hoi). LLM khong con thay the duoc ket qua quy tac.
    hv_rules = rules["hanh_vi"]
    hv_llm = got.get("hanh_vi") or []
    them = [h for h in hv_llm if h not in hv_rules and co_bang_chung(h, question)]
    bo = [h for h in hv_llm if h not in hv_rules and h not in them]
    facts["hanh_vi"] = list(dict.fromkeys(hv_rules + them))
    src["hanh_vi"] = ("quy_tac+llm" if hv_rules else "llm") if them else "quy_tac"
    errs = errs + [f"bo_hanh_vi_khong_can_cu:{h}" for h in bo]
    return {**facts, "nguon": src, "loi_llm": errs}


def facts_text(f):
    """Dang gon de dua vao prompt IRAC. S6: gia tri enum doi sang NHAN TIENG VIET (LLM viet 'Tinh tiet' bang tieng Viet,
    khong co ma de chep lai). facts noi bo khong doi (van la ma)."""
    keep = {k: nhan_vn(f.get(k)) for k in ENUM_FIELDS}
    keep["hanh_vi"] = [nhan_vn(h) for h in f.get("hanh_vi") or []]
    keep |= {k: f.get(k) for k in ("su_kien", "thong_tin_con_thieu")}
    return json.dumps(keep, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    for s in sys.argv[1:] or ["Công ty tôi đã bán danh sách số điện thoại khách hàng cho đối tác với giá 50 triệu, "
                              "không hỏi ý kiến khách. Có vi phạm không?"]:
        print("is_case:", is_case(s))
        print(json.dumps(extract_rules(s), ensure_ascii=False, indent=1))
