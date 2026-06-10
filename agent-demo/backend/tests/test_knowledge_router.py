from __future__ import annotations

from unittest.mock import AsyncMock

import pytest


@pytest.mark.asyncio
async def test_knowledge_router_search_proxies_to_client(monkeypatch):
    from app.gateway.routers import knowledge
    from agent_demo.knowledge.client import KnowledgeSearchResponse

    fake_client = AsyncMock()
    fake_client.search.return_value = KnowledgeSearchResponse(
        items=[{"id": "DEF-20260410-001", "score": 0.9}],
        trace={"tiers": ["project"]},
        raw={"items": [{"id": "DEF-20260410-001", "score": 0.9}], "trace": {"tiers": ["project"]}},
    )
    monkeypatch.setattr(knowledge, "get_knowledge_client", lambda _config=None: fake_client)

    result = await knowledge.search_knowledge(
        knowledge.KnowledgeSearchRequest(
            query="enum drift",
            top_k=2,
            filters={"maturity": ["proven"]},
        )
    )

    fake_client.search.assert_awaited_once_with(
        "enum drift",
        top_k=2,
        filters={"maturity": ["proven"]},
    )
    assert result.items == [{"id": "DEF-20260410-001", "score": 0.9}]
    assert result.trace == {"tiers": ["project"]}


@pytest.mark.asyncio
async def test_knowledge_router_stats_and_lint_proxy_to_client(monkeypatch):
    from app.gateway.routers import knowledge

    fake_client = AsyncMock()
    fake_client.stats.return_value = {"total": 3}
    fake_client.lint.return_value = {"findings": []}
    monkeypatch.setattr(knowledge, "get_knowledge_client", lambda _config=None: fake_client)

    assert await knowledge.get_knowledge_stats() == {"total": 3}
    assert await knowledge.get_knowledge_lint() == {"findings": []}
