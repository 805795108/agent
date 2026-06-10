from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from langchain_core.messages import HumanMessage


def _runtime(**context):
    return SimpleNamespace(context=context)


def _app_config(enabled: bool = True):
    return SimpleNamespace(
        knowledge=SimpleNamespace(
            enabled=enabled,
            sop_stage_map={
                "chat": "development",
                "plan": "start-iteration",
            },
        )
    )


@pytest.mark.asyncio
async def test_knowledge_context_middleware_injects_hook_context(monkeypatch):
    from agent_demo.agents.middlewares.knowledge_context_middleware import KnowledgeContextMiddleware

    fake_client = AsyncMock()
    fake_client.hook.return_value = {
        "action": "inject",
        "inject_md": "### Known pitfalls\n- enum drift => add lenient fallback",
        "hits": [{"id": "DEF-20260410-001"}],
    }
    monkeypatch.setattr(
        "agent_demo.agents.middlewares.knowledge_context_middleware.get_knowledge_client",
        lambda _config=None: fake_client,
    )

    middleware = KnowledgeContextMiddleware(app_config=_app_config())
    state = {"messages": [HumanMessage(content="Fix enum drift bug", id="msg-1")]}

    result = await middleware.abefore_agent(state, _runtime())

    fake_client.hook.assert_awaited_once_with(
        "development",
        {
            "description": "Fix enum drift bug",
            "query": "Fix enum drift bug",
        },
    )
    assert result is not None
    reminder, user_msg = result["messages"]
    assert reminder.id == "msg-1"
    assert reminder.additional_kwargs["knowledge_context_reminder"] is True
    assert "enum drift" in reminder.content
    assert user_msg.id == "msg-1__user"
    assert user_msg.content == "Fix enum drift bug"


@pytest.mark.asyncio
async def test_knowledge_context_middleware_skips_when_disabled(monkeypatch):
    from agent_demo.agents.middlewares.knowledge_context_middleware import KnowledgeContextMiddleware

    fake_client = AsyncMock()
    monkeypatch.setattr(
        "agent_demo.agents.middlewares.knowledge_context_middleware.get_knowledge_client",
        lambda _config=None: fake_client,
    )

    middleware = KnowledgeContextMiddleware(app_config=_app_config(enabled=False))
    result = await middleware.abefore_agent(
        {"messages": [HumanMessage(content="hello", id="msg-1")]},
        _runtime(),
    )

    assert result is None
    fake_client.hook.assert_not_called()


@pytest.mark.asyncio
async def test_knowledge_context_middleware_skips_when_already_injected(monkeypatch):
    from agent_demo.agents.middlewares.knowledge_context_middleware import KnowledgeContextMiddleware

    fake_client = AsyncMock()
    monkeypatch.setattr(
        "agent_demo.agents.middlewares.knowledge_context_middleware.get_knowledge_client",
        lambda _config=None: fake_client,
    )

    middleware = KnowledgeContextMiddleware(app_config=_app_config())
    result = await middleware.abefore_agent(
        {
            "messages": [
                HumanMessage(
                    content="<system-reminder><knowledge>old</knowledge></system-reminder>",
                    id="msg-1",
                    additional_kwargs={"knowledge_context_reminder": True},
                ),
                HumanMessage(content="follow up", id="msg-2"),
            ]
        },
        _runtime(),
    )

    assert result is None
    fake_client.hook.assert_not_called()
