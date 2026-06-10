from __future__ import annotations

import json
import secrets
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/api/share", tags=["share"])


class CreateShareRequest(BaseModel):
    thread_id: str
    title: str | None = None
    mode: Literal["read-only", "embed"] = "read-only"


class ShareStore:
    def __init__(self, path: str | Path = ".agent-demo/shares.jsonl") -> None:
        self.path = Path(path)

    def create(self, request: CreateShareRequest) -> dict[str, Any]:
        record = {
            "share_id": f"shr_{secrets.token_urlsafe(18)}",
            "thread_id": request.thread_id,
            "title": request.title or request.thread_id,
            "mode": request.mode,
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    def get(self, share_id: str) -> dict[str, Any] | None:
        if not self.path.exists():
            return None
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("share_id") == share_id:
                return record
        return None


def get_share_store() -> ShareStore:
    return ShareStore()


@router.post("")
async def create_share(request: CreateShareRequest) -> dict[str, Any]:
    record = get_share_store().create(request)
    return {
        **record,
        "embed_url": f"/embed/{record['share_id']}",
    }


@router.get("/{share_id}")
async def get_share(share_id: str) -> dict[str, Any]:
    record = get_share_store().get(share_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Share not found")
    return record
