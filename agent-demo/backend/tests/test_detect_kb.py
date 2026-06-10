from __future__ import annotations

import json

import detect_kb


def test_build_report_normalizes_stats_and_lint_findings():
    report = detect_kb.build_report(
        stats={"total": 3, "maturity": {"draft": 1, "verified": 2}},
        lint={"declared_contradictions": [{"a": "DEF-1", "b": "DEF-2"}], "integrity_issues": [{"id": "DEF-3"}]},
    )

    assert report["summary"]["total_cards"] == 3
    assert report["summary"]["maturity"] == {"draft": 1, "verified": 2}
    assert report["findings"] == [
        {
            "priority": "HIGH",
            "type": "declared_contradiction",
            "detail": {"a": "DEF-1", "b": "DEF-2"},
        },
        {
            "priority": "HIGH",
            "type": "integrity_issue",
            "detail": {"id": "DEF-3"},
        },
    ]


def test_write_report_creates_parent_directory(tmp_path):
    output = tmp_path / ".agent-demo" / "kb-findings.json"
    detect_kb.write_report(output, {"summary": {"total_cards": 0}, "findings": []})

    assert json.loads(output.read_text(encoding="utf-8")) == {
        "summary": {"total_cards": 0},
        "findings": [],
    }
