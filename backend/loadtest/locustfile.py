"""Load test (PRD 12.4) against a running API in `QA_MODE=real`. Normally started by `loadtest/run.py`.

Each virtual user registers its own account, opens one conversation and asks questions over SSE, like the
frontend. One JSON line per question goes to `LOADTEST_OUT` (status, cache hit, wall time, server timings, the first
`eta_seconds` it was told and the queue wait it really had); `run.py` turns those lines into the report.

Environment:
  LOADTEST_SET        a = every question new (cache miss) | b = 50% repeats of questions already answered
  LOADTEST_QUESTIONS  JSONL file with a "question" field (default: tests/parity/qa_dev.jsonl, the 50 DEV questions)
  LOADTEST_OUT        output JSONL file
"""

import json
import os
import random
import time
import uuid
from pathlib import Path
from typing import Any

from locust import HttpUser, between, events, task
from locust.exception import StopUser

BACKEND_DIR = Path(__file__).resolve().parents[1]
QUESTION_FILE = Path(os.environ.get("LOADTEST_QUESTIONS", BACKEND_DIR / "tests" / "parity" / "qa_dev.jsonl"))
SET = os.environ.get("LOADTEST_SET", "a")
OUT = Path(os.environ.get("LOADTEST_OUT", "loadtest_results.jsonl"))
API = "/api/v1"
REPEAT_SHARE = 0.5  # set b
MAX_BACKOFF_SECONDS = 30

QUESTIONS = [json.loads(line)["question"] for line in QUESTION_FILE.read_text(encoding="utf-8").splitlines() if line]
random.Random(42).shuffle(QUESTIONS)
_next_new = 0
_answered: list[str] = []  # questions answered in this run: the pool set b repeats from
_out = OUT.open("a", encoding="utf-8")


def pick_question() -> tuple[str, bool]:
    """(question, is it a repeat). Locust users are gevent greenlets in one thread, so plain globals are safe."""
    global _next_new
    if SET == "b" and _answered and random.random() < REPEAT_SHARE:
        return random.choice(_answered), True
    if _next_new >= len(QUESTIONS):
        raise StopUser()  # set a must never repeat; the question file is used up
    _next_new += 1
    return QUESTIONS[_next_new - 1], False


@events.test_stop.add_listener
def _close(**_: Any) -> None:
    _out.flush()


class Reader(HttpUser):
    wait_time = between(5, 15)  # reading the answer before asking again

    def on_start(self) -> None:
        username = f"lt.{uuid.uuid4().hex[:10]}"
        body = {"username": username, "password": "mat-khau-load-test"}
        token = self.client.post(f"{API}/auth/register", json=body, name="register").json()["access_token"]
        self.client.headers["Authorization"] = f"Bearer {token}"
        self.conversation = self.client.post(f"{API}/conversations", json={"title": None}, name="conversation").json()[
            "id"
        ]

    @task
    def ask(self) -> None:
        question, repeat = pick_question()
        record: dict[str, Any] = {"set": SET, "repeat": repeat, "started": time.time()}
        began = time.perf_counter()
        url = f"{API}/conversations/{self.conversation}/messages"
        with self.client.post(
            url,
            json={"content": question, "generator": "llm"},
            headers={"Accept": "text/event-stream"},
            stream=True,
            catch_response=True,
            name="question (SSE until done)",
        ) as response:
            record["http"] = response.status_code
            if response.status_code != 200:
                error = response.json()["error"]
                record["error"] = error["code"]
                retry_after = int(response.headers.get("Retry-After", "5"))
                # 429 / 503 are measured outcomes, not test failures
                response.success() if response.status_code in (429, 503) else response.failure(error["code"])
            else:
                retry_after = 0
                self._read_stream(response, record)
                if "answer" in record:
                    response.success()
                    if not repeat:
                        _answered.append(question)
                else:
                    response.failure(record.get("error", "no answer"))
        record["wall_ms"] = round((time.perf_counter() - began) * 1000, 1)
        _out.write(json.dumps(record) + "\n")
        if retry_after:
            time.sleep(min(retry_after, MAX_BACKOFF_SECONDS))  # what the frontend does (API_CONTRACT 4.7)

    @staticmethod
    def _read_stream(response: Any, record: dict[str, Any]) -> None:
        event = None
        for line in response.iter_lines(decode_unicode=True):
            if line.startswith("event: "):
                event = line[7:]
            elif line.startswith("data: "):
                data = json.loads(line[6:])
                if event == "status" and data["stage"] == "queued" and "eta_seconds" not in record:
                    record["eta_seconds"] = data["eta_seconds"]
                    record["queue_position"] = data["queue_position"]
                elif event == "answer":
                    record["answer"] = data["status"]
                    record["cache_hit"] = data["cache_hit"]
                    record["warnings"] = [w["code"] for w in data["system_warnings"]]
                    record["timings"] = data["timings_ms"]
                    record["llm_calls"] = data["usage"]["llm_calls"]
                elif event == "error":
                    record["error"] = data["code"]
