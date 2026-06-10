from __future__ import annotations

import json

from langchain.tools import tool

from agent_demo.config.knowledge_config import get_knowledge_config
from agent_demo.knowledge.client import get_knowledge_client


@tool("knowledge_capture", parse_docstring=True)
async def knowledge_capture_tool(
    note: str | None = None,
    card_id: str | None = None,
    outcome: str = "applied",
    query: str = "",
    stage: str = "post-fix",
    platform: str = "unknown",
    module: str = "unknown",
    severity: str = "P2",
) -> str:
    """Capture delivery knowledge or record adoption feedback in defect-kb.

    Use this after a verified fix, review, or post-fix session. Provide either
    a note to ingest as a draft experience card, or a card_id to record that a
    retrieved knowledge card was applied.

    Args:
        note: New defect/experience note to capture as a draft card.
        card_id: Existing defect-kb card id to mark as used.
        outcome: Feedback outcome for an existing card, usually applied.
        query: Query/task that led to this card being used.
        stage: SOP stage, usually review or post-fix.
        platform: Platform for new draft cards, such as backend or frontend.
        module: Module/component for new draft cards.
        severity: Severity for new draft cards, such as P0, P1, or P2.
    """
    payload: dict[str, str] = {}
    if note:
        payload.update(
            {
                "note": note,
                "platform": platform,
                "module": module,
                "severity": severity,
            }
        )
    elif card_id:
        payload.update(
            {
                "card_id": card_id,
                "query": query,
                "outcome": outcome,
            }
        )
    else:
        return json.dumps({"error": "knowledge_capture requires either note or card_id"}, ensure_ascii=False)

    try:
        response = await get_knowledge_client(get_knowledge_config()).hook(stage, payload)
    except Exception as exc:
        return json.dumps({"error": f"knowledge_capture failed: {exc}"}, ensure_ascii=False)

    return json.dumps(response, ensure_ascii=False)
