"use client";

import {
  ChevronDownIcon,
  ChevronUpIcon,
  ArrowLeftIcon,
  Bug,
  DatabaseIcon,
  FileTextIcon,
  FlaskConical,
  PlusIcon,
  SearchIcon,
  ShieldCheckIcon,
  UploadIcon,
} from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import {
  useKBCollections,
  useKBData,
  useKBSearchTest,
  useKnowledgeBases,
  useKnowledgeBaseDetail,
} from "@/core/knowledge";
import type { KBCollection } from "@/core/knowledge";

import { KBTypeBadge } from "./kb-type-badge";
import {
  FileSourceSelector,
  ImportWizard,
  TemplateImportModal,
} from "./import";
import type { ImportSource } from "./import";

/* ---------- Helpers ---------- */

function useDefectKbId() {
  const { data: kbList } = useKnowledgeBases();
  return kbList?.find((kb) => kb.type === "defect")?.id ?? "";
}

/* ---------- Tab definitions ---------- */

type TabKey = "overview" | "search" | "datasets";

const tabs: { key: TabKey; label: string; icon: React.ReactNode }[] = [
  { key: "overview", label: "数据概览", icon: <Bug className="size-4" /> },
  { key: "search", label: "检索测试", icon: <FlaskConical className="size-4" /> },
  { key: "datasets", label: "数据集", icon: <DatabaseIcon className="size-4" /> },
];

/* ---------- Component ---------- */

export function KnowledgeWorkspace() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<TabKey>("overview");
  const defectKbId = useDefectKbId();

  // KB-scoped hooks
  const kbDetail = useKnowledgeBaseDetail(defectKbId);
  const collections = useKBCollections(defectKbId, { page: 1, page_size: 100 });

  const kb = kbDetail.data;
  const colList = collections.data?.list ?? [];
  const totalCollections = collections.data?.total ?? 0;
  const totalChunks = colList.reduce((sum, c) => sum + (c.data_count ?? 0), 0);

  return (
    <main className="min-h-screen bg-background px-4 py-4 text-foreground">
      <div className="mx-auto max-w-[1400px]">
        {/* Breadcrumb + Back */}
        <div className="mb-3 flex items-center gap-3">
          <Button
            variant="ghost"
            size="icon-sm"
            onClick={() => router.push("/workspace/knowledge")}
          >
            <ArrowLeftIcon className="size-4" />
          </Button>
          <div className="flex items-center gap-2 text-sm">
            <span
              className="cursor-pointer text-muted-foreground hover:text-foreground"
              onClick={() => router.push("/workspace/knowledge")}
            >
              根目录
            </span>
            <span className="text-muted-foreground">/</span>
            <span className="font-medium">{kb?.name ?? "缺陷知识库"}</span>
          </div>
        </div>

        {/* Tab Bar */}
        <div className="relative mb-3 flex items-center border-b border-border">
          <div className="absolute left-1/2 flex -translate-x-1/2 items-center gap-1">
            {tabs.map((tab) => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key)}
                className={`flex items-center gap-1.5 rounded-t-md border-b-2 px-5 py-2 text-sm font-medium transition-colors ${
                  activeTab === tab.key
                    ? "border-primary text-primary"
                    : "border-transparent text-muted-foreground hover:text-foreground"
                }`}
              >
                {tab.icon}
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        {/* Main: Left content + Right sidebar */}
        <div className="flex gap-3">
          {/* Left content area */}
          <div className="min-w-0 flex-1 overflow-hidden rounded-lg border border-border bg-card shadow-sm">
            <div className="p-4">
              {activeTab === "overview" && (
                <OverviewTab
                  kbId={defectKbId}
                  colList={colList}
                  totalCollections={totalCollections}
                  totalChunks={totalChunks}
                  isLoading={collections.isLoading}
                />
              )}
              {activeTab === "search" && defectKbId && (
                <SearchTab kbId={defectKbId} colList={colList} />
              )}
              {activeTab === "datasets" && defectKbId && (
                <DatasetsTab
                  kbId={defectKbId}
                  colList={colList}
                  isLoading={collections.isLoading}
                  isError={collections.isError}
                />
              )}
            </div>
          </div>

          {/* Right sidebar */}
          <aside className="hidden w-[17rem] shrink-0 overflow-y-auto rounded-lg border border-border bg-card shadow-sm lg:block">
            <div className="flex h-full flex-col p-5 text-sm">
              {/* Header */}
              <div className="flex items-center gap-2">
                <div className="flex size-5 shrink-0 items-center justify-center rounded-sm bg-orange-500/80 text-[10px] text-white">
                  <Bug className="size-3" />
                </div>
                <span className="flex-1 truncate font-semibold text-foreground">
                  {kb?.name ?? "缺陷知识库"}
                </span>
              </div>

              <div className="mt-2">
                <KBTypeBadge type="defect" />
              </div>

              <p className="mt-3 line-clamp-3 text-xs text-muted-foreground break-all">
                {kb?.description || "缺陷知识管理工作台"}
              </p>

              <div className="my-4 h-px bg-border" />

              {/* Stats */}
              <div className="flex flex-col gap-1.5">
                <span className="text-xs font-medium text-foreground">统计概览</span>
              </div>

              <div className="mt-3 space-y-3">
                <div className="rounded-lg border border-border bg-muted/30 p-3">
                  <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
                    <DatabaseIcon className="size-3.5 text-primary" />
                    数据集
                  </div>
                  <div className="mt-1.5 text-2xl font-semibold">
                    {collections.isLoading ? (
                      <Skeleton className="h-7 w-12" />
                    ) : (
                      String(totalCollections)
                    )}
                  </div>
                </div>

                <div className="rounded-lg border border-border bg-muted/30 p-3">
                  <div className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
                    <ShieldCheckIcon className="size-3.5 text-primary" />
                    数据总量
                  </div>
                  <div className="mt-1.5 text-2xl font-semibold">
                    {collections.isLoading ? (
                      <Skeleton className="h-7 w-12" />
                    ) : (
                      String(totalChunks)
                    )}
                  </div>
                </div>
              </div>
            </div>
          </aside>
        </div>
      </div>
    </main>
  );
}

