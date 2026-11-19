# -*- coding: utf-8 -*-
"""
case_pipeline.py - Duong ong hoi-dap co SUY LUAN THEO TINH HUONG (Chuong 20B). Mo rong LegalQA (Chuong 20):

  cau hoi -> tien xu ly (Ch.17) -> DINH TUYEN: tra cuu hay tinh huong?
     tra cuu   : giu nguyen duong ong Ch.20, nhung bo sinh "llm" goi qua llm_backends (chay duoc LLM local)
     tinh huong: B1 trich tinh tiet (case_facts) -> B2 truy hoi theo tung van de + do thi (case_query)
                 -> B3 IRAC (irac) -> kiem tra dinh dang + trich dan -> sinh lai 1 lan -> du phong: khung IRAC

Cau hinh:
  CaseQA({"llm": "ollama:qwen3.5:4b", "che_do": "tu_dong"|"tra_cuu"|"tinh_huong",
          "m_case": 5, "e_case": 3, "dense_model": None})   # ngan sach 5 + 3 = 8 passage, bang Chuong 20

TICH HOP VAO REPO NHOM (09/11/2026) - khac ban goc cua 20B:
  - KHONG ghi de _generate: nhanh tra cuu = LegalQA.answer() nguyen ven (he P da danh gia o Ch.21, prompt_sha khong doi).
    Ban goc tra ve str trong khi LegalQA cua nhom can (text, usage) -> crash nhanh tra cuu.
  - "llm" la chuoi model cua nhom ("<cong>:<ten>", "mock", "none"); dang dict {"backend": ...} cua 20B van doc duoc.
  - Truy van cau_goc dung text_truy_hoi (giong dau vao tang 1 da chot); loc hieu luc dung status_at(as_of).
  - Kiem tra IRAC doi chieu voi self.vt (loi dan cap cha + cap con, nhu check() cua nhom), khong phai self.raw.
  - Mac dinh KHONG ghi case_log.jsonl: chatbot.py ghi log (da che PII, muc 20.4).
"""
import time
import warnings

warnings.filterwarnings("ignore")
# Pha A (PRD 8.7.2): package-relative imports instead of sys.path
from ..llm_backends import LLMError  # noqa: E402
from ..passages import load_units  # noqa: E402
from ..pipeline import vi_tri  # noqa: E402
from ..query_preprocess import analyze  # noqa: E402
from .case_facts import extract, extract_rules, facts_text, ngoai_pham_vi  # noqa: E402
from .case_query import build_queries, case_context, children_map, dinh_kem_muc_phat, expand_ids  # noqa: E402
from .irac import build_prompt_irac, irac_khung, parse_irac, render_irac, validate_irac  # noqa: E402
from ..answer_gen import DISCLAIMER  # noqa: E402

STRICT = ("\n\nLƯU Ý LẦN 2: Lần trước sai định dạng hoặc trích dẫn ({loi}). Viết đủ 4 mục và NHÃN; mỗi dòng QUY ĐỊNH và "
          "ÁP DỤNG phải có mã trong ngoặc vuông lấy từ ĐOẠN LUẬT; chép đúng con số.")


