import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  createKnowledgeBase,
  createKBCollection,
  createKBCollectionFromFile,
  createKBCollectionFromLink,
  createKBCollectionFromTemplate,
  deleteKBCollection,
  deleteKBData,
  deleteKnowledgeBase,
  insertKBData,
  kbSearchTest,
  loadKBCollectionDetail,
  loadKBCollections,
  loadKBData,
  loadKBDataDetail,
  loadKnowledgeBaseDetail,
  loadKnowledgeBases,
  loadKnowledgeDatasets,
  loadKnowledgeLint,
  loadKnowledgeStats,
  rebuildKBEmbedding,
  retrainKBCollection,
  searchKnowledge,
  updateKBCollection,
  updateKBData,
  updateKnowledgeBase,
} from "./api";
import type {
  CreateCollectionRequest,
  CreateKBRequest,
  InsertDataRequest,
  SearchTestRequest,
  UpdateCollectionRequest,
  UpdateDataRequest,
  UpdateKBRequest,
} from "./type";

// -- Existing defect-kb hooks --
export function useKnowledgeStats() {
  return useQuery({
    queryKey: ["knowledge", "stats"],
    queryFn: loadKnowledgeStats,
  });
}

export function useKnowledgeLint() {
  return useQuery({
    queryKey: ["knowledge", "lint"],
    queryFn: loadKnowledgeLint,
  });
}

export function useKnowledgeDatasets() {
  return useQuery({
    queryKey: ["knowledge", "datasets"],
    queryFn: loadKnowledgeDatasets,
  });
}

export function useKnowledgeSearch() {
  return useMutation({
    mutationFn: searchKnowledge,
  });
}

// -- KB Registry hooks --
export function useKnowledgeBases() {
  return useQuery({
    queryKey: ["knowledge", "kb", "list"],
    queryFn: loadKnowledgeBases,
  });
}

export function useKnowledgeBaseDetail(kbId: string) {
  return useQuery({
    queryKey: ["knowledge", "kb", kbId],
    queryFn: () => loadKnowledgeBaseDetail(kbId),
    enabled: !!kbId,
  });
}

export function useCreateKB() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: createKnowledgeBase,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["knowledge", "kb"] }),
  });
}

export function useUpdateKB() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ kbId, ...req }: { kbId: string } & UpdateKBRequest) =>
      updateKnowledgeBase(kbId, req),
    onSuccess: (_, { kbId }) => {
      qc.invalidateQueries({ queryKey: ["knowledge", "kb"] });
      qc.invalidateQueries({ queryKey: ["knowledge", "kb", kbId] });
    },
  });
}

export function useDeleteKB() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: deleteKnowledgeBase,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["knowledge", "kb"] }),
  });
}

// -- Collection hooks --
export function useKBCollections(
  kbId: string,
  params?: { search_key?: string; page?: number; page_size?: number },
) {
  return useQuery({
    queryKey: ["knowledge", "kb", kbId, "collections", params],
    queryFn: () => loadKBCollections(kbId, params),
    enabled: !!kbId,
  });
}

export function useKBCollectionDetail(kbId: string, colId: string) {
  return useQuery({
    queryKey: ["knowledge", "kb", kbId, "collections", colId],
    queryFn: () => loadKBCollectionDetail(kbId, colId),
    enabled: !!kbId && !!colId,
  });
}

export function useCreateKBCollection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ kbId, ...req }: { kbId: string } & CreateCollectionRequest) =>
      createKBCollection(kbId, req),
    onSuccess: (_, { kbId }) =>
      qc.invalidateQueries({ queryKey: ["knowledge", "kb", kbId, "collections"] }),
  });
}

export function useCreateKBCollectionFromFile() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ kbId, ...req }: { kbId: string } & CreateCollectionRequest) =>
      createKBCollectionFromFile(kbId, req),
    onSuccess: (_, { kbId }) =>
      qc.invalidateQueries({ queryKey: ["knowledge", "kb", kbId, "collections"] }),
  });
}

