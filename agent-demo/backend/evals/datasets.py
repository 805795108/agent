from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_golden_dataset(path: str | Path) -> list[dict[str, Any]]:
    dataset_path = Path(path)
    cases: list[dict[str, Any]] = []
    for line in dataset_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            cases.append(json.loads(line))
    return cases
