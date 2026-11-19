import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from app.core.integrity import (
    ENGINE_COMMIT_SUBJECT,
    REQUIRED_DATA_FILES,
    find_forbidden_test_files,
    parse_checksums,
    quick_check,
    verify_artifacts,
    verify_data,
    verify_engine_vendored,
    verify_parity_inputs,
    write_manifest,
)

ENCODER = "F1-D2-s42"


def statuses(results: list) -> dict[str, str]:
    return {r.item: r.status for r in results}


def make_data(data_dir: Path, *, path_prefix: str = "") -> None:
    lines = []
    for relative in REQUIRED_DATA_FILES:
        path = data_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(f"{relative}\r\n".encode())  # CRLF kept byte for byte
        lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path_prefix}{relative}")
    (data_dir / "CHECKSUMS.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_artifacts(artifacts_dir: Path) -> None:
    for relative in (
        f"index/{ENCODER}/faiss.index",
        f"index/{ENCODER}/meta.json",
        f"models/{ENCODER}/config.json",
        f"models/{ENCODER}/1_Pooling/config.json",
    ):
        (artifacts_dir / relative).parent.mkdir(parents=True, exist_ok=True)
        (artifacts_dir / relative).write_bytes(relative.encode())


def test_parse_checksums() -> None:
    text = f"{'a' * 64}  corpus/units.jsonl\n{'B' * 64} *graph/edges.csv\n\n"
    assert parse_checksums(text) == [("a" * 64, "corpus/units.jsonl"), ("b" * 64, "graph/edges.csv")]
    with pytest.raises(ValueError):
        parse_checksums("not a checksum line")


@pytest.mark.parametrize("prefix", ["", "data/", "./data/"])
def test_verify_data_ok(tmp_path: Path, prefix: str) -> None:
    make_data(tmp_path, path_prefix=prefix)
    results = verify_data(tmp_path)
    assert all(r.ok for r in results) and len(results) == len(REQUIRED_DATA_FILES)


def test_verify_data_detects_change_and_missing(tmp_path: Path) -> None:
    make_data(tmp_path)
    (tmp_path / "graph/edges.csv").write_bytes(b"changed\n")  # e.g. CRLF -> LF
    (tmp_path / "corpus/units.jsonl").unlink()
    result = statuses(verify_data(tmp_path))
    assert result["data/graph/edges.csv"] == "mismatch"
    assert result["data/corpus/units.jsonl"] == "missing"
    assert result["data/config/retrieval.json"] == "ok"


def test_verify_data_without_checksums(tmp_path: Path) -> None:
    (tmp_path / "CHECKSUMS.sha256").write_text("", encoding="utf-8")
    result = statuses(verify_data(tmp_path))
    assert result["data/CHECKSUMS.sha256"] == "missing"
    assert result["data/corpus/units.jsonl"] == "missing"


def test_required_file_not_listed(tmp_path: Path) -> None:
    make_data(tmp_path)
    lines = (tmp_path / "CHECKSUMS.sha256").read_text(encoding="utf-8").splitlines()
    (tmp_path / "CHECKSUMS.sha256").write_text("\n".join(lines[1:]), encoding="utf-8")
    assert statuses(verify_data(tmp_path))[f"data/{REQUIRED_DATA_FILES[0]}"] == "missing"


def test_manifest_write_then_verify(tmp_path: Path) -> None:
    make_artifacts(tmp_path)
    assert all(r.ok for r in write_manifest(tmp_path, ENCODER))
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["files"]) == 4
    assert all(r.ok for r in verify_artifacts(tmp_path, ENCODER))

    (tmp_path / f"index/{ENCODER}/meta.json").write_bytes(b"other")  # different content, different size
    (tmp_path / f"models/{ENCODER}/config.json").write_bytes(b"models/F1-D2-s42/config.jsoX")  # same size
    result = statuses(verify_artifacts(tmp_path, ENCODER))
    assert result[f"artifacts/index/{ENCODER}/meta.json"] == "mismatch"
    assert result[f"artifacts/models/{ENCODER}/config.json"] == "mismatch"
    quick = statuses(quick_check(tmp_path, tmp_path, ENCODER))
    assert f"artifacts/models/{ENCODER}/config.json" not in quick  # quick check does not hash
    assert quick[f"artifacts/index/{ENCODER}/meta.json"] == "mismatch"


