from __future__ import annotations

from collections.abc import Callable
from typing import Any

RecallResult = dict[str, Any]
Reranker = Callable[[str, list[str], int], list[int]]


def hybrid_rank(
    *,
    query: str,
    vector_results: list[RecallResult],
    keyword_results: list[RecallResult],
    top_k: int,
    reranker: Reranker | None = None,
    rrf_k: int = 60,
) -> list[RecallResult]:
    """Fuse vector and full-text recall results with reciprocal rank fusion."""

    fused: dict[str, RecallResult] = {}
    for source, results in (("vector", vector_results), ("keyword", keyword_results)):
        for rank, item in enumerate(results, start=1):
            item_id = str(item["id"])
            rec = fused.setdefault(
                item_id,
                {
                    **item,
                    "id": item_id,
                    "sources": [],
                    "rrf_score": 0.0,
                    "vector_score": None,
                    "keyword_score": None,
                },
            )
            rec["sources"].append(source)
            rec["rrf_score"] += 1.0 / (rrf_k + rank)
            rec[f"{source}_score"] = item.get("score")
            if not rec.get("text") and item.get("text"):
                rec["text"] = item["text"]

    ranked = sorted(fused.values(), key=lambda item: item["rrf_score"], reverse=True)
    ranked = ranked[: max(0, top_k)]
    if reranker and ranked:
        docs = [str(item.get("text", "")) for item in ranked]
        order = reranker(query, docs, len(ranked))
        ranked = [ranked[index] for index in order if 0 <= index < len(ranked)]
    return ranked
