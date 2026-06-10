from __future__ import annotations

import httpx
import json
import pytest

from agent_demo.knowledge.client import KnowledgeClient


@pytest.mark.asyncio
async def test_knowledge_client_search_forwards_rag_options() -> None:
    captured: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured.update(json.loads(request.content.decode("utf-8")))
        return httpx.Response(200, json={"items": [{"id": "chunk-1"}], "trace": {"ok": True}})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = KnowledgeClient(
            service_url="http://kb/api/v1",
            http_client=http_client,
        )
        response = await client.search(
            "rag",
            top_k=3,
            dataset_id="tech-wiki",
            search_mode="mixed",
            use_query_extension=True,
            deep_rag=True,
        )

    assert response.items == [{"id": "chunk-1"}]
    assert captured["dataset_id"] == "tech-wiki"
    assert captured["search_mode"] == "mixed"
    assert captured["query_extension"] is True
    assert captured["deep_rag"] is True
