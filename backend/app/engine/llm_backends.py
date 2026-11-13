# -*- coding: utf-8 -*-
"""
llm_backends.py - Goi LLM qua MOT giao dien chung cho 3 cong (Chuong 19, Chuong 21).

Model chi dinh dang "<cong>:<ten_model>":
  anthropic:claude-sonnet-5            Claude (Anthropic API)            khoa: ANTHROPIC_API_KEY
  gemini:gemini-2.5-flash              Gemini (Google AI Studio API)     khoa: GEMINI_API_KEY (hoac GOOGLE_API_KEY)
  openai:gpt-5-mini                    OpenAI                            khoa: OPENAI_API_KEY
  ollama:qwen3.5:4b                    Ollama, API GOC /api/chat (khong qua lop OpenAI), mac dinh http://localhost:11434
                                       -> CACH CHAY CHINH cua nhom: Qwen nhe (< 5 GB) sinh cau tra loi cuoi cung.
                                          Tat suy nghi bang "think": false (truong chinh thuc cua API goc Ollama).
  llamacpp:qwen3.5-4b                  llama-server (llama.cpp, tuong thich OpenAI), mac dinh http://localhost:8080/v1
  vllm:Qwen/Qwen3.5-4B                 may chu vLLM tu dung (tuong thich OpenAI), mac dinh http://localhost:8000/v1
Khoa API CHI doc tu bien moi truong - khong ghi vao ma nguon, khong ghi vao log.

call(model, system, user, max_tokens=600) -> dict
  {text, in_tok, out_tok, ms, model, stop, tham_so}
  in_tok/out_tok lay tu bao cao 'usage' cua nha cung cap (con so tinh tien that), khong phai uoc luong.

Ghi chu ve tham so (ghi vao 'tham_so' de bao cao tai lap duoc):
  - temperature = 0 khi mo hinh cho phep. KHONG phai mo hinh nao cung cho: Claude tu Opus 4.7 tro di tra loi 400 neu dat
    temperature (thu roi lui ve mac dinh); mo hinh suy luan OpenAI (gpt-5*, o*) khong nhan temperature -> dat
    reasoning_effort="minimal"; Gemini 3: Google khuyen giu temperature mac dinh -> dat GEMINI_TEMPERATURE neu can.
    => Tai lap duoc bang: co dinh ten phien ban mo hinh + ghi tham so + chay lap 3 lan tren 1 tap con de do do dao dong.
  - Tat "thinking" khi co the (Qwen3/3.5/3.6: chat_template_kwargs.enable_thinking=False; Gemini 2.5: thinking_budget=0)
    vi token suy nghi duoc TINH NHU TOKEN DAU RA (ton thoi gian GPU / tien) va lam sai lech so token so sanh.
    Qwen3.5 tro di BO cong tac mem "/no_think" -> phai dung chat_template_kwargs (llama-server can --jinja;
    nen chay them --reasoning-budget 0 de chan ca phia may chu).
"""
import os
import re
import time

THINK = re.compile(r"<think>.*?</think>\s*", re.S)


def _split(model):
    if ":" not in model:
        raise ValueError(f"Model phai co dang <cong>:<ten>, vd anthropic:claude-haiku-4-5 (nhan: {model})")
    backend, name = model.split(":", 1)
    return backend.lower(), name


def call(model, system, user, max_tokens=600, json_mode=False):
    """json_mode (Ch.20B, mac dinh False = hanh vi cu): chi Ollama dung (format: "json"); cong khac bo qua."""
    backend, name = _split(model)
    t0 = time.perf_counter()
    if backend == "anthropic":
        r = _anthropic(name, system, user, max_tokens)
    elif backend == "gemini":
        r = _gemini(name, system, user, max_tokens)
    elif backend == "ollama":
        r = _ollama(name, system, user, max_tokens, json_mode=json_mode)
    elif backend in ("openai", "vllm", "llamacpp"):
        r = _openai_compat(backend, name, system, user, max_tokens)
    else:
        raise ValueError(f"Cong khong ho tro: {backend}")
    r["text"] = THINK.sub("", r["text"] or "").strip()
    r.update(ms=round((time.perf_counter() - t0) * 1000, 1), model=model)
    return r