/* ---------- Markdown renderer components ---------- */

const mdComponents = {
  h1: ({ children }: { children?: React.ReactNode }) => (
    <h1 className="mb-2 mt-4 text-lg font-bold text-foreground first:mt-0">
      {children}
    </h1>
  ),
  h2: ({ children }: { children?: React.ReactNode }) => (
    <h2 className="mb-2 mt-3 text-base font-bold text-foreground first:mt-0">
      {children}
    </h2>
  ),
  h3: ({ children }: { children?: React.ReactNode }) => (
    <h3 className="mb-1.5 mt-3 text-sm font-semibold text-foreground first:mt-0">
      {children}
    </h3>
  ),
  h4: ({ children }: { children?: React.ReactNode }) => (
    <h4 className="mb-1 mt-2 text-sm font-semibold text-foreground/90 first:mt-0">
      {children}
    </h4>
  ),
  p: ({ children }: { children?: React.ReactNode }) => (
    <p className="mb-2 leading-relaxed text-sm text-foreground/90 last:mb-0">
      {children}
    </p>
  ),
  ul: ({ children }: { children?: React.ReactNode }) => (
    <ul className="mb-2 ml-5 list-disc space-y-1 text-sm last:mb-0">
      {children}
    </ul>
  ),
  ol: ({ children }: { children?: React.ReactNode }) => (
    <ol className="mb-2 ml-5 list-decimal space-y-1 text-sm last:mb-0">
      {children}
    </ol>
  ),
  li: ({ children }: { children?: React.ReactNode }) => (
    <li className="leading-relaxed">{children}</li>
  ),
  code: ({
    className,
    children,
  }: {
    className?: string;
    children?: React.ReactNode;
  }) => {
    const isBlock = className?.includes("language-");
    if (isBlock) {
      return (
        <pre className="mb-2 overflow-x-auto rounded-md bg-muted p-3 text-xs last:mb-0">
          <code className={className}>{children}</code>
        </pre>
      );
    }
    return (
      <code className="rounded bg-muted px-1.5 py-0.5 text-[0.8em] font-medium text-foreground">
        {children}
      </code>
    );
  },
  pre: ({ children }: { children?: React.ReactNode }) => <>{children}</>,
  blockquote: ({ children }: { children?: React.ReactNode }) => (
    <blockquote className="mb-2 border-l-[3px] border-primary/40 pl-3 text-sm italic text-muted-foreground last:mb-0">
      {children}
    </blockquote>
  ),
  table: ({ children }: { children?: React.ReactNode }) => (
    <div className="mb-2 overflow-x-auto rounded-md border border-border last:mb-0">
      <table className="min-w-full text-xs">{children}</table>
    </div>
  ),
  thead: ({ children }: { children?: React.ReactNode }) => (
    <thead className="bg-muted/50">{children}</thead>
  ),
  th: ({ children }: { children?: React.ReactNode }) => (
    <th className="border-b border-border px-3 py-1.5 text-left font-semibold">
      {children}
    </th>
  ),
  td: ({ children }: { children?: React.ReactNode }) => (
    <td className="border-b border-border/50 px-3 py-1.5">{children}</td>
  ),
  strong: ({ children }: { children?: React.ReactNode }) => (
    <strong className="font-semibold text-foreground">{children}</strong>
  ),
  em: ({ children }: { children?: React.ReactNode }) => (
    <em className="italic">{children}</em>
  ),
  hr: () => <hr className="my-3 border-border" />,
  a: ({
    href,
    children,
  }: {
    href?: string;
    children?: React.ReactNode;
  }) => (
    <a
      href={href}
      className="text-primary underline underline-offset-2 hover:text-primary/80"
      target="_blank"
      rel="noopener noreferrer"
    >
      {children}
    </a>
  ),
};

