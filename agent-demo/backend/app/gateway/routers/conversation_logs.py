from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from app.gateway.authz import require_permission
from app.gateway.deps import get_run_event_store
from agent_demo.knowledge.client import get_knowledge_client

router = APIRouter(prefix="/api/conversation-logs", tags=["conversation-logs"])


class ConversationAnnotationRequest(BaseModel):
    label: str = Field(..., min_length=1)
    note: str = Field(default="")
    tags: list[str] = Field(default_factory=list)


class ExportKbCandidateRequest(BaseModel):
    platform: str = "unknown"
    module: str = "conversation"
    severity: str = "P2"


class AnnotationStore:
    def __init__(self, path: Path | str = ".agent-demo/conversation-annotations.jsonl") -> None:
        self.path = Path(path)

    def save(self, thread_id: str, run_id: str, annotation: ConversationAnnotationRequest) -> dict[str, Any]:
        record = {
            "annotation_id": f"ann-{datetime.now().strftime('%Y%m%d%H%M%S%f')}",
            "thread_id": thread_id,
            "run_id": run_id,
            "label": annotation.label,
            "note": annotation.note,
            "tags": annotation.tags,
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    def list(self, thread_id: str | None = None, run_id: str | None = None) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        rows: list[dict[str, Any]] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            if thread_id is not None and record.get("thread_id") != thread_id:
                continue
            if run_id is not None and record.get("run_id") != run_id:
                continue
            rows.append(record)
        return rows

    def get(self, annotation_id: str) -> dict[str, Any] | None:
        return next((row for row in self.list() if row.get("annotation_id") == annotation_id), None)


def get_annotation_store() -> AnnotationStore:
    return AnnotationStore()


def _message_role(event_type: str) -> str:
    if event_type == "human_message":
        return "User"
    if event_type == "ai_message":
        return "Assistant"
    if event_type == "tool_message":
        return "Tool"
    return event_type or "Message"


def build_kb_candidate_note(*, annotation: dict[str, Any], messages: list[dict[str, Any]]) -> str:
    lines = [
        f"Label: {annotation.get('label', '')}",
        f"Tags: {', '.join(annotation.get('tags', []))}",
        "",
        "Annotation:",
        annotation.get("note", ""),
        "",
        "Conversation:",
    ]
    for message in messages:
        content = message.get("content") or message.get("text") or ""
        if not content:
            continue
        lines.append(f"{_message_role(str(message.get('event_type', '')))}: {content}")
    return "\n".join(lines).strip()


@router.get("/threads/{thread_id}")
@require_permission("runs", "read", owner_check=True)
async def get_conversation_log(
    thread_id: str,
    request: Request,
    limit: int = Query(default=100, le=500),
) -> dict[str, Any]:
    event_store = get_run_event_store(request)
    messages = await event_store.list_messages(thread_id, limit=limit)
    annotations = get_annotation_store().list(thread_id=thread_id)
    return {"thread_id": thread_id, "messages": messages, "annotations": annotations}


@router.post("/threads/{thread_id}/runs/{run_id}/annotations")
@require_permission("runs", "read", owner_check=True)
async def annotate_run(
    thread_id: str,
    run_id: str,
    annotation: ConversationAnnotationRequest,
    request: Request,
) -> dict[str, Any]:
    _ = request
    return get_annotation_store().save(thread_id, run_id, annotation)


@router.post("/annotations/{annotation_id}/export-kb")
@require_permission("runs", "read")
async def export_annotation_to_kb(
    annotation_id: str,
    body: ExportKbCandidateRequest,
    request: Request,
) -> dict[str, Any]:
    store = get_annotation_store()
    annotation = store.get(annotation_id)
    if annotation is None:
        raise HTTPException(status_code=404, detail="Annotation not found")
    event_store = get_run_event_store(request)
    messages = await event_store.list_messages_by_run(
        annotation["thread_id"],
        annotation["run_id"],
        limit=100,
    )
    note = build_kb_candidate_note(annotation=annotation, messages=messages)
    result = await get_knowledge_client().hook(
        "post-fix",
        {
            "note": note,
            "platform": body.platform,
            "module": body.module,
            "severity": body.severity,
        },
    )
    return {"status": "ok", "knowledge": result}
