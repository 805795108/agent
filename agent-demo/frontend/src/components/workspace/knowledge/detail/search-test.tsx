"use client";

import { FlaskConical, Search } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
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

interface SearchTestPanelProps {
  kbId: string;
}

export function SearchTestPanel({ kbId }: SearchTestPanelProps) {
  const [text, setText] = useState("");
  const [searchMode, setSearchMode] = useState<"embedding" | "fullText" | "mixed">("mixed");
  const [similarity, setSimilarity] = useState("0.5");
  const [limit, setLimit] = useState("5");
  const [usingReRank, setUsingReRank] = useState(false);
  const [results, setResults] = useState<SearchTestResult[]>([]);
  const [hasSearched, setHasSearched] = useState(false);

  const searchTest = useKBSearchTest();

  const handleSearch = async () => {
    if (!text.trim()) return;
    const response = await searchTest.mutateAsync({
      kbId,
      text: text.trim(),
      searchMode,
      similarity: Number(similarity),
      limit: Number(limit),
      usingReRank,
    });
    setResults(response.results ?? []);
    setHasSearched(true);
  };

  return (
    <div className="flex gap-6">
      {/* Left: Input Panel */}
      <div className="w-[400px] shrink-0 space-y-4">
        <div className="rounded-lg border border-border bg-card p-5 shadow-sm">
          <h3 className="mb-4 flex items-center gap-2 text-sm font-semibold">
            <FlaskConical className="size-4" />
            搜索参数
          </h3>

          <div className="space-y-4">
            <div className="flex flex-col gap-2">
              <label className="text-sm font-medium">搜索文本</label>
              <Textarea
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="输入搜索文本进行测试..."
                rows={4}
              />
            </div>

            <div className="flex flex-col gap-2">
              <label className="text-sm font-medium">搜索模式</label>
              <Select value={searchMode} onValueChange={(v) => setSearchMode(v as typeof searchMode)}>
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

            <Button
              className="w-full"
              onClick={handleSearch}
              disabled={!text.trim() || searchTest.isPending}
            >
              <Search className="size-4" />
              {searchTest.isPending ? "搜索中..." : "测试搜索"}
            </Button>
          </div>
        </div>
      </div>

      {/* Right: Results */}
      <div className="min-w-0 flex-1">
        <div className="rounded-lg border border-border bg-card p-5 shadow-sm">
          <h3 className="mb-4 text-sm font-semibold">搜索结果</h3>

          {!hasSearched && (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <FlaskConical className="text-muted-foreground size-8" />
              <p className="text-muted-foreground mt-2 text-sm">输入文本并点击搜索测试</p>
            </div>
          )}

          {hasSearched && results.length === 0 && (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <p className="text-muted-foreground text-sm">未找到匹配结果</p>
            </div>
          )}

          <div className="space-y-3">
            {results.map((result, index) => (
              <div
                key={result.id || index}
                className="rounded-lg border border-border bg-muted/30 p-4"
              >
                <div className="flex items-start justify-between gap-3">
                  <p className="flex-1 whitespace-pre-wrap text-sm">{result.text}</p>
                  {typeof result.score === "number" && (
                    <Badge variant="outline" className="shrink-0">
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
          </div>

          {hasSearched && results.length > 0 && (
            <p className="text-muted-foreground mt-4 text-xs">
              共找到 {results.length} 条结果
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
