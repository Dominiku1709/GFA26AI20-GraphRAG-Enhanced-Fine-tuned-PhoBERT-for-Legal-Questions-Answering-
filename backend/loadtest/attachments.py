"""DK4 measurements (PRD appendix E, DK4) on the demo laptop; writes raw records and summary.md.

1. OCR: every image of the sample set `docs/test_images` uploaded through the API, `--ocr-repeats` times.
   Time = the server's own reading time (log line of AttachmentService._read), also the client wait upload -> ready.
2. One doc_check answer: `--doc-check-runs` questions on the B1 sample.
3. Lookup (qa_dev) and case questions (tests/case/cases_mau.jsonl), first without OCR, then while another account
   uploads phone photos without pause (OCR and PhoBERT both run on the CPU).

  cd backend
  uv run --group loadtest python loadtest/attachments.py

Starts its own API: QA_MODE=real, ATTACHMENTS / DOC_CHECK / CASE_ANALYSIS on, rate limits raised (one account sends
every question), LOG_LEVEL=INFO for the OCR times (that line logs ids and numbers only). Needs
`docker compose up -d postgres neo4j redis`, native Ollama, Tesseract (TESSERACT_CMD) and the sample set.
Accounts are `lt.dk4.*`: delete them afterwards (RUNBOOK section 4).
"""

import argparse
import csv
import json
import os
import re
import statistics
import subprocess
import sys
import threading
import time
import unicodedata
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import redis

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import REPO_DIR, get_settings  # noqa: E402
from loadtest.run import percentile, wait_ready, warm_up  # noqa: E402

SAMPLES = REPO_DIR / "docs" / "test_images"
DOC_CHECK_SAMPLE = "images/B1_qd_xu_phat_01__sach.png"
DOC_CHECK_QUESTION = "Kiểm tra giúp tôi các căn cứ pháp luật được viện dẫn trong văn bản này."
VARIANTS = ("sach", "chat_luong_thap", "chup_dien_thoai")
THRESHOLDS = (0.85, 0.88, 0.90, 0.92)
BAD_CER = 0.10  # a page this wrong is worth a LOW_CONFIDENCE warning
LOG_LINE = re.compile(r"Attachment (\S+) (ready|failed): (\S+) pages, \d+ chars, (\d+) ms")
PER_CONVERSATION = 20  # ATTACH_MAX_PER_CONVERSATION default


def norm(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def cer(hyp: str, ref: str) -> float:
    """Character error rate, same as tests/integration/test_attachment_samples.py."""
    prev = list(range(len(ref) + 1))
    for i, a in enumerate(hyp, 1):
        cur = [i]
        for j, b in enumerate(ref, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a != b)))
        prev = cur
    return prev[-1] / max(len(ref), 1)


class Account:
    def __init__(self, base: str) -> None:
        self.client = httpx.Client(base_url=f"{base}/api/v1", timeout=900)
        body = {"username": f"lt.dk4.{uuid.uuid4().hex[:8]}", "password": "mat-khau-load-test"}
        token = self.client.post("/auth/register", json=body).raise_for_status().json()["access_token"]
        self.client.headers["Authorization"] = f"Bearer {token}"
        self._conversation: str | None = None
        self._files = 0

    def conversation(self, new: bool = False) -> str:
        if new or self._conversation is None or self._files >= PER_CONVERSATION:
            self._conversation = (
                self.client.post("/conversations", json={"title": None}).raise_for_status().json()["id"]
            )
            self._files = 0
        return self._conversation

    def upload(self, path: Path) -> dict[str, Any]:
        """Upload, then poll every 0.1 s until the file is read. Returns the Attachment plus the client wait."""
        cid = self.conversation()
        began = time.perf_counter()
        response = self.client.post(f"/conversations/{cid}/attachments", files={"file": (path.name, path.read_bytes())})
        attachment = response.raise_for_status().json()
        self._files += 1
        while attachment["status"] == "processing":
            time.sleep(0.1)
            attachment = self.client.get(f"/attachments/{attachment['id']}").raise_for_status().json()
        attachment["client_ms"] = round((time.perf_counter() - began) * 1000, 1)
        return attachment

    def text(self, attachment_id: str) -> str:
        pages = self.client.get(f"/attachments/{attachment_id}/text").raise_for_status().json()["pages"]
        return " ".join(c["text"] for p in pages for c in p["chunks"])

    def ask(self, content: str, mode: str, attachment_ids: list[str] | None = None) -> dict[str, Any]:
        """One question over SSE, as the frontend asks it."""
        body: dict[str, Any] = {"content": content, "mode": mode, "generator": "llm"}
        if attachment_ids:
            body["attachment_ids"] = attachment_ids
        record: dict[str, Any] = {"mode": mode}
        began = time.perf_counter()
        url = f"/conversations/{self.conversation()}/messages"
        with self.client.stream("POST", url, json=body, headers={"Accept": "text/event-stream"}) as response:
            record["http"] = response.status_code
            if response.status_code != 200:
                response.read()
                record["error"] = response.json()["error"]["code"]
            else:
                event = None
                for line in response.iter_lines():
                    if line.startswith("event: "):
                        event = line[7:]
                    elif line.startswith("data: ") and event in ("answer", "error"):
                        data = json.loads(line[6:])
                        if event == "error":
                            record["error"] = data["code"]
                        else:
                            record.update(
                                status=data["status"],
                                timings=data["timings_ms"],
                                llm_calls=data["usage"]["llm_calls"],
                                cache_hit=data["cache_hit"],
                            )
        record["wall_ms"] = round((time.perf_counter() - began) * 1000, 1)
        return record