class CaseEngine:
    """Pha A (PRD 8.7.4): was `CaseQA(LegalQA)`. Takes a loaded LegalQA and only reads it; the LLM, `today` and
    `on_stage` come per request, so concurrent requests share nothing mutable. No routing (D23), no `set_llm`, no log
    file. The body of `answer_case` is the research version (a09a0c2) with `self.<LegalQA attr>` -> `self.qa.<attr>`."""

    def __init__(self, qa, config=None):
        self.qa = qa
        self.cfg = {"m_case": 5, "e_case": 3, "n_seed_case": 4, **(config or {})}
        units = load_units()
        self.kids = children_map(units)
        self.cha = {u["id"]: u.get("parent_id") for u in units}         # S6 diem 4: tim Muc cua Chuong II ND330

    def answer_case(self, question, *, llm, today=None, on_stage=None):
        """llm: llm_backends.get_llm(...) object made for THIS request (usage is counted on it), or None -> rule-based
        facts + fallback frame. today: date for analyze() (as in LegalQA.answer)."""
        stage = on_stage or (lambda _name: None)
        qa = self.qa
        t0 = time.perf_counter()
        stage("analyzing")
        info = analyze(question, today=today)
        if llm is not None and hasattr(llm, "reset_usage"):
            llm.reset_usage()
        stage("extracting_facts")
        facts = extract(question, llm)                                            # B1
        t1 = time.perf_counter()
        stage("retrieving")
        queries = build_queries(facts, info["text_truy_hoi"])                     # B2 (cau_goc = dau vao tang 1 da chot)
        status = qa.status_at(info["as_of"]) if qa.cfg["only_valid"] else qa.status
        ctx = case_context(queries, qa.first_stage, qa.g, qa.ids, status, info["refs"],
                           m=self.cfg["m_case"], e=self.cfg["e_case"], n_seed=self.cfg["n_seed_case"],
                           only_valid=qa.cfg["only_valid"])
        ctx = dinh_kem_muc_phat(ctx, self.cha, qa.ids)                          # S6 diem 4: ND330 D7.K1
        allowed = expand_ids([c["id"] for c in ctx], self.kids)
        t2 = time.perf_counter()
        tries, fallback, raw = 0, False, ""                                       # B3
        p = rep = None
        # S6 diem 2: ngoai pham vi theo QUY TAC -> tu choi truoc B3 (khong goi LLM IRAC, khong trich ma).
        # Tang 1 luon tra vai doan nen ctx khong bao gio rong -> truoc S6 khong bao gio vao nhanh ngoai_pham_vi.
        tu_choi_qt = ngoai_pham_vi(question, extract_rules(question))
        if tu_choi_qt:
            p = irac_khung(question, facts, [], qa.text)                         # nhanh "not ctx": cau tu choi chuan
            rep = validate_irac(p, set(), qa.g, qa.vt)
        elif llm is not None:
            system, user = build_prompt_irac(question, facts_text(facts), ctx, qa.text, self.kids, info["as_of"])
            for attempt in (1, 2):
                tries = attempt
                stage("regenerating" if attempt == 2 else "generating")
                try:
                    raw = llm.generate(system, user, max_tokens=1200)
                except LLMError as e:
                    raw = ""
                    rep = {"dat": False, "dinh_dang": [("LLM", str(e)[:80])], "loi": [], "canh_bao": [], "trich_dan": []}
                    break
                stage("verifying")
                p = parse_irac(raw)
                rep = validate_irac(p, allowed, qa.g, qa.vt)
                if rep["dat"]:
                    break
                loi = ", ".join(str(x[0]) for x in rep["dinh_dang"] + rep["loi"])[:80]
                user = user + STRICT.format(loi=loi)
        if p is None or not rep["dat"]:
            stage("fallback")
            fallback = True
            p = irac_khung(question, facts, ctx, qa.text)
            rep_fb = validate_irac(p, allowed, qa.g, qa.vt)
            rep = {**rep_fb, "lan_cuoi_llm": rep} if rep else rep_fb
        luu_y = qa.luu_y_hieu_luc(info)          # S6 diem 3: cau hoi nhac van ban het hieu luc -> bao (nhu tra cuu)
        out = {
            "che_do": "tinh_huong", "question": question, "facts": facts,
            "truy_van": queries, "context": ctx, "irac": p, "nhan": p["nhan"], "hoi_lai": p.get("hoi_lai", []),
            "luu_y_hieu_luc": luu_y,
            "answer": (luu_y + "\n\n" if luu_y else "") + render_irac(p) + f"\n\n{DISCLAIMER}",
            "citations": self._citations(rep["trich_dan"], ctx),
            "check": rep, "tries": tries, "fallback": fallback, "llm": llm.describe() if llm else "none",
            "raw": raw, "analysis": info, "as_of": info["as_of"],
            "usage": dict(getattr(llm, "usage", None) or {"model": "none", "in_tok": 0, "out_tok": 0, "lan_goi": []}),
            "ms": {"trich_tinh_tiet": round((t1 - t0) * 1000, 1), "truy_hoi": round((t2 - t1) * 1000, 1),
                   "total": round((time.perf_counter() - t0) * 1000, 1)},
        }
        if tu_choi_qt:
            out["ly_do_tu_choi"] = "ngoai_pham_vi_quy_tac"
        return out

    def _citations(self, ids, ctx):
        """Cung dinh dang citations cua LegalQA (pipeline.py) de giao dien / backend dung chung the can cu."""
        qa = self.qa
        nguon = {c["id"]: c for c in ctx}
        out = []
        for cid in ids:
            doc = qa.docs.get(cid.split(".")[0], {})
            c = nguon.get(cid, {})
            out.append({"id": cid, "vi_tri": vi_tri(cid, qa.short), "van_ban": doc.get("title"),
                        "text": qa.raw.get(cid, ""), "status": qa.status.get(cid, self._status_of(cid)),
                        "hieu_luc_tu": doc.get("effective_from"), "nguon": c.get("nguon"), "ly_do": c.get("ly_do")})
        return out

    def _status_of(self, uid):
        parent = uid.rsplit(".", 1)[0]
        return self.qa.status.get(parent)
