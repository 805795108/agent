from __future__ import annotations

import argparse
import json
from pathlib import Path

from evals.datasets import load_golden_dataset
from evals.report import build_report
from evals.scorers import keyword_score, llm_judge_score


def run_offline_eval(dataset_path: str | Path) -> dict:
    """Run an offline eval against expected_output or input text.

    This is intentionally dependency-free. Live AgentDemoClient execution can be
    layered on top once a stable eval environment and model budget are configured.
    """

    results = []
    for case in load_golden_dataset(dataset_path):
        output = case.get("expected_output") or case.get("input") or ""
        score = keyword_score(str(output), list(case.get("expected_keywords", [])))
        results.append({"id": case.get("id"), **score})
    return build_report(results)


def run_live_eval(dataset_path: str | Path, *, executor, judge=None) -> dict:
    """Run eval cases through a caller-provided AgentDemo executor."""

    results = []
    for case in load_golden_dataset(dataset_path):
        output = executor(str(case.get("input", "")), case)
        if judge and case.get("expected_output"):
            score = llm_judge_score(str(output), str(case["expected_output"]), judge=judge)
        else:
            score = keyword_score(str(output), list(case.get("expected_keywords", [])))
        results.append({"id": case.get("id"), "input": case.get("input"), "output": output, **score})
    return build_report(results)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run AgentDemo golden evals.")
    parser.add_argument("--dataset", default="evals/datasets/golden.jsonl")
    parser.add_argument("--output", default=".agent-demo/eval-report.json")
    args = parser.parse_args(argv)

    report = run_offline_eval(args.dataset)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
