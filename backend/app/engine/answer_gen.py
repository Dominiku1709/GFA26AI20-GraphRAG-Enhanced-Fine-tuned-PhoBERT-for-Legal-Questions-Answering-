# -*- coding: utf-8 -*-
"""
answer_gen.py - Sinh cau tra loi co trich dan (Chuong 19).
  build_prompt(...)        : prompt cho he RAG (B1) va he de xuat (P): vai tro + 5 quy tac, doan luat co ma, cau hoi
  build_prompt_closed(...) : prompt cho baseline B0 "hoi thang LLM" (khong truy hoi) - cung quy tac trich ma de so sanh
  generate_llm(...)        : goi LLM qua llm_backends (Anthropic / Gemini / OpenAI / vLLM / Ollama)
  generate_extractive(...) : cau tra loi "trich nguyen van" khong can LLM - dung de chay thu duong ong,
                             va lam phuong an du phong khi cau tra loi cua LLM khong qua kiem tra (Ch.19, muc 19.5)
"""

PROMPT_VERSION = "v2"   # Ch.19: tang moi lan sua SYSTEM/STRICT; ghi lai bien ban o docs/ch19/bien_ban_prompt.md
# Cach dua DOAN LUAT vao prompt va vao cau tra loi trich nguyen van (khong doi SYSTEM, khong doi truy hoi):
#   v1: nguyen van text_with_context cua tung doan (Ch.19 dev 20/10/2026).
#   v2 (25/10/2026): doan chi co CAU DAN (ket thuc ':' - 531 khoan va 26 Dieu trong corpus) duoc kem cac muc con
#       (diem / khoan) theo thu tu; trich nguyen van giu cau dan cua cap cha khi trich diem. Ly do: doan chi co cau dan
#       ("Biện pháp khắc phục hậu quả:") khien LLM suy dien sai Dieu va cau trich nguyen van mat nghia / mat muc phat.
#       Bien ban: docs/ch19/bien_ban_ngu_canh_v2.md
NGU_CANH_VERSION = "v2"      # doan luat dua cho LLM (build_prompt)
TRICH_VERSION = "v2"         # cau tra loi trich nguyen van (generate_extractive) - tach rieng: sua loi nay khong phu thuoc LLM
MAX_KY_TU_CON = 3000    # gioi han phan muc con ghep them cho moi doan (doan lon nhat corpus ~5.100 ky tu: L116_2025.D2)

REFUSAL = "Không tìm thấy căn cứ trong các văn bản mà hệ thống đang có để trả lời câu hỏi này."
DISCLAIMER = "Thông tin chỉ nhằm tra cứu, không thay thế tư vấn pháp lý."

SYSTEM_V1 = """Bạn là trợ lý tra cứu pháp luật Việt Nam về bảo vệ dữ liệu cá nhân và an ninh mạng.
QUY TẮC BẮT BUỘC:
1. CHỈ dùng thông tin trong các ĐOẠN LUẬT được cung cấp. Không dùng kiến thức bên ngoài.
2. Mỗi câu khẳng định phải kết thúc bằng mã căn cứ trong ngoặc vuông, ví dụ [L91_2025.D23.K1]. Chỉ dùng mã có trong ĐOẠN LUẬT.
3. Giữ nguyên các ĐIỀU KIỆN, NGOẠI LỆ và CON SỐ (thời hạn, mức phạt) đúng như đoạn luật. Không làm tròn, không đổi đơn vị.
4. Nếu các đoạn luật không đủ để trả lời, chỉ viết đúng câu: "{refusal}"
5. Trả lời bằng tiếng Việt, ngắn gọn, tối đa 6 câu. Không đưa lời khuyên ngoài nội dung văn bản.""".format(refusal=REFUSAL)

