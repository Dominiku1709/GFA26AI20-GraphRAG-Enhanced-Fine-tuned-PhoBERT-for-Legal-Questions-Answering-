# -*- coding: utf-8 -*-
"""
pipeline.py - Ghep toan bo he thong hoi-dap (Chuong 20):
  cau hoi -> tien xu ly (Ch.17) -> truy hoi tang 1 (Ch.13-16) -> mo rong do thi, dinh kem (Ch.18)
          -> sinh cau tra loi (Ch.19) -> kiem tra trich dan -> (neu khong dat) sinh lai 1 lan -> du phong trich nguyen van
Cau hinh qua dict CONFIG; moi lan tra loi ghi 1 dong vao logs/qa_log.jsonl.

DAU RA (dict, xem BAO_CAO_PHUONG_PHAP.md muc 3 - dac ta dau ra):
  trang_thai   : "tra_loi" (LLM, da qua kiem tra) | "du_phong" (trich nguyen van) | "tu_choi"
                 (check.tu_choi_mot_phan = True: tra loi mot phan co trich dan + cau tu choi cho phan con lai -> van la "tra_loi")
  answer       : cau tra loi, moi cau khang dinh co [ma] ; them dong mien tru o cuoi (tru khi tu choi)
  citations    : [{id, vi_tri, van_ban, text, status, hieu_luc_tu, nguon, ly_do}] - nguyen van doan duoc trich
  check        : {dat, loi, canh_bao, trich_dan} cua cau tra loi CUOI CUNG
  context      : ngu canh da dua LLM [{id, nguon, ly_do}] ; analysis: ket qua Ch.17 ; as_of ; tries ; fallback
  usage        : {model, in_tok, out_tok} cong don cac lan goi LLM ; ms : thoi gian
"""
import json
import threading
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import sys  # noqa: E402

from app.core.config import get_settings  # noqa: E402

from .answer_gen import DISCLAIMER, REFUSAL, build_prompt, generate_extractive  # noqa: E402
from .citation_check import check, unit_texts  # noqa: E402
from .graph_api import NxGraph  # noqa: E402
from .graph_retrieval import build_context  # noqa: E402
from .passages import build_passages, load_units  # noqa: E402
from .query_preprocess import analyze  # noqa: E402
from .retrievers import BM25Retriever, rrf  # noqa: E402

CONFIG = {
    "generator": "extractive",        # "llm" khi co API key / may chu mo hinh mo
    "model": "ollama:qwen3.5:4b",     # dang <cong>:<ten> (xem llm_backends.py); LLM-B: "ollama:qwen3.5:2b"
    "max_tokens": 600,
    "dense_model": None,              # duong dan retriever Chuong 15 (vd finetune/models/F1-D2-s42); None = chi BM25
    "dense_index": None,              # chi muc FAISS dung san (data/index/F1-D2-s42, Ch.16); None = ma hoa lai moi lan mo
    "bm25": None,                     # "finetune/ket_qua/bm25_tham_so.json" = k1, b da chinh tren dev (Ch.13); None = mac dinh 1,5 / 0,75
                                      # (giu None de cac so da bao cao o BAO_CAO_PHUONG_PHAP khong doi; cau hinh cuoi dat o Ch.16)
    "rrf_k": 60, "rrf_n": 50, "rrf_w": 1.0,        # RRF(BM25, bi-encoder): k, so ung vien moi ben, trong so phia vector (Ch.16)
    "m": 5, "e": 3, "n_seed": 3,      # ngu canh: 5 passage tang 1 + toi da 3 passage mo rong do thi
    "do_thi": {},                     # tham so mo rong do thi them cho build_context (loai canh, buoc, anh_em, ...; Ch.18)
    "only_valid": True,               # loc van ban KHONG co hieu luc tai ngay ap dung (as_of)
    "regenerate": True,               # sinh lai 1 lan neu khong qua kiem tra
    "log": None,                      # Pha A: no log file (PRD 8.1); the service stores answers in PostgreSQL
}


