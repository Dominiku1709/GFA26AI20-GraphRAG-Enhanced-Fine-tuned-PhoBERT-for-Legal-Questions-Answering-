"""Produce the parity reference `reference_dev50.jsonl` (PRD 12.2) with the ORIGINAL engine of the research repo.

Kept here only as the record of how the reference was made; the app never imports it (CLAUDE.md: no other repo).
Run it with the research repo's Python environment (Anaconda on the demo machine), not the app's uv env:

  C:/Users/HOME/anaconda3/python.exe docs/parity/export_reference.py ^
      --research-repo D:/KEEP/FPTUni/DH_FPT/FPTU/Syllabuses/Sem9_2/capstone/code/legal-graphrag_20B ^
      --qa backend/tests/parity/qa_dev.jsonl --out backend/tests/parity/reference_dev50.jsonl

Conditions (PRD 12.2): PhoBERT on CPU, today = 2026-11-03, generator = extractive, the frozen configuration
(`cau_hinh_phan_iv`, as in the demo), networkx graph. The research code runs unchanged; the only difference from
calling `LegalQA.answer(question)` is that `analyze` gets `today` fixed instead of the real date (PRD 8.3).
"""

import argparse
import datetime
import functools
import hashlib
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

TODAY = datetime.date(2026, 11, 3)
ENCODER = "F1-D2-s42"
CONTEXT_KEYS = ("id", "nguon", "ly_do")


def jsonable(value):
    if isinstance(value, set | frozenset):
        return sorted(value)
    if hasattr(value, "item"):  # numpy scalar
        return value.item()
    raise TypeError(f"not JSON serializable: {type(value).__name__}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--research-repo", type=Path, required=True)
    parser.add_argument("--qa", type=Path, required=True, help="qa_dev.jsonl (50 questions); never qa_test")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=int, help="only the first N questions (smoke test)")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if "qa_test" in args.qa.name:
        print("Từ chối: chỉ dùng qa_dev (PRD 12.3).")
        return 1

    os.environ["CUDA_VISIBLE_DEVICES"] = ""  # PhoBERT on CPU; must be set before torch is imported
    repo = args.research_repo.resolve()
    sys.path.insert(0, str(repo / "src"))
    import pipeline
    import query_preprocess
    import torch

    assert not torch.cuda.is_available(), "PhoBERT must run on CPU (PRD 12.2)"
    pipeline.analyze = functools.partial(query_preprocess.analyze, today=TODAY)
    qa = pipeline.LegalQA(
        {**pipeline.cau_hinh_phan_iv(ENCODER), "generator": "extractive", "log": None, "only_valid": True}
    )
    assert qa.dense is not None, "dense retriever not loaded: RRF(BM25, PhoBERT) is required"

    questions = [json.loads(line) for line in args.qa.read_text(encoding="utf-8").splitlines() if line.strip()]
    questions = questions[: args.limit] if args.limit else questions
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="\n") as handle:
        for number, q in enumerate(questions, 1):
            out = qa.answer(q["question"])
            top = qa.first_stage(out["analysis"]["text_truy_hoi"], 50)
            record = {
                "qid": q["qid"],
                "analysis": out["analysis"],
                "first_stage_top50": [[doc_id, float(score)] for doc_id, score in top],
                "context": [{key: c.get(key) for key in CONTEXT_KEYS} for c in out["context"]],
                "answer": out["answer"],
                "trang_thai": out["trang_thai"],
                "citations_ids": [c["id"] for c in out["citations"]],
                "check": out["check"],
            }
            handle.write(json.dumps(record, ensure_ascii=False, default=jsonable) + "\n")
            print(f"{number}/{len(questions)} {q['qid']} {out['trang_thai']}", flush=True)

    git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    versions = {}
    for name in ("torch", "transformers", "sentence_transformers", "faiss", "numpy", "rank_bm25", "pyvi", "networkx"):
        try:
            versions[name] = getattr(__import__(name), "__version__", "?")
        except ImportError:
            versions[name] = None
    meta = {
        "research_repo_commit": git("rev-parse", "HEAD"),
        "research_repo_src_dirty": bool(git("status", "--porcelain", "src", "data", "finetune")),
        "today": TODAY.isoformat(),
        "generator": "extractive",
        "device": "cpu",
        "questions": len(questions),
        "qa_sha256": hashlib.sha256(args.qa.read_bytes()).hexdigest(),
        "python": platform.python_version(),
        "versions": versions,
        "created_at": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
    }
    args.out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