# v2 (20/10/2026): sua theo phieu doc 20 cau dev (de xuat P1-P5, nhom duyet) - docs/ch19/bien_ban_prompt.md
SYSTEM_V2 = """Bạn là trợ lý tra cứu pháp luật Việt Nam về bảo vệ dữ liệu cá nhân và an ninh mạng.
QUY TẮC BẮT BUỘC:
1. CHỈ dùng thông tin trong các ĐOẠN LUẬT được cung cấp. Không dùng kiến thức bên ngoài.
2. Câu đầu tiên trả lời thẳng câu hỏi (Có/Không, ai, mức nào, cấp nào...). Không đưa ra một kết luận rồi đổi sang kết luận khác.
3. Mỗi câu khẳng định phải kết thúc bằng mã căn cứ trong ngoặc vuông, ví dụ [L91_2025.D23.K1]. Mỗi mã một cặp ngoặc riêng: nhiều mã thì viết [A][B], không viết [A; B]. Chỉ dùng mã có trong ĐOẠN LUẬT.
4. Giữ nguyên các ĐIỀU KIỆN, NGOẠI LỆ và CON SỐ (thời hạn, mức phạt) đúng như đoạn luật. Không làm tròn, không đổi đơn vị. Không thêm chế tài, hậu quả hay suy luận không có nguyên văn trong đoạn luật; chỉ nêu những ý trả lời câu hỏi.
5. Với câu hỏi so sánh, nêu quy định áp dụng cho từng trường hợp (đúng điểm, khoản theo số lượng, loại đối tượng) rồi mới so sánh.
6. Nếu các đoạn luật không đủ để trả lời, chỉ viết đúng câu: "{refusal}" và không viết gì thêm. Không được vừa trả lời vừa viết câu này. Nếu chỉ trả lời được một phần, trả lời phần đó rồi nói rõ phần nào các đoạn luật không đề cập.
7. Trả lời bằng tiếng Việt, ngắn gọn, tối đa 6 câu. Không đưa lời khuyên ngoài nội dung văn bản.""".format(refusal=REFUSAL)

SYSTEM = {"v1": SYSTEM_V1, "v2": SYSTEM_V2}[PROMPT_VERSION]


def build_prompt(question, context, as_of=None):
    """context: list {id, text, ly_do?}. Doan mo rong theo do thi duoc ghi chu ly do de LLM hieu vi sao co mat."""
    blocks = []
    for c in context:
        note = f" (được dẫn chiếu từ {c['ly_do']['hat_giong']})" if c.get("ly_do") else ""
        blocks.append(f"[{c['id']}]{note}\n{doan_day_du(c['id'], c['text'])}")
    time_note = f"\nNgày áp dụng: {as_of}. Chỉ dùng quy định có hiệu lực vào ngày này." if as_of else ""
    user = f"ĐOẠN LUẬT:\n\n" + "\n\n".join(blocks) + f"\n\nCÂU HỎI: {question}{time_note}\n\nTRẢ LỜI:"
    return SYSTEM, user


def build_prompt_graphrag(question, ngu_canh):
    """Baseline 2 (Microsoft GraphRAG): ngu canh la bang Reports/Entities/Relationships/Sources do Local Search cua
    GraphRAG dung; ma doan luat nam trong ngoac vuong o dau moi dong cua Sources. CUNG SYSTEM voi RAG va he de xuat."""
    user = ("ĐOẠN LUẬT (ngữ cảnh do GraphRAG dựng: báo cáo cộng đồng, thực thể, quan hệ và đoạn nguồn; "
            "mã căn cứ là chuỗi trong ngoặc vuông ở đầu mỗi đoạn luật trong phần Sources):\n\n"
            f"{ngu_canh}\n\nCÂU HỎI: {question}\n\nTRẢ LỜI:")
    return SYSTEM, user


SYSTEM_CLOSED = """Bạn là trợ lý tra cứu pháp luật Việt Nam về bảo vệ dữ liệu cá nhân và an ninh mạng.
Hệ thống áp dụng các văn bản sau (mã văn bản: tên văn bản):
{danh_sach}
QUY TẮC BẮT BUỘC:
1. Trả lời theo hiểu biết của bạn về các văn bản trên.
2. Mỗi câu khẳng định phải kết thúc bằng mã căn cứ trong ngoặc vuông, dạng <mã văn bản>.D<số điều>[.K<số khoản>[.P<điểm>]], ví dụ [L91_2025.D23.K1] là khoản 1 Điều 23 của L91_2025; điểm đ viết là Pdd.
3. Giữ nguyên các ĐIỀU KIỆN, NGOẠI LỆ và CON SỐ (thời hạn, mức phạt). Không làm tròn, không đổi đơn vị.
4. Nếu không chắc chắn về căn cứ, chỉ viết đúng câu: "{refusal}"
5. Trả lời bằng tiếng Việt, ngắn gọn, tối đa 6 câu. Không đưa lời khuyên ngoài nội dung văn bản."""


def danh_sach_van_ban(docs):
    """docs: data/corpus/documents.json -> mot dong / van ban cho prompt B0. Chi van ban co toan van trong corpus
    (bo lop lich_su chi co metadata) - de B0, B1, P cung pham vi van ban."""
    return "\n".join(f"- {d['doc_id']}: {d['title']}" for d in docs if d.get("layer") != "lich_su")


