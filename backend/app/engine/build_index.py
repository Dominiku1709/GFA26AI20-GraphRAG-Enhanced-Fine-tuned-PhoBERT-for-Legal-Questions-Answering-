# -*- coding: utf-8 -*-
"""
build_index.py - Chi muc vector FAISS cho retriever (Chuong 16).
  VectorIndex.build(encoder, passages) -> luu data/index/<ten>/{faiss.index, meta.json}
  VectorIndex.load(dir).search(qvec, k, only_valid=True)
IndexFlatIP + vector da chuan hoa = tim kiem CHINH XAC theo cosine. Voi vai nghin passage, khong can index xap xi.
Loc hieu luc (RQ4): lay du ra (k*4) roi bo passage thuoc van ban 'het_hieu_luc'.
"""
import json
from pathlib import Path

import numpy as np


class VectorIndex:
    def __init__(self, index, meta):
        self.index, self.meta = index, meta

    @classmethod
    def build(cls, vectors, passages, out_dir=None, info=None):
        import faiss                                # Pha A: offline only (migrate group), not a runtime dependency
        vectors = np.ascontiguousarray(vectors, dtype="float32")
        faiss.normalize_L2(vectors)
        idx = faiss.IndexFlatIP(vectors.shape[1])
        idx.add(vectors)
        meta = {"ids": [p["id"] for p in passages], "status": [p.get("status") for p in passages], "info": info or {}}
        obj = cls(idx, meta)
        if out_dir:
            Path(out_dir).mkdir(parents=True, exist_ok=True)
            faiss.write_index(idx, str(Path(out_dir) / "faiss.index"))
            Path(out_dir, "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        return obj

    @classmethod
    def load(cls, d):
        import faiss
        return cls(faiss.read_index(str(Path(d) / "faiss.index")),
                   json.loads(Path(d, "meta.json").read_text(encoding="utf-8")))

    @classmethod
    def load_pg(cls, bind):
        """Pha A (PRD D2, 8.1): the same exact inner-product index, served by PostgreSQL + pgvector."""
        from app.repositories.vector_store import PgVectorIndex
        index = PgVectorIndex(bind)
        return cls(index, index.meta())

    def search(self, qvec, k=50, only_valid=True):
        q = np.ascontiguousarray(np.atleast_2d(qvec), dtype="float32")
        q = q / np.linalg.norm(q, axis=1, keepdims=True)   # Pha A: numpy instead of faiss.normalize_L2
        D, I = self.index.search(q, min(k * 4 if only_valid else k, self.index.ntotal))
        out = []
        for s, i in zip(D[0], I[0]):
            if i < 0 or (only_valid and self.meta["status"][i] == "het_hieu_luc"):
                continue
            out.append((self.meta["ids"][i], float(s)))
            if len(out) == k:
                break
        return out
