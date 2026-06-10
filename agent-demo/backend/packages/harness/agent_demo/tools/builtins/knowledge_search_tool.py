from __future__ import annotations

import json
from typing import Any

from langchain.tools import tool

from agent_demo.config.knowledge_config import get_knowledge_config
from agent_demo.knowledge.client import get_knowledge_client


def _split_filter(value: str | None) -> list[str] | None:
    if not value:
        return None
    values = [part.strip() for part in value.split(",") if part.strip()]
    return values or None


@tool("knowledge_search", parse_docstring=True)
async def knowledge_search_tool(
    query: str,
    top_k: int | None = None,
    type: str | None = None,
    layer: str | None = None,
    maturity: str | None = None,
    dataset_id: str | None = None,
    search_mode: str | None = None,
    use_query_extension: bool = False,
    deep_rag: bool = False,
) -> str:
    """Search governed knowledge or a document RAG dataset.

    Use this tool before coding, debugging, reviewing, or making design
    decisions when historical pitfalls, reusable fixes, or team/project
    decisions could prevent repeated mistakes.

    Args:
        query: Error message, task description, design question, or keywords to search.
        top_k: Optional number of results to return. Defaults to knowledge.search.top_k.
        type: Optional comma-separated card types to filter, such as pitfall,decision,guideline.
        layer: Optional comma-separated governance layers, such as project,team,tech-wiki.
        maturity: Optional comma-separated maturity levels, such as verified,proven.
        dataset_id: Optional document dataset id. When set, searches per-dataset RAG chunks.
        search_mode: Optional search mode: embedding or mixed.
        use_query_extension: Whether to expand the query before retrieval.
        deep_rag: Whether to iteratively retrieve with Deep RAG.
    """
    config = get_knowledge_config()
    filters: dict[str, Any] = {}
    for name, value in {
        "type": type,
        "layer": layer,
        "maturity": maturity,
    }.items():
        parsed = _split_filter(value)
        if parsed:
            filters[name] = parsed

    if "layer" not in filters and config.default_layers:
        filters["layer"] = config.default_layers

    try:
        response = await get_knowledge_client(config).search(
            query,
            top_k=top_k,
            filters=filters,
            dataset_id=dataset_id,
            search_mode=search_mode,
            use_query_extension=use_query_extension,
            deep_rag=deep_rag,
        )
    except Exception as exc:
        return json.dumps(
            {
                "error": f"knowledge_search failed: {exc}",
                "query": query,
            },
            ensure_ascii=False,
        )

    return json.dumps(
        {
            "query": query,
            "total_results": len(response.items),
            "results": response.items,
            "trace": response.trace,
        },
        ensure_ascii=False,
    )
