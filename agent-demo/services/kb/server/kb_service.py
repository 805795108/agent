#!/usr/bin/env python3
"""KB-as-a-Service — M1 (T1-T4).

A single entry point for ALL knowledge-base reads and writes. Consumers (stage
agents, CLI, CI, UI) only ever talk to this service; nobody touches cards.jsonl
directly. The service reuses the defect-kb engine (cli.py) IN-PROCESS — no drift,
no re-implementation — and serializes every write behind a file lock.

Run:
    # uses the service-local venv that has the engine deps
    ./start.sh                                  # http://localhost:8765
    KB_PORT=9000 ./start.sh

Env:
    DEFECT_KB_ENGINE  path to defect-kb engine dir (default: ../engine)
    DEFECT_KB_ROOT    project root holding defect-kb.yaml (default: service root)
    KB_PORT           port (default 8765)

Architecture seams reserved for the FastGPT-aligned north star:
    T2 NodeCatalog    every op is a named node (GET /api/v1/nodes) -> future Flow editor
    T3 EngineBackend  pluggable backend (InProcessEngine now; CliSubprocess / DB later)
    T4 AuthContext    X-Actor header -> writes carry an actor (api_write audit event)
    Trace             every search/write gets an X-Trace-Id; GET /api/v1/trace/{id}
"""
from __future__ import annotations

import contextlib
import io
import json
import math
import os
import re
import sys
import threading
import uuid
from collections import deque
from contextlib import redirect_stdout
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlparse, parse_qs

from server.doc_loaders import document_to_cards, load_document, chunk_document_text, raw_text_to_chunks, _TextHTMLParser, _load_csv_rows
from server.query_planning import deep_rag_search, extend_query
from server.rag_search import hybrid_rank

# --------------------------------------------------------------------------- #
# Locations & engine import
# --------------------------------------------------------------------------- #
HERE = Path(__file__).resolve().parent
ENGINE_DIR = Path(os.environ.get(
    "DEFECT_KB_ENGINE",
    str(HERE.parent / "engine"),
))
ROOT = Path(os.environ.get("DEFECT_KB_ROOT", str(HERE.parent))).resolve()
DATA = ROOT / "defect-kb-data"
HTML = HERE.parent / "知识库原型-defect-kb-dashboard.html"
_ARGV_PORT = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8765
PORT = int(os.environ.get("KB_PORT", _ARGV_PORT))
HOST = os.environ.get("KB_HOST", "127.0.0.1")  # set 0.0.0.0 inside Docker so peers can reach it
# FastGPT API File Library integration (Option C — FastGPT as outer shell)
KB_WEB_BASE = os.environ.get("KB_WEB_BASE", "http://localhost:3000")  # dashboard for /file/read
KB_API_TOKEN = os.environ.get("KB_API_TOKEN", "")  # if set, /v1/file/* requires Bearer match
# Governance detail page base (self-built frontend). Baked into every RAG chunk so a
# FastGPT hit links straight back to maturity/decay/lineage + "mark adopted".
KB_DETAIL_BASE = os.environ.get("KB_DETAIL_BASE", "http://localhost:3001").rstrip("/")

# --- best-effort FastGPT vector re-sync after a write (env-gated, never blocks) ---
# defect-kb is the SOURCE OF TRUTH; FastGPT holds a vector MIRROR for its chat UI.
# Skill reads go through /api/v1/search (instant, reads JSONL live) and do NOT need
# this. This only nudges FastGPT to refresh its vector copy after a write. Disabled
# unless FASTGPT_RESYNC_URL is set. NOTE: OSS FastGPT can re-pull EXISTING collections
# via /api/core/dataset/collection/sync; brand-new cards still need a dataset-level
# "同步" in FastGPT (manual / pro scheduler — OSS has no datasetSync worker).
FASTGPT_RESYNC_URL = os.environ.get("FASTGPT_RESYNC_URL", "")
FASTGPT_RESYNC_TOKEN = os.environ.get("FASTGPT_RESYNC_TOKEN", "")

sys.path.insert(0, str(ENGINE_DIR))
try:
    import cli as engine          # type: ignore
    import config as engine_cfg   # type: ignore
    from llm import call_llm      # type: ignore
    from llm import get_embedding  # type: ignore
    from llm import rerank as cross_encoder_rerank  # type: ignore
    ENGINE_OK = True
    ENGINE_ERR = ""
except Exception as e:            # pragma: no cover - import diagnostics
    engine = None                 # type: ignore
    engine_cfg = None             # type: ignore
    call_llm = None               # type: ignore
    get_embedding = None          # type: ignore
    cross_encoder_rerank = None   # type: ignore
    ENGINE_OK = False
    ENGINE_ERR = f"{type(e).__name__}: {e}"


def _cfg():
    return engine_cfg.load_config(str(ROOT))


def notify_fastgpt(reason: str, extra: dict | None = None) -> None:
    """Fire-and-forget nudge so FastGPT refreshes its vector mirror after a write.

    No-op unless FASTGPT_RESYNC_URL is set. Runs on a daemon thread so a slow or
    down FastGPT can NEVER block / fail a knowledge-base write.
    """
    if not FASTGPT_RESYNC_URL:
        return

    def _fire():
        import urllib.request
        import urllib.error
        body = {"reason": reason, **(extra or {})}
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if FASTGPT_RESYNC_TOKEN:
            headers["Authorization"] = f"Bearer {FASTGPT_RESYNC_TOKEN}"
        try:
            req = urllib.request.Request(FASTGPT_RESYNC_URL, data=data,
                                         headers=headers, method="POST")
            urllib.request.urlopen(req, timeout=8).read()
        except Exception:
            pass  # best-effort only

    threading.Thread(target=_fire, daemon=True).start()


# --------------------------------------------------------------------------- #
# Write serialization (in-process lock + cross-process file lock)
# --------------------------------------------------------------------------- #
_WRITE_LOCK = threading.Lock()
LOCKFILE = DATA / ".kb-write.lock"


@contextlib.contextmanager
def write_lock():
    DATA.mkdir(parents=True, exist_ok=True)
    with _WRITE_LOCK:
        f = open(LOCKFILE, "w")
        try:
            try:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX)
            except Exception:
                pass  # non-POSIX: in-process lock still applies
            yield
        finally:
            try:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_UN)
            except Exception:
                pass
            f.close()