export function useCreateKBCollectionFromLink() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ kbId, ...req }: { kbId: string } & CreateCollectionRequest) =>
      createKBCollectionFromLink(kbId, req),
    onSuccess: (_, { kbId }) =>
      qc.invalidateQueries({ queryKey: ["knowledge", "kb", kbId, "collections"] }),
  });
}

export function useUpdateKBCollection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      kbId,
      colId,
      ...req
    }: { kbId: string; colId: string } & UpdateCollectionRequest) =>
      updateKBCollection(kbId, colId, req),
    onSuccess: (_, { kbId }) =>
      qc.invalidateQueries({ queryKey: ["knowledge", "kb", kbId, "collections"] }),
  });
}

export function useDeleteKBCollection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ kbId, colId }: { kbId: string; colId: string }) =>
      deleteKBCollection(kbId, colId),
    onSuccess: (_, { kbId }) =>
      qc.invalidateQueries({ queryKey: ["knowledge", "kb", kbId, "collections"] }),
  });
}

export function useRetrainKBCollection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      kbId,
      colId,
      chunkSettings,
    }: { kbId: string; colId: string; chunkSettings?: Record<string, unknown> }) =>
      retrainKBCollection(kbId, colId, chunkSettings),
    onSuccess: (_, { kbId, colId }) => {
      qc.invalidateQueries({ queryKey: ["knowledge", "kb", kbId, "collections"] });
      qc.invalidateQueries({ queryKey: ["knowledge", "kb", kbId, "collections", colId, "data"] });
    },
  });
}

// -- Data hooks --
export function useKBData(
  kbId: string,
  colId: string,
  params?: { search_key?: string; page?: number; page_size?: number },
) {
  return useQuery({
    queryKey: ["knowledge", "kb", kbId, "collections", colId, "data", params],
    queryFn: () => loadKBData(kbId, colId, params),
    enabled: !!kbId && !!colId,
  });
}

export function useKBDataDetail(kbId: string, colId: string, dataId: string) {
  return useQuery({
    queryKey: ["knowledge", "kb", kbId, "collections", colId, "data", dataId],
    queryFn: () => loadKBDataDetail(kbId, colId, dataId),
    enabled: !!kbId && !!colId && !!dataId,
  });
}

export function useInsertKBData() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      kbId,
      colId,
      ...req
    }: { kbId: string; colId: string } & InsertDataRequest) =>
      insertKBData(kbId, colId, req),
    onSuccess: (_, { kbId, colId }) =>
      qc.invalidateQueries({ queryKey: ["knowledge", "kb", kbId, "collections", colId, "data"] }),
  });
}

export function useUpdateKBData() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      kbId,
      colId,
      ...req
    }: { kbId: string; colId: string } & UpdateDataRequest) =>
      updateKBData(kbId, colId, req),
    onSuccess: (_, { kbId, colId }) =>
      qc.invalidateQueries({ queryKey: ["knowledge", "kb", kbId, "collections", colId, "data"] }),
  });
}

export function useDeleteKBData() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      kbId,
      colId,
      dataId,
    }: { kbId: string; colId: string; dataId: string }) =>
      deleteKBData(kbId, colId, dataId),
    onSuccess: (_, { kbId, colId }) =>
      qc.invalidateQueries({ queryKey: ["knowledge", "kb", kbId, "collections", colId, "data"] }),
  });
}

// -- Training hooks --
export function useRebuildKBEmbedding() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (kbId: string) => rebuildKBEmbedding(kbId),
    onSuccess: (_, kbId) =>
      qc.invalidateQueries({ queryKey: ["knowledge", "kb", kbId] }),
  });
}

// -- Search Test hook --
export function useKBSearchTest() {
  return useMutation({
    mutationFn: ({ kbId, ...req }: { kbId: string } & SearchTestRequest) =>
      kbSearchTest(kbId, req),
  });
}

// -- Template Import hook --
export function useCreateKBCollectionFromTemplate() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      kbId,
      ...req
    }: { kbId: string; name?: string; file_id: string; type?: string; tags?: string[] }) =>
      createKBCollectionFromTemplate(kbId, req),
    onSuccess: (_, { kbId }) =>
      qc.invalidateQueries({ queryKey: ["knowledge", "kb", kbId, "collections"] }),
  });
}
