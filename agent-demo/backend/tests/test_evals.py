from __future__ import annotations

import json


def test_run_live_eval_uses_executor_output(tmp_path) -> None:
    from evals.runner import run_live_eval

    dataset = tmp_path / "golden.jsonl"
    dataset.write_text(
        json.dumps(
            {
                "id": "case-1",
                "input": "How to improve RAG?",
                "expected_keywords": ["mixed", "rerank"],
            }
        )
        + "\n",
        encoding="utf-8",
    )

    report = run_live_eval(
        dataset,
        executor=lambda prompt, _case: f"{prompt}: use mixed recall and rerank",
    )

    assert report["passed"] is True
    assert report["results"][0]["output"].endswith("mixed recall and rerank")


def test_llm_judge_score_parses_json() -> None:
    from evals.scorers import llm_judge_score

    score = llm_judge_score(
        "answer",
        "expected",
        judge=lambda _prompt: '{"score": 0.8, "reason": "mostly correct"}',
    )

    assert score == {"score": 0.8, "reason": "mostly correct"}
