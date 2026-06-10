from __future__ import annotations

import json
from pathlib import Path

from evals.datasets import load_golden_dataset
from evals.report import build_report
from evals.scorers import keyword_score


def test_load_golden_dataset_reads_jsonl(tmp_path: Path):
    dataset = tmp_path / "golden.jsonl"
    dataset.write_text(
        json.dumps({"id": "case-1", "input": "Fix enum drift", "expected_keywords": ["enum", "fallback"]}) + "\n",
        encoding="utf-8",
    )

    cases = load_golden_dataset(dataset)

    assert cases[0]["id"] == "case-1"
    assert cases[0]["expected_keywords"] == ["enum", "fallback"]


def test_keyword_score_returns_fraction_and_missing_terms():
    result = keyword_score("Use enum fallback parsing", ["enum", "fallback", "test"])

    assert result["score"] == 2 / 3
    assert result["missing"] == ["test"]


def test_build_report_computes_average_score():
    report = build_report(
        [
            {"id": "a", "score": 1.0},
            {"id": "b", "score": 0.5},
        ]
    )

    assert report["total"] == 2
    assert report["average_score"] == 0.75
