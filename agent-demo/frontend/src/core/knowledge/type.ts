export type KBType = "general" | "defect";

export interface ChunkSettings {
  training_type?: string;
  chunk_size?: number;
  overlap?: number;
  chunk_split_mode?: string;
}

export interface KBConfig {
  vector_model?: string;
  agent_model?: string;
  vlm_model?: string;
  chunk_settings?: ChunkSettings;
}

export interface KnowledgeBase {
  id: string;
  type: KBType;
  name: string;
  avatar: string;
  description: string;
  created_at: string;
  updated_at: string;
  config?: KBConfig;
  stats?: {
    total_collections: number;
    total_chunks: number;
  };
}

export interface CreateKBRequest {
  type: KBType;
  name: string;
  avatar?: string;
  description?: string;
  config?: KBConfig;
}

export interface UpdateKBRequest {
  name?: string;
  avatar?: string;
  description?: string;
  config?: KBConfig;
}

export interface KBCollection {
  id: string;
  kb_id: string;
  name: string;
  type: string;
  tags: string[];
  forbid: boolean;
  data_count: number;
  status: string;
  training_type: string;
  chunk_settings?: ChunkSettings;
  raw_text_length: number;
  created_at: string;
  updated_at: string;
  source_text?: string;
  raw_link?: string;
  file_id?: string;
}

export interface CreateCollectionRequest {
  name: string;
  type?: string;
  text?: string;
  link?: string;
  file_id?: string;
  tags?: string[];
  training_type?: string;
  chunk_settings?: ChunkSettings;
}

export interface UpdateCollectionRequest {
  name?: string;
  tags?: string[];
  forbid?: boolean;
  chunk_settings?: ChunkSettings;
}

export interface KBData {
  id: string;
  kb_id: string;
  collection_id: string;
  q: string;
  a: string;
  chunk_index: number;
  indexes: KBDataIndex[];
  created_at: string;
}

export interface KBDataIndex {
  type?: string;
  dataId?: string;
  text?: string;
}

export interface InsertDataRequest {
  q: string;
  a?: string;
  chunk_index?: number;
}

export interface UpdateDataRequest {
  id: string;
  q?: string;
  a?: string;
}

export interface SearchTestRequest {
  text: string;
  searchMode?: "embedding" | "fullText" | "mixed";
  similarity?: number;
  limit?: number;
  usingReRank?: boolean;
}

export interface SearchTestResult {
  id: string;
  text: string;
  score: number;
  metadata: Record<string, unknown>;
}

export interface SearchTestResponse {
  status: string;
  results: SearchTestResult[];
  total: number;
}

export interface PaginatedResponse<T> {
  total: number;
  page: number;
  page_size: number;
  list: T[];
}

// Keep existing types for backward compatibility (defect-kb)
export interface KnowledgeStats {
  total?: number;
  cards?: number;
  maturity?: Record<string, number>;
  [key: string]: unknown;
}

export interface KnowledgeLint {
  declared_contradictions?: unknown[];
  integrity_issues?: unknown[];
  near_duplicates?: unknown[];
  findings?: unknown[];
  [key: string]: unknown;
}

export interface KnowledgeSearchResult {
  id?: string;
  title?: string;
  summary?: string;
  score?: number;
  maturity?: string;
  layer?: string;
  kind?: string;
  collection?: string;
  [key: string]: unknown;
}

export interface KnowledgeSearchResponse {
  items: KnowledgeSearchResult[];
  trace?: Record<string, unknown> | null;
  raw?: Record<string, unknown> | null;
}

export interface KnowledgeDatasetCollection {
  id: string;
  name: string;
  chunks: number;
}

export interface KnowledgeDataset {
  id: string;
  name: string;
  chunks: number;
  kinds?: Record<string, number>;
  collections: KnowledgeDatasetCollection[];
}

export interface KnowledgeDatasetsResponse {
  datasets: KnowledgeDataset[];
}

export interface KnowledgeSearchRequest {
  query: string;
  top_k?: number;
  filters?: Record<string, unknown>;
  dataset_id?: string;
  search_mode?: "embedding" | "fullText" | "mixed";
  use_query_extension?: boolean;
  deep_rag?: boolean;
}

// --- Import types ---
export type ImportSource = "fileLocal" | "fileLink" | "fileCustom";

export interface ImportSourceItem {
  id: string;
  sourceName: string;
  file?: File;
  dbFileId?: string;
  link?: string;
  rawText?: string;
  status: "waiting" | "creating" | "finish" | "error";
  errorMsg?: string;
}

export interface ImportChunkSettings {
  training_type?: string;
  chunk_size?: number;
  overlap?: number;
  chunk_split_mode?: string;
}

export interface FilePreviewChunk {
  chunk_index: number;
  q: string;
  a?: string;
}

export interface FilePreviewResponse {
  status: string;
  chunks: FilePreviewChunk[];
  total_chunks: number;
}

export interface TemplateImportRequest {
  name?: string;
  file_id: string;
  type?: string;
  tags?: string[];
}