def server_times(log: Path) -> dict[str, tuple[float, int | None]]:
    """attachment id -> (reading ms, pages) from the server log."""
    times = {}
    for match in LOG_LINE.finditer(log.read_text(encoding="utf-8", errors="replace")):
        pages = None if match[3] == "None" else int(match[3])
        times[match[1]] = (float(match[4]), pages)
    return times


# ---------------------------------------------------------------------------------------------- measurements
def measure_ocr(account: Account, rows: list[dict[str, str]], repeats: int) -> list[dict[str, Any]]:
    records = []
    for repeat in range(repeats):
        for row in rows:
            attachment = account.upload(SAMPLES / row["file"])
            record = {
                "file": row["file"],
                "variant": row["bien_the"],
                "repeat": repeat,
                "id": attachment["id"],
                "status": attachment["status"],
                "pages": attachment["pages"],
                "confidence": attachment["confidence"],
                "warnings": [w["code"] for w in attachment["warnings"]],
                "client_ms": attachment["client_ms"],
            }
            if repeat == 0 and attachment["status"] == "ready":  # OCR is deterministic: CER once per file
                truth = norm((SAMPLES / row["gt_text"]).read_text(encoding="utf-8"))
                record["cer"] = round(cer(norm(account.text(attachment["id"])), truth), 4)
            records.append(record)
            print(f"  OCR {repeat + 1}/{repeats} {row['file']}: {attachment['client_ms']:.0f} ms", flush=True)
    return records


def measure_doc_check(account: Account, runs: int) -> list[dict[str, Any]]:
    account.conversation(new=True)
    attachment = account.upload(SAMPLES / DOC_CHECK_SAMPLE)
    return [account.ask(DOC_CHECK_QUESTION, "doc_check", [attachment["id"]]) for _ in range(runs)]


class OcrLoad(threading.Thread):
    """Another account uploading phone photos one after another while the questions run."""

    def __init__(self, base: str, files: list[Path]) -> None:
        super().__init__(daemon=True)
        self.account = Account(base)
        self.files = files
        self.done = 0
        self._stop_event = threading.Event()

    def run(self) -> None:
        while not self._stop_event.is_set():
            self.account.upload(self.files[self.done % len(self.files)])
            self.done += 1

    def stop(self) -> int:
        self._stop_event.set()
        self.join()
        return self.done


def measure_questions(
    account: Account, cache: redis.Redis, questions: list[tuple[str, str]], condition: str
) -> list[dict[str, Any]]:
    for key in cache.scan_iter("qa:*"):  # every question is new to the cache
        cache.delete(key)
    records = []
    for qid, (mode, content) in enumerate(questions):
        record = account.ask(content, mode)
        record.update(condition=condition, qid=qid)
        records.append(record)
        print(f"  {condition} {mode} {qid}: {record['wall_ms'] / 1000:.1f} s", flush=True)
    return records


# ---------------------------------------------------------------------------------------------- summary
def fmt(value: float | None, digits: int = 1, scale: float = 1000) -> str:
    return "—" if value is None else f"{value / scale:.{digits}f}"


