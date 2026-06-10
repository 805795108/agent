"use client";

import { AlertTriangleIcon, DatabaseIcon, FileTextIcon, GitBranchIcon, SearchIcon, ShieldCheckIcon } from "lucide-react";
import { useState } from "react";

import {
  useKnowledgeLint,
  useKnowledgeDatasets,
  useKnowledgeSearch,
  useKnowledgeStats,
} from "@/core/knowledge";

function countLint(lint: Record<string, unknown> | undefined) {
  if (!lint) return 0;
  return (
    (Array.isArray(lint.declared_contradictions) ? lint.declared_contradictions.length : 0) +
    (Array.isArray(lint.integrity_issues) ? lint.integrity_issues.length : 0) +
    (Array.isArray(lint.near_duplicates) ? lint.near_duplicates.length : 0) +
    (Array.isArray(lint.findings) ? lint.findings.length : 0)
  );
}

function formatJSON(value: unknown) {
  return JSON.stringify(value ?? {}, null, 2);
}

export function KnowledgeWorkspace() {
  const [query, setQuery] = useState("");
  const [selectedDataset, setSelectedDataset] = useState<string>("");
  const [useQueryExtension, setUseQueryExtension] = useState(true);
  const [useDeepRag, setUseDeepRag] = useState(false);
  const stats = useKnowledgeStats();
  const lint = useKnowledgeLint();
  const datasets = useKnowledgeDatasets();
  const search = useKnowledgeSearch();
  const totalCards = stats.data?.total ?? stats.data?.cards ?? 0;
  const lintCount = countLint(lint.data);
  const datasetList = datasets.data?.datasets ?? [];

  return (
    <main className="min-h-screen bg-background px-6 py-6 text-foreground">
      <div className="mx-auto flex max-w-6xl flex-col gap-6">
        <section className="rounded-2xl border border-border bg-card p-6 shadow-sm">
          <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
            <div>
              <p className="text-primary text-sm font-semibold">通用文档 RAG 知识库</p>
              <h1 className="mt-1 text-3xl font-semibold tracking-tight">
                数据集、检索与治理工作台
              </h1>
              <p className="text-muted-foreground mt-2 max-w-3xl text-sm">
                面向 AgentDemo 的 FastGPT 风格运营界面：数据集管理、chunk 检索测试、
                query extension / Deep RAG 和 defect-kb 治理指标。
              </p>
            </div>
            <div className="rounded-full bg-primary/10 px-4 py-2 text-sm font-medium text-primary">
              HTTP 桥接：KB Service
            </div>
          </div>
        </section>

        <section className="grid gap-4 md:grid-cols-3">
          <div className="rounded-xl border border-border bg-card p-5 shadow-sm">
            <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
              <ShieldCheckIcon className="size-4 text-primary" />
              卡片总数
            </div>
            <div className="mt-3 text-3xl font-semibold">{String(totalCards)}</div>
          </div>
          <div className="rounded-xl border border-border bg-card p-5 shadow-sm">
            <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
              <AlertTriangleIcon className="size-4 text-destructive" />
              Lint 发现
            </div>
            <div className="mt-3 text-3xl font-semibold">{lintCount}</div>
          </div>
          <div className="rounded-xl border border-border bg-card p-5 shadow-sm">
            <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
              <GitBranchIcon className="size-4 text-primary" />
              成熟度
            </div>
            <pre className="mt-3 overflow-auto text-xs text-muted-foreground">
              {formatJSON(stats.data?.maturity)}
            </pre>
          </div>
        </section>

        <section className="grid gap-4 lg:grid-cols-[0.8fr_1.1fr_0.9fr]">
          <div className="rounded-xl border border-border bg-card p-5 shadow-sm">
            <div className="flex items-center gap-2">
              <DatabaseIcon className="size-5 text-primary" />
              <h2 className="text-lg font-semibold">数据集</h2>
            </div>
            <div className="mt-4 space-y-3">
              <button
                type="button"
                onClick={() => setSelectedDataset("")}
                className={`w-full rounded-lg border px-3 py-2 text-left text-sm ${selectedDataset === "" ? "border-primary bg-primary/10 text-primary" : "border-border bg-muted/30"}`}
              >
                <div className="font-medium">治理卡片库</div>
                <div className="text-xs text-muted-foreground">defect-card fallback</div>
              </button>
              {datasetList.map((dataset) => (
                <button
                  key={dataset.id}
                  type="button"
                  onClick={() => setSelectedDataset(dataset.id)}
                  className={`w-full rounded-lg border px-3 py-2 text-left text-sm ${selectedDataset === dataset.id ? "border-primary bg-primary/10 text-primary" : "border-border bg-muted/30"}`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium">{dataset.name}</span>
                    <span className="text-xs">{dataset.chunks} chunks</span>
                  </div>
                  <div className="mt-2 space-y-1 text-xs text-muted-foreground">
                    {dataset.collections.map((collection) => (
                      <div key={collection.id} className="flex items-center gap-1">
                        <FileTextIcon className="size-3" />
                        {collection.name} · {collection.chunks}
                      </div>
                    ))}
                  </div>
                </button>
              ))}
              {datasets.isError && (
                <p className="text-sm text-destructive">数据集列表不可用，请检查 KB Service。</p>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-border bg-card p-5 shadow-sm">
            <div className="flex items-center gap-2">
              <SearchIcon className="size-5 text-primary" />
              <h2 className="text-lg font-semibold">检索测试</h2>
            </div>
            <div className="mt-3 flex flex-wrap gap-3 text-sm text-muted-foreground">
              <span>当前范围：{selectedDataset || "治理卡片库"}</span>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={useQueryExtension}
                  onChange={(event) => setUseQueryExtension(event.target.checked)}
                />
                Query Extension
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={useDeepRag}
                  onChange={(event) => setUseDeepRag(event.target.checked)}
                />
                Deep RAG
              </label>
            </div>
            <form
              className="mt-4 flex gap-2"
              onSubmit={(event) => {
                event.preventDefault();
                if (!query.trim()) return;
                search.mutate({
                  query,
                  top_k: 5,
                  dataset_id: selectedDataset || undefined,
                  search_mode: selectedDataset ? "mixed" : undefined,
                  use_query_extension: selectedDataset ? useQueryExtension : undefined,
                  deep_rag: selectedDataset ? useDeepRag : undefined,
                  filters: { maturity: ["verified", "proven"] },
                });
              }}
            >
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="搜索知识，例如：RAG 混合检索、枚举漂移兜底"
                className="min-w-0 flex-1 rounded-lg border border-input bg-background px-3 py-2 text-sm outline-none ring-ring transition focus:ring-2"
              />
              <button
                type="submit"
                className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
              >
                搜索
              </button>
            </form>

            <div className="mt-5 space-y-3">
              {search.data?.items.map((item, index) => (
                <div key={`${item.id ?? index}`} className="rounded-lg border border-border bg-muted/40 p-4">
                  <div className="flex items-center justify-between gap-3">
                    <div className="font-medium">{item.title ?? item.summary ?? item.id ?? "知识条目"}</div>
                    {typeof item.score === "number" && (
                      <span className="rounded-full bg-primary/10 px-2 py-1 text-xs text-primary">
                        {item.score.toFixed(2)}
                      </span>
                    )}
                  </div>
                  <div className="mt-2 flex flex-wrap gap-2 text-xs text-muted-foreground">
                    {item.maturity && <span>{item.maturity}</span>}
                    {item.layer && <span>{item.layer}</span>}
                    {item.kind && <span>{item.kind}</span>}
                    {item.collection && <span>{item.collection}</span>}
                  </div>
                </div>
              ))}
              {search.isError && (
                <p className="text-sm text-destructive">检索失败，请检查 defect-kb 服务和 Gateway 日志。</p>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-border bg-card p-5 shadow-sm">
            <h2 className="text-lg font-semibold">治理详情</h2>
            <p className="text-muted-foreground mt-2 text-sm">
              这里展示原始 stats/lint 数据。后续可将卡片生命周期、知识图谱和回放视图拆成独立页面。
            </p>
            <div className="mt-4 space-y-4">
              <div>
                <div className="mb-2 text-sm font-medium">统计</div>
                <pre className="max-h-56 overflow-auto rounded-lg bg-muted p-3 text-xs">
                  {stats.isError ? "defect-kb 统计不可用" : formatJSON(stats.data)}
                </pre>
              </div>
              <div>
                <div className="mb-2 text-sm font-medium">Lint</div>
                <pre className="max-h-56 overflow-auto rounded-lg bg-muted p-3 text-xs">
                  {lint.isError ? "defect-kb Lint 不可用" : formatJSON(lint.data)}
                </pre>
              </div>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}
