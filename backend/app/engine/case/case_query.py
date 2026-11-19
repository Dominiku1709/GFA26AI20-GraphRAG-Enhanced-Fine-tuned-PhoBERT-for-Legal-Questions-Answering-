# -*- coding: utf-8 -*-
"""
case_query.py - BUOC 2: truy hoi theo TUNG VAN DE cua tinh huong (Chuong 20B).

Mot tinh huong thuong cham 2-4 van de phap ly cung luc (vd. ban du lieu = MUA BAN + CUNG CAP KHONG DONG Y + MUC PHAT).
Mot truy van duy nhat (ca cau hoi) chi bat duoc van de noi bat nhat ve tu vung. Vi vay:
  1. build_queries(facts, question): sinh 1 truy van cho cau goc + 1 truy van cho moi van de suy ra tu tinh tiet
     (hanh vi, linh vuc, su dong y, co hoi muc phat khong)
  2. case_context(...): moi truy van -> truy hoi tang 1 (BM25 / PhoBERT, Ch.13-16) -> tron bang RRF
     -> mo rong do thi 1 buoc tu cac hat giong dau (THAM_CHIEU, Ch.18) de keo theo NGOAI LE va DIEU DUOC DAN CHIEU
     -> ngan sach ngu canh m + e passage, moi passage ghi lai "truy van nao dua no vao" de giai thich.

LUU Y: cac mau truy van ben duoi viet bang TU VUNG CUA LUAT (vd. "mua, ban du lieu ca nhan") de bac cau giua loi nguoi
hoi va van ban luat. Chung duoc viet khi da xem 16 tinh huong mau -> phai do lai tren tap dev rieng.
"""
import sys
from pathlib import Path

# Pha A (PRD 8.7.2): package-relative imports instead of sys.path
from ..graph_retrieval import expand  # noqa: E402
from ..retrievers import rrf  # noqa: E402

Q_HANH_VI = {
    "thu_thap": "thu thập dữ liệu cá nhân phải được sự đồng ý của chủ thể dữ liệu cá nhân trước khi thu thập",
    "chia_se_cung_cap": "cung cấp dữ liệu cá nhân cho cơ quan tổ chức cá nhân khác khi được chủ thể dữ liệu cá nhân đồng ý chuyển giao",
    "mua_ban": "mua, bán dữ liệu cá nhân hành vi bị nghiêm cấm",
    "chuyen_xuyen_bien_gioi": "chuyển dữ liệu cá nhân đang lưu trữ tại Việt Nam đến hệ thống lưu trữ đặt ngoài lãnh thổ "
                              "phải lập hồ sơ đánh giá tác động trong 60 ngày",
    "lo_lot": "phát hiện vi phạm quy định về bảo vệ dữ liệu cá nhân thông báo cho cơ quan chuyên trách chậm nhất",
    "quang_cao": "xử lý dữ liệu cá nhân của khách hàng để kinh doanh dịch vụ quảng cáo phải được sự đồng ý của khách hàng",
    "xoa_huy": "xóa, hủy dữ liệu cá nhân theo yêu cầu của chủ thể dữ liệu cá nhân",
    "tu_choi_yeu_cau": "không thực hiện yêu cầu của chủ thể dữ liệu cá nhân về việc xóa, hủy dữ liệu cá nhân trong các trường hợp",
    "giam_sat": "dữ liệu cá nhân của người lao động thu thập bằng biện pháp công nghệ, kỹ thuật người lao động biết rõ",
    "luu_tru": "lưu trữ dữ liệu cá nhân thời hạn lưu trữ xóa, hủy khi hoàn thành mục đích",
    "rut_lai_dong_y": "rút lại sự đồng ý không áp dụng đối với hoạt động xử lý dữ liệu cá nhân trước thời điểm",
    "cham_diem_tin_dung": "sử dụng thông tin tín dụng để chấm điểm, xếp hạng tín dụng khi chưa có sự đồng ý",
    "xac_thuc_giay_to": "không được yêu cầu cung cấp hình ảnh, video giấy tờ tùy thân làm yếu tố xác thực tài khoản",
    "cong_khai": "dữ liệu cá nhân chỉ được công khai trong các trường hợp khi có sự đồng ý của chủ thể dữ liệu cá nhân",
}
Q_LINH_VUC = {
    "quang_cao": "chủ thể dữ liệu cá nhân có quyền yêu cầu ngừng nhận thông tin từ dịch vụ quảng cáo",
    "lao_dong": "bảo vệ dữ liệu cá nhân trong quản lý, sử dụng người lao động",
    "tuyen_dung": "xóa, hủy thông tin đã cung cấp của người dự tuyển trong trường hợp không tuyển dụng",
    "suc_khoe_bao_hiem": "lĩnh vực sức khỏe không cung cấp dữ liệu cá nhân cho bên thứ ba bảo hiểm sức khỏe, bảo hiểm nhân thọ",
    "tai_chinh_ngan_hang": "hoạt động tài chính, ngân hàng, thông tin tín dụng bảo vệ dữ liệu cá nhân",
    "mang_xa_hoi": "nền tảng mạng xã hội không được yêu cầu cung cấp giấy tờ tùy thân",
    "dien_toan_dam_may": "lưu trữ dữ liệu cá nhân trên dịch vụ điện toán đám mây ngoài lãnh thổ",
    "tre_em": "bảo vệ dữ liệu cá nhân của trẻ em người đại diện theo pháp luật",
}
Q_DONG_Y = {
    "im_lang": "sự im lặng hoặc không phản hồi không được coi là sự đồng ý",
    "rut_lai": "yêu cầu rút lại sự đồng ý cho phép xử lý dữ liệu cá nhân",
    "khong": "sự đồng ý của chủ thể dữ liệu cá nhân chỉ có hiệu lực khi tự nguyện và biết rõ",
}
Q_DOI_TUONG_NHO = "hộ kinh doanh, doanh nghiệp siêu nhỏ không phải thực hiện đánh giá tác động xử lý dữ liệu cá nhân"
Q_PHAT = {"mua_ban": "mức phạt tiền tối đa đối với hành vi mua, bán dữ liệu cá nhân là 10 lần khoản thu",
          "chuyen_xuyen_bien_gioi": "mức phạt tiền tối đa vi phạm chuyển dữ liệu cá nhân xuyên biên giới 5% doanh thu",
          "_khac": "mức phạt tiền tối đa đối với các hành vi vi phạm khác trong lĩnh vực bảo vệ dữ liệu cá nhân"}


