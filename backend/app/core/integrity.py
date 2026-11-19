"""Checks of the inputs supplied by the team (PRD 3, 8.6). Missing or changed input => stop, never substitute.

Full check (`scripts/verify_inputs.py`): sha256 of `data/` against `data/CHECKSUMS.sha256`, sha256 of the
artifacts against `artifacts/manifest.json`, parity inputs, vendored engine commit. Quick check (app startup in
real mode): existence + size only.
`qa_test*` files are never opened: only their presence is reported, as an error.
"""

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

Status = Literal["ok", "missing", "mismatch", "error"]

REQUIRED_DATA_FILES = (
    "corpus/units.jsonl",
    "corpus/documents.json",
    "graph/nodes.csv",
    "graph/edges.csv",
    "config/retrieval.json",
)
REFERENCE_FIELDS = frozenset(
    {"qid", "analysis", "first_stage_top50", "context", "answer", "trang_thai", "citations_ids", "check"}
)
PARITY_QUESTIONS = 50
ENGINE_COMMIT_SUBJECT = "chore(engine): vendor frozen engine source"
CASE_COMMIT_SUBJECT = "chore(engine): vendor case-reasoning source (Ch.20B)"  # PRD 3, C2
CASE_SAMPLE_LINES = {"cases_mau.jsonl": 16, "mock_llm.jsonl": 10}
MANIFEST_NAME = "manifest.json"
_CHECKSUM_LINE = re.compile(r"^([0-9a-fA-F]{64}) [ *](.+)$")
_SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache"}


@dataclass(frozen=True)
class CheckResult:
    status: Status
    item: str
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "ok"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_checksums(text: str) -> list[tuple[str, str]]:
    """`sha256sum` output -> [(hex, path)]. Raises ValueError on a malformed line."""
    entries = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        match = _CHECKSUM_LINE.match(line.rstrip("\r"))
        if not match:
            raise ValueError(f"dòng {number} không đúng định dạng sha256sum: {line[:80]!r}")
        entries.append((match.group(1).lower(), match.group(2).strip()))
    return entries


def _data_relative(path: str) -> str:
    """Paths in CHECKSUMS.sha256 may be relative to data/ or to the repo root (`data/...`)."""
    path = path.replace("\\", "/").removeprefix("./")
    return path.removeprefix("data/")


def verify_data(data_dir: Path) -> list[CheckResult]:
    checksums = data_dir / "CHECKSUMS.sha256"
    if not checksums.is_file() or not checksums.read_text(encoding="utf-8").strip():
        missing_list = CheckResult("missing", "data/CHECKSUMS.sha256", "chưa có hoặc rỗng — nhóm tạo từ bản đóng băng")
        files = [CheckResult("missing", f"data/{f}") for f in REQUIRED_DATA_FILES if not (data_dir / f).is_file()]
        return [missing_list, *files]
    try:
        entries = parse_checksums(checksums.read_text(encoding="utf-8"))
    except ValueError as exc:
        return [CheckResult("error", "data/CHECKSUMS.sha256", str(exc))]
    results = []
    listed = set()
    for expected, raw_path in entries:
        relative = _data_relative(raw_path)
        listed.add(relative)
        path = data_dir / relative
        if not path.is_file():
            results.append(CheckResult("missing", f"data/{relative}"))
        elif (actual := sha256_file(path)) != expected:
            results.append(CheckResult("mismatch", f"data/{relative}", f"sha256 {actual[:12]}… ≠ {expected[:12]}…"))
        else:
            results.append(CheckResult("ok", f"data/{relative}"))
    for relative in REQUIRED_DATA_FILES:
        if relative not in listed:
            exists = (data_dir / relative).is_file()
            detail = "có file nhưng không có trong CHECKSUMS.sha256" if exists else "không có file"
            results.append(CheckResult("missing", f"data/{relative}", detail))
    return results


def required_artifacts(encoder: str) -> list[str]:
    return [f"index/{encoder}/faiss.index", f"index/{encoder}/meta.json", f"models/{encoder}/config.json"]


def artifact_files(artifacts_dir: Path, encoder: str) -> list[str]:
    """Every file of the model directory and of the index directory, relative to artifacts/."""
    files = []
    for sub in (f"models/{encoder}", f"index/{encoder}"):
        root = artifacts_dir / sub
        if root.is_dir():
            files += [p.relative_to(artifacts_dir).as_posix() for p in sorted(root.rglob("*")) if p.is_file()]
    return files


