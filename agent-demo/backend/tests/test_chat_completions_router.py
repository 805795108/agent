from __future__ import annotations

import pytest
from langchain_core.messages import AIMessage

from app.gateway.routers import chat_completions


def test_extract_last_user_message():
    request = chat_completions.ChatCompletionRequest(
        model="default",
        messages=[
            chat_completions.ChatCompletionMessage(role="system", content="You are helpful"),
            chat_completions.ChatCompletionMessage(role="user", content="Hello"),
        ],
    )

    assert chat_completions.extract_last_user_message(request) == "Hello"


def test_build_chat_completion_response_matches_openai_shape():
    response = chat_completions.build_chat_completion_response(
        model="default",
        content="Hello back",
    )

    assert response["object"] == "chat.completion"
    assert response["choices"][0]["message"] == {
        "role": "assistant",
        "content": "Hello back",
    }
    assert response["choices"][0]["finish_reason"] == "stop"


def test_build_stream_chunk_matches_openai_shape():
    chunk = chat_completions.build_stream_chunk(model="default", content="Hi")

    assert chunk["object"] == "chat.completion.chunk"
    assert chunk["choices"][0]["delta"] == {"content": "Hi"}


@pytest.mark.asyncio
async def test_execute_chat_completion_uses_agent_graph_output():
    class FakeGraph:
        async def ainvoke(self, graph_input, config=None):
            assert graph_input["messages"][-1].content == "Hello"
            return {"messages": [AIMessage(content="Hello from graph")]}

    request = chat_completions.ChatCompletionRequest(
        model="lead_agent",
        messages=[chat_completions.ChatCompletionMessage(role="user", content="Hello")],
    )

    response = await chat_completions.execute_chat_completion(
        request,
        agent_factory=lambda _config: FakeGraph(),
    )

    assert response["choices"][0]["message"]["content"] == "Hello from graph"


def test_openai_api_key_is_required_when_configured(monkeypatch):
    monkeypatch.setenv("AGENT_DEMO_OPENAI_API_KEYS", "sk-test")

    assert chat_completions.is_valid_openai_api_key("Bearer sk-test") is True
    assert chat_completions.is_valid_openai_api_key("Bearer wrong") is False
