# init_dirs.ps1 - Create the directory skeleton of graphrag-phobert-legalqa-app (PRD section 7).
# Only creates folders (+ .gitkeep so git keeps empty folders). Never overwrites or deletes anything.
#
# Usage (PowerShell, from the repo root):
#   powershell -ExecutionPolicy Bypass -File .\init_dirs.ps1
#   powershell -ExecutionPolicy Bypass -File .\init_dirs.ps1 -Root D:\code\graphrag-phobert-legalqa-app
#   powershell -ExecutionPolicy Bypass -File .\init_dirs.ps1 -NoGitkeep
#
# NOTE: backend/alembic is NOT created here: 'alembic init' (session S1) requires that it does not exist yet.

param(
    [string]$Root = ".",
    [switch]$NoGitkeep
)

$ErrorActionPreference = "Stop"

# Folders tracked by git (get a .gitkeep while empty)
$tracked = @(
    "backend/app/core",
    "backend/app/api/v1",
    "backend/app/schemas",
    "backend/app/db",
    "backend/app/repositories",
    "backend/app/services",
    "backend/app/engine",
    "backend/scripts",
    "backend/tests/unit",
    "backend/tests/api",
    "backend/tests/integration",
    "backend/tests/parity",
    "backend/loadtest",
    "data/corpus",
    "data/graph",
    "data/config",
    "docs/parity",
    "docs/loadtest",
    "docs/ops",
    "frontend",
    ".github/workflows"
)

# Folders ignored by git (artifacts are copied in by hand, never committed)
$ignored = @(
    "artifacts/models/F1-D2-s42",
    "artifacts/index/F1-D2-s42"
)

$rootPath = (New-Item -ItemType Directory -Force -Path $Root).FullName
Write-Host "Repo root: $rootPath"

$created = 0
foreach ($rel in ($tracked + $ignored)) {
    $dir = Join-Path $rootPath $rel
    if (-not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        $created++
        Write-Host "  + $rel"
    }
}

if (-not $NoGitkeep) {
    foreach ($rel in $tracked) {
        $dir = Join-Path $rootPath $rel
        $isEmpty = -not (Get-ChildItem -LiteralPath $dir -Force | Select-Object -First 1)
        if ($isEmpty) {
            New-Item -ItemType File -Path (Join-Path $dir ".gitkeep") | Out-Null
        }
    }
}

Write-Host "Done: $created new folder(s)."
Write-Host "Next: copy data/corpus (units.jsonl, documents.json) and data/graph (nodes.csv, edges.csv) from the research repo tag;"
Write-Host "      copy PhoBERT F1-D2-s42 + faiss.index + meta.json into artifacts/ (see artifacts/README.md)."