/* ---------- Expandable Markdown Card ---------- */

function MarkdownCard({ content }: { content: string }) {
  const [expanded, setExpanded] = useState(false);
  const isLong = content.length > 500;

  return (
    <div>
      <div
        className={
          expanded
            ? ""
            : "relative max-h-[12rem] overflow-hidden"
        }
      >
        <ReactMarkdown remarkPlugins={[remarkGfm]} components={mdComponents}>
          {content}
        </ReactMarkdown>
        {!expanded && isLong && (
          <div className="absolute inset-x-0 bottom-0 h-16 bg-gradient-to-t from-card via-card/80 to-transparent" />
        )}
      </div>
      {isLong && (
        <button
          onClick={() => setExpanded(!expanded)}
          className="mt-2 flex items-center gap-1 text-xs font-medium text-primary transition-colors hover:text-primary/80"
        >
          {expanded ? (
            <>
              <ChevronUpIcon className="size-3.5" />
              收起
            </>
          ) : (
            <>
              <ChevronDownIcon className="size-3.5" />
              展开全部
            </>
          )}
        </button>
      )}
    </div>
  );
}

/* ---------- Module group helpers ---------- */

const MODULE_ORDER = ["服务端", "小程序前端", "运营后台前端"];

const MODULE_ICONS: Record<string, React.ReactNode> = {
  服务端: <DatabaseIcon className="size-3.5" />,
  小程序前端: <FileTextIcon className="size-3.5" />,
  运营后台前端: <ShieldCheckIcon className="size-3.5" />,
};

interface ModuleGroup {
  name: string;
  cards: { id: string; q: string; a: string; chunk_index: number }[];
}

function groupByModule(cards: { id: string; q: string; a: string; chunk_index: number; indexes?: { type?: string; text?: string }[] }[]): ModuleGroup[] {
  const groups: Record<string, ModuleGroup["cards"]> = {};
  for (const card of cards) {
    const mod = card.indexes?.[0]?.text ?? "未分类";
    if (!groups[mod]) groups[mod] = [];
    groups[mod].push(card);
  }
  // Sort by MODULE_ORDER, unknown modules last
  const ordered = MODULE_ORDER.filter((m) => groups[m]);
  const rest = Object.keys(groups).filter((m) => !MODULE_ORDER.includes(m));
  return [...ordered, ...rest]
    .filter((name) => groups[name])
    .map((name) => ({ name, cards: groups[name]! }));
}

/* ---------- DefectCard: summary + expandable detail ---------- */

function DefectCard({ summary, detail, index }: { summary: string; detail: string; index: number }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="rounded-lg border border-border/60 bg-card transition-shadow hover:shadow-sm">
      <button
        onClick={() => setOpen(!open)}
        className="flex w-full items-start gap-3 px-4 py-3 text-left"
      >
        <span className="mt-0.5 flex size-5 shrink-0 items-center justify-center rounded bg-muted text-[10px] font-medium text-muted-foreground">
          {index}
        </span>
        <span className="flex-1 text-sm leading-relaxed text-foreground/90">
          {summary}
        </span>
        {open ? (
          <ChevronUpIcon className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
        ) : (
          <ChevronDownIcon className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
        )}
      </button>
      {open && detail && (
        <div className="border-t border-border/40 px-4 py-4">
          <MarkdownCard content={detail} />
        </div>
      )}
    </div>
  );
}

/* ---------- Overview Tab ---------- */