def write_manifest(artifacts_dir: Path, encoder: str) -> list[CheckResult]:
    """`--write`: record sha256 + size of the artifacts placed by the team (first time only)."""
    missing = [
        CheckResult("missing", f"artifacts/{f}")
        for f in required_artifacts(encoder)
        if not (artifacts_dir / f).is_file()
    ]
    if missing:
        return missing
    files = {
        rel: {"sha256": sha256_file(artifacts_dir / rel), "size": (artifacts_dir / rel).stat().st_size}
        for rel in artifact_files(artifacts_dir, encoder)
    }
    manifest = {"encoder": encoder, "created_at": datetime.now(UTC).isoformat(timespec="seconds"), "files": files}
    (artifacts_dir / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return [CheckResult("ok", f"artifacts/{MANIFEST_NAME}", f"đã ghi {len(files)} file")]


def _read_manifest(artifacts_dir: Path) -> dict[str, Any] | CheckResult:
    path = artifacts_dir / MANIFEST_NAME
    if not path.is_file():
        return CheckResult(
            "missing", f"artifacts/{MANIFEST_NAME}", "chạy `verify_inputs.py --write` sau khi đặt artifacts"
        )
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(manifest.get("files"), dict):
            raise ValueError("thiếu khoá 'files'")
    except ValueError as exc:
        return CheckResult("error", f"artifacts/{MANIFEST_NAME}", f"không đọc được: {exc}")
    return manifest


def verify_artifacts(artifacts_dir: Path, encoder: str, *, hashes: bool = True) -> list[CheckResult]:
    manifest = _read_manifest(artifacts_dir)
    if isinstance(manifest, CheckResult):
        missing = [
            CheckResult("missing", f"artifacts/{f}")
            for f in required_artifacts(encoder)
            if not (artifacts_dir / f).is_file()
        ]
        return [manifest, *missing]
    results = []
    for relative, info in manifest["files"].items():
        path = artifacts_dir / relative
        if not path.is_file():
            results.append(CheckResult("missing", f"artifacts/{relative}"))
        elif path.stat().st_size != info.get("size"):
            results.append(
                CheckResult(
                    "mismatch", f"artifacts/{relative}", f"kích thước {path.stat().st_size} ≠ {info.get('size')}"
                )
            )
        elif hashes and sha256_file(path) != info.get("sha256"):
            results.append(CheckResult("mismatch", f"artifacts/{relative}", "sha256 khác manifest"))
        else:
            results.append(CheckResult("ok", f"artifacts/{relative}"))
    for relative in required_artifacts(encoder):
        if relative not in manifest["files"]:
            results.append(CheckResult("missing", f"artifacts/{relative}", "không có trong manifest"))
    return results


def _jsonl(path: Path) -> list[Any]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def verify_parity_inputs(parity_dir: Path) -> list[CheckResult]:
    results = []
    questions_path, reference_path = parity_dir / "qa_dev.jsonl", parity_dir / "reference_dev50.jsonl"
    question_ids: set[str] | None = None
    if not questions_path.is_file():
        results.append(CheckResult("missing", "tests/parity/qa_dev.jsonl"))
    else:
        try:
            questions = _jsonl(questions_path)
        except ValueError as exc:
            results.append(CheckResult("error", "tests/parity/qa_dev.jsonl", f"JSON lỗi: {exc}"))
        else:
            if len(questions) != PARITY_QUESTIONS:
                results.append(
                    CheckResult("error", "tests/parity/qa_dev.jsonl", f"{len(questions)} dòng, cần {PARITY_QUESTIONS}")
                )
            else:
                results.append(CheckResult("ok", "tests/parity/qa_dev.jsonl", f"{len(questions)} câu"))
            if all(isinstance(q, dict) and "qid" in q for q in questions):
                question_ids = {str(q["qid"]) for q in questions}
    if not reference_path.is_file():
        results.append(CheckResult("missing", "tests/parity/reference_dev50.jsonl"))
        return results
    try:
        references = _jsonl(reference_path)
    except ValueError as exc:
        return [*results, CheckResult("error", "tests/parity/reference_dev50.jsonl", f"JSON lỗi: {exc}")]
    problems = []
    if len(references) != PARITY_QUESTIONS:
        problems.append(f"{len(references)} dòng, cần {PARITY_QUESTIONS}")
    for number, row in enumerate(references, 1):
        lacking = REFERENCE_FIELDS - set(row) if isinstance(row, dict) else REFERENCE_FIELDS
        if lacking:
            problems.append(f"dòng {number} thiếu {sorted(lacking)}")
            break
    if question_ids is not None and not problems:
        unknown = {str(r["qid"]) for r in references} - question_ids
        if unknown:
            problems.append(f"qid không có trong qa_dev.jsonl: {sorted(unknown)[:5]}")
    if problems:
        results.append(CheckResult("error", "tests/parity/reference_dev50.jsonl", "; ".join(problems)))
    else:
        results.append(CheckResult("ok", "tests/parity/reference_dev50.jsonl", f"{len(references)} dòng, đủ trường"))
    return results


def find_forbidden_test_files(repo_dir: Path) -> list[CheckResult]:
    """`qa_test*` (thesis test set) must never be in this repo. Only names are looked at."""
    found = []
    for path in repo_dir.rglob("qa_test*"):
        if not _SKIP_DIRS.intersection(path.relative_to(repo_dir).parts):
            found.append(
                CheckResult("error", path.relative_to(repo_dir).as_posix(), "tập test luận văn — phải xoá khỏi repo")
            )
    return found


def verify_engine_vendored(
    repo_dir: Path, engine_dir: Path, subject: str = ENGINE_COMMIT_SUBJECT, name: str = "engine"
) -> list[CheckResult]:
    sources = [p for p in engine_dir.glob("*.py") if p.name != "__init__.py"] if engine_dir.is_dir() else []
    try:
        run = subprocess.run(
            ["git", "log", "--fixed-strings", "--format=%h %s", f"--grep={subject}"],
            cwd=repo_dir,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except OSError as exc:
        return [CheckResult("error", name, f"không chạy được git: {exc}")]
    if run.returncode != 0 and "does not have any commits" not in run.stderr:
        return [CheckResult("error", name, f"git log lỗi: {run.stderr.strip()[:200]}")]
    log = run.stdout.strip()
    commit = next((line for line in log.splitlines() if line.split(" ", 1)[-1] == subject), None)
    if commit is None:
        return [CheckResult("missing", name, f"chưa có commit '{subject}'")]
    if not sources:
        return [CheckResult("error", name, f"có commit {commit.split()[0]} nhưng {engine_dir.name}/ không có file .py")]
    return [CheckResult("ok", name, f"commit {commit.split()[0]}, {len(sources)} file .py")]


def verify_case_samples(case_dir: Path) -> list[CheckResult]:
    """Case-branch samples (PRD 3, smoke test only): present with the expected number of lines."""
    results = []
    for file, expected in CASE_SAMPLE_LINES.items():
        path = case_dir / file
        if not path.is_file():
            results.append(CheckResult("missing", f"tests/case/{file}"))
            continue
        lines = sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
        status = "ok" if lines == expected else "error"
        results.append(CheckResult(status, f"tests/case/{file}", f"{lines} dòng (cần {expected})"))
    return results


def quick_check(data_dir: Path, artifacts_dir: Path, encoder: str) -> list[CheckResult]:
    """Startup check in real mode: required inputs exist and match the manifest size. No hashing."""
    results = [CheckResult("ok" if (data_dir / f).is_file() else "missing", f"data/{f}") for f in REQUIRED_DATA_FILES]
    results += verify_artifacts(artifacts_dir, encoder, hashes=False)
    return [r for r in results if not r.ok]


# ---------------------------------------------------------------------- prompt_sha / config_version (contract 8.6)
EXPECTED_PROMPT_SHA = "b1907aa72cee"
EXPECTED_CONFIG_VERSION = "b4c24a0975c8"
EXPECTED_CASE_PROMPT_SHAS = ("c5671abff418", "df4fa4223d7a")  # SYSTEM_FACTS, SYSTEM_IRAC at a09a0c2 (PRD 8.7.5)
EXPECTED_CASE_CONFIG_VERSION = "c8aac2245fe4"


def prompt_sha(system_prompt: str) -> str:
    """First 12 hex chars of sha1(system prompt, UTF-8): `sha_system` of the Ch.19 / Ch.21 runs."""
    return hashlib.sha1(system_prompt.encode("utf-8")).hexdigest()[:12]


def config_version(retrieval_json: Path, prompt_sha_: str, llm_digest: str) -> str:
    """First 12 hex chars of sha256(bytes(retrieval.json) + "\n" + prompt_sha + "\n" + LLM digest)."""
    payload = retrieval_json.read_bytes() + b"\n" + prompt_sha_.encode() + b"\n" + llm_digest.encode()
    return hashlib.sha256(payload).hexdigest()[:12]


def case_config_version(config_version_: str, sha_facts: str, sha_irac: str) -> str:
    """PRD 8.7.5: first 12 hex chars of sha256(config_version + "\n" + sha_facts + "\n" + sha_irac)."""
    return hashlib.sha256(f"{config_version_}\n{sha_facts}\n{sha_irac}".encode()).hexdigest()[:12]
