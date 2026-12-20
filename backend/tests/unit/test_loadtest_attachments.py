import json
from pathlib import Path

from loadtest.attachments import cer, contention_table, server_times, threshold_table


def test_cer() -> None:
    assert cer("abc", "abc") == 0
    assert cer("abd", "abc") == 1 / 3
    assert cer("", "") == 0


def test_server_times_reads_the_json_log(tmp_path: Path) -> None:
    lines = [
        {"msg": "Attachment a1 ready: 1 pages, 900 chars, 2345 ms, warnings []"},
        {"msg": "Attachment a2 failed: None pages, 0 chars, 12 ms, warnings []"},
        {"msg": "GET /api/v1/health 200"},
    ]
    log = tmp_path / "server.log"
    log.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    assert server_times(log) == {"a1": (2345.0, 1), "a2": (12.0, None)}


def test_threshold_table_counts_flagged_and_badly_read_files() -> None:
    def read(name: str, confidence: float, error_rate: float) -> dict:
        return {"file": name, "repeat": 0, "status": "ready", "confidence": confidence, "cer": error_rate}

    rows = threshold_table([read("a", 0.95, 0.01), read("b", 0.89, 0.02), read("c", 0.80, 0.30)]).splitlines()
    assert "| 0.85 | 1 | 1 | 0 |" in rows  # only c: badly read and flagged
    assert "| 0.90 | 2 | 1 | 0 |" in rows  # b is a false warning


def test_contention_pairs_only_questions_with_the_same_llm_calls() -> None:
    def asked(qid: int, condition: str, total: float, calls: int) -> dict:
        return {"mode": "lookup", "condition": condition, "qid": qid, "status": "answered", "wall_ms": total,
                "llm_calls": calls, "timings": {"total": total, "retrieval": total / 10}}  # fmt: skip

    records = [asked(0, "a", 2000, 1), asked(0, "b", 3000, 1), asked(1, "a", 2000, 1), asked(1, "b", 9000, 2)]
    assert "1 cặp cùng câu" in contention_table(records, ocr_done=4)
    assert "server +1.00 s" in contention_table(records, ocr_done=4)