def ingest_doc_cards(cards: list[dict], *, actor: str = "api") -> dict:
    """Append doc-chunk cards to the JSONL truth source."""

    if not cards:
        return {"status": "ok", "written": 0, "cards": []}
    cards_path = DATA / "cards.jsonl"
    with write_lock():
        cards_path.parent.mkdir(parents=True, exist_ok=True)
        with cards_path.open("a", encoding="utf-8") as handle:
            for card in cards:
                handle.write(json.dumps(card, ensure_ascii=False) + "\n")
        events_path = DATA / "events.jsonl"
        with events_path.open("a", encoding="utf-8") as events:
            events.write(
                json.dumps(
                    {
                        "action": "doc_ingest",
                        "actor": actor,
                        "written": len(cards),
                        "card_ids": [card.get("metadata", {}).get("id") for card in cards],
                        "ts": datetime.now().isoformat(timespec="seconds"),
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
    return {
        "status": "ok",
        "written": len(cards),
        "cards": [card.get("metadata", {}).get("id") for card in cards],
    }


def _dataset_collection_name(dataset_id: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", dataset_id).strip("_").lower()
    return f"dataset_{safe or 'default'}"


def index_doc_cards(cards: list[dict], *, dataset_id: str) -> dict:
    """Embed document chunk bodies into a per-dataset Chroma collection."""

    if not cards:
        return {"indexed": 0, "collection": _dataset_collection_name(dataset_id)}
    if not ENGINE_OK or get_embedding is None:
        return {
            "indexed": 0,
            "collection": _dataset_collection_name(dataset_id),
            "index_error": ENGINE_ERR or "engine unavailable",
        }
    import chromadb

    chroma_path = DATA / "chroma_db"
    chroma_path.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(chroma_path))
    collection_name = _dataset_collection_name(dataset_id)
    collection = client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine", "dataset_id": dataset_id},
    )
    cfg = _cfg()
    ids: list[str] = []
    documents: list[str] = []
    embeddings: list[list[float]] = []
    metadatas: list[dict] = []
    for card in cards:
        metadata = card.get("metadata", {})
        resolution = card.get("resolution_layer", {})
        index_layer = card.get("index_layer", {})
        text = str(resolution.get("fix_strategy") or index_layer.get("problem_summary") or "").strip()
        if not text:
            continue
        ids.append(str(metadata.get("id")))
        documents.append(text)
        embeddings.append(get_embedding(cfg, text))
        metadatas.append(
            {
                "kind": metadata.get("kind", "doc-chunk"),
                "dataset_id": metadata.get("dataset_id", dataset_id),
                "collection_id": metadata.get("collection_id") or metadata.get("collection") or "default",
                "source_doc_id": metadata.get("source_doc_id") or "",
                "chunk_index": metadata.get("chunk_index", 0),
                "title": index_layer.get("problem_summary", ""),
            }
        )
    if ids:
        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
    return {"indexed": len(ids), "collection": collection_name}


def _next_doc_id(index: int) -> str:
    today = datetime.now().strftime("%Y%m%d")
    existing = _load("cards.jsonl")
    nums = []
    for card in existing:
        cid = card.get("metadata", {}).get("id", "")
        m = re.match(rf"^DEF-{today}-(\d{{3}})$", cid)
        if m:
            nums.append(int(m.group(1)))
    return f"DEF-{today}-{(max(nums) if nums else 0) + index + 1:03d}"


def ingest_document_payload(body: dict, *, actor: str = "api") -> dict:
    """Load text/path payload into doc-chunk cards and append them."""

    if body.get("path"):
        document = load_document(Path(body["path"]))
        title = body.get("title") or document.title
        text = document.text
    else:
        title = body.get("title") or "Untitled document"
        text = body.get("text") or ""
    if not text.strip():
        return {"status": "error", "message": "document text is empty", "written": 0}

    cards = document_to_cards(
        title=title,
        text=text,
        project=body.get("project", "defect-kb"),
        platform=body.get("platform", "unknown"),
        module=body.get("module", "unknown"),
        collection=body.get("collection", "default"),
        id_factory=_next_doc_id,
        chunk_size=int(body.get("chunk_size", 1000)),
        overlap=int(body.get("overlap", 120)),
        chunk_mode=body.get("chunk_mode", "char"),
    )
    result = ingest_doc_cards(cards, actor=actor)
    index_result = index_doc_cards(cards, dataset_id=body.get("dataset_id") or body.get("collection", "default"))
    result.update(index_result)
    result["kind"] = "doc-chunk"
    result["collection"] = body.get("collection", "default")
    return result


# --------------------------------------------------------------------------- #
# KB Registry — knowledge base instance management (JSONL truth source)
# --------------------------------------------------------------------------- #
KB_REGISTRY = DATA / "knowledge_bases.jsonl"
COLLECTIONS_FILE = DATA / "collections.jsonl"
DATAS_FILE = DATA / "datas.jsonl"
KB_UPLOADS = DATA / "uploads"


def _load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def _save_jsonl(path: Path, items: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(i, ensure_ascii=False) for i in items) + "\n", encoding="utf-8")


def _seed_defect_kb():
    """Auto-create the defect KB singleton if missing."""
    kbs = _load_jsonl(KB_REGISTRY)
    if not any(kb.get("id") == "kb-defect-default" for kb in kbs):
        kbs.append({
            "id": "kb-defect-default",
            "type": "defect",
            "name": "治理卡片库",
            "avatar": "",
            "description": "Defect knowledge base — governed card engine",
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "updated_at": datetime.now().isoformat(timespec="seconds"),
            "config": {"vector_model": "default", "agent_model": "default", "vlm_model": "",
                       "chunk_settings": {"training_type": "chunk", "chunk_size": 1000, "overlap": 120}},
        })
        _save_jsonl(KB_REGISTRY, kbs)


def kb_list_all() -> list[dict]:
    kbs = _load_jsonl(KB_REGISTRY)
    for kb in kbs:
        cols = _load_jsonl(COLLECTIONS_FILE)
        kb_cols = [c for c in cols if c.get("kb_id") == kb["id"]]
        kb["stats"] = {"total_collections": len(kb_cols),
                       "total_chunks": sum(c.get("data_count", 0) for c in kb_cols)}
    return kbs


def kb_create(body: dict) -> dict:
    kb_id = f"kb-{uuid.uuid4().hex[:8]}"
    kb = {
        "id": kb_id,
        "type": body.get("type", "general"),
        "name": body.get("name", "Untitled"),
        "avatar": body.get("avatar", ""),
        "description": body.get("description", ""),
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "config": body.get("config", {"vector_model": "default", "agent_model": "default",
                                       "vlm_model": "", "chunk_settings": {"training_type": "chunk",
                                       "chunk_size": 1000, "overlap": 120}}),
    }
    with write_lock():
        kbs = _load_jsonl(KB_REGISTRY)
        kbs.append(kb)
        _save_jsonl(KB_REGISTRY, kbs)
    return {"status": "ok", "id": kb_id, **kb}


def kb_update(kb_id: str, body: dict) -> dict:
    with write_lock():
        kbs = _load_jsonl(KB_REGISTRY)
        for kb in kbs:
            if kb["id"] == kb_id:
                for key in ("name", "avatar", "description", "config"):
                    if key in body:
                        kb[key] = body[key]
                kb["updated_at"] = datetime.now().isoformat(timespec="seconds")
                _save_jsonl(KB_REGISTRY, kbs)
                return {"status": "ok", **kb}
    return {"status": "error", "message": "knowledge base not found"}


def kb_delete(kb_id: str) -> dict:
    with write_lock():
        kbs = _load_jsonl(KB_REGISTRY)
        kbs = [kb for kb in kbs if kb["id"] != kb_id]
        _save_jsonl(KB_REGISTRY, kbs)
        cols = _load_jsonl(COLLECTIONS_FILE)
        col_ids = [c["id"] for c in cols if c.get("kb_id") == kb_id]
        cols = [c for c in cols if c.get("kb_id") != kb_id]
        _save_jsonl(COLLECTIONS_FILE, cols)
        datas = _load_jsonl(DATAS_FILE)
        datas = [d for d in datas if d.get("collection_id") not in col_ids]
        _save_jsonl(DATAS_FILE, datas)
    # clean chroma collection
    try:
        import chromadb
        chroma_path = DATA / "chroma_db"
        if chroma_path.exists():
            client = chromadb.PersistentClient(path=str(chroma_path))
            col_name = f"kb_{re.sub(r'[^a-zA-Z0-9_-]+', '_', kb_id).strip('_').lower()}"
            try:
                client.delete_collection(col_name)
            except Exception:
                pass
    except Exception:
        pass
    return {"status": "ok"}


def kb_get_detail(kb_id: str) -> dict:
    kbs = _load_jsonl(KB_REGISTRY)
    kb = next((k for k in kbs if k["id"] == kb_id), None)
    if not kb:
        return {"status": "error", "message": "not found"}
    cols = _load_jsonl(COLLECTIONS_FILE)
    kb_cols = [c for c in cols if c.get("kb_id") == kb_id]
    kb["stats"] = {"total_collections": len(kb_cols),
                   "total_chunks": sum(c.get("data_count", 0) for c in kb_cols)}
    return kb


# --------------------------------------------------------------------------- #
# Collection CRUD
# --------------------------------------------------------------------------- #
def collection_list(kb_id: str, *, search_key: str = "", page: int = 1, page_size: int = 20) -> dict:
    cols = _load_jsonl(COLLECTIONS_FILE)
    kb_cols = [c for c in cols if c.get("kb_id") == kb_id]
    if search_key:
        key = search_key.lower()
        kb_cols = [c for c in kb_cols if key in c.get("name", "").lower()]
    total = len(kb_cols)
    start = (page - 1) * page_size
    page_items = kb_cols[start:start + page_size]
    return {"total": total, "page": page, "page_size": page_size,
            "list": page_items}


def _process_file_collection(kb_id: str, col_id: str, file_id: str, settings: dict):
    """Read uploaded file, parse with doc_loaders, chunk and index."""
    try:
        files = list(KB_UPLOADS.glob(f"{file_id}*")) if file_id else []
        if not files:
            return
        file_path = files[0]
        doc = load_document(file_path)
        text = doc.text
        if not text.strip():
            return
        # Auto-detect chunk mode from file extension if not explicitly set
        if "chunk_mode" not in settings:
            ext = file_path.suffix.lower().lstrip(".")
            if ext in ("md", "markdown"):
                settings = {**settings, "chunk_mode": "markdown"}
        # update raw_text_length
        with write_lock():
            cols = _load_jsonl(COLLECTIONS_FILE)
            for c in cols:
                if c["id"] == col_id:
                    c["raw_text_length"] = len(text)
                    c["source_text"] = text[:5000]  # keep preview
                    c["training_type"] = settings.get("training_type", "chunk")
                    break
            _save_jsonl(COLLECTIONS_FILE, cols)
        _chunk_and_index_collection(kb_id, col_id, text, settings)
    except Exception as exc:
        with write_lock():
            cols = _load_jsonl(COLLECTIONS_FILE)
            for c in cols:
                if c["id"] == col_id:
                    c["status"] = "error"
                    break
            _save_jsonl(COLLECTIONS_FILE, cols)
        print(f"[kb] file processing error for {col_id}: {exc}")


def _process_link_collection(kb_id: str, col_id: str, link: str, settings: dict):
    """Fetch web page, extract text, chunk and index (best-effort)."""
    try:
        import urllib.request
        req = urllib.request.Request(link, headers={"User-Agent": "Mozilla/5.0 AgentDemo-KB/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read()
        # try to decode as utf-8 html
        html_text = raw.decode("utf-8", errors="replace")
        parser = _TextHTMLParser()
        parser.feed(html_text)
        text = parser.text()
        if not text.strip():
            return
        with write_lock():
            cols = _load_jsonl(COLLECTIONS_FILE)
            for c in cols:
                if c["id"] == col_id:
                    c["raw_text_length"] = len(text)
                    c["source_text"] = text[:5000]
                    break
            _save_jsonl(COLLECTIONS_FILE, cols)
        _chunk_and_index_collection(kb_id, col_id, text, settings)
    except Exception as exc:
        with write_lock():
            cols = _load_jsonl(COLLECTIONS_FILE)
            for c in cols:
                if c["id"] == col_id:
                    c["status"] = "error"
                    break
            _save_jsonl(COLLECTIONS_FILE, cols)
        print(f"[kb] link processing error for {col_id}: {exc}")


def collection_create(kb_id: str, body: dict) -> dict:
    col_id = f"col-{uuid.uuid4().hex[:8]}"
    col = {
        "id": col_id, "kb_id": kb_id,
        "name": body.get("name", "Untitled"),
        "type": body.get("type", "text"),
        "tags": body.get("tags", []),
        "forbid": False,
        "data_count": 0,
        "status": "active",
        "training_type": body.get("training_type", "chunk"),
        "chunk_settings": body.get("chunk_settings", {}),
        "raw_text_length": 0,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "updated_at": datetime.now().isoformat(timespec="seconds"),
    }
    settings = col["chunk_settings"]
    # handle text import
    text = body.get("text", "")
    if text.strip():
        col["raw_text_length"] = len(text)
        col["source_text"] = text
    # handle link import
    link = body.get("link", "")
    if link:
        col["raw_link"] = link
    # handle file import
    file_id = body.get("file_id", "")
    if file_id:
        col["file_id"] = file_id
    with write_lock():
        cols = _load_jsonl(COLLECTIONS_FILE)
        cols.append(col)
        _save_jsonl(COLLECTIONS_FILE, cols)
    # chunk and index the text
    if text.strip():
        _chunk_and_index_collection(kb_id, col_id, text, settings)
    elif file_id:
        _process_file_collection(kb_id, col_id, file_id, settings)
    elif link:
        _process_link_collection(kb_id, col_id, link, settings)
    return {"status": "ok", "id": col_id, **col}


def collection_create_from_template(kb_id: str, body: dict) -> dict:
    """Import Q&A pairs from a CSV template (q,a,indexes columns)."""
    file_id = body.get("file_id", "")
    if not file_id:
        return {"status": "error", "message": "file_id is required"}
    files = list(KB_UPLOADS.glob(f"{file_id}*"))
    if not files:
        return {"status": "error", "message": "file not found"}
    rows = _load_csv_rows(files[0])
    if not rows:
        return {"status": "error", "message": "no valid q/a rows in CSV"}
    col_id = f"col-{uuid.uuid4().hex[:8]}"
    col = {
        "id": col_id, "kb_id": kb_id,
        "name": body.get("name", "CSV Template Import"),
        "type": "template",
        "tags": body.get("tags", []),
        "forbid": False,
        "data_count": 0,
        "status": "active",
        "training_type": "chunk",
        "chunk_settings": {},
        "raw_text_length": 0,
        "file_id": file_id,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "updated_at": datetime.now().isoformat(timespec="seconds"),
    }
    with write_lock():
        cols = _load_jsonl(COLLECTIONS_FILE)
        cols.append(col)
        _save_jsonl(COLLECTIONS_FILE, cols)
    # insert each row as a data record
    datas = _load_jsonl(DATAS_FILE)
    chunks = []
    for i, row in enumerate(rows):
        data_id = f"data-{uuid.uuid4().hex[:8]}"
        q = row.get("q", "")
        a = row.get("a", "")
        datas.append({
            "id": data_id, "kb_id": kb_id, "collection_id": col_id,
            "q": q, "a": a,
            "chunk_index": i,
            "indexes": [],
            "created_at": datetime.now().isoformat(timespec="seconds"),
        })
        chunks.append({"chunk_index": i, "q": q, "a": a})
    _save_jsonl(DATAS_FILE, datas)
    total_text = sum(len(r.get("q", "")) + len(r.get("a", "")) for r in rows)
    # update collection data_count
    with write_lock():
        cols = _load_jsonl(COLLECTIONS_FILE)
        for c in cols:
            if c["id"] == col_id:
                c["data_count"] = len(rows)
                c["raw_text_length"] = total_text
                c["updated_at"] = datetime.now().isoformat(timespec="seconds")
                break
        _save_jsonl(COLLECTIONS_FILE, cols)
    # index into chroma
    _index_datas_to_chroma(kb_id, col_id, chunks)
    return {"status": "ok", "id": col_id, "imported_count": len(rows), **col}


def _chunk_and_index_collection(kb_id: str, col_id: str, text: str, settings: dict):
    """Split text into chunks and index into ChromaDB."""
    chunk_size = int(settings.get("chunk_size", 1000))
    overlap = int(settings.get("overlap", 120))
    chunk_mode = settings.get("chunk_mode", "char")
    text_chunks = chunk_document_text(text, mode=chunk_mode, chunk_size=chunk_size, overlap=overlap)
    chunks = [{"chunk_index": i, "q": c, "a": ""} for i, c in enumerate(text_chunks)]
    # save datas
    datas = _load_jsonl(DATAS_FILE)
    for ch in chunks:
        data_id = f"data-{uuid.uuid4().hex[:8]}"
        datas.append({
            "id": data_id, "kb_id": kb_id, "collection_id": col_id,
            "q": ch["q"], "a": ch.get("a", ""),
            "chunk_index": ch["chunk_index"],
            "indexes": [],
            "created_at": datetime.now().isoformat(timespec="seconds"),
        })
    _save_jsonl(DATAS_FILE, datas)
    # update collection data_count
    with write_lock():
        cols = _load_jsonl(COLLECTIONS_FILE)
        for c in cols:
            if c["id"] == col_id:
                c["data_count"] = len(chunks)
                c["updated_at"] = datetime.now().isoformat(timespec="seconds")
                break
        _save_jsonl(COLLECTIONS_FILE, cols)
    # index into chroma
    _index_datas_to_chroma(kb_id, col_id, chunks)


def _index_datas_to_chroma(kb_id: str, col_id: str, chunks: list[dict]):
    if not ENGINE_OK or get_embedding is None:
        return
    try:
        import chromadb
        chroma_path = DATA / "chroma_db"
        chroma_path.mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(path=str(chroma_path))
        col_name = f"kb_{re.sub(r'[^a-zA-Z0-9_-]+', '_', kb_id).strip('_').lower()}"
        collection = client.get_or_create_collection(
            name=col_name, metadata={"hnsw:space": "cosine", "kb_id": kb_id})
        cfg = _cfg()
        ids, documents, embeddings, metadatas = [], [], [], []
        for ch in chunks:
            data_id = f"{col_id}-{ch['chunk_index']}"
            text = ch.get("q", "")
            if not text.strip():
                continue
            ids.append(data_id)
            documents.append(text)
            embeddings.append(get_embedding(cfg, text))
            metadatas.append({"kb_id": kb_id, "collection_id": col_id,
                              "chunk_index": ch["chunk_index"]})
        if ids:
            collection.upsert(ids=ids, embeddings=embeddings,
                              documents=documents, metadatas=metadatas)
    except Exception as exc:
        # Embedding/ChromaDB failure should not block data access
        print(f"[kb] chroma indexing warning for {col_id}: {exc}")


def collection_get(kb_id: str, col_id: str) -> dict:
    cols = _load_jsonl(COLLECTIONS_FILE)
    col = next((c for c in cols if c["id"] == col_id and c.get("kb_id") == kb_id), None)
    return col or {"status": "error", "message": "not found"}


def collection_update(kb_id: str, col_id: str, body: dict) -> dict:
    with write_lock():
        cols = _load_jsonl(COLLECTIONS_FILE)
        for c in cols:
            if c["id"] == col_id and c.get("kb_id") == kb_id:
                for key in ("name", "tags", "forbid", "chunk_settings"):
                    if key in body:
                        c[key] = body[key]
                c["updated_at"] = datetime.now().isoformat(timespec="seconds")
                _save_jsonl(COLLECTIONS_FILE, cols)
                return {"status": "ok", **c}
    return {"status": "error", "message": "collection not found"}


def collection_delete(kb_id: str, col_id: str) -> dict:
    with write_lock():
        cols = _load_jsonl(COLLECTIONS_FILE)
        cols = [c for c in cols if not (c["id"] == col_id and c.get("kb_id") == kb_id)]
        _save_jsonl(COLLECTIONS_FILE, cols)
        datas = _load_jsonl(DATAS_FILE)
        datas = [d for d in datas if not (d.get("collection_id") == col_id)]
        _save_jsonl(DATAS_FILE, datas)
    # clean chroma entries
    try:
        import chromadb
        chroma_path = DATA / "chroma_db"
        if chroma_path.exists():
            client = chromadb.PersistentClient(path=str(chroma_path))
            col_name = f"kb_{re.sub(r'[^a-zA-Z0-9_-]+', '_', kb_id).strip('_').lower()}"
            col = client.get_collection(col_name)
            ids_to_delete = [f"{col_id}-{i}" for i in range(10000)]
            try:
                col.delete(ids=ids_to_delete)
            except Exception:
                pass
    except Exception:
        pass
    return {"status": "ok"}


def collection_read(kb_id: str, col_id: str) -> dict:
    col = collection_get(kb_id, col_id)
    if "status" in col and col["status"] == "error":
        return col
    if col.get("source_text"):
        return {"status": "ok", "content": col["source_text"], "name": col["name"]}
    if col.get("raw_link"):
        return {"status": "ok", "url": col["raw_link"], "name": col["name"]}
    return {"status": "ok", "content": "", "name": col.get("name", "")}


# --------------------------------------------------------------------------- #
# Data (chunk) CRUD
# --------------------------------------------------------------------------- #
def data_list(kb_id: str, col_id: str, *, search_key: str = "", page: int = 1, page_size: int = 15) -> dict:
    datas = _load_jsonl(DATAS_FILE)
    kb_datas = [d for d in datas if d.get("kb_id") == kb_id and d.get("collection_id") == col_id]
    if search_key:
        key = search_key.lower()
        kb_datas = [d for d in kb_datas if key in d.get("q", "").lower() or key in d.get("a", "").lower()]
    total = len(kb_datas)
    start = (page - 1) * page_size
    return {"total": total, "page": page, "page_size": page_size,
            "list": kb_datas[start:start + page_size]}


def data_insert(kb_id: str, col_id: str, body: dict) -> dict:
    data_id = f"data-{uuid.uuid4().hex[:8]}"
    q = body.get("q", "")
    a = body.get("a", "")
    chunk_index = body.get("chunk_index", 0)
    record = {
        "id": data_id, "kb_id": kb_id, "collection_id": col_id,
        "q": q, "a": a, "chunk_index": chunk_index,
        "indexes": [],
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    with write_lock():
        datas = _load_jsonl(DATAS_FILE)
        datas.append(record)
        _save_jsonl(DATAS_FILE, datas)
        # update collection data_count
        cols = _load_jsonl(COLLECTIONS_FILE)
        for c in cols:
            if c["id"] == col_id:
                c["data_count"] = sum(1 for d in datas if d.get("collection_id") == col_id)
                c["updated_at"] = datetime.now().isoformat(timespec="seconds")
                break
        _save_jsonl(COLLECTIONS_FILE, cols)
    # index into chroma
    if q.strip():
        _index_datas_to_chroma(kb_id, col_id, [{"chunk_index": chunk_index, "q": q}])
    return {"status": "ok", "id": data_id, **record}


def data_update(kb_id: str, col_id: str, data_id: str, body: dict) -> dict:
    with write_lock():
        datas = _load_jsonl(DATAS_FILE)
        for d in datas:
            if d["id"] == data_id and d.get("kb_id") == kb_id and d.get("collection_id") == col_id:
                for key in ("q", "a", "indexes"):
                    if key in body:
                        d[key] = body[key]
                _save_jsonl(DATAS_FILE, datas)
                # re-index if q changed
                if "q" in body and body["q"].strip():
                    _index_datas_to_chroma(kb_id, col_id,
                        [{"chunk_index": d["chunk_index"], "q": body["q"]}])
                return {"status": "ok", **d}
    return {"status": "error", "message": "data not found"}


def data_delete(kb_id: str, col_id: str, data_id: str) -> dict:
    with write_lock():
        datas = _load_jsonl(DATAS_FILE)
        datas = [d for d in datas if not (d["id"] == data_id and d.get("kb_id") == kb_id
                                          and d.get("collection_id") == col_id)]
        _save_jsonl(DATAS_FILE, datas)
        cols = _load_jsonl(COLLECTIONS_FILE)
        for c in cols:
            if c["id"] == col_id:
                c["data_count"] = sum(1 for d in datas if d.get("collection_id") == col_id)
                c["updated_at"] = datetime.now().isoformat(timespec="seconds")
                break
        _save_jsonl(COLLECTIONS_FILE, cols)
    return {"status": "ok"}


def data_get(kb_id: str, col_id: str, data_id: str) -> dict:
    datas = _load_jsonl(DATAS_FILE)
    d = next((x for x in datas if x["id"] == data_id and x.get("kb_id") == kb_id
              and x.get("collection_id") == col_id), None)
    return d or {"status": "error", "message": "not found"}


# --------------------------------------------------------------------------- #
# File upload
# --------------------------------------------------------------------------- #
def file_upload(kb_id: str, filename: str, content: bytes) -> dict:
    KB_UPLOADS.mkdir(parents=True, exist_ok=True)
    file_id = f"file-{uuid.uuid4().hex[:8]}"
    ext = Path(filename).suffix or ".txt"
    file_path = KB_UPLOADS / f"{file_id}{ext}"
    file_path.write_bytes(content)
    return {"status": "ok", "file_id": file_id, "filename": filename, "size": len(content)}


def file_preview(kb_id: str, body: dict) -> dict:
    file_id = body.get("file_id", "")
    files = list(KB_UPLOADS.glob(f"{file_id}*")) if file_id else []
    if not files:
        return {"status": "error", "message": "file not found"}
    # use doc_loaders for multi-format support
    try:
        doc = load_document(files[0])
        text = doc.text
    except Exception:
        text = files[0].read_text(encoding="utf-8", errors="replace")
    chunk_size = int(body.get("chunk_size", 1000))
    overlap = int(body.get("overlap", 120))
    chunks = raw_text_to_chunks(text, chunk_size=chunk_size, overlap=overlap)
    result = [{"chunk_index": i, "q": c} for i, c in enumerate(chunks)]
    return {"status": "ok", "chunks": result, "total_chunks": len(result)}


# --------------------------------------------------------------------------- #
# Training management
# --------------------------------------------------------------------------- #
def training_rebuild_embedding(kb_id: str, body: dict) -> dict:
    """Rebuild vector index for a KB."""
    if not ENGINE_OK or get_embedding is None:
        return {"status": "error", "message": "engine unavailable"}
    datas = _load_jsonl(DATAS_FILE)
    kb_datas = [d for d in datas if d.get("kb_id") == kb_id]
    if not kb_datas:
        return {"status": "ok", "indexed": 0}
    import chromadb
    chroma_path = DATA / "chroma_db"
    chroma_path.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(chroma_path))
    col_name = f"kb_{re.sub(r'[^a-zA-Z0-9_-]+', '_', kb_id).strip('_').lower()}"
    try:
        client.delete_collection(col_name)
    except Exception:
        pass
    collection = client.get_or_create_collection(
        name=col_name, metadata={"hnsw:space": "cosine", "kb_id": kb_id})
    cfg = _cfg()
    ids, documents, embeddings, metadatas = [], [], [], []
    for d in kb_datas:
        text = d.get("q", "")
        if not text.strip():
            continue
        did = f"{d['collection_id']}-{d['chunk_index']}"
        ids.append(did)
        documents.append(text)
        embeddings.append(get_embedding(cfg, text))
        metadatas.append({"kb_id": kb_id, "collection_id": d.get("collection_id", ""),
                          "chunk_index": d.get("chunk_index", 0)})
    indexed = 0
    if ids:
        collection.upsert(ids=ids, embeddings=embeddings,
                          documents=documents, metadatas=metadatas)
        indexed = len(ids)
    return {"status": "ok", "indexed": indexed}


def training_queue(kb_id: str) -> dict:
    return {"status": "ok", "queue": [], "message": "training is synchronous in MVP"}


# --------------------------------------------------------------------------- #
# Search test
# --------------------------------------------------------------------------- #
def search_test(kb_id: str, body: dict) -> dict:
    query = body.get("text", body.get("query", ""))
    if not query.strip():
        return {"status": "error", "message": "query is empty"}
    limit = int(body.get("limit", 10))
    search_mode = body.get("searchMode", body.get("search_mode", "mixed"))
    similarity = float(body.get("similarity", 0.5))
    use_rerank = body.get("usingReRank", body.get("rerank", False))
    hybrid = search_mode in ("mixed", "fullText")
    # vector search from chroma
    results = []
    if search_mode in ("mixed", "embedding"):
        if ENGINE_OK and get_embedding is not None:
            import chromadb
            chroma_path = DATA / "chroma_db"
            if chroma_path.exists():
                client = chromadb.PersistentClient(path=str(chroma_path))
                col_name = f"kb_{re.sub(r'[^a-zA-Z0-9_-]+', '_', kb_id).strip('_').lower()}"
                try:
                    col = client.get_collection(col_name)
                    query_emb = get_embedding(_cfg(), query)
                    data = col.query(query_embeddings=[query_emb], n_results=limit * 2,
                                     include=["documents", "metadatas", "distances"])
                    ids = data.get("ids", [[]])[0]
                    documents = data.get("documents", [[]])[0]
                    metadatas = data.get("metadatas", [[]])[0]
                    distances = data.get("distances", [[]])[0]
                    for item_id, doc, meta, dist in zip(ids, documents, metadatas, distances, strict=False):
                        score = max(0.0, 1.0 - float(dist))
                        if score >= similarity:
                            results.append({"id": item_id, "text": doc, "score": round(score, 4),
                                            "metadata": meta or {}})
                except Exception:
                    pass
    # keyword search fallback
    if search_mode in ("mixed", "fullText") and len(results) < limit:
        datas = _load_jsonl(DATAS_FILE)
        kb_datas = [d for d in datas if d.get("kb_id") == kb_id]
        toks = [t for t in re.split(r"\s+", query.lower()) if t]
        for d in kb_datas:
            text = d.get("q", "").lower()
            score = sum(1 for t in toks if t in text) / max(1, len(toks))
            if score >= similarity:
                results.append({"id": d["id"], "text": d.get("q", ""), "score": round(score, 4),
                                "metadata": {"collection_id": d.get("collection_id", ""),
                                             "chunk_index": d.get("chunk_index", 0)}})
    # enrich results with 'a' field from datas.jsonl
    try:
        all_datas = _load_jsonl(DATAS_FILE)
        data_map = {d["id"]: d for d in all_datas if d.get("kb_id") == kb_id}
        for r in results:
            rid = r.get("id", "")
            # chroma id format: {col_id}-{chunk_index}; also try direct match
            matched = data_map.get(rid)
            if not matched:
                # try matching by collection_id + chunk_index in metadata
                meta = r.get("metadata", {})
                col_id = meta.get("collection_id", "")
                ci = meta.get("chunk_index")
                for d in all_datas:
                    if d.get("collection_id") == col_id and d.get("chunk_index") == ci and d.get("kb_id") == kb_id:
                        matched = d
                        break
            if matched:
                r.setdefault("metadata", {})
                r["metadata"]["a"] = matched.get("a", "")
                r["metadata"]["indexes"] = matched.get("indexes", [])
    except Exception:
        pass
    # sort and limit
    results.sort(key=lambda x: x["score"], reverse=True)
    results = results[:limit]
    # rerank
    if use_rerank and cross_encoder_rerank and results:
        try:
            results = cross_encoder_rerank(query, results, top_k=limit)
        except Exception:
            pass
    return {"status": "ok", "results": results, "total": len(results)}


# --------------------------------------------------------------------------- #
# Trace (in-memory ring buffer)
# --------------------------------------------------------------------------- #
_TRACES: dict[str, dict] = {}
_TRACE_ORDER: deque[str] = deque(maxlen=300)


def new_trace(kind: str, detail: dict) -> str:
    tid = uuid.uuid4().hex[:12]
    _TRACES[tid] = {"trace_id": tid, "kind": kind,
                    "ts": datetime.now().isoformat(timespec="seconds"), **detail}
    if len(_TRACE_ORDER) == _TRACE_ORDER.maxlen:
        _TRACES.pop(_TRACE_ORDER[0], None)
    _TRACE_ORDER.append(tid)
    return tid


# --------------------------------------------------------------------------- #
# Read side (direct JSONL — works even if engine import failed)
# --------------------------------------------------------------------------- #
def _load(name: str) -> list[dict]:
    p = DATA / name
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _norm(card: dict) -> dict:
    m = card.get("metadata", {})
    il = card.get("index_layer", {})
    rl = card.get("resolution_layer", {})
    return {
        "id": m.get("id", ""),
        "type": m.get("defect_category") or "framework-pitfall",
        "kind": m.get("kind", "defect-card"),          # T16 seam (default)
        "collection": m.get("collection_id") or m.get("collection") or "default",  # T15 seam
        "platform": m.get("platform", ""),
        "module": m.get("module", ""),
        "sev": m.get("severity", "P2"),
        "maturity": m.get("maturity", "draft"),
        "layer": m.get("layer", "project"),
        "sop": m.get("sop_stage", []),
        "hits": int(m.get("usage_count", 0)),
        "adopted": int(m.get("adopted_count", 0)),
        "decay": m.get("decay_score"),
        "summary": il.get("problem_summary", ""),
        "signals": il.get("signals", []),
        "root": rl.get("root_cause", ""),
        "fix": rl.get("fix_strategy", ""),
        "content": rl.get("fix_strategy", ""),
        "verify": rl.get("verification_plan", ""),
        "refs": m.get("references", []),
        "contradicts": m.get("contradicts", []),
        "superseded": m.get("superseded_by"),
        "archived": bool(m.get("archived", False)),
        "quick": bool(m.get("quick", False)),
        "seed": bool(m.get("seed", False)),
    }


def cards_payload() -> list[dict]:
    return [_norm(c) for c in _load("cards.jsonl")]


def stats_payload() -> dict:
    cards = cards_payload()
    live = [c for c in cards if not c["archived"]]
    by_mat = lambda m: sum(1 for c in live if c["maturity"] == m)
    hits = sum(c["hits"] for c in cards)
    adopted = sum(c["adopted"] for c in cards)
    return {
        "total": len(cards),
        "archived": sum(1 for c in cards if c["archived"]),
        "maturity": {"draft": by_mat("draft"), "verified": by_mat("verified"),
                     "proven": by_mat("proven")},
        "hits": hits, "adopted": adopted,
        "adopt_rate": round(adopted / hits * 100) if hits else 0,
        "lint": [{"id": c["id"], "contradicts": c["contradicts"]}
                 for c in cards if c["contradicts"]],
        "stale_drafts": [c["id"] for c in cards
                         if c["maturity"] == "draft" and c["adopted"] == 0 and not c["archived"]],
        "engine": ENGINE_OK,
    }


def datasets_payload() -> dict:
    datasets: dict[str, dict] = {}
    for card in cards_payload():
        dataset_id = card.get("collection") or "default"
        entry = datasets.setdefault(
            dataset_id,
            {
                "id": dataset_id,
                "name": dataset_id,
                "collections": {},
                "chunks": 0,
                "kinds": {},
            },
        )
        collection_id = card.get("collection") or "default"
        collection = entry["collections"].setdefault(
            collection_id,
            {"id": collection_id, "name": collection_id, "chunks": 0},
        )
        collection["chunks"] += 1
        entry["chunks"] += 1
        kind = card.get("kind") or "defect-card"
        entry["kinds"][kind] = entry["kinds"].get(kind, 0) + 1
    return {
        "datasets": [
            {**dataset, "collections": list(dataset["collections"].values())}
            for dataset in datasets.values()
        ]
    }


def _search_body_to_qs(body: dict) -> dict[str, list[str]]:
    query = body.get("q") or body.get("query") or ""
    filters = body.get("filters") if isinstance(body.get("filters"), dict) else {}
    qs: dict[str, list[str]] = {"q": [str(query)]}
    for key in (
        "top_k",
        "hybrid",
        "rerank",
        "type",
        "maturity",
        "sop_stage",
        "tier",
        "dataset_id",
        "query_extension",
        "deep_rag",
        "deep_rag_depth",
    ):
        value = body.get(key)
        if value is None and key in filters:
            value = filters[key]
        if isinstance(value, bool):
            qs[key] = ["1" if value else "0"]
        elif isinstance(value, list):
            qs[key] = [",".join(str(item) for item in value)]
        elif value is not None:
            qs[key] = [str(value)]
    search_mode = body.get("search_mode")
    if search_mode == "embedding":
        qs["hybrid"] = ["0"]
    elif search_mode == "mixed":
        qs["hybrid"] = ["1"]
    return qs


# --------------------------------------------------------------------------- #
# M3 — on-demand consumption: three-tier index descent + query budget + decay
# --------------------------------------------------------------------------- #
# Tier order = specific -> authoritative. Descent stops as soon as a tier
# satisfies the stage budget's min_results, so cheap queries never touch the
# deep authoritative tier ("按需消费"). Unknown layers fall into a final bucket.
TIER_ORDER = ["project", "team", "tech-wiki"]
TIER_LABEL = {"project": "tier1·project", "team": "tier2·team", "tech-wiki": "tier3·tech-wiki"}

# Per-SOP-stage query budget. Earlier/cheaper stages get tighter budgets so the
# agent isn't flooded; review/dev get more room. Unknown stage -> "default".
STAGE_BUDGET = {
    "prd-opt":              {"max_cards": 3, "max_tokens": 1500, "min_results": 1},
    "system-design":        {"max_cards": 4, "max_tokens": 2500, "min_results": 2},
    "system-design-opt":    {"max_cards": 4, "max_tokens": 2500, "min_results": 2},
    "split-tasks":          {"max_cards": 3, "max_tokens": 1500, "min_results": 1},
    "split-dev-tasks":      {"max_cards": 3, "max_tokens": 1500, "min_results": 1},
    "development":          {"max_cards": 5, "max_tokens": 3000, "min_results": 2},
    "planned-development":  {"max_cards": 5, "max_tokens": 3000, "min_results": 2},
    "review":               {"max_cards": 6, "max_tokens": 3500, "min_results": 2},
    "default":              {"max_cards": 5, "max_tokens": 3000, "min_results": 2},
}
DECAY_FLOOR = 0.25   # cards below this are dropped from retrieval unless proven


def _est_tokens(c: dict) -> int:
    """Rough CJK-aware token estimate for the governance-baked card body."""
    txt = c["summary"] + c["root"] + c["fix"] + c["verify"] + " ".join(c["signals"])
    return max(1, len(txt) // 2)


def _score_one(c: dict, toks: list[str], hybrid: bool, rerank: bool) -> dict:
    """Hybrid keyword/signal score for one card, then decay-weighted to `adj`."""
    text = (c["summary"] + " " + " ".join(c["signals"]) + " " + c["root"]).lower()
    kw = sum(1 for t in toks if t in text)
    keyword = min(1.0, kw / max(3, len(toks))) if toks else 0.0
    sig_overlap = (sum(1 for s in c["signals"] if any(t in s.lower() or s.lower() in t for t in toks)) /
                   len(c["signals"])) if c["signals"] else 0.0
    semantic = min(0.98, 0.45 + sig_overlap * 0.5 + keyword * 0.15)
    final = (semantic * 0.7 + keyword * 0.3) if hybrid else semantic
    final *= 1 + math.log1p(c["hits"]) * 0.04
    rr = (min(0.99, final * 0.6 + sig_overlap * 0.5 + (0.08 if c["maturity"] == "proven" else 0))
          if rerank else None)
    base = rr if rerank else final
    decay = c["decay"] if isinstance(c["decay"], (int, float)) else 1.0
    adj = base * (decay if decay else 1.0)
    return {"card": c, "semantic": round(semantic, 2), "keyword": round(keyword, 2),
            "final": round(final, 2), "rerank": (round(rr, 2) if rr is not None else None),
            "decay": round(decay, 2), "adj": round(adj, 4), "sort": adj}


def _keyword_recall_from_collection(collection, query: str, *, top_k: int) -> list[dict]:
    data = collection.get(include=["documents", "metadatas"])
    toks = [token for token in re.split(r"\s+", query.lower()) if token]
    results: list[dict] = []
    for item_id, document, metadata in zip(
        data.get("ids", []),
        data.get("documents", []),
        data.get("metadatas", []),
        strict=False,
    ):
        text = str(document or "")
        lower = text.lower()
        score = sum(1 for token in toks if token in lower) / max(1, len(toks))
        if score:
            results.append({"id": item_id, "text": text, "score": score, "metadata": metadata or {}})
    return sorted(results, key=lambda item: item["score"], reverse=True)[:top_k]


def _vector_recall_from_collection(collection, query: str, *, top_k: int) -> list[dict]:
    if not ENGINE_OK or get_embedding is None:
        return []
    query_embedding = get_embedding(_cfg(), query)
    data = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )
    ids = data.get("ids", [[]])[0]
    documents = data.get("documents", [[]])[0]
    metadatas = data.get("metadatas", [[]])[0]
    distances = data.get("distances", [[]])[0]
    results: list[dict] = []
    for item_id, document, metadata, distance in zip(ids, documents, metadatas, distances, strict=False):
        results.append(
            {
                "id": item_id,
                "text": str(document or ""),
                "score": max(0.0, 1.0 - float(distance)),
                "metadata": metadata or {},
            }
        )
    return results


def _search_dataset_chunks(
    query: str,
    *,
    dataset_id: str,
    top_k: int,
    hybrid: bool,
    rerank: bool,
) -> list[dict]:
    if not dataset_id:
        return []
    import chromadb

    chroma_path = DATA / "chroma_db"
    if not chroma_path.exists():
        return []
    client = chromadb.PersistentClient(path=str(chroma_path))
    collection = client.get_collection(_dataset_collection_name(dataset_id))
    vector_results = _vector_recall_from_collection(collection, query, top_k=top_k * 3)
    keyword_results = (
        _keyword_recall_from_collection(collection, query, top_k=top_k * 3)
        if hybrid
        else []
    )
    reranker = cross_encoder_rerank if rerank and cross_encoder_rerank else None
    ranked = hybrid_rank(
        query=query,
        vector_results=vector_results,
        keyword_results=keyword_results,
        top_k=top_k,
        reranker=reranker,
    )
    card_by_id = {card["id"]: card for card in cards_payload()}
    records: list[dict] = []
    for item in ranked:
        card = card_by_id.get(item["id"])
        metadata = item.get("metadata") or {}
        if not card:
            card = {
                "id": item["id"],
                "type": "doc-chunk",
                "kind": metadata.get("kind", "doc-chunk"),
                "collection": metadata.get("collection_id", "default"),
                "platform": "",
                "module": "",
                "sev": "P2",
                "maturity": "verified",
                "layer": "tech-wiki",
                "sop": ["development"],
                "hits": 0,
                "adopted": 0,
                "decay": 1.0,
                "summary": metadata.get("title", item["id"]),
                "signals": [],
                "root": "Reference document chunk",
                "fix": item.get("text", ""),
                "content": item.get("text", ""),
                "verify": "Review source document.",
                "refs": [],
                "contradicts": [],
                "superseded": None,
                "archived": False,
                "quick": False,
                "seed": False,
            }
        score = float(item.get("rrf_score", item.get("score", 0.0)))
        records.append(
            {
                "card": card,
                "semantic": item.get("vector_score"),
                "keyword": item.get("keyword_score"),
                "final": round(score, 4),
                "rerank": None,
                "decay": 1.0,
                "adj": round(score, 4),
                "sort": score,
                "tier": f"dataset·{dataset_id}",
            }
        )
    return records


def _merge_ranked_records(groups: list[list[dict]], *, top_k: int) -> list[dict]:
    merged: dict[str, dict] = {}
    for group in groups:
        for rank, record in enumerate(group, start=1):
            card_id = record["card"]["id"]
            existing = merged.get(card_id)
            boosted = {**record, "sort": float(record.get("sort", 0.0)) + 1.0 / (60 + rank)}
            if existing is None or boosted["sort"] > existing["sort"]:
                merged[card_id] = boosted
    return sorted(merged.values(), key=lambda item: item["sort"], reverse=True)[:top_k]


def _context_md(results: list[dict], trace: dict) -> str:
    """LLM-ready context block. A FastGPT Flow HTTP node maps this single field
    straight into the AI node prompt — governed retrieval replaces raw recall (T18)."""
    if not results:
        return ("（治理知识库无命中：当前 SOP 阶段「" + trace.get("sop_stage", "default") +
                "」的查询预算内未检索到相关卡片。可放宽阶段或确认问题描述。）")
    lines = [f"# 治理检索命中 {len(results)} 条 · 下沉路径 {' → '.join(trace.get('tier_path', []))}",
             f"_停止原因: {trace.get('budget', {}).get('stopped_reason', '')}_", ""]
    for i, r in enumerate(results, 1):
        c = r["card"]
        lines += [
            f"## {i}. [{c['maturity']} · {r.get('tier', c['layer'])}] {c['summary']}",
            f"- 信号: {', '.join(c['signals'])}",
            f"- 根因: {c['root']}",
            f"- 修复: {c['fix']}",
        ]
        if c.get("verify"):
            lines.append(f"- 验证: {c['verify']}")
        lines += [f"- 治理: 采纳 {c['adopted']}/{c['hits']} · 衰减 {c['decay']} · 卡片 {c['id']}", ""]
    return "\n".join(lines)


def _score_cards(qs: dict) -> tuple[list[dict], dict]:
    """M3 governed retrieval: decay-filter -> tiered descent under a stage budget.

    Replaces the old flat ranking. The hybrid keyword/signal core lives in
    `_score_one`; this orchestrates which tiers to query and when to stop.
    Production swaps `_score_one` for the engine's ChromaDB semantic search.
    """
    q = (qs.get("q", [""])[0] or "").lower()
    hybrid = qs.get("hybrid", ["1"])[0] in ("1", "true")
    rerank = qs.get("rerank", ["1"])[0] in ("1", "true")
    ftype = qs.get("type", ["all"])[0]
    fmat = qs.get("maturity", ["all"])[0]
    sop = (qs.get("sop_stage", ["default"])[0] or "default").strip()
    budget = STAGE_BUDGET.get(sop, STAGE_BUDGET["default"])
    # explicit top_k overrides the stage's max_cards; tokens/min_results stay governed
    max_cards = int(qs.get("top_k", [budget["max_cards"]])[0])
    max_tokens, min_results = budget["max_tokens"], budget["min_results"]
    toks = [t for t in re.split(r"\s+", q) if t]
    dataset_id = (qs.get("dataset_id", [""])[0] or "").strip()
    if dataset_id:
        use_query_extension = qs.get("query_extension", ["0"])[0] in ("1", "true")
        use_deep_rag = qs.get("deep_rag", ["0"])[0] in ("1", "true")
        try:
            if use_deep_rag:
                selected = deep_rag_search(
                    q,
                    search=lambda query: _search_dataset_chunks(
                        query,
                        dataset_id=dataset_id,
                        top_k=max_cards,
                        hybrid=hybrid,
                        rerank=rerank,
                    ),
                    extender=lambda query: extend_query(
                        query,
                        llm=lambda prompt: call_llm(_cfg(), prompt) if call_llm else "[]",
                        max_queries=3,
                    ),
                    max_depth=int(qs.get("deep_rag_depth", ["2"])[0]),
                    top_k=max_cards,
                )
                planned_queries = ["deep_rag"]
            else:
                queries = (
                    extend_query(
                        q,
                        llm=lambda prompt: call_llm(_cfg(), prompt) if call_llm else "[]",
                        max_queries=3,
                    )
                    if use_query_extension
                    else [q]
                )
                planned_queries = queries
                selected = _merge_ranked_records(
                    [
                        _search_dataset_chunks(
                            query,
                            dataset_id=dataset_id,
                            top_k=max_cards,
                            hybrid=hybrid,
                            rerank=rerank,
                        )
                        for query in queries
                    ],
                    top_k=max_cards,
                )
        except Exception as exc:
            selected = []
            dataset_error = f"{type(exc).__name__}: {exc}"
        else:
            dataset_error = ""
        if selected:
            trace = {
                "query": q,
                "hybrid": hybrid,
                "rerank": rerank,
                "dataset_id": dataset_id,
                "query_extension": use_query_extension,
                "deep_rag": use_deep_rag,
                "planned_queries": planned_queries,
                "sop_stage": sop,
                "pool_size": len(selected),
                "considered": len(selected),
                "returned": len(selected),
                "tier_path": [f"dataset·{dataset_id}"],
                "decay_filtered": [],
                "budget": {
                    "sop_stage": sop,
                    "max_cards": max_cards,
                    "max_tokens": max_tokens,
                    "min_results": min_results,
                    "tokens_used": sum(_est_tokens(r["card"]) for r in selected),
                    "tier_cap": 0,
                    "deepest_tier": f"dataset·{dataset_id}",
                    "stopped_reason": "dataset_results",
                },
                "hits": [
                    {
                        "id": r["card"]["id"],
                        "tier": r.get("tier"),
                        "final": r["final"],
                        "rerank": r["rerank"],
                        "decay": r["decay"],
                        "adj": r["adj"],
                        "maturity": r["card"]["maturity"],
                        "layer": r["card"]["layer"],
                    }
                    for r in selected
                ],
            }
            return selected, trace
        if dataset_error:
            qs = {**qs, "_dataset_error": [dataset_error]}

    pool = [c for c in cards_payload() if not c["archived"]]   # decay archival respected
    if ftype != "all":
        pool = [c for c in pool if c["type"] == ftype]
    if fmat != "all":
        pool = [c for c in pool if c["maturity"] == fmat]

    # decay floor: stale low-confidence cards are filtered out (proven cards exempt)
    decay_filtered = []
    kept = []
    for c in pool:
        d = c["decay"] if isinstance(c["decay"], (int, float)) else 1.0
        if d < DECAY_FLOOR and c["maturity"] != "proven":
            decay_filtered.append({"id": c["id"], "decay": round(d, 2)})
        else:
            kept.append(c)

    # tier sequence: known order first, then any leftover layers as a final bucket.
    # `tier` caps the deepest layer the descent may reach (1/2/3) — pre-iteration
    # injection forces tier=1 to pull only the cheapest, most specific knowledge.
    tier_cap = max(1, min(len(TIER_ORDER), int(qs.get("tier", [str(len(TIER_ORDER))])[0])))
    leftover = sorted({c["layer"] for c in kept} - set(TIER_ORDER))
    tiers = TIER_ORDER[:tier_cap] + (leftover if tier_cap >= len(TIER_ORDER) else [])

    selected, tier_path, considered, tokens_used = [], [], 0, 0
    stopped = "all_tiers_exhausted"
    for tier in tiers:
        tier_pool = [c for c in kept if c["layer"] == tier]
        if not tier_pool:
            continue
        label = TIER_LABEL.get(tier, f"tier·{tier}")
        scored = []
        for c in tier_pool:
            considered += 1
            rec = _score_one(c, toks, hybrid, rerank)
            if rec["sort"] > 0.35:
                scored.append(rec)
        scored.sort(key=lambda x: x["sort"], reverse=True)
        tier_path.append(f"{label}(pool={len(tier_pool)},hit={len(scored)})")
        hit_budget = False
        for rec in scored:
            if len(selected) >= max_cards:
                stopped, hit_budget = "max_cards", True
                break
            t = _est_tokens(rec["card"])
            if selected and tokens_used + t > max_tokens:
                stopped, hit_budget = "token_budget", True
                break
            rec["tier"] = label
            selected.append(rec)
            tokens_used += t
        if hit_budget:
            break
        if len(selected) >= min_results:
            stopped = f"min_results_met@{label}"
            break

    trace = {
        "query": q, "hybrid": hybrid, "rerank": rerank,
        "sop_stage": sop, "pool_size": len(pool), "considered": considered,
        "returned": len(selected),
        "tier_path": tier_path or ["(empty)"],
        "decay_filtered": decay_filtered,
        "budget": {"sop_stage": sop, "max_cards": max_cards, "max_tokens": max_tokens,
                   "min_results": min_results, "tokens_used": tokens_used,
                   "tier_cap": tier_cap,
                   "deepest_tier": tier_path[-1] if tier_path else "none",
                   "stopped_reason": stopped},
        "hits": [{"id": r["card"]["id"], "tier": r.get("tier"), "final": r["final"],
                  "rerank": r["rerank"], "decay": r["decay"], "adj": r["adj"],
                  "maturity": r["card"]["maturity"], "layer": r["card"]["layer"]}
                 for r in selected],
    }
    return selected, trace


# --------------------------------------------------------------------------- #
# M4 — workflow flywheel: every SOP stage maps to a canonical KB action.
# READ stages INJECT governed knowledge (tier-capped, cheap); WRITE stages
# CAPTURE knowledge (ingest a draft card) or record adoption feedback. The
# feedback drives adopted_count -> maturity upgrade -> next iteration's recall.
# --------------------------------------------------------------------------- #
STAGE_HOOK = {
    "start-iteration":     {"action": "inject",  "tier": 1, "sop": "prd-opt"},
    "prd-opt":             {"action": "inject",  "tier": 1, "sop": "prd-opt"},
    "system-design-opt":   {"action": "inject",  "tier": 2, "sop": "system-design-opt"},
    "split-dev-tasks":     {"action": "inject",  "tier": 2, "sop": "split-dev-tasks"},
    "planned-development": {"action": "inject",  "tier": 3, "sop": "development"},
    "development":         {"action": "inject",  "tier": 3, "sop": "development"},
    "review":              {"action": "capture", "sop": "review"},
    "post-fix":            {"action": "capture", "sop": "review"},
}

_STOPWORDS = {"的", "了", "和", "与", "在", "是", "对", "本次", "迭代", "新增", "支持",
              "需要", "以及", "进行", "实现", "功能", "优化", "处理"}


def _keywords(text: str) -> str:
    """Naive keyword extraction for pre-iteration injection (T11): split on
    CJK/space separators, drop short tokens + stopwords. Latin words kept."""
    parts = re.split(r"[\s,，、。/;；:：()（）\[\]【】!！?？]+", text or "")
    toks = []
    for p in parts:
        p = p.strip()
        if not p or p in _STOPWORDS:
            continue
        if len(p) >= 2 or re.match(r"[a-zA-Z0-9]", p):
            toks.append(p)
    return " ".join(toks)


# --------------------------------------------------------------------------- #
# T3 — EngineBackend abstraction. InProcessEngine reuses cli.py cmd_* exactly.
# --------------------------------------------------------------------------- #
class EngineBackend:
    """Pluggable persistence/governance backend. JSONL is the source of truth.

    Implementations: InProcessEngine (now) · CliSubprocessEngine / DbEngine (T19, later).
    """
    def promote_batch(self, actor, dry_run=False): raise NotImplementedError
    def promote_one(self, cid, to, actor, dry_run=False): raise NotImplementedError
    def decay(self, half_life, threshold, actor, dry_run=False): raise NotImplementedError
    def quick(self, note, platform, module, severity, actor): raise NotImplementedError
    def ingest(self, card_json, quality_json, platform, module, source, actor): raise NotImplementedError
    def feedback(self, action_type, data, actor): raise NotImplementedError
    def lint(self, threshold): raise NotImplementedError


class InProcessEngine(EngineBackend):
    """Calls cli.py command handlers in-process and serializes writes via write_lock()."""

    def _run_json(self, fn, **kwargs) -> dict:
        if not ENGINE_OK:
            return {"status": "error", "message": f"engine unavailable: {ENGINE_ERR}"}
        args = SimpleNamespace(project_root=str(ROOT), output_format="json", **kwargs)
        buf = io.StringIO()
        with redirect_stdout(buf):
            try:
                fn(args)
            except SystemExit:
                pass
            except Exception as e:  # surface engine errors as JSON, don't crash service
                return {"status": "error", "message": f"{type(e).__name__}: {e}"}
        # cmd_* print one (possibly multi-line, indent=2) JSON object via _output,
        # optionally preceded by plain-text lines. Parse from the first '{' line.
        text = buf.getvalue()
        lines = text.splitlines()
        for i, line in enumerate(lines):
            if line.lstrip().startswith("{"):
                blob = "\n".join(lines[i:]).strip()
                try:
                    obj, _ = json.JSONDecoder().raw_decode(blob)
                    return obj
                except json.JSONDecodeError:
                    continue
        return {"status": "ok", "raw": text.strip()}

    def _audit(self, actor, endpoint, extra=None):
        if not ENGINE_OK:
            return
        ev = {"action": "api_write", "endpoint": endpoint, "actor": actor or "local"}
        if extra:
            ev.update(extra)
        try:
            engine._log_event(_cfg(), ev)
        except Exception:
            pass

    def promote_batch(self, actor, dry_run=False):
        with write_lock():
            res = self._run_json(engine.cmd_promote, id=None, to=None, dry_run=dry_run)
            if not dry_run:
                self._audit(actor, "promote_batch", {"changed": res.get("changed")})
        return res

    def promote_one(self, cid, to, actor, dry_run=False):
        with write_lock():
            res = self._run_json(engine.cmd_promote, id=cid, to=to, dry_run=dry_run)
            if not dry_run:
                self._audit(actor, "promote_one", {"card_id": cid, "to": to})
        return res

    def decay(self, half_life, threshold, actor, dry_run=False):
        with write_lock():
            res = self._run_json(engine.cmd_decay, half_life=half_life,
                                 threshold=threshold, dry_run=dry_run)
            if not dry_run:
                self._audit(actor, "decay", {"archived_total": res.get("archived_total")})
        return res

    def quick(self, note, platform, module, severity, actor):
        with write_lock():
            res = self._run_json(engine.cmd_quick, note=note, platform=platform,
                                 module=module, severity=severity,
                                 json_input=None, no_llm=True)
            self._audit(actor, "quick", {"platform": platform, "module": module})
        return res

    def ingest(self, card_json, quality_json, platform, module, source, actor):
        """Full structured card ingest (govern --json + --quality-json) via engine."""
        with write_lock():
            res = self._run_json(
                engine.cmd_govern,
                json_input=card_json, input=None,
                platform=platform, module=module, source=source or "manual",
                quality_json=quality_json, skip_quality=(quality_json is None),
                force=False, auto_retry=False, confidence=None, discovery_method=None)
            self._audit(actor, "ingest", {"platform": platform, "module": module})
        return res

    def feedback(self, action_type, data, actor):
        if not ENGINE_OK:
            return {"status": "error", "message": f"engine unavailable: {ENGINE_ERR}"}
        with write_lock():
            args = SimpleNamespace(project_root=str(ROOT),
                                   action_type=action_type, data=json.dumps(data))
            buf = io.StringIO()
            promoted = None
            with redirect_stdout(buf):
                try:
                    engine.cmd_log_event(args)
                except SystemExit:
                    pass
                except Exception as e:
                    return {"status": "error", "message": f"{type(e).__name__}: {e}"}
            for line in buf.getvalue().splitlines():
                if "promoted:" in line:
                    promoted = line.strip()
            self._audit(actor, "feedback", {"action_type": action_type,
                                            "card_id": data.get("card_id") or data.get("top_card_id")})
        return {"status": "ok", "action_type": action_type, "promoted": promoted}

    def lint(self, threshold):
        return self._run_json(engine.cmd_lint, threshold=threshold)


BACKEND: EngineBackend = InProcessEngine()


# --------------------------------------------------------------------------- #
# T2 — Node catalog (the single contract a future visual Flow editor reads)
# --------------------------------------------------------------------------- #
NODE_CATALOG = {
    "version": "v1",
    "generated_at": datetime.now().isoformat(timespec="seconds"),
    "nodes": [
        {"name": "kb.list", "kind": "read", "method": "GET", "path": "/api/v1/cards",
         "input": {"layer?": "str", "maturity?": "str", "kind?": "str",
                   "collection?": "str", "platform?": "str", "archived?": "bool"},
         "output": "Card[]"},
        {"name": "kb.get", "kind": "read", "method": "GET", "path": "/api/v1/cards/{id}",
         "input": {"id": "str"}, "output": "Card"},
        {"name": "kb.search", "kind": "read", "method": "GET", "path": "/api/v1/search",
         "input": {"q": "str", "hybrid?": "bool", "rerank?": "bool",
                   "tier?": "1|2|3", "top_k?": "int", "sop_stage?": "str"},
         "output": "{trace_id, tier_path, results}"},
        {"name": "kb.stats", "kind": "read", "method": "GET", "path": "/api/v1/stats",
         "input": {}, "output": "Stats"},
        {"name": "kb.lint", "kind": "read", "method": "GET", "path": "/api/v1/lint",
         "input": {"threshold?": "float"},
         "output": "{declared_contradictions, candidates, integrity_issues}"},
        {"name": "kb.quick", "kind": "write", "method": "POST", "path": "/api/v1/cards/quick",
         "input": {"note": "str", "platform?": "str", "module?": "str", "severity?": "str"},
         "output": "{status, id}"},
        {"name": "kb.ingest", "kind": "write", "method": "POST", "path": "/api/v1/cards",
         "input": {"card": "ExperienceCard"}, "output": "{status, id}",
         "status": "reserved (M1 exposes quick; full govern gate = M6/engine)"},
        {"name": "kb.promote", "kind": "write", "method": "POST",
         "path": "/api/v1/cards/{id}/promote",
         "input": {"id?": "str", "to?": "draft|verified|proven", "dry_run?": "bool"},
         "output": "{status, changes}"},
        {"name": "kb.decay", "kind": "write", "method": "POST", "path": "/api/v1/govern/decay",
         "input": {"half_life?": "int", "threshold?": "float", "dry_run?": "bool"},
         "output": "{status, changes, archived_total}"},
        {"name": "kb.feedback", "kind": "write", "method": "POST", "path": "/api/v1/events",
         "input": {"action_type": "str", "card_id?": "str", "query?": "str", "outcome?": "str"},
         "output": "{status, promoted?}"},
        {"name": "kb.hook", "kind": "write", "method": "POST", "path": "/api/v1/hook",
         "input": {"stage": "start-iteration|prd-opt|system-design-opt|split-dev-tasks|"
                   "planned-development|development|review|post-fix",
                   "query?": "str", "description?": "str", "note?": "str",
                   "card_id?": "str", "outcome?": "str"},
         "output": "inject:{inject_md, hits, tier_path} | capture:{captured, card|result}",
         "status": "M4 workflow flywheel — one tool per SOP stage"},
        {"name": "kb.promote_layer", "kind": "write", "method": "POST",
         "path": "/api/v1/cards/{id}/promote-layer",
         "input": {"id": "str", "to_layer": "team|tech-wiki|biz-wiki"},
         "output": "{status}", "status": "reserved (M5 / §五 team sharing)"},
    ],
}


def write_node_catalog():
    try:
        (HERE / "node-catalog.json").write_text(
            json.dumps(NODE_CATALOG, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


# --------------------------------------------------------------------------- #
# FastGPT API File Library adapter (Option C).
#
# FastGPT mounts us as an external "API 文件库": it pulls a file tree + content
# and does its OWN chunk/embed/retrieval. We bake governance INTO the boundary:
#   · archived cards (decayed) are NEVER exposed -> decay governance respected
#   · the file tree is grouped by knowledge LAYER (team / tech-wiki / project)
#   · each file's content carries a governance header (maturity/decay/lineage)
# so FastGPT's chunks inherit our governance even though it retrieves on its side.
# (For fully governed retrieval inside FastGPT, use a Flow HTTP node -> /api/v1/search.)
# --------------------------------------------------------------------------- #
_FOLDER_PREFIX = "layer::"


def _fg_envelope(data, success=True, message=""):
    return {"success": success, "message": message, "data": data}


def _fg_auth_ok(headers) -> bool:
    if not KB_API_TOKEN:
        return True
    auth = headers.get("Authorization", "")
    return auth.strip() == f"Bearer {KB_API_TOKEN}"


def _fg_files() -> list[dict]:
    """Non-archived cards as FastGPT file items (governance boundary: hide archived)."""
    out = []
    for c in _load("cards.jsonl"):
        m = c.get("metadata", {})
        if m.get("archived"):
            continue
        summary = c.get("index_layer", {}).get("problem_summary", "") or m.get("id", "")
        out.append({
            "id": m.get("id", ""),
            "layer": m.get("layer", "project"),
            "name": f'{m.get("id", "")}-{summary[:24]}.md',
            "updateTime": m.get("last_hit_at") or (m.get("date", "") + "T00:00:00"),
            "createTime": (m.get("date", "") + "T00:00:00") if m.get("date") else "",
            "summary": summary,
            "raw": c,
        })
    return out


def _fg_content(card: dict) -> tuple[str, str]:
    m = card.get("metadata", {})
    il = card.get("index_layer", {})
    rl = card.get("resolution_layer", {})
    title = il.get("problem_summary", "") or m.get("id", "")
    sigs = "\n".join(f"- {s}" for s in il.get("signals", []))
    body = (
        f"# {title}\n\n"
        f"> 治理元数据 | 成熟度: {m.get('maturity', 'draft')} | 层级: {m.get('layer', 'project')} "
        f"| 采纳: {m.get('adopted_count', 0)} | 衰减: {m.get('decay_score')} "
        f"| 平台: {m.get('platform', '')} | SOP: {', '.join(m.get('sop_stage', [])) or '—'}\n\n"
        f"## 信号 Signals\n{sigs}\n\n"
        f"## 根因 Root cause\n{rl.get('root_cause', '')}\n\n"
        f"## 修复 Fix\n{rl.get('fix_strategy', '')}\n\n"
        f"## 验证 Verification\n{rl.get('verification_plan', '')}\n\n"
        f"## 血缘 Lineage\n"
        f"- references: {', '.join(m.get('references', [])) or '—'}\n"
        f"- contradicts: {', '.join(m.get('contradicts', [])) or '—'}\n"
        f"- superseded_by: {m.get('superseded_by') or '—'}\n"
        f"\n---\n"
        f"治理详情（成熟度/衰减/血缘/采纳，可在此标记“已采纳”驱动提升）："
        f"{KB_DETAIL_BASE}/cards/{m.get('id', '')}\n"
    )
    return title, body


def fg_list(parent_id, search_key) -> list[dict]:
    files = _fg_files()
    key = (search_key or "").lower().strip()
    if key:  # flat search across all non-archived cards
        return [{"id": f["id"], "parentId": None, "name": f["name"], "type": "file",
                 "updateTime": f["updateTime"], "createTime": f["createTime"], "hasChild": False}
                for f in files
                if key in (f["summary"] + " " + " ".join(f["raw"].get("index_layer", {}).get("signals", []))).lower()]
    if not parent_id:  # root -> layer folders
        layers = sorted({f["layer"] for f in files})
        return [{"id": f"{_FOLDER_PREFIX}{ly}", "parentId": None, "name": ly, "type": "folder",
                 "updateTime": "", "createTime": "", "hasChild": True} for ly in layers]
    if parent_id.startswith(_FOLDER_PREFIX):  # inside a layer -> its cards
        ly = parent_id[len(_FOLDER_PREFIX):]
        return [{"id": f["id"], "parentId": parent_id, "name": f["name"], "type": "file",
                 "updateTime": f["updateTime"], "createTime": f["createTime"], "hasChild": False}
                for f in files if f["layer"] == ly]
    return []


def fg_file_by_id(fid):
    for f in _fg_files():
        if f["id"] == fid:
            return f
    return None


# --------------------------------------------------------------------------- #
# HTTP handler
# --------------------------------------------------------------------------- #
class H(BaseHTTPRequestHandler):
    def log_message(self, *a):  # quiet
        pass

    # -- helpers --
    def _send(self, code, body, ctype="application/json; charset=utf-8", trace_id=None):
        b = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Actor")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        if trace_id:
            self.send_header("X-Trace-Id", trace_id)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(b)

    def _json(self, code, obj, trace_id=None):
        self._send(code, json.dumps(obj, ensure_ascii=False), trace_id=trace_id)

    def _actor(self) -> str:  # T4 AuthContext placeholder
        return self.headers.get("X-Actor", "local")

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length", 0) or 0)
        if not n:
            return {}
        raw = self.rfile.read(n).decode("utf-8")
        try:
            return json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError:
            return {}

    # -- CORS preflight --
    def do_OPTIONS(self):
        self._send(204, b"")

    # -- reads --
    def do_GET(self):
        u = urlparse(self.path)
        path, qs = u.path, parse_qs(u.query)
        try:
            # dashboard
            if path in ("/", "/index.html"):
                if HTML.exists():
                    return self._send(200, HTML.read_bytes(), "text/html; charset=utf-8")
                return self._send(
                    200,
                    "defect-kb service is running. Use /api/v1/health, /api/v1/stats, or /api/v1/search.",
                    "text/plain; charset=utf-8",
                )

            # health
            if path in ("/api/v1/health", "/api/health"):
                return self._json(200, {
                    "status": "ok", "engine": ENGINE_OK, "engine_error": ENGINE_ERR,
                    "engine_dir": str(ENGINE_DIR), "root": str(ROOT),
                    "data_exists": DATA.exists(), "cards": len(_load("cards.jsonl")),
                    "events": len(_load("events.jsonl")),
                })

            # node catalog (T2)
            if path == "/api/v1/nodes":
                return self._json(200, NODE_CATALOG)

            # cards list (+ filters on v1)
            if path in ("/api/v1/cards", "/api/cards"):
                cards = cards_payload()
                if path.startswith("/api/v1"):
                    for key, field in (("layer", "layer"), ("maturity", "maturity"),
                                       ("kind", "kind"), ("collection", "collection"),
                                       ("platform", "platform")):
                        val = qs.get(key, [None])[0]
                        if val and val != "all":
                            cards = [c for c in cards if c.get(field) == val]
                    arch = qs.get("archived", [None])[0]
                    if arch in ("0", "false"):
                        cards = [c for c in cards if not c["archived"]]
                    elif arch in ("1", "true"):
                        cards = [c for c in cards if c["archived"]]
                return self._json(200, cards)

            if path in ("/api/v1/datasets", "/api/datasets"):
                return self._json(200, datasets_payload())

            # --- KB Registry ---
            if path == "/api/v1/kb/list":
                return self._json(200, kb_list_all())

            # --- KB Detail ---
            m = re.match(r"^/api/v1/kb/([^/]+)/detail$", path)
            if m:
                return self._json(200, kb_get_detail(m.group(1)))

            # --- Collection List ---
            m = re.match(r"^/api/v1/kb/([^/]+)/collections$", path)
            if m:
                kb_id = m.group(1)
                search_key = qs.get("search_key", [""])[0]
                page = int(qs.get("page", ["1"])[0])
                page_size = int(qs.get("page_size", ["20"])[0])
                return self._json(200, collection_list(kb_id, search_key=search_key,
                                                       page=page, page_size=page_size))

            # --- Collection Detail ---
            m = re.match(r"^/api/v1/kb/([^/]+)/collections/([^/]+)$", path)
            if m:
                return self._json(200, collection_get(m.group(1), m.group(2)))

            # --- Data List ---
            m = re.match(r"^/api/v1/kb/([^/]+)/collections/([^/]+)/data$", path)
            if m:
                kb_id, col_id = m.group(1), m.group(2)
                search_key = qs.get("search_key", [""])[0]
                page = int(qs.get("page", ["1"])[0])
                page_size = int(qs.get("page_size", ["15"])[0])
                return self._json(200, data_list(kb_id, col_id, search_key=search_key,
                                                  page=page, page_size=page_size))

            # --- Data Detail ---
            m = re.match(r"^/api/v1/kb/([^/]+)/collections/([^/]+)/data/([^/]+)$", path)
            if m:
                return self._json(200, data_get(m.group(1), m.group(2), m.group(3)))

            # --- Training Queue ---
            m = re.match(r"^/api/v1/kb/([^/]+)/training/queue$", path)
            if m:
                return self._json(200, training_queue(m.group(1)))

            # single card
            m = re.match(r"^/api/v1/cards/([^/]+)$", path)
            if m:
                cid = m.group(1)
                card = next((c for c in cards_payload() if c["id"] == cid), None)
                return self._json(200 if card else 404, card or {"error": "not found"})

            # stats
            if path in ("/api/v1/stats", "/api/stats"):
                return self._json(200, stats_payload())

            # lint (engine)
            if path == "/api/v1/lint":
                thr = float(qs.get("threshold", ["0.6"])[0])
                return self._json(200, BACKEND.lint(thr))

            # search
            if path in ("/api/v1/search", "/api/search"):
                results, trace = _score_cards(qs)
                tid = new_trace("search", trace)
                if path.startswith("/api/v1"):
                    return self._json(200, {"trace_id": tid, "tier_path": trace["tier_path"],
                                            "trace": trace,
                                            "context_md": _context_md(results, trace),
                                            "items": [r["card"] | {"score": r["adj"]} for r in results],
                                            "results": results}, trace_id=tid)
                return self._send(200, json.dumps(results, ensure_ascii=False), trace_id=tid)

            # trace replay
            m = re.match(r"^/api/v1/trace/([^/]+)$", path)
            if m:
                t = _TRACES.get(m.group(1))
                return self._json(200 if t else 404, t or {"error": "trace not found"})

            # --- FastGPT API File Library (Option C) ---
            if path in ("/v1/file/content", "/v1/file/read", "/v1/file/detail"):
                if not _fg_auth_ok(self.headers):
                    return self._json(401, _fg_envelope(None, False, "unauthorized"))
                fid = qs.get("id", [""])[0]
                f = fg_file_by_id(fid)
                if not f:
                    return self._json(200, _fg_envelope(None, False, "file not found"))
                if path == "/v1/file/content":
                    title, content = _fg_content(f["raw"])
                    return self._json(200, _fg_envelope({"title": title, "content": content}))
                if path == "/v1/file/read":
                    return self._json(200, _fg_envelope({"url": f"{KB_WEB_BASE}/cards/{fid}"}))
                # /v1/file/detail
                return self._json(200, _fg_envelope({
                    "id": f["id"], "name": f["name"], "parentId": None, "type": "file",
                    "updateTime": f["updateTime"], "createTime": f["createTime"]}))

            return self._json(404, {"error": "not found", "path": path})
        except Exception as e:
            return self._json(500, {"error": f"{type(e).__name__}: {e}"})

    # -- writes (all serialized in the backend) --
    def do_POST(self):
        u = urlparse(self.path)
        path = u.path
        actor = self._actor()
        try:
            body = self._body()

            # --- FastGPT API File Library: file tree ---
            if path == "/v1/file/list":
                if not _fg_auth_ok(self.headers):
                    return self._json(401, _fg_envelope(None, False, "unauthorized"))
                items = fg_list(body.get("parentId"), body.get("searchKey", ""))
                return self._json(200, _fg_envelope(items))

            # --- M4 workflow flywheel: stage-driven hook orchestration ---
            if path == "/api/v1/hook":
                stage = body.get("stage", "")
                cfg = STAGE_HOOK.get(stage)
                if not cfg:
                    return self._json(400, {"error": f"unknown stage '{stage}'",
                                            "known": list(STAGE_HOOK)})
                if cfg["action"] == "inject":
                    query = (body.get("query") or _keywords(body.get("description", ""))).strip()
                    sq = {"q": [query], "sop_stage": [cfg["sop"]], "tier": [str(cfg["tier"])],
                          "hybrid": ["1"], "rerank": ["1"]}
                    results, trace = _score_cards(sq)
                    htid = new_trace("hook", {"stage": stage, "role": "inject",
                                              "query": query, "tier_cap": cfg["tier"],
                                              "search": trace})
                    return self._json(200, {
                        "stage": stage, "action": "inject", "query": query,
                        "tier_cap": cfg["tier"], "tier_path": trace["tier_path"],
                        "injected": len(results), "inject_md": _context_md(results, trace),
                        "hits": [{"id": r["card"]["id"], "tier": r.get("tier"),
                                  "maturity": r["card"]["maturity"], "adj": r["adj"]}
                                 for r in results],
                    }, trace_id=htid)
                # capture stage (review / post-fix)
                htid = new_trace("hook", {"stage": stage, "role": "capture",
                                          "body_keys": list(body)})
                if body.get("note"):
                    res = BACKEND.quick(note=body["note"],
                                        platform=body.get("platform", "unknown"),
                                        module=body.get("module", "unknown"),
                                        severity=body.get("severity", "P2"), actor=actor)
                    if res.get("status") in ("written", "ok"):
                        notify_fastgpt("hook-capture", {"stage": stage, "card_id": res.get("card_id")})
                    return self._json(200, {"stage": stage, "action": "capture",
                                            "captured": "ingest-draft", "card": res},
                                      trace_id=htid)
                if body.get("card_id"):
                    res = BACKEND.feedback(action_type="search_outcome",
                                           data={"card_id": body["card_id"],
                                                 "query": body.get("query", ""),
                                                 "outcome": body.get("outcome", "applied")},
                                           actor=actor)
                    return self._json(200, {"stage": stage, "action": "capture",
                                            "captured": "feedback", "result": res},
                                      trace_id=htid)
                return self._json(400, {"error": "capture stage needs `note` (ingest draft) "
                                        "or `card_id`+`outcome` (feedback)"})

            tid = new_trace("write", {"path": path, "actor": actor, "body_keys": list(body)})

            if path == "/api/v1/cards/quick":
                res = BACKEND.quick(
                    note=body.get("note", ""), platform=body.get("platform", "unknown"),
                    module=body.get("module", "unknown"), severity=body.get("severity", "P2"),
                    actor=actor)
                if res.get("status") in ("written", "ok"):
                    notify_fastgpt("quick", {"card_id": res.get("card_id")})
                return self._json(200, res, trace_id=tid)

            if path == "/api/v1/docs/ingest":
                res = ingest_document_payload(body, actor=actor)
                if res.get("status") == "ok":
                    notify_fastgpt("doc-ingest", {"collection": res.get("collection"), "written": res.get("written")})
                return self._json(200 if res.get("status") == "ok" else 400, res, trace_id=tid)

            if path in ("/api/v1/search", "/api/search"):
                sq = _search_body_to_qs(body)
                results, trace = _score_cards(sq)
                stid = new_trace("search", trace)
                return self._json(200, {
                    "trace_id": stid,
                    "tier_path": trace["tier_path"],
                    "trace": trace,
                    "context_md": _context_md(results, trace),
                    "items": [r["card"] | {"score": r["adj"]} for r in results],
                    "results": results,
                }, trace_id=stid)

            # full structured ingest (kb.ingest) — Agent-standardized card + optional quality
            if path in ("/api/v1/cards", "/api/cards"):
                card = body.get("card")
                if card is None:
                    return self._json(400, {"error": "body needs `card` (Experience Card JSON)"})
                card_json = card if isinstance(card, str) else json.dumps(card, ensure_ascii=False)
                quality = body.get("quality")
                quality_json = None if quality is None else (
                    quality if isinstance(quality, str) else json.dumps(quality, ensure_ascii=False))
                res = BACKEND.ingest(
                    card_json=card_json, quality_json=quality_json,
                    platform=body.get("platform", "unknown"),
                    module=body.get("module", "unknown"),
                    source=body.get("source", "manual"), actor=actor)
                if res.get("status") in ("written", "ok"):
                    notify_fastgpt("ingest", {"card_id": res.get("card_id")})
                return self._json(200, res, trace_id=tid)

            if path == "/api/v1/govern/promote":
                res = BACKEND.promote_batch(actor=actor, dry_run=bool(body.get("dry_run")))
                return self._json(200, res, trace_id=tid)

            m = re.match(r"^/api/v1/cards/([^/]+)/promote$", path)
            if m:
                res = BACKEND.promote_one(cid=m.group(1), to=body.get("to"),
                                          actor=actor, dry_run=bool(body.get("dry_run")))
                return self._json(200, res, trace_id=tid)

            if path == "/api/v1/govern/decay":
                res = BACKEND.decay(half_life=int(body.get("half_life", 90)),
                                    threshold=float(body.get("threshold", 0.35)),
                                    actor=actor, dry_run=bool(body.get("dry_run")))
                return self._json(200, res, trace_id=tid)

            if path == "/api/v1/events":
                action_type = body.pop("action_type", "search_outcome")
                res = BACKEND.feedback(action_type=action_type, data=body, actor=actor)
                # promotion changes a card's maturity -> baked content stale -> refresh
                if res.get("promoted"):
                    notify_fastgpt("promote", {"action_type": action_type})
                return self._json(200, res, trace_id=tid)

            # reserved (M5/M6)
            if re.match(r"^/api/v1/cards/([^/]+)/promote-layer$", path):
                return self._json(501, {"status": "reserved",
                                        "message": "promote-layer lands in M5 (§五 team sharing)"})

            # --- KB Registry writes ---
            if path == "/api/v1/kb/create":
                res = kb_create(body)
                if res.get("status") == "ok":
                    notify_fastgpt("kb-create", {"kb_id": res.get("id")})
                return self._json(200, res, trace_id=tid)

            m = re.match(r"^/api/v1/kb/([^/]+)/update$", path)
            if m:
                return self._json(200, kb_update(m.group(1), body), trace_id=tid)

            m = re.match(r"^/api/v1/kb/([^/]+)/delete$", path)
            if m:
                return self._json(200, kb_delete(m.group(1)), trace_id=tid)

            # --- Collection writes ---
            m = re.match(r"^/api/v1/kb/([^/]+)/collections$", path)
            if m:
                return self._json(200, collection_create(m.group(1), body), trace_id=tid)

            m = re.match(r"^/api/v1/kb/([^/]+)/collections/file$", path)
            if m:
                return self._json(200, collection_create(m.group(1), body), trace_id=tid)

            m = re.match(r"^/api/v1/kb/([^/]+)/collections/link$", path)
            if m:
                return self._json(200, collection_create(m.group(1), body), trace_id=tid)

            m = re.match(r"^/api/v1/kb/([^/]+)/collections/template$", path)
            if m:
                return self._json(200, collection_create_from_template(m.group(1), body), trace_id=tid)

            m = re.match(r"^/api/v1/kb/([^/]+)/collections/([^/]+)/update$", path)
            if m:
                return self._json(200, collection_update(m.group(1), m.group(2), body), trace_id=tid)

            m = re.match(r"^/api/v1/kb/([^/]+)/collections/([^/]+)/delete$", path)
            if m:
                return self._json(200, collection_delete(m.group(1), m.group(2)), trace_id=tid)

            m = re.match(r"^/api/v1/kb/([^/]+)/collections/([^/]+)/retrain$", path)
            if m:
                col = collection_get(m.group(1), m.group(2))
                if "status" not in col:
                    text = col.get("source_text", "")
                    if text:
                        # re-chunk with new settings
                        with write_lock():
                            datas = _load_jsonl(DATAS_FILE)
                            datas = [d for d in datas if d.get("collection_id") != m.group(2)]
                            _save_jsonl(DATAS_FILE, datas)
                        _chunk_and_index_collection(m.group(1), m.group(2), text,
                                                    body.get("chunk_settings", col.get("chunk_settings", {})))
                return self._json(200, {"status": "ok"}, trace_id=tid)

            m = re.match(r"^/api/v1/kb/([^/]+)/collections/([^/]+)/read$", path)
            if m:
                return self._json(200, collection_read(m.group(1), m.group(2)), trace_id=tid)

            m = re.match(r"^/api/v1/kb/([^/]+)/collections/([^/]+)/export$", path)
            if m:
                datas = _load_jsonl(DATAS_FILE)
                kb_datas = [d for d in datas if d.get("kb_id") == m.group(1)
                            and d.get("collection_id") == m.group(2)]
                csv_lines = ["chunk_index,q,a"]
                for d in sorted(kb_datas, key=lambda x: x.get("chunk_index", 0)):
                    q = d.get("q", "").replace('"', '""')
                    a = d.get("a", "").replace('"', '""')
                    csv_lines.append(f'{d.get("chunk_index", 0)},"{q}","{a}"')
                return self._send(200, "\n".join(csv_lines), "text/csv; charset=utf-8")

            # --- Data writes ---
            m = re.match(r"^/api/v1/kb/([^/]+)/collections/([^/]+)/data$", path)
            if m:
                return self._json(200, data_insert(m.group(1), m.group(2), body), trace_id=tid)

            m = re.match(r"^/api/v1/kb/([^/]+)/collections/([^/]+)/data/update$", path)
            if m:
                data_id = body.get("id", "")
                return self._json(200, data_update(m.group(1), m.group(2), data_id, body), trace_id=tid)

            m = re.match(r"^/api/v1/kb/([^/]+)/collections/([^/]+)/data/delete$", path)
            if m:
                data_id = body.get("id", "")
                return self._json(200, data_delete(m.group(1), m.group(2), data_id), trace_id=tid)

            # --- File upload ---
            m = re.match(r"^/api/v1/kb/([^/]+)/file/upload$", path)
            if m:
                filename = body.get("filename", "upload.txt")
                content = body.get("content", "").encode("utf-8") if isinstance(body.get("content"), str) else b""
                return self._json(200, file_upload(m.group(1), filename, content), trace_id=tid)

            m = re.match(r"^/api/v1/kb/([^/]+)/file/preview$", path)
            if m:
                return self._json(200, file_preview(m.group(1), body), trace_id=tid)

            # --- Training ---
            m = re.match(r"^/api/v1/kb/([^/]+)/training/rebuild-embedding$", path)
            if m:
                return self._json(200, training_rebuild_embedding(m.group(1), body), trace_id=tid)

            # --- Search Test ---
            m = re.match(r"^/api/v1/kb/([^/]+)/search-test$", path)
            if m:
                return self._json(200, search_test(m.group(1), body), trace_id=tid)

            return self._json(404, {"error": "not found", "path": path})
        except Exception as e:
            return self._json(500, {"error": f"{type(e).__name__}: {e}"})


if __name__ == "__main__":
    write_node_catalog()
    _seed_defect_kb()
    print("KB-as-a-Service (M1)")
    print(f"  engine : {'OK' if ENGINE_OK else 'UNAVAILABLE — ' + ENGINE_ERR}")
    print(f"  dir    : {ENGINE_DIR}")
    print(f"  data   : {DATA}")
    print(f"  nodes  : {HERE / 'node-catalog.json'}")
    print(f"  bind   : {HOST}:{PORT}")
    print(f"  open   : http://localhost:{PORT}/   (api: /api/v1/*)")
    ThreadingHTTPServer((HOST, PORT), H).serve_forever()
