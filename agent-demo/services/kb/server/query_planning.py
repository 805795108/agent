from __future__ import annotations

import json
import re
from collections.abc import Callable
from typing import Any


def extend_query(
    query: str,
    *,
    llm: Callable[[str], str],
    max_queries: int = 3,
) -> list[str]:
    """Ask an LLM to produce retrieval-oriented query variants."""

    prompt = (
        "Rewrite the user query into concise retrieval queries. "
        "Return a JSON array of strings only.\n\n"
        f"Query: {query}"
    )
    raw = llm(prompt)
    variants = _parse_queries(raw)
    merged: list[str] = []
    for item in [query, *variants]:
        clean = re.sub(r"\s+", " ", item).strip()
        if clean and clean not in merged:
            merged.append(clean)
        if len(merged) >= max_queries:
            break
    return merged


def deep_rag_search(
    query: str,
    *,
    search: Callable[[str], list[dict[str, Any]]],
    extender: Callable[[str], list[str]],
    max_depth: int = 2,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Iteratively search expanded queries and deduplicate hits by id."""

    queue = [query]
    seen_queries: set[str] = set()
    seen_ids: set[str] = set()
    results: list[dict[str, Any]] = []
    depth = 0
    while queue and depth < max_depth and len(results) < top_k:
        current = queue.pop(0)
        if current in seen_queries:
            continue
        seen_queries.add(current)
        for item in search(current):
            item_id = str(item.get("id") or item.get("card", {}).get("id") or "")
            if item_id and item_id not in seen_ids:
                seen_ids.add(item_id)
                results.append(item)
                if len(results) >= top_k:
                    break
        for next_query in extender(current):
            if next_query not in seen_queries and next_query not in queue:
                queue.append(next_query)
        depth += 1
    return results


def _parse_queries(raw: str) -> list[str]:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\[[\s\S]*\]", raw)
        if not match:
            return []
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError:
            return []
    if not isinstance(data, list):
        return []
    return [item for item in data if isinstance(item, str)]
