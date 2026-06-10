from __future__ import annotations

import json
import os
import time
import uuid
from collections.abc import AsyncIterator

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from agent_demo.runtime.converters import langchain_to_openai_completion
from app.gateway.services import build_run_config, resolve_agent_factory

router = APIRouter(prefix="/v1", tags=["openai-compatible"])


class ChatCompletionMessage(BaseModel):
    role: str
    content: str | None = None


class ChatCompletionRequest(BaseModel):
    model: str
    messages: list[ChatCompletionMessage]
    stream: bool = False
    temperature: float | None = None
    max_tokens: int | None = None
    metadata: dict | None = None


def extract_last_user_message(request: ChatCompletionRequest) -> str:
    for message in reversed(request.messages):
        if message.role == "user" and message.content:
            return message.content
    return ""


def build_chat_completion_response(*, model: str, content: str) -> dict:
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        },
    }


def is_valid_openai_api_key(authorization: str | None) -> bool:
    configured = [
        key.strip()
        for key in os.getenv("AGENT_DEMO_OPENAI_API_KEYS", "").split(",")
        if key.strip()
    ]
    if not configured:
        return True
    if not authorization or not authorization.startswith("Bearer "):
        return False
    return authorization.removeprefix("Bearer ").strip() in configured


def _to_langchain_messages(request: ChatCompletionRequest):
    messages = []
    for message in request.messages:
        if message.role == "system":
            messages.append(SystemMessage(content=message.content or ""))
        elif message.role == "assistant":
            messages.append(AIMessage(content=message.content or ""))
        else:
            messages.append(HumanMessage(content=message.content or ""))
    return messages


async def execute_chat_completion(request: ChatCompletionRequest, *, agent_factory=None) -> dict:
    factory = agent_factory or resolve_agent_factory(request.model)
    thread_id = f"openai-{uuid.uuid4().hex}"
    config = build_run_config(thread_id, None, request.metadata, assistant_id=request.model)
    graph = factory(config)
    result = await graph.ainvoke({"messages": _to_langchain_messages(request)}, config=config)
    messages = result.get("messages", []) if isinstance(result, dict) else []
    ai_message = next(
        (message for message in reversed(messages) if getattr(message, "type", "") == "ai"),
        AIMessage(content=""),
    )
    completion = langchain_to_openai_completion(ai_message)
    return {
        "id": completion.get("id") or f"chatcmpl-{uuid.uuid4().hex}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": completion.get("model") or request.model,
        "choices": completion["choices"],
        "usage": completion.get("usage")
        or {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    }


def build_stream_chunk(*, model: str, content: str, finish_reason: str | None = None) -> dict:
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex}",
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "delta": {"content": content} if content else {},
                "finish_reason": finish_reason,
            }
        ],
    }


async def _stream_response(model: str, content: str) -> AsyncIterator[bytes]:
    yield f"data: {json.dumps(build_stream_chunk(model=model, content=content), ensure_ascii=False)}\n\n".encode()
    yield f"data: {json.dumps(build_stream_chunk(model=model, content='', finish_reason='stop'), ensure_ascii=False)}\n\n".encode()
    yield b"data: [DONE]\n\n"


@router.post("/chat/completions")
async def create_chat_completion(
    request: ChatCompletionRequest,
    authorization: str | None = Header(default=None),
):
    if not is_valid_openai_api_key(authorization):
        raise HTTPException(status_code=401, detail="Invalid API key")
    response = await execute_chat_completion(request)
    content = response["choices"][0]["message"].get("content") or ""
    if request.stream:
        return StreamingResponse(_stream_response(request.model, content), media_type="text/event-stream")
    return response
