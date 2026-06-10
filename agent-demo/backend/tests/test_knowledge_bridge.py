from __future__ import annotations

import json
from importlib import import_module
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from agent_demo.config.knowledge_config import KnowledgeConfig, get_knowledge_config, load_knowledge_config_from_dict
from agent_demo.tools.tools import get_available_tools


def test_knowledge_config_defaults_to_defect_kb_http_bridge():
    config = KnowledgeConfig()

    assert config.enabled is False
    assert config.service_url == "http://localhost:8765/api/v1"
    assert config.timeout == 30.0
    assert config.default_layers == ["project", "team", "tech-wiki"]
    assert config.search.top_k == 5
    assert config.search.rerank is True
    assert config.search.min_similarity == 0.3


def test_load_knowledge_config_from_dict_updates_singleton():
    load_knowledge_config_from_dict(
        {
            "enabled": True,
            "service_url": "http://kb.internal/api/v1",
            "timeout": 9,
            "default_layers": ["team"],
            "search": {
                "top_k": 3,
                "hybrid": True,
                "rerank": False,
                "min_similarity": 0.6,
                "semantic_weight": 0.8,
                "keyword_weight": 0.2,
            },
        }
    )

    config = get_knowledge_config()
    assert config.enabled is True
    assert config.service_url == "http://kb.internal/api/v1"
    assert config.timeout == 9
    assert config.default_layers == ["team"]
    assert config.search.top_k == 3
    assert config.search.rerank is False
    assert config.search.semantic_weight == 0.8
    assert config.search.keyword_weight == 0.2

    load_knowledge_config_from_dict({})


@pytest.mark.asyncio
async def test_knowledge_client_search_calls_defect_kb_service():
    from agent_demo.knowledge.client import KnowledgeClient

    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        assert request.url.path == "/api/v1/search"
        payload = json.loads(request.content.decode("utf-8"))
        assert payload["query"] == "enum drift"
        assert payload["top_k"] == 2
        assert payload["hybrid"] is True
        assert payload["rerank"] is True
        assert payload["filters"]["maturity"] == ["verified", "proven"]
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": "DEF-20260410-001",
                        "title": "Enum drift",
                        "score": 0.91,
                        "metadata": {"maturity": "proven"},
                    }
                ],
                "trace": {"tiers": ["project"]},
            },
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = KnowledgeClient(
            service_url="http://kb.local/api/v1",
            http_client=http_client,
        )
        response = await client.search(
            "enum drift",
            top_k=2,
            filters={"maturity": ["verified", "proven"]},
        )

    assert len(requests) == 1
    assert response.items[0]["id"] == "DEF-20260410-001"
    assert response.trace == {"tiers": ["project"]}


@pytest.mark.asyncio
async def test_knowledge_client_stats_and_lint_call_service():
    from agent_demo.knowledge.client import KnowledgeClient

    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        if request.url.path == "/api/v1/stats":
            return httpx.Response(200, json={"total": 7})
        if request.url.path == "/api/v1/lint":
            return httpx.Response(200, json={"findings": [{"issue": "dangling reference"}]})
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = KnowledgeClient(
            service_url="http://kb.local/api/v1/",
            http_client=http_client,
        )
        stats = await client.stats()
        lint = await client.lint()

    assert paths == ["/api/v1/stats", "/api/v1/lint"]
    assert stats == {"total": 7}
    assert lint == {"findings": [{"issue": "dangling reference"}]}


@patch("agent_demo.tools.tools.is_host_bash_allowed", return_value=True)
def test_knowledge_search_tool_is_added_when_knowledge_enabled(_mock_bash):
    config = MagicMock()
    config.tools = []
    config.models = []
    config.tool_search.enabled = False
    config.skill_evolution.enabled = False
    config.sandbox = MagicMock()
    config.acp_agents = {}
    config.knowledge.enabled = True

    tools = get_available_tools(include_mcp=False, app_config=config)

    names = {tool.name for tool in tools}
    assert "knowledge_search" in names
    assert "knowledge_capture" in names


@pytest.mark.asyncio
async def test_knowledge_capture_tool_sends_post_fix_hook(monkeypatch):
    capture_module = import_module("agent_demo.tools.builtins.knowledge_capture_tool")

    fake_client = AsyncMock()
    fake_client.hook.return_value = {"stage": "post-fix", "action": "capture", "captured": "ingest-draft"}
    monkeypatch.setattr(capture_module, "get_knowledge_client", lambda _config=None: fake_client)

    result = await capture_module.knowledge_capture_tool.ainvoke(
        {
            "note": "Enum drift bug fixed with lenient fallback.",
            "stage": "post-fix",
            "platform": "backend",
            "module": "cities",
            "severity": "P1",
        }
    )

    fake_client.hook.assert_awaited_once_with(
        "post-fix",
        {
            "note": "Enum drift bug fixed with lenient fallback.",
            "platform": "backend",
            "module": "cities",
            "severity": "P1",
        },
    )
    assert '"captured": "ingest-draft"' in result

