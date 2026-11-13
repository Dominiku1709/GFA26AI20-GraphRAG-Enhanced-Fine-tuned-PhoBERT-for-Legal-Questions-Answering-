# -*- coding: utf-8 -*-
"""
retrievers.py - Cac bo truy hoi dung chung giao dien: .index(passages) va .search(query, k) -> [(id, diem)]
  BM25Retriever     : rank_bm25 tren van ban da chuan hoa + tach tu (baseline bat buoc)
  TfidfRetriever    : TF-IDF (unigram + bigram tu)
  LsaRetriever      : TF-IDF -> SVD (vector dac "ngheo", chi de thu duong ong vector/FAISS khi chua co GPU)
  DenseRetriever    : SentenceTransformer (PhoBERT fine-tune, bi-encoder co san...) - CAN GPU/mang, chua chay thu
  rrf               : tron nhieu bang xep hang (Reciprocal Rank Fusion)
"""
import re
import sys
from pathlib import Path

import numpy as np

from .text_norm import normalize_text, segment  # noqa: E402


def tokens(s, normalize=True):
    """normalize=False: chi NFC + chu thuong (dung de do dong gop cua chuan hoa o cau hoi)."""
    if normalize:
        seg = segment(normalize_text(s, lower=True))
    else:
        import unicodedata
        from pyvi import ViTokenizer
        seg = ViTokenizer.tokenize(unicodedata.normalize("NFC", s).lower())
    return [t for t in seg.split() if re.search(r"\w", t)]


class BM25Retriever:
    def __init__(self, normalize=True, k1=1.5, b=0.75):
        self.normalize, self.k1, self.b = normalize, k1, b

    def index(self, passages):
        from rank_bm25 import BM25Okapi
        self.ids = [p["id"] for p in passages]
        self.bm = BM25Okapi([tokens(p["text"], self.normalize) for p in passages], k1=self.k1, b=self.b)
        return self

    def search(self, q, k=50):
        sc = self.bm.get_scores(tokens(q, self.normalize))
        top = np.argsort(-sc)[:k]
        return [(self.ids[i], float(sc[i])) for i in top]


class TfidfRetriever:
    def index(self, passages):
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.ids = [p["id"] for p in passages]
        self.vec = TfidfVectorizer(analyzer=lambda s: tokens(s), ngram_range=(1, 1), sublinear_tf=True)
        self.X = self.vec.fit_transform([p["text"] for p in passages])
        return self

    def search(self, q, k=50):
        sc = (self.X @ self.vec.transform([q]).T).toarray().ravel()
        top = np.argsort(-sc)[:k]
        return [(self.ids[i], float(sc[i])) for i in top]


class LsaRetriever(TfidfRetriever):
    def __init__(self, dim=128, seed=42):
        self.dim, self.seed = dim, seed

    def index(self, passages):
        from sklearn.decomposition import TruncatedSVD
        super().index(passages)
        self.svd = TruncatedSVD(self.dim, random_state=self.seed)
        self.E = self.svd.fit_transform(self.X).astype("float32")
        self.E /= np.linalg.norm(self.E, axis=1, keepdims=True) + 1e-9
        return self

    def encode(self, texts):
        v = self.svd.transform(self.vec.transform(texts)).astype("float32")
        return v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)

    def search(self, q, k=50):
        sc = self.E @ self.encode([q])[0]
        top = np.argsort(-sc)[:k]
        return [(self.ids[i], float(sc[i])) for i in top]


class DenseRetriever:
    """Bi-encoder bat ky cua sentence-transformers. PhoBERT: van ban phai TACH TU truoc (segment=True).
    Mo hinh e5 can tien to 'query: ' / 'passage: '. CHUA chay thu trong tai lieu."""

    def __init__(self, model_name, segment_input=True, q_prefix="", p_prefix="", max_len=256, batch=32):
        from sentence_transformers import SentenceTransformer
        self.m = SentenceTransformer(model_name, device="cpu")  # Pha A: PhoBERT on CPU (PRD 8.5), as in the reference
        self.m.max_seq_length = max_len
        self.seg, self.qp, self.pp, self.batch = segment_input, q_prefix, p_prefix, batch

    def _prep(self, s):
        s = normalize_text(s)
        return segment(s) if self.seg else s

    def encode(self, texts, prefix=""):
        return self.m.encode([prefix + self._prep(t) for t in texts], batch_size=self.batch,
                             normalize_embeddings=True, convert_to_numpy=True).astype("float32")

    def index(self, passages):
        self.ids = [p["id"] for p in passages]
        self.E = self.encode([p["text"] for p in passages], self.pp)
        return self

    def search(self, q, k=50):
        sc = self.E @ self.encode([q], self.qp)[0]
        top = np.argsort(-sc)[:k]
        return [(self.ids[i], float(sc[i])) for i in top]


class IndexedDenseRetriever:
    """Bi-encoder + chi muc FAISS DUNG SAN (Chuong 16): chi ma hoa CAU HOI, khong ma hoa lai 4.056 doan.
    index_dir do finetune/ch16_rrf_dev.py tao (faiss.index + meta.json, info.encoder = ten mo hinh)."""

    def __init__(self, model_name, vector_index, segment_input=True, max_len=256, only_valid=False):
        self.enc = DenseRetriever(model_name, segment_input=segment_input, max_len=max_len)
        self.vi = vector_index                # Pha A: build_index.VectorIndex over pgvector instead of a faiss.index dir
        self.only_valid = only_valid      # loc hieu luc lam o pipeline theo ngay ap dung, khong lam o day

    def search(self, q, k=50):
        return self.vi.search(self.enc.encode([q], self.enc.qp)[0], k=k, only_valid=self.only_valid)


def rrf(rankings, k=60, top=50, weights=None):
    """Reciprocal Rank Fusion: diem(d) = sum w_he / (k + hang(d)). rankings: list cac list [(id, diem)].
    weights: trong so tung he thong (Chuong 16.3, "RRF co trong so"); None = moi he thong 1."""
    s = {}
    weights = weights or [1.0] * len(rankings)
    for r, w in zip(rankings, weights):
        for rank, (d, _) in enumerate(r, start=1):
            s[d] = s.get(d, 0.0) + w / (k + rank)
    return sorted(s.items(), key=lambda x: -x[1])[:top]
