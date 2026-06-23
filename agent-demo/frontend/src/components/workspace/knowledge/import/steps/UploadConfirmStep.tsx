"use client";

import { CheckCircle2Icon, Loader2Icon, XCircleIcon } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  createKBCollectionFromFile,
  createKBCollectionFromLink,
} from "@/core/knowledge/api";
import { useCreateKBCollection } from "@/core/knowledge/hooks";

import type { ImportChunkSettings, ImportSource, ImportSourceItem } from "../types";

interface UploadConfirmStepProps {
  kbId: string;
  items: ImportSourceItem[];
  setItems: React.Dispatch<React.SetStateAction<ImportSourceItem[]>>;
  source: ImportSource;
  chunkSettings: ImportChunkSettings;
  onComplete: () => void;
}

export function UploadConfirmStep({
  kbId,
  items,
  setItems,
  source,
  chunkSettings,
  onComplete,
}: UploadConfirmStepProps) {
  const [processing, setProcessing] = useState(false);
  const [started, setStarted] = useState(false);
  const createFromText = useCreateKBCollection();

  const handleCreate = async () => {
    setProcessing(true);
    setStarted(true);

    for (let i = 0; i < items.length; i++) {
      const item = items[i];
      if (!item || item.status === "finish") continue;

      setItems((prev) =>
        prev.map((p) => (p.id === item.id ? { ...p, status: "creating" as const } : p)),
      );

      try {
        const chunkSettingsPayload = {
          training_type: chunkSettings.training_type,
          chunk_size: chunkSettings.chunk_size,
          overlap: chunkSettings.overlap,
        };

        if (source === "fileLocal" && item.dbFileId) {
          await createKBCollectionFromFile(kbId, {
            name: item.sourceName,
            file_id: item.dbFileId,
            type: "file",
            training_type: chunkSettings.training_type,
            chunk_settings: chunkSettingsPayload,
          });
        } else if (source === "fileLink" && item.link) {
          await createKBCollectionFromLink(kbId, {
            name: item.sourceName,
            link: item.link,
            type: "link",
            training_type: chunkSettings.training_type,
            chunk_settings: chunkSettingsPayload,
          });
        } else if (source === "fileCustom" && item.rawText) {
          await createFromText.mutateAsync({
            kbId,
            name: item.sourceName,
            text: item.rawText,
            type: "text",
            training_type: chunkSettings.training_type,
            chunk_settings: chunkSettingsPayload,
          });
        }

        setItems((prev) =>
          prev.map((p) => (p.id === item.id ? { ...p, status: "finish" as const } : p)),
        );
      } catch (e) {
        setItems((prev) =>
          prev.map((p) =>
            p.id === item.id
              ? {
                  ...p,
                  status: "error" as const,
                  errorMsg: e instanceof Error ? e.message : "创建失败",
                }
              : p,
          ),
        );
      }
    }

    setProcessing(false);
    // Check if all succeeded
    const allDone = items.every(
      (item) => item.status === "finish" || item.status === "waiting",
    );
    if (allDone) {
      onComplete();
    }
  };

  const allDone = started && items.every((i) => i.status === "finish");
  const hasErrors = started && items.some((i) => i.status === "error");

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h4 className="text-sm font-medium">确认创建</h4>
        <Badge variant="secondary">{items.length} 个数据集</Badge>
      </div>

      {/* Items table */}
      <div className="rounded-lg border border-border overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border bg-muted/50">
              <th className="px-3 py-2 text-left text-xs font-medium text-muted-foreground">
                名称
              </th>
              <th className="px-3 py-2 text-left text-xs font-medium text-muted-foreground">
                类型
              </th>
              <th className="px-3 py-2 text-right text-xs font-medium text-muted-foreground">
                状态
              </th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id} className="border-b border-border last:border-0">
                <td className="px-3 py-2">
                  <span className="font-medium">{item.sourceName}</span>
                </td>
                <td className="px-3 py-2">
                  <Badge variant="outline" className="text-[10px]">
                    {source === "fileLocal" ? "文件" : source === "fileLink" ? "链接" : "文本"}
                  </Badge>
                </td>
                <td className="px-3 py-2 text-right">
                  {item.status === "finish" && (
                    <CheckCircle2Icon className="inline size-4 text-emerald-500" />
                  )}
                  {item.status === "creating" && (
                    <Loader2Icon className="inline size-4 animate-spin text-primary" />
                  )}
                  {item.status === "error" && (
                    <span className="inline-flex items-center gap-1 text-xs text-destructive">
                      <XCircleIcon className="size-3.5" />
                      {item.errorMsg}
                    </span>
                  )}
                  {item.status === "waiting" && (
                    <span className="text-xs text-muted-foreground">等待中</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Action */}
      <div className="flex items-center justify-between">
        {hasErrors && (
          <p className="text-sm text-destructive">
            部分创建失败，可重试失败的项目
          </p>
        )}
        {allDone && (
          <p className="text-sm text-emerald-600">全部创建完成！</p>
        )}
        {!allDone && (
          <Button
            size="sm"
            onClick={handleCreate}
            disabled={processing}
            className="ml-auto"
          >
            {processing ? (
              <>
                <Loader2Icon className="mr-1 size-4 animate-spin" />
                创建中...
              </>
            ) : started ? (
              "重试失败项"
            ) : (
              "开始创建"
            )}
          </Button>
        )}
      </div>
    </div>
  );
}
