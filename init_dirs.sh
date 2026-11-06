#!/usr/bin/env bash
# init_dirs.sh - Same as init_dirs.ps1, for Git Bash / WSL / macOS / Linux.
# Usage: bash init_dirs.sh [ROOT] [--no-gitkeep]
# Only creates folders (+ .gitkeep). Never overwrites or deletes anything.
# backend/alembic is NOT created here: 'alembic init' (session S1) requires that it does not exist yet.
set -euo pipefail

ROOT="."
GITKEEP=1
for arg in "$@"; do
  case "$arg" in
    --no-gitkeep) GITKEEP=0 ;;
    *) ROOT="$arg" ;;
  esac
done

TRACKED=(
  backend/app/core backend/app/api/v1 backend/app/schemas backend/app/db
  backend/app/repositories backend/app/services backend/app/engine
  backend/scripts
  backend/tests/unit backend/tests/api backend/tests/integration backend/tests/parity
  backend/loadtest
  data/corpus data/graph data/config
  docs/parity docs/loadtest docs/ops
  frontend
  .github/workflows
)
IGNORED=(artifacts/models/F1-D2-s42 artifacts/index/F1-D2-s42)

mkdir -p "$ROOT"
echo "Repo root: $(cd "$ROOT" && pwd)"
created=0
for rel in "${TRACKED[@]}" "${IGNORED[@]}"; do
  if [ ! -d "$ROOT/$rel" ]; then
    mkdir -p "$ROOT/$rel"; created=$((created + 1)); echo "  + $rel"
  fi
done

if [ "$GITKEEP" -eq 1 ]; then
  for rel in "${TRACKED[@]}"; do
    if [ -z "$(ls -A "$ROOT/$rel")" ]; then touch "$ROOT/$rel/.gitkeep"; fi
  done
fi

echo "Done: $created new folder(s)."
