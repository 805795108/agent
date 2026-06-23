from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import httpx

from agent_demo.config.knowledge_config import KnowledgeConfig, get_knowledge_config


@dataclass(frozen=True)
class KnowledgeSearchResponse:
    """Normalized response returned by defect-kb search endpoints."""

    items: list[dict[str, Any]]
    trace: dict[str, Any] | None = None
    raw: dict[str, Any] | None = None


class KnowledgeClient:
    """Async HTTP client for the standalone defect-kb service."""

    def __init__(
        self,
        *,
        service_url: str,
        timeout: float = 30.0,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.service_url = service_url.rstrip("/")
        self.timeout = timeout
        self._http_client = http_client

    @classmethod
    def from_config(cls, config: KnowledgeConfig | None = None) -> "KnowledgeClient":
        config = config or get_knowledge_config()
        return cls(service_url=config.service_url, timeout=config.timeout)

    async def search(
        self,
        query: str,
        *,
        top_k: int | None = None,
        filters: Mapping[str, Any] | None = None,
        hybrid: bool | None = None,
        rerank: bool | None = None,
        min_similarity: float | None = None,
        semantic_weight: float | None = None,
        keyword_weight: float | None = None,
        dataset_id: str | None = None,
        search_mode: str | None = None,
        use_query_extension: bool | None = None,
        deep_rag: bool | None = None,
    ) -> KnowledgeSearchResponse:
        config = get_knowledge_config()
        search_config = config.search
        payload: dict[str, Any] = {
            "query": query,
            "top_k": top_k if top_k is not None else search_config.top_k,
            "hybrid": hybrid if hybrid is not None else search_config.hybrid,
            "rerank": rerank if rerank is not None else search_config.rerank,
            "min_similarity": min_similarity if min_similarity is not None else search_config.min_similarity,
            "semantic_weight": semantic_weight if semantic_weight is not None else search_config.semantic_weight,
            "keyword_weight": keyword_weight if keyword_weight is not None else search_config.keyword_weight,
            "filters": dict(filters or {}),
        }
        if dataset_id:
            payload["dataset_id"] = dataset_id
        if search_mode:
            payload["search_mode"] = search_mode
        if use_query_extension is not None:
            payload["query_extension"] = use_query_extension
        if deep_rag is not None:
            payload["deep_rag"] = deep_rag
        data = await self._post_json("/search", payload)
        items = data.get("items") or data.get("results") or data.get("cards") or []
        if not isinstance(items, list):
            items = []
        trace = data.get("trace") if isinstance(data.get("trace"), dict) else None
        return KnowledgeSearchResponse(items=items, trace=trace, raw=data)

    async def stats(self) -> dict[str, Any]:
        return await self._get_json("/stats")

    async def lint(self) -> dict[str, Any]:
        return await self._get_json("/lint")

    async def hook(self, stage: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        body = {"stage": stage, **dict(payload)}
        return await self._post_json("/hook", body)

    async def ingest(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        return await self._post_json("/docs/ingest", dict(payload))

    async def datasets(self) -> dict[str, Any]:
        return await self._get_json("/datasets")

    async def quick(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        return await self._post_json("/quick", dict(payload))

    # -- KB Registry --
    async def kb_list(self) -> dict[str, Any]:
        return await self._get_json("/kb/list")

    async def kb_create(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        return await self._post_json("/kb/create", dict(payload))

    async def kb_update(self, kb_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/update", dict(payload))

    async def kb_delete(self, kb_id: str) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/delete", {})

    async def kb_detail(self, kb_id: str) -> dict[str, Any]:
        return await self._get_json(f"/kb/{kb_id}/detail")

    # -- Collections --
    async def kb_collections(self, kb_id: str, *, search_key: str = "",
                             page: int = 1, page_size: int = 20) -> dict[str, Any]:
        params = f"?search_key={search_key}&page={page}&page_size={page_size}"
        return await self._get_json(f"/kb/{kb_id}/collections{params}")

    async def kb_collection_create(self, kb_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/collections", dict(payload))

    async def kb_collection_create_file(self, kb_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/collections/file", dict(payload))

    async def kb_collection_create_link(self, kb_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/collections/link", dict(payload))

    async def kb_collection_create_template(self, kb_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/collections/template", dict(payload))

    async def kb_collection_retrain(self, kb_id: str, col_id: str,
                                     payload: Mapping[str, Any]) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/collections/{col_id}/retrain", dict(payload))

    async def kb_collection_detail(self, kb_id: str, col_id: str) -> dict[str, Any]:
        return await self._get_json(f"/kb/{kb_id}/collections/{col_id}")

    async def kb_collection_update(self, kb_id: str, col_id: str,
                                    payload: Mapping[str, Any]) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/collections/{col_id}/update", dict(payload))

    async def kb_collection_delete(self, kb_id: str, col_id: str) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/collections/{col_id}/delete", {})

    async def kb_collection_read(self, kb_id: str, col_id: str) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/collections/{col_id}/read", {})

    async def kb_collection_export(self, kb_id: str, col_id: str) -> str:
        response = await self._request("POST", f"{self.service_url}/kb/{kb_id}/collections/{col_id}/export",
                                        json={})
        return response.text

    # -- Data --
    async def kb_data_list(self, kb_id: str, col_id: str, *, search_key: str = "",
                           page: int = 1, page_size: int = 15) -> dict[str, Any]:
        params = f"?search_key={search_key}&page={page}&page_size={page_size}"
        return await self._get_json(f"/kb/{kb_id}/collections/{col_id}/data{params}")

    async def kb_data_insert(self, kb_id: str, col_id: str,
                              payload: Mapping[str, Any]) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/collections/{col_id}/data", dict(payload))

    async def kb_data_update(self, kb_id: str, col_id: str,
                              payload: Mapping[str, Any]) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/collections/{col_id}/data/update", dict(payload))

    async def kb_data_delete(self, kb_id: str, col_id: str, data_id: str) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/collections/{col_id}/data/delete",
                                      {"id": data_id})

    async def kb_data_detail(self, kb_id: str, col_id: str, data_id: str) -> dict[str, Any]:
        return await self._get_json(f"/kb/{kb_id}/collections/{col_id}/data/{data_id}")

    # -- File --
    async def kb_file_upload(self, kb_id: str, filename: str,
                              content: str) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/file/upload",
                                      {"filename": filename, "content": content})

    async def kb_file_preview(self, kb_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/file/preview", dict(payload))

    # -- Training --
    async def kb_rebuild_embedding(self, kb_id: str,
                                    payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/training/rebuild-embedding",
                                      dict(payload or {}))

    async def kb_training_queue(self, kb_id: str) -> dict[str, Any]:
        return await self._get_json(f"/kb/{kb_id}/training/queue")

    # -- Search Test --
    async def kb_search_test(self, kb_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        return await self._post_json(f"/kb/{kb_id}/search-test", dict(payload))

    async def _get_json(self, path: str) -> dict[str, Any]:
        response = await self._request("GET", path)
        return self._decode_json(response)

    async def _post_json(self, path: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        response = await self._request("POST", path, json=dict(payload))
        return self._decode_json(response)

    async def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        url = f"{self.service_url}{path}"
        if self._http_client is not None:
            response = await self._http_client.request(method, url, **kwargs)
        else:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.request(method, url, **kwargs)
        response.raise_for_status()
        return response

    @staticmethod
    def _decode_json(response: httpx.Response) -> dict[str, Any]:
        data = response.json()
        return data if isinstance(data, dict) else {"data": data}


def get_knowledge_client(config: KnowledgeConfig | None = None) -> KnowledgeClient:
    """Create a knowledge client from the active bridge configuration."""

    return KnowledgeClient.from_config(config)
