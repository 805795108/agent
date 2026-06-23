"use client";

import { Loader2Icon } from "lucide-react";
import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { previewKBFile } from "@/core/knowledge/api";

import type { ImportChunkSettings, ImportSource, ImportSourceItem } from "../types";

interface PreviewDataStepProps {
  kbId: string;
  items: ImportSourceItem[];
  source: ImportSource;
  chunkSettings: ImportChunkSettings;
}

interface PreviewChunk {
  chunk_index: number;
  q: string;
}

export function PreviewDataStep({ kbId, items, source, chunkSettings }: PreviewDataStepProps) {
  const [chunks, setChunks] = useState<PreviewChunk[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const firstItem = items[0];
    if (!firstItem) return;

    // Only file items can be previewed via previewKBFile
    if (source === "fileLocal" && firstItem.dbFileId) {
      setLoading(true);
      setError("");
      previewKBFile(
        kbId,
        firstItem.dbFileId,
        chunkSettings.chunk_size ?? 1000,
        chunkSettings.overlap ?? 120,
      )
        .then((resp) => {
          setChunks(resp.chunks ?? []);
        })
        .catch((e) => {
          setError(e instanceof Error ? e.message : "预览失败");
        })
        .finally(() => setLoading(false));
    } else if (source === "fileCustom" && firstItem.rawText) {
      // For custom text, simulate chunking client-side
      const text = firstItem.rawText;
      const size = chunkSettings.chunk_size ?? 1000;
      const overlap = chunkSettings.overlap ?? 120;
      const simulated: PreviewChunk[] = [];
      let start = 0;
      let idx = 0;
      while (start < text.length) {
        simulated.push({
          chunk_index: idx,
          q: text.slice(start, start + size),
        });
        start += size - overlap;
        idx++;
        if (idx > 50) break; // safety limit
      }
      setChunks(simulated);
    } else if (source === "fileLink") {
      // Link preview not available until crawled
      setChunks([]);
    }
  }, [kbId, items, source, chunkSettings]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2Icon className="size-5 animate-spin text-muted-foreground" />
        <span className="ml-2 text-sm text-muted-foreground">正在生成预览...</span>
      </div>
    );
  }

  if (error) {
    return <p className="py-4 text-sm text-destructive">{error}</p>;
  }

  if (source === "fileLink") {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <p className="text-sm text-muted-foreground">
          网页链接内容将在创建后自动抓取并处理
        </p>
        <p className="mt-1 text-xs text-muted-foreground">
          共 {items.length} 个链接待处理
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h4 className="text-sm font-medium">分块预览</h4>
        <Badge variant="secondary">{chunks.length} 个分块</Badge>
      </div>

      <div className="max-h-[400px] space-y-2 overflow-y-auto">
        {chunks.map((chunk) => (
          <div
            key={chunk.chunk_index}
            className="rounded-md border border-border bg-muted/30 p-3"
          >
            <div className="mb-1 flex items-center gap-2">
              <Badge variant="outline" className="text-[10px]">
                #{chunk.chunk_index}
              </Badge>
              <span className="text-xs text-muted-foreground">
                {chunk.q.length} 字符
              </span>
            </div>
            <p className="whitespace-pre-wrap text-sm leading-relaxed line-clamp-6">
              {chunk.q}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
