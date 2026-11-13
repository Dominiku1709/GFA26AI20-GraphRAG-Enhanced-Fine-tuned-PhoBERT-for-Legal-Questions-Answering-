# -*- coding: utf-8 -*-
"""
text_norm.py - HAM CHUAN HOA VAN BAN DUY NHAT CUA DU AN.
Moi chuoi di vao he thong (van ban luat, du lieu huan luyen, cau hoi nguoi dung)
deu phai qua ham normalize_text(). Khong ai duoc viet mot phien ban rieng.
"""
import re
import unicodedata

# 1. Ky tu dac biet -> ky tu chuan
CHAR_MAP = {
    "\u00a0": " ", "\u2007": " ", "\u202f": " ", "\t": " ",
    "\u200b": "", "\u200c": "", "\u200d": "", "\ufeff": "", "\u00ad": "",
    "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u00ab": '"', "\u00bb": '"',
    "\u2018": "'", "\u2019": "'",
    "\u2013": "-", "\u2014": "-", "\u2212": "-",
    "\u2026": "...",
    "\u00d0": "\u0110",   # "Ð" (Eth, hay gap sau OCR) -> "Đ"
    "\u00f0": "\u0111",   # "ð" -> "đ"
}

# 2. Dat dau thanh "kieu cu" (xoá, hoà, khoẻ, thuỷ) -> "kieu moi" (xóa, hòa, khỏe, thủy)
_TONES = {"\u0301", "\u0300", "\u0309", "\u0303", "\u0323"}
_VOWEL_AFTER = "a-zđăâêôơưáàảãạéèẻẽẹíìỉĩịóòỏõọúùủũụýỳỷỹỵ"
_PAT = re.compile(r"(?i)(?<![q])([ou])([aáàảãạeéèẻẽẹyýỳỷỹỵ])(?![" + _VOWEL_AFTER + r"])")


def _move_tone(m):
    a, b = m.group(1), m.group(2)
    d = unicodedata.normalize("NFD", b)
    tone = [c for c in d if c in _TONES]
    if not tone:
        return m.group(0)
    base_b = "".join(c for c in d if c not in _TONES)
    new_a = unicodedata.normalize("NFC", unicodedata.normalize("NFD", a) + tone[0])
    return new_a + unicodedata.normalize("NFC", base_b)


def normalize_tone(s: str) -> str:
    """Chuyen cach dat dau oa/oe/uy ve kieu moi; giu nguyen 'qu' (quý)."""
    return _PAT.sub(_move_tone, unicodedata.normalize("NFC", s))


def normalize_text(s: str, lower: bool = False) -> str:
    """NFC -> thay ky tu dac biet -> thong nhat dat dau -> gop khoang trang."""
    s = unicodedata.normalize("NFC", s)
    for k, v in CHAR_MAP.items():
        s = s.replace(k, v)
    s = normalize_tone(s)
    s = re.sub(r"[ ]{2,}", " ", s).strip()
    return s.lower() if lower else s


_SEGMENTER = None


def segment(s: str, backend: str = "pyvi") -> str:
    """Tach tu. Du an dung MOT backend duy nhat cho ca huan luyen va chay that.
    backend='vncorenlp' can goi init_vncorenlp() truoc."""
    s = normalize_text(s)
    if backend == "pyvi":
        from pyvi import ViTokenizer
        return ViTokenizer.tokenize(s)
    if backend == "vncorenlp":
        if _SEGMENTER is None:
            raise RuntimeError("Goi init_vncorenlp(save_dir) truoc")
        return " ".join(_SEGMENTER.word_segment(s))
    raise ValueError(backend)


def init_vncorenlp(save_dir: str):
    """Tai (lan dau) va khoi dong VnCoreNLP. Can Java."""
    global _SEGMENTER
    import os
    import py_vncorenlp
    os.makedirs(save_dir, exist_ok=True)
    if not any(f.endswith(".jar") for f in os.listdir(save_dir)):
        py_vncorenlp.download_model(save_dir=save_dir)
    _SEGMENTER = py_vncorenlp.VnCoreNLP(annotators=["wseg"], save_dir=save_dir)