def cau_hinh_phan_iv(mo_hinh=None):
    """Cau hinh "truy hoi Phan IV" (Chuong 16) = tang 1 dung chung cho RAG truyen thong va GraphRAG (Ch.18, 21).
    Doc tu finetune/ket_qua/ch16/chon_rrf.json (chon tren DEV theo docs/ch16/quy_tac_chon.md, NB5 14/10/2026) - khong
    go tay so. BM25 dung k1, b da chinh tren dev (bm25_tham_so.json), DUNG nhu luc chay luoi RRF.
    Khong doi CONFIG mac dinh: cac so da bao cao truoc Ch.16 van tai lap duoc."""
    # Pha A: chon_rrf.json + bm25_tham_so.json are frozen into data/config/retrieval.json; paths come from Settings
    s = get_settings()
    rc = json.loads((s.data_dir / "config" / "retrieval.json").read_text(encoding="utf-8"))
    mo_hinh = mo_hinh or rc["dense"]["encoder"]
    fs, ctx = rc["first_stage"], rc["context"]
    assert fs["type"] == "rrf", "retrieval.json: first stage must be RRF(BM25, PhoBERT)"
    return {"dense_model": str(s.artifacts_dir / "models" / mo_hinh), "dense_index": "pgvector", "bm25": rc["bm25"],
            "rrf_k": fs["rrf_k"], "rrf_n": fs["rrf_n"], "rrf_w": fs["rrf_w"], "m": ctx["m"], "e": ctx["e"],
            "n_seed": ctx["n_seed"], "do_thi": ctx["graph"], "only_valid": rc["only_valid"], "regenerate": rc["regenerate"]}


STRICT = "\n(Lưu ý: CHỈ trích mã có trong ĐOẠN LUẬT; chép đúng con số và giữ nguyên chữ \"không\"/ngoại lệ như đoạn luật.)"


def vi_tri(uid, short):
    """L91_2025.D23.K1.Pa -> 'điểm a khoản 1 Điều 23 Luật BVDLCN 2025'."""
    parts = uid.split(".")
    out = []
    for p in reversed(parts[1:]):
        if p.startswith("P"):
            out.append("điểm " + ("đ" if p[1:] == "dd" else p[1:]))
        elif p.startswith("K"):
            out.append("khoản " + p[1:])
        elif p.startswith("D"):
            out.append("Điều " + p[1:])
        elif p.startswith("C"):
            out.append("Chương " + p[1:])
        elif p.startswith("M"):
            out.append("Mục " + p[1:])
    return " ".join(out + [short.get(parts[0], parts[0])])


