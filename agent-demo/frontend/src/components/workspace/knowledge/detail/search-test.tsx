"use client";

import { Clock, FlaskConical, Search, Settings2, Trash2 } from "lucide-react";
import { useCallback, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { useKBSearchTest } from "@/core/knowledge";
import type { SearchTestResult } from "@/core/knowledge";

/* ---------- Types ---------- */

interface HistoryItem {
  id: string;
  text: string;
  time: Date;
  results: SearchTestResult[];
}

interface SearchTestPanelProps {
  kbId: string;
}

/* ---------- Score color helper ---------- */

function scoreBadgeClass(score: number): string {
  if (score >= 0.8) return "bg-emerald-50 text-emerald-700 border-emerald-200";
  if (score >= 0.5) return "bg-amber-50 text-amber-700 border-amber-200";
  return "bg-red-50 text-red-600 border-red-200";
}

/* ---------- Component ---------- */

export function SearchTestPanel({ kbId }: SearchTestPanelProps) {
  // Input state
  const [text, setText] = useState("");

  // Search config (inside dialog)
  const [searchMode, setSearchMode] = useState<"embedding" | "fullText" | "mixed">("mixed");
  const [similarity, setSimilarity] = useState("0.5");
  const [limit, setLimit] = useState("5");
  const [usingReRank, setUsingReRank] = useState(false);
  const [configOpen, setConfigOpen] = useState(false);

  // Results
  const [results, setResults] = useState<SearchTestResult[]>([]);
  const [hasSearched, setHasSearched] = useState(false);

  // History (max 50)
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [selectedHistoryId, setSelectedHistoryId] = useState<string | null>(null);

  const searchTest = useKBSearchTest();

  const handleSearch = useCallback(async () => {
    if (!text.trim()) return;
    const response = await searchTest.mutateAsync({
      kbId,
      text: text.trim(),
      searchMode,
      similarity: Number(similarity),
      limit: Number(limit),
      usingReRank,
    });
    const items = response.results ?? [];
    setResults(items);
    setHasSearched(true);
    setSelectedHistoryId(null);

    // Push to history (prepend, cap at 50)
    setHistory((prev) => {
      const item: HistoryItem = {
        id: Date.now().toString(),
        text: text.trim(),
        time: new Date(),
        results: items,
      };
      return [item, ...prev].slice(0, 50);
    });
  }, [kbId, text, searchMode, similarity, limit, usingReRank, searchTest]);

  const handleSelectHistory = (item: HistoryItem) => {
    setSelectedHistoryId(item.id);
    setResults(item.results);
    setHasSearched(true);
  };

  const handleClearHistory = () => {
    setHistory([]);
    setSelectedHistoryId(null);
  };

  return (
    <div className="flex h-full">
      {/* Left: Input + History */}
      <div className="flex w-[468px] shrink-0 flex-col gap-5 border-r border-border pr-5">
        {/* Input area */}
        <div className="flex flex-col gap-3">
          <div className="flex items-center justify-between">
            <span className="text-sm font-semibold">输入测试内容</span>
            <Button
              variant="outline"
              size="sm"
              className="h-7 gap-1 text-xs"
              onClick={() => setConfigOpen(true)}
            >
              <Settings2 className="size-3.5" />
              搜索配置
            </Button>
          </div>

          <Textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="输入需要测试的内容"
            rows={8}
            className="resize-none text-sm"
          />

          <Button
            className="w-full"
            onClick={handleSearch}
            disabled={!text.trim() || searchTest.isPending}
          >
            <Search className="size-4" />
            {searchTest.isPending ? "搜索中..." : "测试"}
          </Button>
        </div>

        {/* History */}
        <div className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto">
          <div className="flex items-center justify-between">
            <span className="flex items-center gap-1.5 text-sm font-medium">
              <Clock className="size-3.5 text-muted-foreground" />
              测试历史
            </span>
            {history.length > 0 && (
              <button
                type="button"
                className="text-xs text-muted-foreground transition-colors hover:text-destructive"
                onClick={handleClearHistory}
              >
                <Trash2 className="size-3" />
              </button>
            )}
          </div>

          {history.length === 0 && (
            <p className="py-4 text-center text-xs text-muted-foreground">暂无历史记录</p>
          )}

          <div className="space-y-1">
            {history.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => handleSelectHistory(item)}
                className={`flex w-full items-center gap-2 rounded-md px-3 py-2 text-left text-xs transition-colors ${
                  selectedHistoryId === item.id
                    ? "bg-primary/10 text-primary"
                    : "text-muted-foreground hover:bg-muted"
                }`}
              >
                <span className="flex-1 truncate">{item.text}</span>
                <span className="shrink-0 text-[10px] opacity-60">
                  {item.time.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}
                </span>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Right: Results */}
      <div className="min-w-0 flex-1 overflow-y-auto pl-5">
        {!hasSearched && (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <div className="mb-3 flex size-16 items-center justify-center rounded-2xl bg-muted">
              <FlaskConical className="size-7 text-muted-foreground" />
            </div>
            <p className="text-sm text-muted-foreground">测试结果将在这里展示</p>
          </div>
        )}

        {hasSearched && results.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <p className="text-sm text-muted-foreground">未找到匹配结果</p>
          </div>
        )}

        {hasSearched && results.length > 0 && (
          <div className="space-y-3">
            {results.map((result, index) => (
              <div
                key={result.id || index}
                className="rounded-lg border border-border bg-muted/30 p-4"
              >
                <div className="flex items-start justify-between gap-3">
                  <p className="flex-1 whitespace-pre-wrap text-sm">{result.text}</p>
                  {typeof result.score === "number" && (
                    <Badge
                      variant="outline"
                      className={`shrink-0 font-mono ${scoreBadgeClass(result.score)}`}
                    >
                      {result.score.toFixed(3)}
                    </Badge>
                  )}
                </div>
                {result.metadata && Object.keys(result.metadata).length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-2">
                    {Object.entries(result.metadata).map(([key, value]) => (
                      <span key={key} className="text-xs text-muted-foreground">
                        {key}: {String(value)}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
            <p className="text-xs text-muted-foreground">共找到 {results.length} 条结果</p>
          </div>
        )}
      </div>

      {/* Search Config Dialog */}
      <Dialog open={configOpen} onOpenChange={setConfigOpen}>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>搜索配置</DialogTitle>
          </DialogHeader>

          <div className="flex flex-col gap-4">
            <div className="flex flex-col gap-2">
              <label className="text-sm font-medium">搜索模式</label>
              <Select
                value={searchMode}
                onValueChange={(v) => setSearchMode(v as typeof searchMode)}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="embedding">向量搜索</SelectItem>
                  <SelectItem value="fullText">全文搜索</SelectItem>
                  <SelectItem value="mixed">混合搜索</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="flex flex-col gap-2">
                <label className="text-sm font-medium">相似度阈值</label>
                <Input
                  type="number"
                  value={similarity}
                  onChange={(e) => setSimilarity(e.target.value)}
                  min={0}
                  max={1}
                  step={0.1}
                />
              </div>
              <div className="flex flex-col gap-2">
                <label className="text-sm font-medium">返回数量</label>
                <Input
                  type="number"
                  value={limit}
                  onChange={(e) => setLimit(e.target.value)}
                  min={1}
                  max={20}
                />
              </div>
            </div>

            <div className="flex items-center justify-between">
              <label className="text-sm font-medium">使用 Rerank</label>
              <Switch checked={usingReRank} onCheckedChange={setUsingReRank} />
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setConfigOpen(false)}>
              取消
            </Button>
            <Button onClick={() => setConfigOpen(false)}>确定</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
