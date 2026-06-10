from __future__ import annotations

import json
from typing import Any


def keyword_score(output: str, expected_keywords: list[str]) -> dict[str, Any]:
    lowered = output.lower()
    matched = [keyword for keyword in expected_keywords if keyword.lower() in lowered]
    missing = [keyword for keyword in expected_keywords if keyword.lower() not in lowered]
    score = len(matched) / len(expected_keywords) if expected_keywords else 1.0
    return {"score": score, "matched": matched, "missing": missing}


def llm_judge_score(
    output: str,
    expected: str,
    *,
    judge,
) -> dict[str, Any]:
    prompt = (
        "Score the answer against the expected result. "
        "Return JSON only: {\"score\": 0..1, \"reason\": string}.\n\n"
        f"Expected:\n{expected}\n\nOutput:\n{output}"
    )
    raw = judge(prompt)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {"score": 0.0, "reason": raw}
    score = float(data.get("score", 0.0))
    return {"score": max(0.0, min(1.0, score)), "reason": str(data.get("reason", ""))}
