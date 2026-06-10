#!/usr/bin/env python3
"""Refresh FastGPT's vector mirror of the defect-kb dataset (per-collection sync).

defect-kb is the source of truth; FastGPT holds a vector COPY for its chat UI.
This re-pulls each collection of the configured dataset so FastGPT re-vectorizes
cards whose content changed (maturity promoted, fix updated, etc.).

  Read paths do NOT need this — skills read via /api/v1/search (instant, live JSONL).
  This only keeps FastGPT's *chat/explore* view fresh.

OSS limitation: /api/core/dataset/collection/sync re-pulls EXISTING collections
only. Brand-new cards (new files -> new collections) are discovered by FastGPT's
dataset-level sync, which OSS does not run automatically (no datasetSync worker) —
trigger it once via the dataset "同步" button in the FastGPT UI (or a pro scheduler).

Usage:
    python resync_fastgpt.py --dataset-id <id> --api-key <fastgpt-key> [--dry-run]
    # or via env:
    FASTGPT_BASE_URL=http://localhost:3000 \
    FASTGPT_DATASET_ID=<id> FASTGPT_API_KEY=<key> python resync_fastgpt.py

Can be run manually, from cron, or pointed at by defect-kb's FASTGPT_RESYNC_URL
seam (wrap it in a tiny relay endpoint).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request


def _post(base: str, path: str, key: str, body: dict, timeout: float = 30) -> dict:
    data = json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}"}
    req = urllib.request.Request(base.rstrip("/") + path, data=data,
                                 headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        raise SystemExit(f"FastGPT HTTP {e.code} on {path}: {detail}")
    except (urllib.error.URLError, OSError) as e:
        raise SystemExit(f"cannot reach FastGPT at {base} ({getattr(e, 'reason', e)})")


def _list_leaf_collections(base: str, key: str, dataset_id: str,
                           parent_id: str | None = None) -> list[dict]:
    """Recurse folders, returning all non-folder (leaf) collections."""
    leaves: list[dict] = []
    page = 1
    while True:
        res = _post(base, "/api/core/dataset/collection/listV2", key, {
            "datasetId": dataset_id, "parentId": parent_id,
            "pageNum": page, "pageSize": 100, "simple": True,
        })
        data = res.get("data", res)
        items = data.get("list", [])
        for it in items:
            if it.get("type") == "folder":
                leaves.extend(_list_leaf_collections(base, key, dataset_id, it["_id"]))
            else:
                leaves.append(it)
        total = data.get("total", len(items))
        if page * 100 >= total or not items:
            break
        page += 1
    return leaves


def main() -> None:
    ap = argparse.ArgumentParser(description="Re-sync FastGPT vector mirror of defect-kb")
    ap.add_argument("--base-url", default=os.environ.get("FASTGPT_BASE_URL", "http://localhost:3000"))
    ap.add_argument("--dataset-id", default=os.environ.get("FASTGPT_DATASET_ID", ""))
    ap.add_argument("--api-key", default=os.environ.get("FASTGPT_API_KEY", ""))
    ap.add_argument("--dry-run", action="store_true", help="list collections, do not sync")
    args = ap.parse_args()

    if not args.dataset_id or not args.api_key:
        raise SystemExit("--dataset-id and --api-key (or FASTGPT_DATASET_ID/FASTGPT_API_KEY) required")

    leaves = _list_leaf_collections(args.base_url, args.api_key, args.dataset_id)
    print(f"found {len(leaves)} collection(s) under dataset {args.dataset_id}")
    if args.dry_run:
        for it in leaves:
            print(f"  · {it['_id']}  {it.get('name','')}")
        print("(dry-run; nothing synced)")
        return

    ok, skipped, failed = 0, 0, 0
    for it in leaves:
        cid = it["_id"]
        try:
            res = _post(args.base_url, "/api/core/dataset/collection/sync", args.api_key,
                        {"collectionId": cid})
            status = (res.get("data") or {}).get("status") or res.get("data") or "ok"
            print(f"  synced {cid} {it.get('name','')} -> {status}")
            ok += 1
        except SystemExit as e:
            print(f"  FAILED {cid}: {e}", file=sys.stderr)
            failed += 1
    print(f"done: {ok} synced, {skipped} skipped, {failed} failed")


if __name__ == "__main__":
    main()