def build_queries(facts, question):
    """Tra ve list (nhan, truy_van). Truy van dau luon la cau hoi goc (khong mat thong tin)."""
    qs = [("cau_goc", question)]
    for h in facts.get("hanh_vi", []):
        if h in Q_HANH_VI:
            qs.append((f"hanh_vi:{h}", Q_HANH_VI[h]))
    lv = facts.get("linh_vuc")
    if lv in Q_LINH_VUC:
        qs.append((f"linh_vuc:{lv}", Q_LINH_VUC[lv]))
    dy = facts.get("dong_y")
    if dy in Q_DONG_Y:
        qs.append((f"dong_y:{dy}", Q_DONG_Y[dy]))
    low = question.lower()
    if any(w in low for w in ("hộ kinh doanh", "siêu nhỏ", "khởi nghiệp", "doanh nghiệp nhỏ")):
        qs.append(("doi_tuong:nho", Q_DOI_TUONG_NHO))
    if any(w in low for w in ("phạt", "chế tài", "bị xử lý")):
        keys = [h for h in facts.get("hanh_vi", []) if h in Q_PHAT] or ["_khac"]
        qs += [(f"che_tai:{k}", Q_PHAT[k]) for k in keys]
    seen, out = set(), []
    for lab, q in qs:
        if q not in seen:
            seen.add(q)
            out.append((lab, q))
    return out


