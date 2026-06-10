from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Request

from app.gateway.authz import require_permission
from app.gateway.deps import get_run_event_store

router = APIRouter(prefix="/api/trace", tags=["trace"])


def _kind(event_type: str) -> str:
    if event_type in {"human_message", "ai_message"} or event_type.startswith("llm_") or event_type.startswith("llm."):
        return "llm"
    if event_type == "tool_message" or event_type.startswith("tool_"):
        return "tool"
    if event_type.startswith("subagent_"):
        return "subagent"
    if "middleware" in event_type:
        return "middleware"
    return "event"


def _name(event: dict[str, Any]) -> str:
    payload = event.get("payload") if isinstance(event.get("payload"), dict) else {}
    return str(payload.get("name") or payload.get("model") or event.get("event_type") or "event")


def build_timeline(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    timeline: list[dict[str, Any]] = []
    for event in events:
        event_type = str(event.get("event_type", ""))
        timeline.append(
            {
                "kind": _kind(event_type),
                "name": _name(event),
                "event_type": event_type,
                "ts": event.get("ts") or event.get("created_at"),
                "payload": event.get("payload", {}),
            }
        )
    return timeline


@router.get("/{thread_id}/runs/{run_id}")
@require_permission("runs", "read", owner_check=True)
async def get_run_trace(
    thread_id: str,
    run_id: str,
    request: Request,
    limit: int = Query(default=1000, le=5000),
) -> dict[str, Any]:
    event_store = get_run_event_store(request)
    events = await event_store.list_events(thread_id, run_id, limit=limit)
    return {
        "thread_id": thread_id,
        "run_id": run_id,
        "timeline": build_timeline(events),
        "events": events,
    }
