from __future__ import annotations

from typing import Any, Literal

import httpx
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from agent_demo.knowledge.client import get_knowledge_client

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


class KnowledgeSearchRequest(BaseModel):
    """Search request proxied to the defect-kb service."""

    query: str = Field(..., min_length=1, description="Search query")
    top_k: int | None = Field(default=None, ge=1, le=50, description="Maximum number of results")
    filters: dict[str, Any] = Field(default_factory=dict, description="defect-kb governance filters")
    dataset_id: str | None = Field(default=None, description="Optional dataset id for document RAG")
    search_mode: str | None = Field(default=None, description="embedding | fullText | mixed")
    use_query_extension: bool | None = Field(default=None, description="Enable LLM query extension")
    deep_rag: bool | None = Field(default=None, description="Enable iterative Deep RAG")


class KnowledgeSearchResponse(BaseModel):
    """Search response normalized for the AgentDemo frontend."""

    items: list[dict[str, Any]]
    trace: dict[str, Any] | None = None
    raw: dict[str, Any] | None = None


def _to_gateway_error(exc: Exception) -> HTTPException:
    if isinstance(exc, httpx.HTTPStatusError):
        status_code = exc.response.status_code
        try:
            detail = exc.response.json()
        except Exception:
            detail = exc.response.text
        return HTTPException(status_code=status_code, detail=detail)
    if isinstance(exc, httpx.RequestError):
        return HTTPException(status_code=503, detail=f"defect-kb service unavailable: {exc}")
    return HTTPException(status_code=500, detail=f"knowledge service error: {exc}")


@router.post("/search", response_model=KnowledgeSearchResponse)
async def search_knowledge(request: KnowledgeSearchRequest) -> KnowledgeSearchResponse:
    """Search defect-kb through the configured knowledge bridge."""

    try:
        response = await get_knowledge_client().search(
            request.query,
            top_k=request.top_k,
            filters=request.filters,
            dataset_id=request.dataset_id,
            search_mode=request.search_mode,
            use_query_extension=request.use_query_extension,
            deep_rag=request.deep_rag,
        )
    except Exception as exc:
        raise _to_gateway_error(exc) from exc

    return KnowledgeSearchResponse(items=response.items, trace=response.trace, raw=response.raw)


@router.get("/stats")
async def get_knowledge_stats() -> dict[str, Any]:
    """Return defect-kb stats for the governance dashboard."""

    try:
        return await get_knowledge_client().stats()
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.get("/lint")
async def get_knowledge_lint() -> dict[str, Any]:
    """Return defect-kb lint findings for the governance dashboard."""

    try:
        return await get_knowledge_client().lint()
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.get("/datasets")
async def list_knowledge_datasets() -> dict[str, Any]:
    """Return document RAG dataset summaries."""

    try:
        return await get_knowledge_client().datasets()
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


# --------------------------------------------------------------------------- #
# KB Registry — knowledge base instance CRUD
# --------------------------------------------------------------------------- #
class CreateKBRequest(BaseModel):
    type: Literal["general", "defect"] = "general"
    name: str = Field(..., min_length=1, max_length=50)
    avatar: str = ""
    description: str = ""
    config: dict[str, Any] = Field(default_factory=dict)


class UpdateKBRequest(BaseModel):
    name: str | None = None
    avatar: str | None = None
    description: str | None = None
    config: dict[str, Any] | None = None


class CreateCollectionRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    type: str = "text"
    text: str = ""
    link: str = ""
    file_id: str = ""
    tags: list[str] = Field(default_factory=list)
    training_type: str = "chunk"
    chunk_settings: dict[str, Any] = Field(default_factory=dict)


class UpdateCollectionRequest(BaseModel):
    name: str | None = None
    tags: list[str] | None = None
    forbid: bool | None = None
    chunk_settings: dict[str, Any] | None = None


class InsertDataRequest(BaseModel):
    q: str = Field(..., min_length=1)
    a: str = ""
    chunk_index: int = 0


class UpdateDataRequest(BaseModel):
    id: str
    q: str | None = None
    a: str | None = None


class SearchTestRequest(BaseModel):
    text: str = Field(..., min_length=1)
    searchMode: str = "mixed"
    similarity: float = 0.5
    limit: int = Field(default=10, ge=1, le=50)
    usingReRank: bool = False


@router.get("/kb/list")
async def list_knowledge_bases() -> list[dict[str, Any]]:
    try:
        result = await get_knowledge_client().kb_list()
        # _decode_json wraps list responses in {"data": [...]}; unwrap it
        if isinstance(result, dict) and "data" in result and isinstance(result["data"], list):
            return result["data"]
        if isinstance(result, list):
            return result
        return []
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/create")
async def create_knowledge_base(req: CreateKBRequest) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_create(req.model_dump())
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/{kb_id}/update")
async def update_knowledge_base(kb_id: str, req: UpdateKBRequest) -> dict[str, Any]:
    try:
        payload = {k: v for k, v in req.model_dump().items() if v is not None}
        return await get_knowledge_client().kb_update(kb_id, payload)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.delete("/kb/{kb_id}")
