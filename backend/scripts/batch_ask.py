"""Ask every question of a file through the running API, then export the answers to one JSON file (PRD D32).

Questions: `.jsonl` (`qid` + `question`, or `id` + `cau_hoi` as in tests/case/cases_mau.jsonl) or `.xlsx` (header
row with `qid` + `cau_hoi` or `question`). `--mode case_analysis` asks in case-analysis mode. One account
`e2e.r.<name>.<random>` asks everything (one conversation per generator); `runs/<name>.progress.jsonl` records each
answer, so a rerun with the same `--name` only asks what is missing. Needs the app running (any QA_MODE) and postgres.

Usage (in backend/):
  uv run python scripts/batch_ask.py --api http://localhost:8090/api/v1 --name so_sanh_40 \
      --questions ../data/qa/cau_hoi_so_sanh_LLM_40.xlsx --generators llm extractive
"""

import argparse
import hashlib
import json
import re
import secrets
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import redis
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import REPO_DIR, get_settings  # noqa: E402
from app.db.session import create_sync_engine  # noqa: E402
from scripts.export_answers import build_export, fetch, write_json  # noqa: E402

# Thesis TEST material (CLAUDE.md): never sent through the app.
FORBIDDEN = ("qa_test", "qa_bo_227", "phieu_duyet", "test_dieu")
NAME = re.compile(r"^[a-z0-9_]{1,19}$")  # e2e.r.<name>.<6 hex> stays within the 32-character username limit
RETRY_STATUSES = {429, 503}  # rate limit, BUSY / ENGINE_NOT_READY: both send Retry-After


def read_questions(path: Path) -> list[tuple[str, str]]:
    """(qid, question) pairs; refuses TEST files, duplicate qids and empty questions."""
    if any(word in path.name.lower() for word in FORBIDDEN):
        raise SystemExit(f"Từ chối: {path.name} là dữ liệu TEST của luận văn.")
    if path.suffix == ".jsonl":
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        pairs = [
            (str(r["qid"] if "qid" in r else r["id"]), r["question"] if "question" in r else r["cau_hoi"]) for r in rows
        ]
    elif path.suffix == ".xlsx":
        from openpyxl import load_workbook

        table = list(load_workbook(path, read_only=True).active.iter_rows(values_only=True))
        header = [str(c).strip().lower() if c else "" for c in table[0]]
        text_col = header.index("cau_hoi") if "cau_hoi" in header else header.index("question")
        pairs = [(str(r[header.index("qid")]), r[text_col]) for r in table[1:] if any(r)]
    else:
        raise SystemExit("Chỉ nhận .jsonl hoặc .xlsx")
    qids = [q for q, _ in pairs]
    if len(set(qids)) != len(qids) or any(not isinstance(t, str) or not t.strip() for _, t in pairs):
        raise SystemExit("File câu hỏi có qid trùng hoặc câu hỏi rỗng.")
    return pairs


class Asker:
    """One account asking through the API; waits on 429/503 and logs in again on 401 (Docker clock drift)."""

    def __init__(self, client: httpx.Client, account: dict[str, str], sleep: Callable[[float], None] = time.sleep):
        self._client, self._account, self._sleep = client, account, sleep

    def login(self) -> None:
        response = self._client.post("/auth/login", json=self._account)
        response.raise_for_status()
        self._client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"

    def post(self, url: str, body: dict[str, Any]) -> dict[str, Any]:
        for _ in range(100):
            response = self._client.post(url, json=body)
            if response.status_code in RETRY_STATUSES:
                self._sleep(int(response.headers.get("Retry-After", "10")))
            elif response.status_code == 401:
                self._sleep(30)  # token "issued in the future" until the container clock catches up
                self.login()
            else:
                response.raise_for_status()
                return response.json()
        raise RuntimeError(f"{url}: vẫn bị từ chối sau 100 lần thử")


