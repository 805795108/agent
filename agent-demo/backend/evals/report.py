from __future__ import annotations

from typing import Any


def build_report(results: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(results)
    average = sum(float(result.get("score", 0.0)) for result in results) / total if total else 0.0
    return {
        "total": total,
        "average_score": average,
        "passed": all(float(result.get("score", 0.0)) >= 0.7 for result in results),
        "results": results,
    }