def _anthropic(name, system, user, max_tokens):
    """Claude: tu Opus 4.7 tro di API tra loi 400 neu gui temperature/top_p/top_k khac mac dinh, va SDK moi da bo tham so
    temperature khoi messages.create. Thu gui temperature=0 qua extra_body (mo hinh cu, vd Haiku 4.5, con nhan);
    neu bi tu choi vi temperature thi goi lai voi mac dinh va GHI LAI vao tham_so."""
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    kw = dict(model=name, max_tokens=max_tokens, system=system, messages=[{"role": "user", "content": user}])
    try:
        msg = client.messages.create(extra_body={"temperature": 0}, **kw)
        ts = {"temperature": 0}
    except anthropic.BadRequestError as e:
        if "temperature" not in str(e).lower() and "sampling" not in str(e).lower():
            raise
        msg = client.messages.create(**kw)
        ts = {"temperature": "mac_dinh (mo hinh khong cho dat)"}
    return {"text": "".join(b.text for b in msg.content if b.type == "text"), "in_tok": msg.usage.input_tokens,
            "out_tok": msg.usage.output_tokens, "stop": msg.stop_reason, "tham_so": ts}


def _gemini(name, system, user, max_tokens):
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY") or os.environ["GOOGLE_API_KEY"])
    temp = os.environ.get("GEMINI_TEMPERATURE")
    temp = float(temp) if temp else (None if name.startswith("gemini-3") else 0.0)
    cfg = {"system_instruction": system, "max_output_tokens": max_tokens}
    if temp is not None:
        cfg["temperature"] = temp
    level = None
    if name.startswith("gemini-2.5"):
        cfg["thinking_config"] = types.ThinkingConfig(thinking_budget=0)
    elif name.startswith("gemini-3"):                     # Gemini 3 khong tat han duoc suy nghi -> dat muc thap
        level = os.environ.get("GEMINI_THINKING_LEVEL", "low")
        cfg["thinking_config"] = types.ThinkingConfig(thinking_level=level)
    r = client.models.generate_content(model=name, contents=user, config=types.GenerateContentConfig(**cfg))
    u = r.usage_metadata
    out = (u.candidates_token_count or 0) + (getattr(u, "thoughts_token_count", 0) or 0)   # token suy nghi tinh nhu dau ra
    return {"text": r.text or "", "in_tok": u.prompt_token_count, "out_tok": out,
            "stop": str(r.candidates[0].finish_reason) if r.candidates else None,
            "tham_so": {"temperature": temp if temp is not None else "mac_dinh",
                        "thinking": "budget=0" if name.startswith("gemini-2.5") else (f"level={level}" if level else "mac_dinh"),
                        "token_suy_nghi": getattr(u, "thoughts_token_count", 0) or 0}}


