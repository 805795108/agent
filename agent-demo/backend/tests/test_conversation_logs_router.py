from __future__ import annotations

from pathlib import Path

from app.gateway.routers import conversation_logs


def test_annotation_store_round_trips_annotation(tmp_path: Path):
    store = conversation_logs.AnnotationStore(tmp_path / "annotations.jsonl")
    annotation = conversation_logs.ConversationAnnotationRequest(
        label="good_fix",
        note="Enum drift fix is reusable.",
        tags=["kb-candidate", "backend"],
    )

    saved = store.save("thread-1", "run-1", annotation)

    assert saved["thread_id"] == "thread-1"
    assert saved["run_id"] == "run-1"
    assert saved["label"] == "good_fix"
    assert store.list("thread-1") == [saved]


def test_export_annotation_to_kb_note_includes_context():
    note = conversation_logs.build_kb_candidate_note(
        annotation={
            "label": "good_fix",
            "note": "Enum drift fix is reusable.",
            "tags": ["kb-candidate"],
        },
        messages=[
            {"event_type": "human_message", "content": "Fix enum drift"},
            {"event_type": "ai_message", "content": "Use lenient parsing and tests."},
        ],
    )

    assert "Label: good_fix" in note
    assert "Enum drift fix is reusable." in note
    assert "User: Fix enum drift" in note
    assert "Assistant: Use lenient parsing and tests." in note
