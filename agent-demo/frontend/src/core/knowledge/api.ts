import { fetch } from "@/core/api/fetcher";
import { getBackendBaseURL } from "@/core/config";

import type {
  CreateKBRequest,
  CreateCollectionRequest,
  InsertDataRequest,
  KnowledgeLint,
  KnowledgeDatasetsResponse,
  KnowledgeSearchRequest,
  KnowledgeSearchResponse,
  KnowledgeStats,
  KBCollection,
  KBData,
  KnowledgeBase,
  PaginatedResponse,
  SearchTestRequest,
  SearchTestResponse,
  UpdateCollectionRequest,
  UpdateDataRequest,
  UpdateKBRequest,
} from "./type";

const baseURL = () => `${getBackendBaseURL()}/api/knowledge`;

// Helper to unwrap backend response (backend wraps arrays in {data: [...]})
async function unwrap<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`HTTP ${response.status}: ${errorText}`);
  }
  const result = await response.json();
  if (Array.isArray(result)) return result as T;
  if (result && typeof result === "object" && "data" in result) return result.data as T;
  return result as T;
}

// -- Existing defect-kb APIs --
export async function loadKnowledgeStats(): Promise<KnowledgeStats> {
  const response = await fetch(`${baseURL()}/stats`);
  return response.json();
}

export async function loadKnowledgeLint(): Promise<KnowledgeLint> {
  const response = await fetch(`${baseURL()}/lint`);
  return response.json();
}

export async function loadKnowledgeDatasets(): Promise<KnowledgeDatasetsResponse> {
  const response = await fetch(`${baseURL()}/datasets`);
  return response.json();
}

export async function searchKnowledge(
  request: KnowledgeSearchRequest,
): Promise<KnowledgeSearchResponse> {
  const response = await fetch(`${baseURL()}/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  return response.json();
}

// -- KB Registry APIs --
export async function loadKnowledgeBases(): Promise<KnowledgeBase[]> {
  const response = await fetch(`${baseURL()}/kb/list`);
  return unwrap<KnowledgeBase[]>(response);
}

export async function createKnowledgeBase(req: CreateKBRequest): Promise<KnowledgeBase> {
  const response = await fetch(`${baseURL()}/kb/create`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  return response.json();
}

export async function updateKnowledgeBase(
  kbId: string,
  req: UpdateKBRequest,
): Promise<KnowledgeBase> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/update`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  return response.json();
}

export async function deleteKnowledgeBase(kbId: string): Promise<{ status: string }> {
  const response = await fetch(`${baseURL()}/kb/${kbId}`, { method: "DELETE" });
  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`HTTP ${response.status}: ${errorText}`);
  }
  const result = await response.json();
  if (result.status === "error") {
    throw new Error(result.message || "删除失败");
  }
  return result;
}

export async function loadKnowledgeBaseDetail(kbId: string): Promise<KnowledgeBase> {
  const response = await fetch(`${baseURL()}/kb/${kbId}`);
  return unwrap<KnowledgeBase>(response);
}

// -- Collection APIs --
export async function loadKBCollections(
  kbId: string,
  params?: { search_key?: string; page?: number; page_size?: number },
): Promise<PaginatedResponse<KBCollection>> {
  const qs = new URLSearchParams();
  if (params?.search_key) qs.set("search_key", params.search_key);
  if (params?.page) qs.set("page", String(params.page));
  if (params?.page_size) qs.set("page_size", String(params.page_size));
  const url = `${baseURL()}/kb/${kbId}/collections${qs.toString() ? `?${qs}` : ""}`;
  const response = await fetch(url);
  return unwrap<PaginatedResponse<KBCollection>>(response);
}

export async function createKBCollection(
  kbId: string,
  req: CreateCollectionRequest,
): Promise<KBCollection> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/collections`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  return response.json();
}

export async function createKBCollectionFromFile(
  kbId: string,
  req: CreateCollectionRequest,
): Promise<KBCollection> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/collections/file`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  return response.json();
}