def build_prompt_closed(question, docs, as_of=None):
    """Baseline B0: KHONG co doan luat; LLM tu nho. Cung quy tac trich ma de citation_check cham duoc."""
    system = SYSTEM_CLOSED.format(danh_sach=danh_sach_van_ban(docs), refusal=REFUSAL)
    time_note = f"\nNgày áp dụng: {as_of}." if as_of else ""
    return system, f"CÂU HỎI: {question}{time_note}\n\nTRẢ LỜI:"


def generate_llm(question, context, as_of=None, model="ollama:qwen3.5:4b", max_tokens=600, full=False):
    """Goi LLM voi prompt RAG. model dang '<cong>:<ten>' (xem llm_backends). full=True -> tra ve ca so token/thoi gian."""
    from .llm_backends import call
    system, user = build_prompt(question, context, as_of)
    r = call(model if ":" in model else "anthropic:" + model, system, user, max_tokens)
    return r if full else r["text"]


_CAY = None


def _cay():
    """{id: [muc con truc tiep theo thu tu]} tu data/corpus/units.jsonl (nap 1 lan)."""
    global _CAY
    if _CAY is None:
        from .passages import load_units
        cay = {}                                         # Pha A (PRD 8.3): publish only a complete tree to other threads
        for u in sorted(load_units(), key=lambda u: u.get("order") or 0):
            cay.setdefault(u.get("parent_id"), []).append(u)
        _CAY = cay
    return _CAY


def cac_muc_con(uid, gioi_han=MAX_KY_TU_CON):
    """Muc con truc tiep cua mot doan: diem -> 'a) ...', khoan -> '1. ...'. Qua gioi han ky tu thi dung lai va ghi
    so muc con lai (de LLM / nguoi doc biet con thieu, khong tu suy dien)."""
    out, n = [], 0
    con = _cay().get(uid, [])
    for i, u in enumerate(con):
        txt = (u.get("text") or u.get("lead") or "").strip().rstrip(".;")
        dong = f"{u['number']}) {txt}" if u.get("level") == "diem" else f"{u['number']}. {txt}"
        if out and n + len(dong) > gioi_han:
            out.append(f"(... còn {len(con) - i} mục nữa, xem nguyên văn)")
            break
        out.append(dong)
        n += len(dong)
    return out


def chi_co_cau_dan(text):
    return (text or "").rstrip().endswith(":")


def doan_day_du(uid, text):
    """Van ban doan dua cho LLM (NGU_CANH_VERSION v2): doan chi co cau dan thi kem cac muc con, moi muc mot dong."""
    if NGU_CANH_VERSION == "v1" or not chi_co_cau_dan(text):
        return text
    con = cac_muc_con(uid)
    return text.rstrip() + ("\n" + "\n".join(con) if con else "")


def generate_extractive(question, context, n=2):
    """Du phong (Ch.19, muc 19.5): dua nguyen van n doan dau kem ma, khong can LLM.
    v2 (25/10/2026): khi trich diem thi giu cau dan cua khoan cha (muc phat, chu the); doan chi co cau dan thi kem cac
    muc con. Ban v1 cat ca hai -> cau trich mat nghia ("Phạt tiền ... đối với một trong các hành vi sau đây:" tro troi)."""
    if not context:
        return REFUSAL
    import re
    parts = []
    for c in context[:n]:
        body = None
        if TRICH_VERSION != "v1":
            seg = c["text"].split(" > ")[1:]                   # bo ten van ban; con: Dieu > Khoan > Diem
            than = [s.split(": ", 1)[-1].strip() for s in seg if s.startswith(("Khoản", "Điểm"))]
            if than:
                body = " ".join(than)                          # "<cau dan khoan> <noi dung diem>"
        if body is None:                                       # v1, hoac doan cap Dieu
            body = c["text"].split(" > ")[-1]
            body = body.split(": ", 1)[-1] if body.startswith(("Khoản", "Điểm", "Điều")) else body
        if TRICH_VERSION != "v1" and chi_co_cau_dan(body):
            con = cac_muc_con(c["id"])
            if con:
                body = body.rstrip() + " " + "; ".join(con) + "."
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-ZĐÀ-Ỹ])", body.strip()):   # moi cau deu mang ma -> khong co cau "mo coi"
            if sent.strip():
                parts.append(f"{sent.strip().rstrip('.;:')} [{c['id']}].")
    return "Theo các quy định liên quan: " + " ".join(parts)