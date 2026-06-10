from __future__ import annotations

from pathlib import Path

from app.gateway.routers import share


def test_share_store_creates_and_reads_share(tmp_path: Path):
    store = share.ShareStore(tmp_path / "shares.jsonl")
    created = store.create(
        share.CreateShareRequest(
            thread_id="thread-1",
            title="Demo",
            mode="read-only",
        )
    )

    loaded = store.get(created["share_id"])

    assert created["share_id"].startswith("shr_")
    assert loaded is not None
    assert loaded["thread_id"] == "thread-1"
    assert loaded["title"] == "Demo"