def test_manifest_write_refuses_missing_artifacts(tmp_path: Path) -> None:
    assert {r.status for r in write_manifest(tmp_path, ENCODER)} == {"missing"}
    assert not (tmp_path / "manifest.json").exists()


def _reference_row(qid: str) -> dict:
    return {key: [] for key in ("analysis", "first_stage_top50", "context", "citations_ids", "check")} | {
        "qid": qid,
        "answer": "…",
        "trang_thai": "tra_loi",
    }


def write_jsonl(path: Path, rows: list) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def test_parity_inputs(tmp_path: Path) -> None:
    assert set(statuses(verify_parity_inputs(tmp_path)).values()) == {"missing"}
    qids = [f"Q{i:03d}" for i in range(50)]
    write_jsonl(tmp_path / "qa_dev.jsonl", [{"qid": q, "question": "?"} for q in qids])
    write_jsonl(tmp_path / "reference_dev50.jsonl", [_reference_row(q) for q in qids])
    assert all(r.ok for r in verify_parity_inputs(tmp_path))

    rows = [_reference_row(q) for q in qids]
    del rows[3]["check"]
    write_jsonl(tmp_path / "reference_dev50.jsonl", rows)
    assert statuses(verify_parity_inputs(tmp_path))["tests/parity/reference_dev50.jsonl"] == "error"

    write_jsonl(tmp_path / "reference_dev50.jsonl", [_reference_row(q) for q in qids[:-1]] + [_reference_row("Q999")])
    assert statuses(verify_parity_inputs(tmp_path))["tests/parity/reference_dev50.jsonl"] == "error"


def test_forbidden_test_files_found_by_name_only(tmp_path: Path) -> None:
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "qa_test.jsonl").write_bytes(b"\x00 never opened")
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "qa_test_lib.py").write_text("", encoding="utf-8")
    found = find_forbidden_test_files(tmp_path)
    assert [r.item for r in found] == ["data/qa_test.jsonl"]


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=repo, check=True, capture_output=True
    )


def test_engine_vendored_commit(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q")
    engine = tmp_path / "engine"
    engine.mkdir()
    assert statuses(verify_engine_vendored(tmp_path, engine))["engine"] == "missing"
    (engine / "pipeline.py").write_text("x = 1\n", encoding="utf-8")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", ENGINE_COMMIT_SUBJECT)
    assert statuses(verify_engine_vendored(tmp_path, engine))["engine"] == "ok"


def test_prompt_sha_and_config_version_of_frozen_inputs() -> None:
    from app.core.config import get_settings
    from app.core.integrity import EXPECTED_CONFIG_VERSION, EXPECTED_PROMPT_SHA, config_version, prompt_sha
    from app.engine.answer_gen import SYSTEM

    sha = prompt_sha(SYSTEM)
    assert sha == EXPECTED_PROMPT_SHA
    settings = get_settings()
    retrieval = settings.data_dir / "config" / "retrieval.json"
    assert config_version(retrieval, sha, settings.llm_model_digest) == EXPECTED_CONFIG_VERSION


def test_case_prompt_shas_and_case_config_version() -> None:
    from app.core.config import BACKEND_DIR
    from app.core.integrity import (
        EXPECTED_CASE_CONFIG_VERSION,
        EXPECTED_CASE_PROMPT_SHAS,
        EXPECTED_CONFIG_VERSION,
        case_config_version,
        prompt_sha,
        verify_case_samples,
    )
    from app.engine.case.case_facts import SYSTEM_FACTS
    from app.engine.case.irac import SYSTEM_IRAC

    shas = (prompt_sha(SYSTEM_FACTS), prompt_sha(SYSTEM_IRAC))
    assert shas == EXPECTED_CASE_PROMPT_SHAS
    assert case_config_version(EXPECTED_CONFIG_VERSION, *shas) == EXPECTED_CASE_CONFIG_VERSION
    assert {r.status for r in verify_case_samples(BACKEND_DIR / "tests" / "case")} == {"ok"}