function OverviewTab({
  kbId,
  colList,
  totalCollections,
  totalChunks,
  isLoading,
}: {
  kbId: string;
  colList: KBCollection[];
  totalCollections: number;
  totalChunks: number;
  isLoading: boolean;
}) {
  const previewCol = colList[0];
  const [expandedModules, setExpandedModules] = useState<Record<string, boolean>>(
    () => Object.fromEntries(MODULE_ORDER.map((m) => [m, true]))
  );

  // Load all cards at once (up to 100, which covers typical defect datasets)
  const cardData = useKBData(kbId, previewCol?.id ?? "", {
    page: 1,
    page_size: 100,
  });

  const allCards = cardData.data?.list ?? [];
  const totalCards = cardData.data?.total ?? 0;
  const moduleGroups = groupByModule(allCards);

  const toggleModule = (name: string) => {
    setExpandedModules((prev) => ({ ...prev, [name]: !prev[name] }));
  };

  return (
    <div className="space-y-6">
      {/* Stats row */}
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-lg border border-border bg-muted/30 p-4">
          <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
            <DatabaseIcon className="size-4 text-primary" />
            数据集数量
          </div>
          <div className="mt-2 text-2xl font-semibold">
            {isLoading ? (
              <Skeleton className="h-7 w-12" />
            ) : (
              String(totalCollections)
            )}
          </div>
        </div>
        <div className="rounded-lg border border-border bg-muted/30 p-4">
          <div className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
            <ShieldCheckIcon className="size-4 text-primary" />
            缺陷卡片总数
          </div>
          <div className="mt-2 text-2xl font-semibold">
            {cardData.isLoading ? (
              <Skeleton className="h-7 w-12" />
            ) : (
              String(totalCards)
            )}
          </div>
        </div>
      </div>

      {/* Module grouped cards */}
      {previewCol && (
        <div>
          <div className="mb-4 flex items-center justify-between">
            <h3 className="text-sm font-semibold">
              缺陷卡片 — {previewCol.name}
            </h3>
            <span className="text-xs text-muted-foreground">
              共 {totalCards} 条
            </span>
          </div>

          {cardData.isLoading && (
            <div className="space-y-3">
              {Array.from({ length: 3 }).map((_, i) => (
                <Skeleton key={i} className="h-32 w-full" />
              ))}
            </div>
          )}

          {!cardData.isLoading && allCards.length === 0 && (
            <p className="py-8 text-center text-sm text-muted-foreground">
              该数据集暂无卡片
            </p>
          )}

          {!cardData.isLoading && moduleGroups.length > 0 && (
            <div className="space-y-4">
              {moduleGroups.map((group) => {
                const isExpanded = expandedModules[group.name] ?? true;
                return (
                  <div
                    key={group.name}
                    className="rounded-xl border border-border bg-muted/10"
                  >
                    {/* Module header */}
                    <button
                      onClick={() => toggleModule(group.name)}
                      className="flex w-full items-center gap-3 px-4 py-3 text-left transition-colors hover:bg-muted/30"
                    >
                      <span className="flex size-7 shrink-0 items-center justify-center rounded-md bg-primary/10 text-primary">
                        {MODULE_ICONS[group.name] ?? (
                          <FileTextIcon className="size-3.5" />
                        )}
                      </span>
                      <span className="flex-1 text-sm font-semibold text-foreground">
                        {group.name}
                      </span>
                      <Badge variant="secondary" className="text-[11px]">
                        {group.cards.length} 条
                      </Badge>
                      {isExpanded ? (
                        <ChevronUpIcon className="size-4 text-muted-foreground" />
                      ) : (
                        <ChevronDownIcon className="size-4 text-muted-foreground" />
                      )}
                    </button>

                    {/* Cards list */}
                    {isExpanded && (
                      <div className="space-y-2 px-3 pb-3">
                        {group.cards.map((card, idx) => (
                          <DefectCard
                            key={card.id}
                            summary={card.q}
                            detail={card.a}
                            index={idx + 1}
                          />
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

/* ---------- Search Tab ---------- */

function SearchTab({
  kbId,
  colList,
}: {
  kbId: string;
  colList: KBCollection[];
}) {
  const [query, setQuery] = useState("");
  const searchTest = useKBSearchTest();
  const results = searchTest.data?.results ?? [];

  return (
    <div className="space-y-5">
      {/* Search input */}
      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (!query.trim()) return;
          searchTest.mutate({ kbId, text: query, limit: 5 });
        }}
      >
        <Input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="输入搜索内容测试检索效果..."
          className="flex-1"
        />
        <Button type="submit" disabled={!query.trim() || searchTest.isPending}>
          <SearchIcon className="size-4" />
          {searchTest.isPending ? "搜索中..." : "测试"}
        </Button>
      </form>

      {/* Results */}
      <div className="space-y-3">
        {results.map((item, index) => {
          const answer = (item.metadata?.a as string) ?? "";
          return (
            <div
              key={`${item.id ?? index}`}
              className="rounded-lg border border-border bg-muted/30"
            >
              <div className="flex items-start justify-between gap-3 p-4">
                <div className="flex-1">
                  <p className="text-sm font-medium text-foreground">
                    {item.text}
                  </p>
                </div>
                {typeof item.score === "number" && (
                  <Badge
                    variant="outline"
                    className={`shrink-0 font-mono ${
                      item.score >= 0.8
                        ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                        : item.score >= 0.5
                          ? "bg-amber-50 text-amber-700 border-amber-200"
                          : "bg-red-50 text-red-600 border-red-200"
                    }`}
                  >
                    {item.score.toFixed(3)}
                  </Badge>
                )}
              </div>
              {answer && (
                <div className="border-t border-border/40 px-4 py-3">
                  <MarkdownCard content={answer} />
                </div>
              )}
            </div>
          );
        })}
        {searchTest.isError && (
          <p className="text-sm text-destructive">
            检索失败，请检查服务日志。
          </p>
        )}
        {!searchTest.data &&
          !searchTest.isPending &&
          !searchTest.isError && (
            <div className="flex flex-col items-center justify-center py-12 text-center">
              <div className="mb-3 flex size-16 items-center justify-center rounded-2xl bg-muted">
                <FlaskConical className="size-7 text-muted-foreground" />
              </div>
              <p className="text-sm text-muted-foreground">
                {colList.length === 0
                  ? "暂无数据集，请先导入数据后再测试检索"
                  : "输入内容后点击测试，结果将在这里展示"}
              </p>
            </div>
          )}
      </div>
    </div>
  );
}

/* ---------- Datasets Tab ---------- */

function DatasetsTab({
  kbId,
  colList,
  isLoading,
  isError,
}: {
  kbId: string;
  colList: KBCollection[];
  isLoading: boolean;
  isError: boolean;
}) {
  const [wizardOpen, setWizardOpen] = useState(false);
  const [wizardSource, setWizardSource] = useState<ImportSource>("fileLocal");
  const [sourceSelectorOpen, setSourceSelectorOpen] = useState(false);
  const [templateOpen, setTemplateOpen] = useState(false);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="flex items-center gap-2 text-sm font-semibold">
          <DatabaseIcon className="size-4 text-primary" />
          数据集列表
        </h3>
        <div className="flex items-center gap-2">
          <span className="text-xs text-muted-foreground">
            共 {colList.length} 个数据集
          </span>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button size="sm" variant="outline">
                <PlusIcon className="size-4" />
                新建/导入
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onClick={() => setSourceSelectorOpen(true)}>
                <FileTextIcon className="size-4" />
                文本数据集
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={() => setTemplateOpen(true)}>
                <UploadIcon className="size-4" />
                CSV 模板导入
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>

      {isError && (
        <p className="text-sm text-destructive">
          数据集列表不可用，请检查 KB Service。
        </p>
      )}

      {isLoading && <Skeleton className="h-20 w-full" />}

      {!isLoading && !isError && colList.length === 0 && (
        <div className="flex flex-col items-center justify-center py-12 text-center">
          <div className="mb-3 flex size-16 items-center justify-center rounded-2xl bg-muted">
            <DatabaseIcon className="size-7 text-muted-foreground" />
          </div>
          <p className="text-sm text-muted-foreground">暂无数据集</p>
        </div>
      )}

      {!isLoading && colList.length > 0 && (
        <div className="space-y-2">
          {colList.map((col) => (
            <div
              key={col.id}
              className="flex items-center justify-between rounded-lg border border-border bg-muted/20 p-3"
            >
              <div className="flex min-w-0 flex-1 items-center gap-2">
                <FileTextIcon className="size-4 shrink-0 text-muted-foreground" />
                <span className="truncate text-sm font-medium">
                  {col.name}
                </span>
                <Badge variant="secondary" className="shrink-0 text-[10px]">
                  {col.type}
                </Badge>
                <Badge variant="outline" className="shrink-0 text-[10px]">
                  {col.status}
                </Badge>
              </div>
              <Badge variant="outline" className="shrink-0 text-xs">
                {col.data_count} 条
              </Badge>
            </div>
          ))}
        </div>
      )}

      {/* Import components */}
      <FileSourceSelector
        open={sourceSelectorOpen}
        onOpenChange={setSourceSelectorOpen}
        onSelect={(source) => {
          setWizardSource(source);
          setWizardOpen(true);
        }}
      />
      <ImportWizard
        open={wizardOpen}
        onOpenChange={setWizardOpen}
        source={wizardSource}
        kbId={kbId}
      />
      <TemplateImportModal
        open={templateOpen}
        onOpenChange={setTemplateOpen}
        kbId={kbId}
      />
    </div>
  );
}
