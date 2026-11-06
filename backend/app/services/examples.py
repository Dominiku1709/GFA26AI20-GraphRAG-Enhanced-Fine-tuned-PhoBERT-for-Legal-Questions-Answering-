"""Read-only access to `contract/examples/` — the data source of mock mode (PRD 10.1)."""

import copy
import json
from pathlib import Path
from typing import Any


class ContractExamples:
    def __init__(self, contract_dir: Path) -> None:
        examples_dir = contract_dir / "examples"
        if not examples_dir.is_dir():
            raise RuntimeError(f"Không tìm thấy thư mục ví dụ của contract: {examples_dir}")
        self._data: dict[str, Any] = {
            path.stem: json.loads(path.read_text(encoding="utf-8")) for path in sorted(examples_dir.glob("*.json"))
        }

    def get(self, name: str) -> Any:
        """A deep copy of `contract/examples/<name>.json`, safe to modify."""
        return copy.deepcopy(self._data[name])

    def names(self) -> list[str]:
        return list(self._data)
