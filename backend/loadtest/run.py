"""Run the whole load test matrix (PRD 12.4) and write a Markdown summary.

Starts its own API in `QA_MODE=real` (needs `docker compose up -d postgres neo4j redis` and native Ollama), then for
each question set and user count: clears the answer cache, runs Locust headless, samples GPU memory, summarises.

  cd backend
  uv run --group loadtest python loadtest/run.py                                # 1/3/5/10 users, sets a and b
  uv run --group loadtest python loadtest/run.py --questions my_questions.jsonl --run-time 300

Only for the sign-up counter the API runs with REGISTER_RATE_LIMIT=1000/minute: every virtual user registers from
127.0.0.1, while real users come from different addresses. Every other setting is the normal `.env`.
"""

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import redis

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402

SET_NAMES = {"a": "(a) câu không trùng", "b": "(b) 50% câu lặp"}


def percentile(values: list[float], q: float) -> float | None:
    """Linear interpolation, same as PostgreSQL percentile_cont."""
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def summarise(records: list[dict[str, Any]], vram_peak_mb: int | None) -> dict[str, Any]:
    """Throughput is over the span from the first question sent to the last one finished: a run that used up the
    question file stops early, and dividing by the planned run time would understate it."""
    answers = [r for r in records if "answer" in r]
    misses = [r for r in answers if not r["cache_hit"]]
    hits = [r for r in answers if r["cache_hit"]]
    queued = [r for r in misses if "eta_seconds" in r]
    deltas = [r["eta_seconds"] - r["timings"]["queue_wait"] / 1000 for r in queued]
    span = max(r["started"] + r["wall_ms"] / 1000 for r in records) - min(r["started"] for r in records)
    return {
        "requests": len(records),
        "new_questions": sum(not r["repeat"] for r in records),
        "answers": len(answers),
        "per_minute": len(answers) / (span / 60) if span > 0 else None,
        "rate_limited": sum(r.get("http") == 429 for r in records),
        "busy": sum(r.get("http") == 503 for r in records),
        "other_errors": sum(
            r.get("http") not in (200, 429, 503) or (r.get("http") == 200 and "answer" not in r) for r in records
        ),
        "cache_hit_rate": len(hits) / len(answers) if answers else None,
        "miss_wall_p50": percentile([r["wall_ms"] for r in misses], 0.5),
        "miss_wall_p95": percentile([r["wall_ms"] for r in misses], 0.95),
        "miss_server_p50": percentile([r["timings"]["total"] for r in misses], 0.5),
        "miss_server_p95": percentile([r["timings"]["total"] for r in misses], 0.95),
        "queue_wait_p95": percentile([r["timings"]["queue_wait"] for r in misses], 0.95),
        "hit_wall_p50": percentile([r["wall_ms"] for r in hits], 0.5),
        "hit_wall_p95": percentile([r["wall_ms"] for r in hits], 0.95),
        "eta_samples": len(queued),
        "eta_bias_s": sum(deltas) / len(deltas) if deltas else None,
        "eta_abs_s": sum(abs(d) for d in deltas) / len(deltas) if deltas else None,
        "vram_peak_mb": vram_peak_mb,
    }


class VramSampler(threading.Thread):
    def __init__(self) -> None:
        super().__init__(daemon=True)
        self.peak: int | None = None
        self._stop_event = threading.Event()

    def run(self) -> None:
        while not self._stop_event.wait(1):
            try:
                out = subprocess.run(
                    ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                    capture_output=True,
                    text=True,
                    timeout=5,
                ).stdout
                used = int(out.split()[0])
            except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
                continue  # no NVIDIA GPU / driver: VRAM stays unknown
            self.peak = max(self.peak or 0, used)

    def stop(self) -> int | None:
        self._stop_event.set()
        self.join()
        return self.peak


def wait_ready(base: str, timeout: float = 600) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            health = httpx.get(f"{base}/api/v1/health", timeout=5).json()
            if health["components"]["engine"]["state"] == "up":
                return
            if health["components"]["engine"]["state"] == "down":
                raise SystemExit(f"Engine failed to load: {health}")
        except httpx.HTTPError:
            pass
        time.sleep(3)
    raise SystemExit("API not ready in time")


def warm_up(base: str) -> None:
    """One question first so the model is in VRAM before the first measured run (not counted)."""
    with httpx.Client(base_url=f"{base}/api/v1", timeout=600) as c:
        user = {"username": f"lt.warmup.{int(time.time())}", "password": "mat-khau-load-test"}
        token = c.post("/auth/register", json=user).json()["access_token"]
        c.headers["Authorization"] = f"Bearer {token}"
        cid = c.post("/conversations", json={"title": None}).json()["id"]
        c.post(f"/conversations/{cid}/messages", json={"content": "Dữ liệu cá nhân là gì?", "generator": "llm"})