def ocr_table(records: list[dict[str, Any]]) -> str:
    lines = [
        "| Biến thể | Lượt đọc | OCR server p50 / p95 / max (s/trang) | Chờ phía client p50 / p95 (s) "
        "| Độ tin cậy TB (min) | CER TB (max) | LOW_CONFIDENCE |",
        "|---|---|---|---|---|---|---|",
    ]
    for variant in VARIANTS:
        rs = [r for r in records if r["variant"] == variant and r["status"] == "ready"]
        per_page = [r["server_ms"] / r["pages"] for r in rs if r.get("server_ms") and r["pages"]]
        cers = [r["cer"] for r in rs if "cer" in r]
        files = {r["file"] for r in rs}
        low = {r["file"] for r in rs if "LOW_CONFIDENCE" in r["warnings"]}
        conf = [r["confidence"] for r in rs if r["confidence"] is not None]
        lines.append(
            f"| {variant} | {len(rs)} | {fmt(percentile(per_page, 0.5))} / {fmt(percentile(per_page, 0.95))} / "
            f"{fmt(max(per_page, default=None))} | {fmt(percentile([r['client_ms'] for r in rs], 0.5))} / "
            f"{fmt(percentile([r['client_ms'] for r in rs], 0.95))} | {statistics.mean(conf):.3f} ({min(conf):.3f}) "
            f"| {statistics.mean(cers):.3f} ({max(cers):.3f}) | {len(low)} / {len(files)} tệp |"
        )
    return "\n".join(lines)


def threshold_table(records: list[dict[str, Any]]) -> str:
    """Q-DK1: how each threshold would flag the 39 files (confidence of the first read; OCR is deterministic)."""
    first = [r for r in records if r["repeat"] == 0 and r["status"] == "ready" and r["confidence"] is not None]
    bad = {r["file"] for r in first if r["cer"] > BAD_CER}
    lines = [
        f"| Ngưỡng | Tệp bị cảnh báo | Trong đó đọc kém (CER > {BAD_CER:.2f}) | Đọc kém mà không bị cảnh báo |",
        "|---|---|---|---|",
    ]
    for t in THRESHOLDS:
        flagged = {r["file"] for r in first if r["confidence"] < t}
        lines.append(f"| {t:.2f} | {len(flagged)} | {len(flagged & bad)} | {len(bad - flagged)} |")
    lines += ["", "| Tệp | Độ tin cậy | CER |", "|---|---|---|"]
    for r in sorted(first, key=lambda r: r["confidence"])[:10]:
        lines.append(f"| {Path(r['file']).name} | {r['confidence']:.4f} | {r['cer']:.3f} |")
    return "\n".join(lines)


def doc_check_table(records: list[dict[str, Any]]) -> str:
    ok = [r for r in records if r.get("status")]
    server = [r["timings"]["total"] for r in ok]
    wall = [r["wall_ms"] for r in ok]
    return "\n".join(
        [
            "| Lượt | Trả lời | Lỗi | LLM calls | Server p50 / p95 (ms) | Chờ+trả lời p50 / p95 (ms) |",
            "|---|---|---|---|---|---|",
            f"| {len(records)} | {len(ok)} | {len(records) - len(ok)} | {sum(r['llm_calls'] for r in ok)} "
            f"| {fmt(percentile(server, 0.5), 1, 1)} / {fmt(percentile(server, 0.95), 1, 1)} "
            f"| {fmt(percentile(wall, 0.5), 0, 1)} / {fmt(percentile(wall, 0.95), 0, 1)} |",
        ]
    )


def contention_table(records: list[dict[str, Any]], ocr_done: int) -> str:
    lines = [
        "| Chế độ | Điều kiện | Trả lời | Chờ+trả lời p50 / p95 (s) | Server p50 / p95 (s) "
        "| Truy hồi p50 / p95 (s) | Số lần gọi LLM |",
        "|---|---|---|---|---|---|---|",
    ]
    for mode in ("lookup", "case_analysis"):
        for condition, label in (("a", "(a) không OCR"), ("b", f"(b) OCR liên tục ({ocr_done} tệp)")):
            rs = [r for r in records if r["mode"] == mode and r["condition"] == condition and r.get("status")]
            if not rs:
                continue
            wall = [r["wall_ms"] for r in rs]
            total = [r["timings"]["total"] for r in rs]
            retrieval = [r["timings"]["retrieval"] for r in rs]
            lines.append(
                f"| {mode} | {label} | {len(rs)} | {fmt(percentile(wall, 0.5))} / {fmt(percentile(wall, 0.95))} "
                f"| {fmt(percentile(total, 0.5))} / {fmt(percentile(total, 0.95))} "
                f"| {fmt(percentile(retrieval, 0.5), 2)} / {fmt(percentile(retrieval, 0.95), 2)} "
                f"| {sum(r['llm_calls'] for r in rs)} |"
            )
    # same questions in both conditions: the median of the paired differences removes the question mix
    pairs = []
    for mode in ("lookup", "case_analysis"):
        a = {r["qid"]: r for r in records if r["mode"] == mode and r["condition"] == "a" and r.get("status")}
        b = {r["qid"]: r for r in records if r["mode"] == mode and r["condition"] == "b" and r.get("status")}
        same = [q for q in a if q in b and a[q]["llm_calls"] == b[q]["llm_calls"]]
        if same:
            d_total = statistics.median(b[q]["timings"]["total"] - a[q]["timings"]["total"] for q in same)
            d_ret = statistics.median(b[q]["timings"]["retrieval"] - a[q]["timings"]["retrieval"] for q in same)
            pairs.append(f"- {mode}: {len(same)} cặp cùng câu, cùng số lần gọi LLM: (b) − (a) trung vị "
                         f"server {d_total / 1000:+.2f} s, truy hồi {d_ret / 1000:+.2f} s")  # fmt: skip
    return "\n".join([*lines, "", *pairs])


