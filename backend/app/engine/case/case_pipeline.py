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
import json
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from answer_gen import DISCLAIMER  # noqa: E402
from case_facts import extract, extract_rules, facts_text, is_case, ngoai_pham_vi  # noqa: E402
from case_query import build_queries, case_context, children_map, dinh_kem_muc_phat, expand_ids  # noqa: E402
from irac import build_prompt_irac, irac_khung, parse_irac, render_irac, validate_irac  # noqa: E402
from llm_backends import LLMError, get_llm  # noqa: E402
from passages import load_units  # noqa: E402
from pipeline import LegalQA, vi_tri  # noqa: E402
from query_preprocess import analyze  # noqa: E402

def llm_cfg(c):
    """Doi cau hinh LLM dang 20B {"backend": "ollama", "model": "qwen2.5:7b-instruct"} -> chuoi model cua nhom."""
    if not isinstance(c, dict) or "backend" not in c:
        return c
    b, m = c.get("backend"), c.get("model")
    if b in (None, "", "none"):
        return "none"
    if b == "mock":
        return "mock"
    if b == "openai_compat":
        b = "vllm"
    return f"{b}:{m}" if m else None


STRICT = ("\n\nLƯU Ý LẦN 2: Lần trước sai định dạng hoặc trích dẫn ({loi}). Viết đủ 4 mục và NHÃN; mỗi dòng QUY ĐỊNH và "
          "ÁP DỤNG phải có mã trong ngoặc vuông lấy từ ĐOẠN LUẬT; chép đúng con số.")


class CaseQA(LegalQA):
    def __init__(self, config=None, graph=None, llm=None):
        cfg = {"llm": "none", "che_do": "tu_dong", "m_case": 5, "e_case": 3, "n_seed_case": 4,
               "log": None, **(config or {})}
        cfg["llm"] = llm_cfg(cfg["llm"])
        super().__init__({k: v for k, v in cfg.items()}, graph)
        self.cfg.update(cfg)
        self.llm = llm if llm is not None else get_llm(cfg["llm"])
        units = load_units()
        self.kids = children_map(units)
        self.cha = {u["id"]: u.get("parent_id") for u in units}         # S6 diem 4: tim Muc cua Chuong II ND330

    def set_llm(self, model):
        """Doi LLM cua nhanh tinh huong luc dang chay (switch pilot o chatbot.py). model: "<cong>:<ten>" | "mock" | "none"."""
        self.cfg["llm"] = model
        self.llm = get_llm(model)

    def route(self, question):
        mode = self.cfg["che_do"]
        return mode if mode in ("tra_cuu", "tinh_huong") else ("tinh_huong" if is_case(question) else "tra_cuu")

    def answer(self, question, as_of=None):
        if self.route(question) == "tra_cuu":
            r = super().answer(question, as_of)
            return {**r, "che_do": "tra_cuu"}
        return self.answer_case(question, as_of)

    def answer_case(self, question, as_of=None):
        t0 = time.perf_counter()
        info = analyze(question)
        if as_of:
            info["as_of"] = as_of
        if self.llm is not None and hasattr(self.llm, "reset_usage"):
            self.llm.reset_usage()
        facts = extract(question, self.llm)                                       # B1
        t1 = time.perf_counter()
        queries = build_queries(facts, info["text_truy_hoi"])                     # B2 (cau_goc = dau vao tang 1 da chot)
        status = self.status_at(info["as_of"]) if self.cfg["only_valid"] else self.status
        ctx = case_context(queries, self.first_stage, self.g, self.ids, status, info["refs"],
                           m=self.cfg["m_case"], e=self.cfg["e_case"], n_seed=self.cfg["n_seed_case"],
                           only_valid=self.cfg["only_valid"])
        ctx = dinh_kem_muc_phat(ctx, self.cha, self.ids)                        # S6 diem 4: ND330 D7.K1
        allowed = expand_ids([c["id"] for c in ctx], self.kids)
        t2 = time.perf_counter()
        tries, fallback, raw = 0, False, ""                                       # B3
        p = rep = None
        # S6 diem 2: ngoai pham vi theo QUY TAC -> tu choi truoc B3 (khong goi LLM IRAC, khong trich ma).
        # Tang 1 luon tra vai doan nen ctx khong bao gio rong -> truoc S6 khong bao gio vao nhanh ngoai_pham_vi.
        tu_choi_qt = ngoai_pham_vi(question, extract_rules(question))
        if tu_choi_qt:
            p = irac_khung(question, facts, [], self.text)                       # nhanh "not ctx": cau tu choi chuan
            rep = validate_irac(p, set(), self.g, self.vt)
        elif self.llm is not None:
            system, user = build_prompt_irac(question, facts_text(facts), ctx, self.text, self.kids, info["as_of"])
            for attempt in (1, 2):
                tries = attempt
                try:
                    raw = self.llm.generate(system, user, max_tokens=1200)
                except LLMError as e:
                    raw = ""
                    rep = {"dat": False, "dinh_dang": [("LLM", str(e)[:80])], "loi": [], "canh_bao": [], "trich_dan": []}
                    break
                p = parse_irac(raw)
                rep = validate_irac(p, allowed, self.g, self.vt)
                if rep["dat"]:
                    break
                loi = ", ".join(str(x[0]) for x in rep["dinh_dang"] + rep["loi"])[:80]
                user = user + STRICT.format(loi=loi)
        if p is None or not rep["dat"]:
            fallback = True
            p = irac_khung(question, facts, ctx, self.text)
            rep_fb = validate_irac(p, allowed, self.g, self.vt)
            rep = {**rep_fb, "lan_cuoi_llm": rep} if rep else rep_fb
        luu_y = self.luu_y_hieu_luc(info)          # S6 diem 3: cau hoi nhac van ban het hieu luc -> bao (nhu tra cuu)
        out = {
            "che_do": "tinh_huong", "question": question, "facts": facts,
            "truy_van": queries, "context": ctx, "irac": p, "nhan": p["nhan"], "hoi_lai": p.get("hoi_lai", []),
            "luu_y_hieu_luc": luu_y,
            "answer": (luu_y + "\n\n" if luu_y else "") + render_irac(p) + f"\n\n{DISCLAIMER}",
            "citations": self._citations(rep["trich_dan"], ctx),
            "check": rep, "tries": tries, "fallback": fallback, "llm": self.llm.describe() if self.llm else "none",
            "raw": raw, "analysis": info, "as_of": info["as_of"],
            "usage": dict(getattr(self.llm, "usage", None) or {"model": "none", "in_tok": 0, "out_tok": 0, "lan_goi": []}),
            "ms": {"trich_tinh_tiet": round((t1 - t0) * 1000, 1), "truy_hoi": round((t2 - t1) * 1000, 1),
                   "total": round((time.perf_counter() - t0) * 1000, 1)},
        }
        if tu_choi_qt:
            out["ly_do_tu_choi"] = "ngoai_pham_vi_quy_tac"
        self._log(out)
        return out

    def _citations(self, ids, ctx):
        """Cung dinh dang citations cua LegalQA (pipeline.py) de giao dien / backend dung chung the can cu."""
        nguon = {c["id"]: c for c in ctx}
        out = []
        for cid in ids:
            doc = self.docs.get(cid.split(".")[0], {})
            c = nguon.get(cid, {})
            out.append({"id": cid, "vi_tri": vi_tri(cid, self.short), "van_ban": doc.get("title"),
                        "text": self.raw.get(cid, ""), "status": self.status.get(cid, self._status_of(cid)),
                        "hieu_luc_tu": doc.get("effective_from"), "nguon": c.get("nguon"), "ly_do": c.get("ly_do")})
        return out

    def _status_of(self, uid):
        parent = uid.rsplit(".", 1)[0]
        return self.status.get(parent)

    def _log(self, out):
        if not self.cfg.get("log"):
            return
        Path(self.cfg["log"]).parent.mkdir(parents=True, exist_ok=True)
        keep = {k: out[k] for k in ("question", "nhan", "hoi_lai", "tries", "fallback", "llm", "ms")}
        keep |= {"facts": {k: v for k, v in out["facts"].items() if k not in ("su_kien",)},
                 "context": [c["id"] for c in out["context"]], "cited": out["check"]["trich_dan"],
                 "dinh_dang": out["check"]["dinh_dang"], "loi": out["check"]["loi"]}
        with open(self.cfg["log"], "a", encoding="utf-8") as f:
            f.write(json.dumps(keep, ensure_ascii=False, default=str) + "\n")


