"""`scripts/batch_ask.py` against the mock app (PRD D32): question files, retries, resume."""

import json
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

from scripts.batch_ask import Asker, ask_all, read_questions
from tests.conftest import API

ACCOUNT = {"username": "e2e.r.test.abc123", "password": "mat-khau-batch-1"}


def test_read_questions(tmp_path: Path) -> None:
    jsonl = tmp_path / "q.jsonl"
    jsonl.write_text('{"qid": "N001", "question": "Câu một?"}\n\n{"qid": 2, "question": "Câu hai?"}\n', "utf-8")
    assert read_questions(jsonl) == [("N001", "Câu một?"), ("2", "Câu hai?")]

    book = Workbook()
    book.active.append(["stt", "qid", "cau_hoi"])
    book.active.append([1, "N001", "Câu một?"])
    book.active.append([None, None, None])  # trailing empty row
    book.save(tmp_path / "q.xlsx")
    assert read_questions(tmp_path / "q.xlsx") == [("N001", "Câu một?")]

    for bad in ("qa_test.jsonl", "QA_BO_227.jsonl", "phieu_duyet_207_x.xlsx"):
        with pytest.raises(SystemExit, match="TEST"):
            read_questions(tmp_path / bad)
    jsonl.write_text('{"qid": "N1", "question": "a"}\n{"qid": "N1", "question": "b"}\n', "utf-8")
    with pytest.raises(SystemExit, match="trùng"):
        read_questions(jsonl)


def test_asker_waits_and_logs_in_again() -> None:
    replies = iter(
        [
            httpx.Response(429, headers={"Retry-After": "7"}),
            httpx.Response(401),
            httpx.Response(200, json={"access_token": "t2"}),  # the login after 401
            httpx.Response(503, headers={"Retry-After": "3"}),
            httpx.Response(201, json={"id": "c1"}),
        ]
    )
    sent: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.path)
        return next(replies)

    slept: list[float] = []
    client = httpx.Client(transport=httpx.MockTransport(handler), base_url="http://x/api/v1/")
    assert Asker(client, ACCOUNT, sleep=slept.append).post("/conversations", {"title": None}) == {"id": "c1"}
    assert slept == [7, 30, 3]
    paths = [path.removeprefix("/api/v1/") for path in sent]
    assert paths == ["conversations", "conversations", "auth/login", "conversations", "conversations"]
    assert client.headers["Authorization"] == "Bearer t2"


def test_ask_all_resumes(make_client: Callable[..., TestClient], tmp_path: Path) -> None:
    client = make_client(validate=False)
    client.base_url = httpx.URL(f"http://testserver{API}/")
    client.post("/auth/register", json=ACCOUNT).raise_for_status()
    asker = Asker(client, ACCOUNT)
    asker.login()
    questions = [("N001", "Câu một?"), ("N002", "Câu hai?")]
    progress, lines = tmp_path / "run.progress.jsonl", []

    first = ask_all(asker, questions[:1], ["llm"], progress, log=lines.append)
    labels = ask_all(asker, questions, ["llm", "extractive"], progress, log=lines.append)
    assert len(lines) == 4  # N001/llm asked once only
    assert sorted(labels.values()) == ["N001", "N001", "N002", "N002"] and first.items() <= labels.items()
    records = [json.loads(line) for line in progress.read_text("utf-8").splitlines()]
    assert [(r["qid"], r["generator"]) for r in records] == [
        ("N001", "llm"),
        ("N002", "llm"),
        ("N001", "extractive"),
        ("N002", "extractive"),
    ]