def table(rows: list[tuple[str, int, dict[str, Any]]], question_count: int) -> str:
    def f(value: float | None, digits: int = 0, scale: float = 1) -> str:
        return "—" if value is None else f"{value / scale:.{digits}f}"

    lines = [
        "| Bộ | User | Câu gửi (mới) | Trả lời | Câu/phút | 429 | 503 | Lỗi khác | Cache hit "
        "| Chờ+trả lời p50 / p95 (s) | Xử lý server p50 / p95 (s) | Chờ hàng đợi p95 (s) | Cache hit p50 (ms) "
        "| ETA lệch TB / tuyệt đối (s, n) | VRAM đỉnh (MiB) |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for set_name, users, s in rows:
        hit_rate = "—" if s["cache_hit_rate"] is None else f"{s['cache_hit_rate']:.0%}"
        used_up = ", hết bộ câu" if s["new_questions"] >= question_count else ""
        eta = "—" if not s["eta_samples"] else f"{s['eta_bias_s']:+.1f} / {s['eta_abs_s']:.1f} (n={s['eta_samples']})"
        lines.append(
            f"| {SET_NAMES[set_name]} | {users} | {s['requests']} ({s['new_questions']}{used_up}) | {s['answers']} "
            f"| {f(s['per_minute'], 1)} "
            f"| {s['rate_limited']} | {s['busy']} | {s['other_errors']} | {hit_rate} "
            f"| {f(s['miss_wall_p50'], 1, 1000)} / {f(s['miss_wall_p95'], 1, 1000)} "
            f"| {f(s['miss_server_p50'], 1, 1000)} / {f(s['miss_server_p95'], 1, 1000)} "
            f"| {f(s['queue_wait_p95'], 1, 1000)} | {f(s['hit_wall_p50'])} | {eta} | {f(s['vram_peak_mb'])} |"
        )
    return "\n".join(lines)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser()
    parser.add_argument("--users", default="1,3,5,10")
    parser.add_argument("--sets", default="a,b")
    parser.add_argument("--run-time", type=int, default=240, help="seconds per run")
    parser.add_argument("--questions", type=Path, default=BACKEND_DIR / "tests" / "parity" / "qa_dev.jsonl")
    parser.add_argument("--port", type=int, default=8013)
    parser.add_argument("--out-dir", type=Path, default=BACKEND_DIR / "loadtest" / "results")
    args = parser.parse_args()

    settings = get_settings()
    base = f"http://127.0.0.1:{args.port}"
    out_dir = args.out_dir / datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out_dir.mkdir(parents=True)
    env = {**os.environ, "QA_MODE": "real", "REGISTER_RATE_LIMIT": "1000/minute", "LOG_LEVEL": "WARNING"}
    server_log = (out_dir / "server.log").open("w", encoding="utf-8")
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(args.port)],
        cwd=BACKEND_DIR,
        env=env,
        stdout=server_log,
        stderr=subprocess.STDOUT,
    )
    rows: list[tuple[str, int, dict[str, Any]]] = []
    try:
        wait_ready(base)
        warm_up(base)
        cache = redis.Redis.from_url(settings.redis_url)
        for set_name in args.sets.split(","):
            for users in (int(u) for u in args.users.split(",")):
                for key in cache.scan_iter("qa:*"):  # every run starts with a cold cache
                    cache.delete(key)
                result = out_dir / f"set{set_name}_u{users}.jsonl"
                print(f"Chạy bộ {set_name}, {users} user, {args.run_time} giây...", flush=True)
                sampler = VramSampler()
                sampler.start()
                subprocess.run(
                    [
                        sys.executable, "-m", "locust", "-f", str(BACKEND_DIR / "loadtest" / "locustfile.py"),
                        "--headless", "--host", base, "-u", str(users), "-r", str(users),
                        "--run-time", f"{args.run_time}s", "--stop-timeout", "300", "--only-summary",
                    ],
                    env={**os.environ, "LOADTEST_SET": set_name, "LOADTEST_QUESTIONS": str(args.questions),
                         "LOADTEST_OUT": str(result)},
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=(out_dir / f"set{set_name}_u{users}.locust.log").open("w", encoding="utf-8"),
                )  # fmt: skip
                records = [json.loads(line) for line in result.read_text(encoding="utf-8").splitlines()]
                summary = summarise(records, sampler.stop())
                rows.append((set_name, users, summary))
                print(json.dumps(summary, ensure_ascii=False), flush=True)
    finally:
        server.terminate()
        server.wait(30)
        server_log.close()
    question_count = sum(1 for line in args.questions.read_text(encoding="utf-8").splitlines() if line)
    report = table(rows, question_count)
    (out_dir / "summary.md").write_text(report + "\n", encoding="utf-8")
    print(report)
    print(f"\nKết quả thô: {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
