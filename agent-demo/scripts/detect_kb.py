#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_SERVICE_URL = "http://localhost:8765/api/v1"


def _fetch_json(service_url: str, path: str) -> dict[str, Any]:
    with urllib.request.urlopen(f"{service_url.rstrip('/')}{path}", timeout=10) as response:
        data = json.loads(response.read().decode("utf-8"))
        return data if isinstance(data, dict) else {"data": data}


def build_report(*, stats: dict[str, Any], lint: dict[str, Any]) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    for item in lint.get("declared_contradictions", []) or []:
        findings.append({"priority": "HIGH", "type": "declared_contradiction", "detail": item})
    for item in lint.get("integrity_issues", []) or []:
        findings.append({"priority": "HIGH", "type": "integrity_issue", "detail": item})
    for item in lint.get("near_duplicates", []) or []:
        findings.append({"priority": "MEDIUM", "type": "near_duplicate", "detail": item})

    return {
        "summary": {
            "total_cards": stats.get("total") or stats.get("cards") or 0,
            "maturity": stats.get("maturity", {}),
            "raw": stats,
        },
        "findings": findings,
    }


def write_report(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Detect defect-kb health and governance findings.")
    parser.add_argument("--service-url", default=os.getenv("DEFECT_KB_SERVICE_URL", DEFAULT_SERVICE_URL))
    parser.add_argument("--output", default="../.agent-demo/kb-findings.json")
    args = parser.parse_args(argv)

    try:
        stats = _fetch_json(args.service_url, "/stats")
        lint = _fetch_json(args.service_url, "/lint")
    except Exception as exc:
        report = {
            "summary": {"total_cards": 0, "raw": {}},
            "findings": [
                {
                    "priority": "HIGH",
                    "type": "service_unavailable",
                    "detail": {"service_url": args.service_url, "error": str(exc)},
                }
            ],
        }
    else:
        report = build_report(stats=stats, lint=lint)

    write_report(Path(args.output), report)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
