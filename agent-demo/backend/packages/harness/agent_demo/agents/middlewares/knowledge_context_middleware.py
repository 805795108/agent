from __future__ import annotations

import logging
import uuid
from typing import TYPE_CHECKING, override

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import HumanMessage
from langgraph.runtime import Runtime

from agent_demo.knowledge.client import get_knowledge_client

if TYPE_CHECKING:
    from agent_demo.config.app_config import AppConfig

logger = logging.getLogger(__name__)

_KNOWLEDGE_CONTEXT_REMINDER_KEY = "knowledge_context_reminder"
_SUMMARY_MESSAGE_NAME = "summary"


def is_knowledge_context_reminder(message: object) -> bool:
    return isinstance(message, HumanMessage) and bool(message.additional_kwargs.get(_KNOWLEDGE_CONTEXT_REMINDER_KEY))


def _is_user_injection_target(message: object) -> bool:
    return isinstance(message, HumanMessage) and not is_knowledge_context_reminder(message) and message.name != _SUMMARY_MESSAGE_NAME


class KnowledgeContextMiddleware(AgentMiddleware):
    """Inject governed defect-kb context at the start of a conversation."""

    def __init__(self, *, app_config: AppConfig | None = None) -> None:
        super().__init__()
        self._app_config = app_config

    @staticmethod
    def _make_reminder_and_user_messages(original: HumanMessage, reminder_content: str) -> tuple[HumanMessage, HumanMessage]:
        stable_id = original.id or str(uuid.uuid4())
        reminder_msg = HumanMessage(
            content=reminder_content,
            id=stable_id,
            additional_kwargs={"hide_from_ui": True, _KNOWLEDGE_CONTEXT_REMINDER_KEY: True},
        )
        user_msg = HumanMessage(
            content=original.content,
            id=f"{stable_id}__user",
            name=original.name,
            additional_kwargs=original.additional_kwargs,
        )
        return reminder_msg, user_msg

    def _resolve_stage(self, runtime: Runtime) -> str:
        config = getattr(self._app_config, "knowledge", None)
        stage_map = getattr(config, "sop_stage_map", {}) or {}
        context = getattr(runtime, "context", {}) or {}
        if context.get("knowledge_stage") or context.get("sop_stage"):
            return str(context.get("knowledge_stage") or context.get("sop_stage"))
        if context.get("is_plan_mode"):
            return stage_map.get("plan", "start-iteration")
        return stage_map.get("chat", "development")

    @staticmethod
    def _message_text(message: HumanMessage) -> str:
        content = message.content
        if isinstance(content, str):
            return content
        return str(content)

    async def _inject(self, state, runtime: Runtime) -> dict | None:
        config = getattr(self._app_config, "knowledge", None)
        if not getattr(config, "enabled", False):
            return None

        messages = list(state.get("messages", []))
        if not messages or any(is_knowledge_context_reminder(message) for message in messages):
            return None

        first_idx = next((i for i, message in enumerate(messages) if _is_user_injection_target(message)), None)
        if first_idx is None:
            return None

        target = messages[first_idx]
        query = self._message_text(target)
        try:
            response = await get_knowledge_client(config).hook(
                self._resolve_stage(runtime),
                {
                    "description": query,
                    "query": query,
                },
            )
        except Exception:
            logger.warning("KnowledgeContextMiddleware: defect-kb hook failed; skipping injection", exc_info=True)
            return None

        inject_md = response.get("inject_md")
        if not inject_md:
            return None

        reminder_content = "\n".join(
            [
                "<system-reminder>",
                "<knowledge>",
                str(inject_md).strip(),
                "</knowledge>",
                "</system-reminder>",
            ]
        )
        reminder_msg, user_msg = self._make_reminder_and_user_messages(target, reminder_content)
        return {"messages": [reminder_msg, user_msg]}

    @override
    def before_agent(self, state, runtime: Runtime) -> dict | None:
        return None

    @override
    async def abefore_agent(self, state, runtime: Runtime) -> dict | None:
        return await self._inject(state, runtime)
