from __future__ import annotations

from agent_demo.runtime.journal import RunJournal


class _Store:
    async def put_batch(self, events):  # pragma: no cover - not needed for buffer assertion
        return None


def test_run_journal_normalizes_message_event_names() -> None:
    journal = RunJournal(run_id="run-1", thread_id="thread-1", event_store=_Store())

    journal._put(event_type="llm.human.input", category="message", content={})
    journal._put(event_type="llm.ai.response", category="message", content={})
    journal._put(event_type="llm.tool.result", category="message", content={})

    assert [event["event_type"] for event in journal._buffer] == [
        "human_message",
        "ai_message",
        "tool_message",
    ]