def print_case(r):
    print(f"[che do] {r['che_do']}  [llm] {r.get('llm')}  [lan sinh] {r.get('tries')}  [du phong] {r.get('fallback')}")
    if r["che_do"] == "tinh_huong":
        f = r["facts"]
        print("[tinh tiet]", {k: f[k] for k in ("vai_tro", "linh_vuc", "loai_du_lieu", "hanh_vi", "dong_y", "co_thu_tien")})
        print("[truy van ]", [lab for lab, _ in r["truy_van"]])
        print("[ngu canh ]", [c["id"].replace("L91_2025.", "") for c in r["context"]])
    print()
    print(r["answer"])
    print()
    if r["che_do"] == "tinh_huong":
        print("[nhan]", r["nhan"], "| [hoi lai]", r["hoi_lai"])
        print("[kiem tra] dinh_dang=", r["check"]["dinh_dang"], "loi=", r["check"]["loi"])
    print("[ms]", r["ms"])


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cau_hoi", nargs="*")
    ap.add_argument("--llm", default="none", help='"ollama:qwen3.5:4b" | "mock" | "none"')
    ap.add_argument("--che-do", default="tu_dong")
    a = ap.parse_args()
    qa = CaseQA({"llm": a.llm, "che_do": a.che_do})
    q = " ".join(a.cau_hoi) or ("Ứng dụng giao đồ ăn gửi tin nhắn hỏi khách có đồng ý cho dùng dữ liệu để gửi quảng cáo không. "
                                "Nhiều khách không trả lời, công ty coi như họ đã đồng ý và bắt đầu gửi quảng cáo. "
                                "Làm vậy có đúng luật không?")
    print_case(qa.answer(q))