class LegalQA:
    def __init__(self, config=None, graph=None, vector_index=None):
        """Read-only after construction (PRD 8.3): per-request state lives in answer()'s locals.
        vector_index: build_index.VectorIndex.load_pg(engine) (Pha A: pgvector instead of a faiss.index dir)."""
        self.cfg = {**CONFIG, **(config or {})}
        units = load_units()
        self.P = build_passages(units)
        self.text = {p["id"]: p["text"] for p in self.P}
        self.raw = {u["id"]: u["text"] for u in units}
        self.vt = unit_texts(units)                      # van ban doi chieu cho kiem tra trich dan
        self.status = {u["id"]: u["status"] for u in units}
        self.docs = {d["doc_id"]: d for d in json.loads((get_settings().data_dir / "corpus" / "documents.json").read_text(encoding="utf-8"))}
        self.short = {k: d["short_title"] for k, d in self.docs.items()}
        self._status_t = {}
        self._status_lock = threading.Lock()             # Pha A (PRD 8.3): cache shared by worker threads
        self.ids = set(self.text)
        k1b = self.cfg.get("bm25") or {"k1": 1.5, "b": 0.75}  # Pha A: {k1, b} from retrieval.json, not a file path
        self.bm25 = BM25Retriever(k1=k1b["k1"], b=k1b["b"]).index(self.P)
        self.dense = None
        if self.cfg["dense_model"] and self.cfg.get("dense_index") and vector_index is not None:
            from .retrievers import IndexedDenseRetriever
            self.dense = IndexedDenseRetriever(self.cfg["dense_model"], vector_index)
            assert self.dense.vi.meta["ids"] == [p["id"] for p in self.P], "chi muc khong khop corpus hien tai: dung lai ch16_rrf_dev.py"
        elif self.cfg["dense_model"]:
            from .retrievers import DenseRetriever
            self.dense = DenseRetriever(self.cfg["dense_model"]).index(self.P)
        self.g = graph or NxGraph()

    def valid_at(self, uid, t):
        """Van ban chua ma `uid` co hieu luc tai ngay t (YYYY-MM-DD): hieu_luc_tu <= t < het_hieu_luc (neu co)."""
        d = self.docs.get(uid.split(".")[0])
        if not d or not t:
            return bool(d) and self.status.get(uid) != "het_hieu_luc"
        return (d.get("effective_from") or "0000") <= t and (not d.get("effective_to") or t < d["effective_to"])

    def status_at(self, t):
        """{passage_id: con_hieu_luc | het_hieu_luc} TAI NGAY t (luu dem theo ngay). Dung cho bo loc hieu luc (RQ4)."""
        with self._status_lock:
            if t not in self._status_t:
                self._status_t[t] = {pid: "con_hieu_luc" if self.valid_at(pid, t) else "het_hieu_luc" for pid in self.ids}
            return self._status_t[t]

    def luu_y_hieu_luc(self, info):
        """Cau hoi nhac toi van ban KHONG con hieu luc tai ngay ap dung (vd Luat ANM 2018, NĐ 13/2023 - lop lich su,
        chi co metadata) -> cau luu y neu ro ngay het hieu luc va van ban thay the (RQ4)."""
        d = self.docs.get(info.get("doc_hint") or "")
        t = info.get("as_of")
        if not d or not t or (d.get("effective_to") is None or t < d["effective_to"]):
            return ""
        moi = [self.docs[x]["title"] for x in d.get("replaced_by", []) if x in self.docs]
        return (f"Lưu ý: {d['title']} đã hết hiệu lực từ ngày {d['effective_to']}"
                + (f", được thay thế bởi {', '.join(moi)}" if moi else "") + ". Câu trả lời dưới đây theo văn bản đang có hiệu lực.")

    def first_stage(self, q, k=50):
        if not self.dense:
            return self.bm25.search(q, k)
        if self.cfg.get("chi_vector"):      # "RAG thuan vector" (dong bo sung cho dung chu proposal)
            return self.dense.search(q, k)
        n = self.cfg["rrf_n"]
        return rrf([self.bm25.search(q, n), self.dense.search(q, n)], k=self.cfg["rrf_k"], top=k,
                   weights=[1.0, self.cfg["rrf_w"]])

    def _generate(self, question, ctx, as_of, strict=False, generator="extractive"):
        """-> (text, usage | None). Pha A: `generator` is a parameter, never read from shared cfg (PRD 8.3)."""
        if generator == "llm":
            from .llm_backends import call
            system, user = build_prompt(question + (STRICT if strict else ""), ctx, as_of)
            r = call(self.cfg["model"], system, user, self.cfg["max_tokens"])
            return r["text"], {"in_tok": r["in_tok"], "out_tok": r["out_tok"], "ms": r["ms"], "tham_so": r["tham_so"]}
        return generate_extractive(question, ctx), None

    def retrieve(self, question, as_of=None, today=None, on_stage=None):
        stage = on_stage or (lambda _name: None)
        stage("analyzing")
        info = analyze(question, today=today)          # Pha A: `today` passed down (PRD 8.3) so parity is reproducible
        if as_of:
            info["as_of"] = as_of
        status = self.status_at(info["as_of"]) if self.cfg["only_valid"] else self.status
        stage("retrieving")
        # 17.1 (15/10/2026): tang 1 nhan cau hoi CHI chuan hoa (khong mo rong viet tat), giong NB5/NB3
        ctx_ids = build_context(info["text_truy_hoi"], self.first_stage, self.g, self.ids, status, info["refs"],
                                m=self.cfg["m"], e=self.cfg["e"], n_seed=self.cfg["n_seed"],
                                cfg={"only_valid": self.cfg["only_valid"], **self.cfg.get("do_thi", {})},
                                entities=info.get("entities", ()), on_stage=on_stage)
        return info, ctx_ids, [{**c, "text": self.text[c["id"]]} for c in ctx_ids]

    def answer(self, question, *, generator, today=None, on_stage=None):
        """Pha A interface (PRD 8.3): generator "llm" | "extractive"; today = date for analyze(); on_stage(stage)."""
        stage = on_stage or (lambda _name: None)
        t0 = time.perf_counter()
        info, ctx_ids, ctx = self.retrieve(question, today=today, on_stage=on_stage)
        cset = {c["id"] for c in ctx}
        t1 = time.perf_counter()
        usage = {"model": self.cfg["model"] if generator == "llm" else "extractive", "in_tok": 0, "out_tok": 0,
                 "lan_goi": []}

        hl = (lambda uid: self.valid_at(uid, info["as_of"]))     # E3 theo ngay ap dung

        def gen(strict=False):
            stage("regenerating" if strict else "generating")
            text, u = self._generate(info["text_norm"], ctx, info["as_of"], strict, generator)
            if u:
                usage["in_tok"] += u["in_tok"]
                usage["out_tok"] += u["out_tok"]
                usage["lan_goi"].append(u)
            stage("verifying")
            return text, check(text, cset, self.g, self.vt, hl, cau_hoi=question)

        if ctx:
            ans, rep = gen()
            tries = 1
        else:                                            # khong con passage nao co hieu luc tai as_of -> tu choi, khong goi LLM
            ans, rep, tries = REFUSAL, check(REFUSAL, cset, self.g, self.vt), 0
        first = {"answer": ans, "check": rep}           # ban nhap dau tien - de do "truoc kiem tra" (ablation)
        if not rep["dat"] and generator == "llm" and self.cfg["regenerate"]:
            ans, rep = gen(strict=True)
            tries = 2
        fallback = False
        if not rep["dat"]:
            stage("fallback")
            ans = generate_extractive(question, ctx)
            rep = check(ans, cset, self.g, self.vt, hl, cau_hoi=question)
            fallback = True
        luu_y = self.luu_y_hieu_luc(info)
        refused = rep.get("tu_choi", False)      # chi tu choi khi KHONG con noi dung co trich dan (citation_check, 20/10/2026)
        trang_thai = "tu_choi" if refused else ("du_phong" if fallback or generator != "llm" else "tra_loi")
        nguon = {c["id"]: c for c in ctx_ids}
        cits = []
        for cid in rep["trich_dan"]:
            doc = self.docs.get(cid.split(".")[0], {})
            c = nguon.get(cid, {})
            cits.append({"id": cid, "vi_tri": vi_tri(cid, self.short), "van_ban": doc.get("title"),
                         "text": self.raw.get(cid, ""), "status": self.status.get(cid),
                         "hieu_luc_tu": doc.get("effective_from"), "nguon": c.get("nguon"), "ly_do": c.get("ly_do")})
        out = {
            "question": question, "as_of": info["as_of"], "trang_thai": trang_thai,
            "answer": (luu_y + "\n\n" if luu_y else "") + ans + ("" if refused else f"\n\n{DISCLAIMER}"),
            "luu_y_hieu_luc": luu_y,
            "citations": cits, "context": ctx_ids, "analysis": info, "check": rep, "first": first,
            "tries": tries, "fallback": fallback, "usage": usage,
            "ms": {"retrieval": round((t1 - t0) * 1000, 1), "total": round((time.perf_counter() - t0) * 1000, 1)},
        }
        if self.cfg["log"]:
            Path(self.cfg["log"]).parent.mkdir(parents=True, exist_ok=True)
            with open(self.cfg["log"], "a", encoding="utf-8") as f:
                f.write(json.dumps({k: out[k] for k in ("question", "answer", "trang_thai", "tries", "fallback", "ms")} |
                                   {"cited": rep["trich_dan"], "loi": rep["loi"],
                                    "in_tok": usage["in_tok"], "out_tok": usage["out_tok"]}, ensure_ascii=False) + "\n")
        return out


if __name__ == "__main__":
    qa = LegalQA({"log": None})
    r = qa.answer(" ".join(sys.argv[1:]) or "Bị lộ dữ liệu khách hàng thì phải báo cho ai trong bao lâu?",
                  generator="extractive")
    print(json.dumps({k: r[k] for k in ("question", "as_of", "trang_thai", "answer", "citations", "check", "tries",
                                        "fallback", "usage", "ms")}, ensure_ascii=False, indent=1))