# ---------------------------------------------------------------------------------------------- main
def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser()
    parser.add_argument("--ocr-repeats", type=int, default=3)
    parser.add_argument("--doc-check-runs", type=int, default=20)
    parser.add_argument("--lookup", type=int, default=20, help="qa_dev questions per condition")
    parser.add_argument("--case", type=int, default=5, help="case questions per condition")
    parser.add_argument("--port", type=int, default=8014)
    parser.add_argument("--out-dir", type=Path, default=BACKEND_DIR / "loadtest" / "results")
    args = parser.parse_args()

    rows = list(csv.DictReader((SAMPLES / "manifest.csv").open(encoding="utf-8")))
    dev = [json.loads(line) for line in (BACKEND_DIR / "tests" / "parity" / "qa_dev.jsonl").open(encoding="utf-8")]
    cases = [json.loads(line) for line in (BACKEND_DIR / "tests" / "case" / "cases_mau.jsonl").open(encoding="utf-8")]
    questions = [("lookup", q["question"]) for q in dev[: args.lookup]] + [
        ("case_analysis", c["cau_hoi"]) for c in cases[: args.case]
    ]
    phone = [SAMPLES / r["file"] for r in rows if r["bien_the"] == "chup_dien_thoai"]

    settings = get_settings()
    base = f"http://127.0.0.1:{args.port}"
    out_dir = args.out_dir / f"dk4_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}"
    out_dir.mkdir(parents=True)
    high = "1000/minute"
    env = {
        **os.environ,
        "QA_MODE": "real",
        "ATTACHMENTS_ENABLED": "true",
        "DOC_CHECK_ENABLED": "true",
        "CASE_ANALYSIS_ENABLED": "true",
        "REGISTER_RATE_LIMIT": high,
        "RATE_LIMIT_LOOKUP": high,
        "RATE_LIMIT_CASE": high,
        "RATE_LIMIT_UPLOAD": high,
        "LOG_LEVEL": "INFO",
    }
    log_path = out_dir / "server.log"
    server_log = log_path.open("w", encoding="utf-8")
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(args.port)],
        cwd=BACKEND_DIR,
        env=env,
        stdout=server_log,
        stderr=subprocess.STDOUT,
    )
    try:
        wait_ready(base)
        warm_up(base)
        account = Account(base)
        print("1. OCR", flush=True)
        ocr = measure_ocr(account, rows, args.ocr_repeats)
        print("2. doc_check", flush=True)
        doc_check = measure_doc_check(account, args.doc_check_runs)
        print("3. Câu hỏi, (a) không OCR", flush=True)
        cache = redis.Redis.from_url(settings.redis_url)
        asked = measure_questions(account, cache, questions, "a")
        print("3. Câu hỏi, (b) OCR liên tục", flush=True)
        load = OcrLoad(base, phone)
        load.start()
        asked += measure_questions(account, cache, questions, "b")
        ocr_done = load.stop()
    finally:
        server.terminate()
        server.wait(30)
        server_log.close()

    times = server_times(log_path)
    for record in ocr:
        record["server_ms"] = times.get(record["id"], (None, None))[0]
    for name, data in (("ocr", ocr), ("doc_check", doc_check), ("questions", asked)):
        (out_dir / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in data), encoding="utf-8")
    report = "\n\n".join(
        [
            "## OCR mỗi trang", ocr_table(ocr),
            "## Ngưỡng LOW_CONFIDENCE (Q-DK1)", threshold_table(ocr),
            "## Một câu doc_check", doc_check_table(doc_check),
            "## Tra cứu / tình huống khi có OCR cùng lúc", contention_table(asked, ocr_done),
        ]
    )  # fmt: skip
    (out_dir / "summary.md").write_text(report + "\n", encoding="utf-8")
    print(report)
    print(f"\nKết quả thô: {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
