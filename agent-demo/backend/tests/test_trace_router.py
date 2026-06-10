from __future__ import annotations

from app.gateway.routers import trace


def test_build_timeline_groups_event_types():
    timeline = trace.build_timeline(
        [
            {"event_type": "llm_request", "ts": "t1", "payload": {"model": "gpt"}},
            {"event_type": "tool_start", "ts": "t2", "payload": {"name": "knowledge_search"}},
            {"event_type": "subagent_start", "ts": "t3", "payload": {"name": "reviewer"}},
        ]
    )

    assert [item["kind"] for item in timeline] == ["llm", "tool", "subagent"]
    assert timeline[1]["name"] == "knowledge_search"
