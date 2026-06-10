"""Async stream bridge factory.

Provides an **async context manager** aligned with
:func:`agent_demo.runtime.checkpointer.async_provider.make_checkpointer`.

Usage (e.g. FastAPI lifespan)::

    from agent_demo.agents.stream_bridge import make_stream_bridge

    async with make_stream_bridge() as bridge:
        app.state.stream_bridge = bridge
"""

from __future__ import annotations

import contextlib
import logging
from collections.abc import AsyncIterator

from agent_demo.config.app_config import AppConfig
from agent_demo.config.stream_bridge_config import get_stream_bridge_config

from .base import StreamBridge

logger = logging.getLogger(__name__)


@contextlib.asynccontextmanager
async def make_stream_bridge(app_config: AppConfig | None = None) -> AsyncIterator[StreamBridge]:
    """Async context manager that yields a :class:`StreamBridge`.

    Falls back to :class:`MemoryStreamBridge` when no configuration is
    provided and nothing is set globally.
    """
    if app_config is None:
        config = get_stream_bridge_config()
    else:
        config = app_config.stream_bridge

    if config is None or config.type == "memory":
        from agent_demo.runtime.stream_bridge.memory import MemoryStreamBridge

        maxsize = config.queue_maxsize if config is not None else 256
        bridge = MemoryStreamBridge(queue_maxsize=maxsize)
        logger.info("Stream bridge initialised: memory (queue_maxsize=%d)", maxsize)
        try:
            yield bridge
        finally:
            await bridge.close()
        return

    if config.type == "redis":
        from agent_demo.runtime.stream_bridge.async_provider import RedisStreamBridge

        if not config.redis_url:
            raise ValueError("stream_bridge.redis_url is required when stream_bridge.type='redis'")
        bridge = RedisStreamBridge(redis_url=config.redis_url, queue_maxsize=config.queue_maxsize)
        logger.info("Stream bridge initialised: redis (%s)", config.redis_url)
        try:
            yield bridge
        finally:
            await bridge.close()
        return

    raise ValueError(f"Unknown stream bridge type: {config.type!r}")


try:
    from agent_demo.runtime.stream_bridge.redis import RedisStreamBridge
except Exception:  # pragma: no cover - optional dependency may be missing
    RedisStreamBridge = None  # type: ignore[assignment]