export async function createKBCollectionFromLink(
  kbId: string,
  req: CreateCollectionRequest,
): Promise<KBCollection> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/collections/link`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  return response.json();
}

export async function loadKBCollectionDetail(
  kbId: string,
  colId: string,
): Promise<KBCollection> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/collections/${colId}`);
  return unwrap<KBCollection>(response);
}

export async function updateKBCollection(
  kbId: string,
  colId: string,
  req: UpdateCollectionRequest,
): Promise<KBCollection> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/collections/${colId}/update`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  return response.json();
}

export async function deleteKBCollection(
  kbId: string,
  colId: string,
): Promise<{ status: string }> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/collections/${colId}/delete`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({}),
  });
  return response.json();
}

export async function retrainKBCollection(
  kbId: string,
  colId: string,
  chunkSettings?: Record<string, unknown>,
): Promise<{ status: string }> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/collections/${colId}/retrain`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(chunkSettings ? { chunk_settings: chunkSettings } : {}),
  });
  return response.json();
}

export async function readKBCollection(
  kbId: string,
  colId: string,
): Promise<{ status: string; content?: string; url?: string; name?: string }> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/collections/${colId}/read`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({}),
  });
  return response.json();
}

// -- Data APIs --
export async function loadKBData(
  kbId: string,
  colId: string,
  params?: { search_key?: string; page?: number; page_size?: number },
): Promise<PaginatedResponse<KBData>> {
  const qs = new URLSearchParams();
  if (params?.search_key) qs.set("search_key", params.search_key);
  if (params?.page) qs.set("page", String(params.page));
  if (params?.page_size) qs.set("page_size", String(params.page_size));
  const url = `${baseURL()}/kb/${kbId}/collections/${colId}/data${qs.toString() ? `?${qs}` : ""}`;
  const response = await fetch(url);
  return unwrap<PaginatedResponse<KBData>>(response);
}

export async function insertKBData(
  kbId: string,
  colId: string,
  req: InsertDataRequest,
): Promise<KBData> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/collections/${colId}/data`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  return response.json();
}

export async function updateKBData(
  kbId: string,
  colId: string,
  req: UpdateDataRequest,
): Promise<KBData> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/collections/${colId}/data/update`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  return response.json();
}

export async function deleteKBData(
  kbId: string,
  colId: string,
  dataId: string,
): Promise<{ status: string }> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/collections/${colId}/data/delete`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ id: dataId }),
  });
  return response.json();
}

export async function loadKBDataDetail(
  kbId: string,
  colId: string,
  dataId: string,
): Promise<KBData> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/collections/${colId}/data/${dataId}`);
  return unwrap<KBData>(response);
}

// -- File APIs --
export async function uploadKBFile(
  kbId: string,
  filename: string,
  content: string,
): Promise<{ status: string; file_id: string; filename: string; size: number }> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/file/upload`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ filename, content }),
  });
  return response.json();
}

export async function previewKBFile(
  kbId: string,
  fileId: string,
  chunkSize = 1000,
  overlap = 120,
): Promise<{ status: string; chunks: { chunk_index: number; q: string }[]; total_chunks: number }> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/file/preview`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ file_id: fileId, chunk_size: chunkSize, overlap }),
  });
  return response.json();
}

// -- Training APIs --
export async function rebuildKBEmbedding(
  kbId: string,
): Promise<{ status: string; indexed: number }> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/training/rebuild-embedding`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({}),
  });
  return response.json();
}

export async function loadKBTrainingQueue(
  kbId: string,
): Promise<{ status: string; queue: unknown[] }> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/training/queue`);
  return response.json();
}

// -- Search Test API --
export async function kbSearchTest(
  kbId: string,
  req: SearchTestRequest,
): Promise<SearchTestResponse> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/search-test`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  return response.json();
}

// -- Template Import API --
export async function createKBCollectionFromTemplate(
  kbId: string,
  req: { name?: string; file_id: string; type?: string; tags?: string[] },
): Promise<KBCollection> {
  const response = await fetch(`${baseURL()}/kb/${kbId}/collections/template`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  return response.json();
}
