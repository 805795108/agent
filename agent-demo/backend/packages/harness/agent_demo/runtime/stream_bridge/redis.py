from __future__ import annotations

import asyncio
import json
import time
from collections.abc import AsyncIterator
from typing import Any

from .base import END_SENTINEL, HEARTBEAT_SENTINEL, StreamBridge, StreamEvent


class RedisStreamBridge(StreamBridge):
    """Redis pub/sub StreamBridge for cross-process SSE delivery."""

    def __init__(self, *, redis_url: str, queue_maxsize: int = 256) -> None:
        try:
            import redis.asyncio as redis
        except ImportError as exc:
            raise RuntimeError("Redis stream bridge requires optional dependency `redis`.") from exc
        self._redis = redis.from_url(redis_url, decode_responses=True)
        self._maxsize = queue_maxsize

    def _channel(self, run_id: str) -> str:
        return f"agent_demo:stream:{run_id}"

    async def publish(self, run_id: str, event: str, data: Any) -> None:
        entry = {
            "id": f"{int(time.time() * 1000)}-0",
            "event": event,
            "data": data,
        }
        await self._redis.publish(self._channel(run_id), json.dumps(entry, ensure_ascii=False))

    async def publish_end(self, run_id: str) -> None:
        await self._redis.publish(
            self._channel(run_id),
            json.dumps({"id": "", "event": END_SENTINEL.event, "data": None}),
        )

    async def subscribe(
        self,
        run_id: str,
        *,
        last_event_id: str | None = None,
        heartbeat_interval: float = 15.0,
    ) -> AsyncIterator[StreamEvent]:
        _ = last_event_id
        pubsub = self._redis.pubsub()
        await pubsub.subscribe(self._channel(run_id))
        try:
            while True:
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=heartbeat_interval)
                if message is None:
                    yield HEARTBEAT_SENTINEL
                    continue
                payload = json.loads(message["data"])
                if payload.get("event") == END_SENTINEL.event:
                    yield END_SENTINEL
                    return
                yield StreamEvent(id=payload.get("id", ""), event=payload.get("event", ""), data=payload.get("data"))
                await asyncio.sleep(0)
        finally:
            await pubsub.unsubscribe(self._channel(run_id))
            await pubsub.close()

    async def cleanup(self, run_id: str, *, delay: float = 0) -> None:
        _ = run_id
        if delay > 0:
            await asyncio.sleep(delay)

    async def close(self) -> None:
        await self._redis.aclose()