def _openai_compat(backend, name, system, user, max_tokens):
    from openai import OpenAI
    base = {"openai": os.environ.get("OPENAI_BASE_URL"), "vllm": os.environ.get("VLLM_BASE_URL", "http://localhost:8000/v1"),
            "llamacpp": os.environ.get("LLAMACPP_BASE_URL", "http://localhost:8080/v1")}[backend]
    key = os.environ["OPENAI_API_KEY"] if backend == "openai" else os.environ.get("LOCAL_API_KEY", "khong-can")
    client = OpenAI(api_key=key, base_url=base) if base else OpenAI(api_key=key)
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    kw, ts = {}, {}
    reasoning = backend == "openai" and re.match(r"(gpt-5|o\d)", name)
    if reasoning:
        kw.update(max_completion_tokens=max_tokens, reasoning_effort="minimal")
        ts = {"temperature": "mac_dinh", "reasoning_effort": "minimal"}
    else:
        kw.update(max_tokens=max_tokens, temperature=0)
        ts = {"temperature": 0}
    seed = os.environ.get("LLM_SEED")
    if seed and backend != "openai":
        kw["seed"] = int(seed)
        ts["seed"] = int(seed)
    if "qwen3" in name.lower():                    # tat che do suy nghi cua Qwen3 / Qwen3.5 / Qwen3.6
        kw["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}
        ts["enable_thinking"] = False
    r = client.chat.completions.create(model=name, messages=msgs, **kw)
    msg = r.choices[0].message
    if not (msg.content or "").strip() and getattr(msg, "reasoning_content", None):
        ts["canh_bao"] = "mo hinh chi tra reasoning_content - kiem tra lai viec tat thinking"
    return {"text": msg.content or "", "in_tok": r.usage.prompt_tokens,
            "out_tok": r.usage.completion_tokens, "stop": r.choices[0].finish_reason, "tham_so": ts}


def _ollama(name, system, user, max_tokens, json_mode=False):
    """Ollama, API goc /api/chat. think=false tat che do suy nghi (Qwen3.5 khong con cong tac "/no_think").
    num_ctx dat ro (mac dinh cua Ollama co the nho hon prompt B0 + 600 token dau ra).
    So token lay tu prompt_eval_count / eval_count do Ollama bao; toc do = eval_count / eval_duration."""
    import json
    import urllib.request
    base = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    if not base.startswith("http"):
        base = "http://" + base
    opts = {"temperature": 0, "num_predict": max_tokens, "num_ctx": int(os.environ.get("OLLAMA_NUM_CTX", 8192)),
            # Qwen3.5 tren Ollama mac dinh presence_penalty 1.5 (log NB9 16/10/2026): phat token da xuat hien -> lam lech
            # viec chep lai ma [L91_2025...] va con so. Dat ro 0 / 1.0 de cau tra loi chi phu thuoc greedy.
            "presence_penalty": 0.0, "frequency_penalty": 0.0, "repeat_penalty": 1.0}
    seed = os.environ.get("LLM_SEED")
    if seed:
        opts["seed"] = int(seed)
    body = {"model": name, "stream": False, "think": False, "options": opts,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if json_mode:                       # Ch.20B buoc 1 (trich tinh tiet): ep dau ra la JSON hop le
        body["format"] = "json"
    # NB9 19/10/2026: cung prompt, temperature 0 ma ban nhap khac nhau 9/10 cau; log cho thay may chu dung lai bo nho dem
    # prompt (cached n_tokens, restored context checkpoint) giua cac cau. OLLAMA_REQ_KEEP_ALIVE=0 -> go mo hinh sau moi
    # lan goi, lan sau tinh lai tu dau (khong dung bo nho dem). Mac dinh khong dat = hanh vi cu.
    ka = os.environ.get("OLLAMA_REQ_KEEP_ALIVE")
    if ka is not None:
        body["keep_alive"] = int(ka) if ka.lstrip("-").isdigit() else ka
    req = urllib.request.Request(base + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=float(os.environ.get("OLLAMA_TIMEOUT", 600))) as f:
        r = json.loads(f.read())
    msg = r.get("message", {})
    ts = {"temperature": 0, "think": False, "num_ctx": opts["num_ctx"], "presence_penalty": 0.0, "repeat_penalty": 1.0, **({"seed": opts["seed"]} if seed else {})}
    if msg.get("thinking"):
        ts["canh_bao"] = "mo hinh van tra 'thinking' du da gui think=false"
    ev, evd = r.get("eval_count", 0), r.get("eval_duration", 0)
    if ka is not None:
        ts["keep_alive"] = body["keep_alive"]
    ts["toc_do_sinh"] = round(ev / (evd / 1e9), 1) if evd else None             # token/giay tren may dang chay
    pe, ped = r.get("prompt_eval_count", 0), r.get("prompt_eval_duration", 0)
    ts["toc_do_doc_prompt"] = round(pe / (ped / 1e9), 1) if ped else None
    return {"text": msg.get("content", ""), "in_tok": pe, "out_tok": ev, "stop": r.get("done_reason"), "tham_so": ts}


def count_claude(model_name, system, user):
    """So token DAU VAO that cua Claude (API count_tokens, mien phi, co gioi han toc do)."""
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    return client.messages.count_tokens(model=model_name, system=system,
                                        messages=[{"role": "user", "content": user}]).input_tokens


# =====================================================================================================================
# Ch.20B - ADAPTER cho nhanh suy luan tinh huong (case_facts.py, irac.py, case_pipeline.py).
# Code 20B goi llm.generate(system, user, json_mode, max_tokens) -> str. Lop TeamLLM boc lai call() o tren nen GIU
# NGUYEN tham so da chot cua nhom (Qwen3.5 qua Ollama API goc, think=false, presence_penalty=0, repeat_penalty=1,
# num_ctx, seed, keep_alive) va dem token that. KHONG thay the call(): nhanh tra cuu (Ch.19-21) van goi call() nhu cu.
# =====================================================================================================================
import json as _json  # noqa: E402
from pathlib import Path as _Path  # noqa: E402

_ROOT = _Path(__file__).resolve().parents[1]


class LLMError(RuntimeError):
    """Loi khi goi LLM (mat ket noi, het thoi gian, phan hoi sai dinh dang)."""


def strip_think(text):
    return THINK.sub("", text or "").strip()


class TeamLLM:
    """llm.generate(...) -> str ; llm.usage = token/thoi gian cong don ; llm.describe() -> "ollama:qwen3.5:4b"."""

    def __init__(self, model, pilot=False):
        backend, _ = _split(model)                     # kiem tra dang "<cong>:<ten>" ngay khi tao
        if backend not in ("anthropic", "gemini", "ollama", "openai", "vllm", "llamacpp"):
            raise ValueError(f"Cong khong ho tro: {backend} (model phai co dang <cong>:<ten>, vd ollama:qwen3.5:4b)")
        self.model, self.pilot = model, pilot
        self.reset_usage()

    def reset_usage(self):
        self.usage = {"model": self.model, "in_tok": 0, "out_tok": 0, "lan_goi": []}

    def generate(self, system, user, json_mode=False, max_tokens=800):
        try:
            r = call(self.model, system, user, max_tokens, json_mode=json_mode)
        except Exception as e:  # noqa: BLE001  (URLError, timeout, loi HTTP cua nha cung cap...)
            raise LLMError(f"{type(e).__name__}: {e}") from e
        self.usage["in_tok"] += r.get("in_tok") or 0
        self.usage["out_tok"] += r.get("out_tok") or 0
        self.usage["lan_goi"].append({k: r.get(k) for k in ("in_tok", "out_tok", "ms", "stop")} | {"json_mode": json_mode})
        return r["text"]

    def describe(self):
        return self.model + (" (pilot)" if self.pilot else "")


class MockLLM:
    """GIA LAP (lay tu 20B): tra loi viet tay trong data/cases/mock_llm.jsonl - CHI de test duong ong.
    Khong phai dau ra cua mo hinh that; khong dung so lieu cua no de bao cao."""
    model = "mock"
    pilot = False

    def __init__(self, path=_ROOT / "data" / "cases" / "mock_llm.jsonl"):
        self.rows = [_json.loads(x) for x in _Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
        self.calls = {}
        self.reset_usage()

    def reset_usage(self):
        self.usage = {"model": "mock", "in_tok": 0, "out_tok": 0, "lan_goi": []}

    def generate(self, system, user, json_mode=False, max_tokens=800):
        loai = "facts" if json_mode else ("irac" if "VẤN ĐỀ" in system else "tra_cuu")
        hits = [r for r in self.rows if r["loai"] == loai and r["khop"] in user]
        self.usage["lan_goi"].append({"json_mode": json_mode})
        if not hits:
            return ""
        key = (loai, hits[0]["khop"])
        self.calls[key] = self.calls.get(key, 0) + 1
        same = sorted(hits, key=lambda r: r.get("lan", 1))
        return strip_think(next((r for r in same if r.get("lan", 1) == self.calls[key]), same[-1])["tra_loi"])

    def describe(self):
        return "mock (GIA LAP)"


def get_llm(cfg=None):
    """cfg: None | "none" | "mock" | "<cong>:<ten>" | {"model": ..., "pilot": bool}. "none"/None -> None (khong dung LLM:
    trich tinh tiet bang quy tac + khung IRAC du phong)."""
    if cfg in (None, "", "none") or (isinstance(cfg, dict) and cfg.get("model") in (None, "", "none")):
        return None
    if isinstance(cfg, str):
        cfg = {"model": cfg}
    if cfg["model"] == "mock":
        return MockLLM()
    return TeamLLM(cfg["model"], pilot=bool(cfg.get("pilot")))


def parse_json(text):
    """Lay doi tuong JSON dau tien trong chuoi (mo hinh nho hay boc ```json ... ``` hoac noi them chu). Lay tu 20B."""
    if not text:
        return None
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.S)
    try:
        return _json.loads(t)
    except _json.JSONDecodeError:
        pass
    m = re.search(r"\{.*\}", t, flags=re.S)
    if m:
        try:
            return _json.loads(m.group(0))
        except _json.JSONDecodeError:
            return None
    return None