async def delete_knowledge_base(kb_id: str) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_delete(kb_id)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.get("/kb/{kb_id}")
async def get_knowledge_base(kb_id: str) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_detail(kb_id)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


# -- Collections --
@router.get("/kb/{kb_id}/collections")
async def list_kb_collections(
    kb_id: str,
    search_key: str = "",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_collections(
            kb_id, search_key=search_key, page=page, page_size=page_size)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/{kb_id}/collections")
async def create_kb_collection(kb_id: str, req: CreateCollectionRequest) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_collection_create(kb_id, req.model_dump())
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/{kb_id}/collections/file")
async def create_kb_collection_from_file(kb_id: str, req: CreateCollectionRequest) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_collection_create_file(kb_id, req.model_dump())
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/{kb_id}/collections/link")
async def create_kb_collection_from_link(kb_id: str, req: CreateCollectionRequest) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_collection_create_link(kb_id, req.model_dump())
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/{kb_id}/collections/template")
async def create_kb_collection_from_template(kb_id: str, req: CreateCollectionRequest) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_collection_create_template(kb_id, req.model_dump())
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.get("/kb/{kb_id}/collections/{col_id}")
async def get_kb_collection(kb_id: str, col_id: str) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_collection_detail(kb_id, col_id)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/{kb_id}/collections/{col_id}/update")
async def update_kb_collection(kb_id: str, col_id: str,
                                req: UpdateCollectionRequest) -> dict[str, Any]:
    try:
        payload = {k: v for k, v in req.model_dump().items() if v is not None}
        return await get_knowledge_client().kb_collection_update(kb_id, col_id, payload)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/{kb_id}/collections/{col_id}/delete")
async def delete_kb_collection(kb_id: str, col_id: str) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_collection_delete(kb_id, col_id)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/{kb_id}/collections/{col_id}/retrain")
async def retrain_kb_collection(kb_id: str, col_id: str,
                                 body: dict[str, Any] = {}) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_collection_retrain(kb_id, col_id, body)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/{kb_id}/collections/{col_id}/read")
async def read_kb_collection(kb_id: str, col_id: str) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_collection_read(kb_id, col_id)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/{kb_id}/collections/{col_id}/export")
async def export_kb_collection(kb_id: str, col_id: str) -> str:
    try:
        return await get_knowledge_client().kb_collection_export(kb_id, col_id)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


# -- Data --
@router.get("/kb/{kb_id}/collections/{col_id}/data")
async def list_kb_data(
    kb_id: str, col_id: str,
    search_key: str = "",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=100),
) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_data_list(
            kb_id, col_id, search_key=search_key, page=page, page_size=page_size)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/{kb_id}/collections/{col_id}/data")
async def insert_kb_data(kb_id: str, col_id: str,
                          req: InsertDataRequest) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_data_insert(kb_id, col_id, req.model_dump())
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/{kb_id}/collections/{col_id}/data/update")
async def update_kb_data(kb_id: str, col_id: str,
                          req: UpdateDataRequest) -> dict[str, Any]:
    try:
        payload = {k: v for k, v in req.model_dump().items() if v is not None}
        return await get_knowledge_client().kb_data_update(kb_id, col_id, payload)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/{kb_id}/collections/{col_id}/data/delete")
async def delete_kb_data(kb_id: str, col_id: str,
                          body: dict[str, Any] = {}) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_data_delete(kb_id, col_id, body.get("id", ""))
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.get("/kb/{kb_id}/collections/{col_id}/data/{data_id}")
async def get_kb_data(kb_id: str, col_id: str, data_id: str) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_data_detail(kb_id, col_id, data_id)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


# -- File --
@router.post("/kb/{kb_id}/file/upload")
async def upload_kb_file(kb_id: str,
                          body: dict[str, Any] = {}) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_file_upload(
            kb_id, body.get("filename", "upload.txt"), body.get("content", ""))
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.post("/kb/{kb_id}/file/preview")
async def preview_kb_file(kb_id: str,
                           body: dict[str, Any] = {}) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_file_preview(kb_id, body)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


# -- Training --
@router.post("/kb/{kb_id}/training/rebuild-embedding")
async def rebuild_kb_embedding(kb_id: str,
                                body: dict[str, Any] = {}) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_rebuild_embedding(kb_id, body)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


@router.get("/kb/{kb_id}/training/queue")
async def get_kb_training_queue(kb_id: str) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_training_queue(kb_id)
    except Exception as exc:
        raise _to_gateway_error(exc) from exc


# -- Search Test --
@router.post("/kb/{kb_id}/search-test")
async def kb_search_test(kb_id: str, req: SearchTestRequest) -> dict[str, Any]:
    try:
        return await get_knowledge_client().kb_search_test(kb_id, req.model_dump())
    except Exception as exc:
        raise _to_gateway_error(exc) from exc