def case_context(queries, first_stage, g, passage_ids, status=None, refs=(), m=6, e=3, n_seed=4, k=30,
                 only_valid=True, per_query=2):
    """first_stage: ham q,k -> [(id, diem)] (BM25 hoac RRF(BM25, PhoBERT) cua LegalQA).
    Chon m passage tang 1 theo 2 vong: (a) moi truy van dong gop toi da `per_query` passage dau cua no (bao dam van de nao
    cung co mat), (b) phan con lai lay theo bang RRF tron moi truy van. Sau do dinh kem toi da e passage mo rong do thi."""
    bad = (lambda d: only_valid and status and status.get(d) == "het_hieu_luc")
    runs = {lab: [(d, s) for d, s in first_stage(q, k) if not bad(d)] for lab, q in queries}
    fused = [d for d, _ in rrf(list(runs.values()), top=k * 2)]
    direct = [r for r in refs if r in passage_ids]
    top, why = list(direct), {r: "nhac_thang" for r in direct}
    for rank in range(per_query):                       # vong (a): xoay vong - moi van de lay 1 passage, roi lay tiep
        for lab, run in runs.items():
            if len(top) >= m or rank >= len(run):
                continue
            d = run[rank][0]
            if d not in top:
                top.append(d)
                why[d] = lab
    for d in fused:                                     # vong (b): lap day theo RRF
        if len(top) >= m:
            break
        if d not in top:
            top.append(d)
            why[d] = next((lab for lab, run in runs.items() if d in dict(run)), "rrf")
    ex = [(u, r) for u, r in expand(top[:n_seed], g, passage_ids,
                                    {"loai": ("THAM_CHIEU", "QUY_DINH_CHI_TIET"), "chieu_vao": False})
          if u not in top and not bad(u)][:e]
    return ([{"id": d, "nguon": "tang1", "truy_van": why[d], "ly_do": None} for d in top] +
            [{"id": u, "nguon": "do_thi", "truy_van": f"mo_rong_tu:{r['hat_giong']}", "ly_do": r} for u, r in ex])


QUY_TAC_MUC_PHAT = "ND330_2026.D7.K1"
CHUONG_PHAT = "ND330_2026.CII"                     # Chuong II ND330: cac Muc M1-M6 (muc phat tung hanh vi)


def thuoc_chuong_phat(uid, cha):
    """uid co to tien la mot Muc cua Chuong II ND330 (ND330_2026.CII.M1 ... M6) khong. Di theo parent_id trong
    units.jsonl - KHONG hardcode khoang so Dieu."""
    seen = set()
    while uid and uid not in seen:
        seen.add(uid)
        p = cha.get(uid)
        if p and p.startswith(CHUONG_PHAT + ".M"):
            return True
        uid = p
    return False


def dinh_kem_muc_phat(ctx, cha, passage_ids):
    """S6 diem 4: ngu canh co don vi thuoc Chuong II ND330 ma chua co ND330_2026.D7.K1 -> dinh kem D7.K1 vao CUOI
    (khong tinh vao ngan sach m/e, giong cach dinh kem Diem). D7.K1 noi muc phat Muc 1-5 la cua CA NHAN (to chuc x2),
    Muc 6 (BVDLCN) la cua TO CHUC (ca nhan x1/2) - thieu no LLM khong biet ve "ca nhan / to chuc" (T11, T22, T23)."""
    ids = [c["id"] for c in ctx]
    if QUY_TAC_MUC_PHAT in ids or QUY_TAC_MUC_PHAT not in passage_ids:
        return ctx
    if not any(thuoc_chuong_phat(i, cha) for i in ids):
        return ctx
    return ctx + [{"id": QUY_TAC_MUC_PHAT, "nguon": "dinh_kem", "truy_van": "quy_tac_muc_phat", "ly_do": None}]


def children_map(units):
    """{ma_khoan: [unit diem con, theo thu tu]} - de dinh kem cac Diem vao Khoan khi dua cho LLM."""
    kids = {}
    for u in units:
        if u["level"] == "diem":
            kids.setdefault(u["parent_id"], []).append(u)
    return {k: sorted(v, key=lambda u: u["order"]) for k, v in kids.items()}


def expand_ids(ctx_ids, kids):
    """Tap ma duoc phep trich = ma trong ngu canh + ma cac Diem da dinh kem."""
    out = set(ctx_ids)
    for c in ctx_ids:
        out |= {u["id"] for u in kids.get(c, [])}
    return out


def context_recall(ctx_ids, gold, kids=None):
    """Ti le can cu dap an co mat trong ngu canh: passage trung ma, la con chau cua ma dap an,
    hoac (neu truyen kids) la Khoan da dinh kem Diem dap an."""
    if not gold:
        return None
    allowed = expand_ids(ctx_ids, kids) if kids else set(ctx_ids)
    hit = sum(any(c == g or c.startswith(g + ".") for c in allowed) for g in gold)
    return hit / len(gold)