def ask_all(
    asker: Asker,
    questions: list[tuple[str, str]],
    generators: list[str],
    progress: Path,
    log: Callable[[str], None] = print,
    mode: str = "lookup",
) -> dict[str, str]:
    """Ask what `progress` does not have yet; return message id → qid for every answer of this run."""
    done = [json.loads(line) for line in progress.read_text(encoding="utf-8").splitlines()] if progress.exists() else []
    asked = {(d["qid"], d["generator"]) for d in done}
    for generator in generators:
        todo = [(qid, text) for qid, text in questions if (qid, generator) not in asked]
        if not todo:
            continue
        conversation = asker.post("/conversations", {"title": f"batch {generator}"})["id"]
        for i, (qid, text) in enumerate(todo, 1):
            started = time.monotonic()
            body = {"content": text, "generator": generator, "mode": mode}
            answer = asker.post(f"/conversations/{conversation}/messages", body)
            record = {"qid": qid, "generator": generator, "message_id": answer["id"], "status": answer["status"]}
            with progress.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record) + "\n")
            done.append(record)
            outcome = answer["status"] or answer["state"]
            log(f"[{generator} {i}/{len(todo)}] {qid} {outcome} {time.monotonic() - started:.1f}s")
    return {d["message_id"]: d["qid"] for d in done}


def account_for(path: Path, name: str) -> tuple[dict[str, str], bool]:
    """The run's account (kept next to the progress file so a rerun reuses it); True when new."""
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8")), False
    account = {"username": f"e2e.r.{name}.{secrets.token_hex(3)}", "password": secrets.token_urlsafe(18)}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(account), encoding="utf-8")
    return account, True


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # Windows consoles default to cp1252
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--api", required=True, help="gốc API, vd http://localhost:8090/api/v1")
    parser.add_argument("--name", required=True, help="tên lần chạy: chữ thường, số, _ (tối đa 19 ký tự)")
    parser.add_argument("--questions", type=Path, required=True, help=".jsonl (qid, question) hoặc .xlsx")
    parser.add_argument("--generators", nargs="+", choices=["llm", "extractive"], default=["llm"])
    parser.add_argument("--mode", choices=["lookup", "case_analysis"], default="lookup", help="chế độ hỏi (v2.2.0)")
    parser.add_argument("--keep-cache", action="store_true", help="không xoá cache câu trả lời trước khi chạy")
    args = parser.parse_args()
    if not NAME.match(args.name):
        parser.error("--name chỉ gồm a-z, 0-9, _ (1–19 ký tự)")

    questions = read_questions(args.questions)
    settings = get_settings()
    runs = REPO_DIR / "runs"
    progress, out = runs / f"{args.name}.progress.jsonl", runs / f"{args.name}.json"
    account, new = account_for(runs / f"{args.name}.account.json", args.name)
    cache_cleared = False
    if new and not args.keep_cache:  # every new run starts with a cold cache, as the load test does
        cache = redis.Redis.from_url(settings.redis_url)
        for key in cache.scan_iter("qa:*"):
            cache.delete(key)
        cache_cleared = True

    started = datetime.now(UTC).isoformat(timespec="seconds")
    with httpx.Client(base_url=args.api.rstrip("/") + "/", timeout=settings.ollama_timeout * 3) as client:
        asker = Asker(client, account)
        if new:
            client.post("/auth/register", json=account).raise_for_status()
        asker.login()
        labels = ask_all(asker, questions, args.generators, progress, mode=args.mode)

    engine = create_sync_engine(settings)
    try:
        with Session(engine) as session:
            results = [r for r in fetch(session, user_prefix=account["username"], labels=labels) if r["qid"]]
    finally:
        engine.dispose()
    order = {key: i for i, key in enumerate((qid, g) for g in args.generators for qid, _ in questions)}
    results.sort(key=lambda r: order.get((r["qid"], r["generator"]), len(order)))
    data = build_export(settings, results, {"user_prefix": account["username"]})
    data = {
        "run": {
            "name": args.name,
            "started_at": started,
            "questions_file": {
                "name": args.questions.name,
                "sha256": hashlib.sha256(args.questions.read_bytes()).hexdigest(),
                "count": len(questions),
            },
            "generators": args.generators,
            "mode": args.mode,
            "cache_cleared": cache_cleared,
            "user": account["username"],
        },
        **data,
    }
    write_json(out, data)
    print(f"{len(results)} câu trả lời → {out}")
    print(json.dumps(data["summary"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
