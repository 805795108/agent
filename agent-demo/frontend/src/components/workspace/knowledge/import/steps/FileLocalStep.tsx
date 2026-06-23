"use client";

import { Trash2Icon, UploadIcon } from "lucide-react";
import { useCallback, useRef, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { uploadKBFile } from "@/core/knowledge/api";

import type { ImportSourceItem } from "../types";

interface FileLocalStepProps {
  kbId: string;
  items: ImportSourceItem[];
  setItems: React.Dispatch<React.SetStateAction<ImportSourceItem[]>>;
}

const MAX_FILES = 5;
const MAX_SIZE = 20 * 1024 * 1024; // 20MB

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function FileLocalStep({ kbId, items, setItems }: FileLocalStepProps) {
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  const processFiles = useCallback(
    async (files: FileList | File[]) => {
      setError("");
      const arr = Array.from(files);

      if (items.length + arr.length > MAX_FILES) {
        setError(`最多上传 ${MAX_FILES} 个文件`);
        return;
      }

      const oversized = arr.filter((f) => f.size > MAX_SIZE);
      if (oversized.length > 0) {
        setError(`文件超过 20MB: ${oversized.map((f) => f.name).join(", ")}`);
        return;
      }

      setUploading(true);
      const newItems: ImportSourceItem[] = [];

      for (const file of arr) {
        try {
          const textContent = await new Promise<string>((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result as string);
            reader.onerror = reject;
            reader.readAsText(file, "utf-8");
          });

          const resp = await uploadKBFile(kbId, file.name, textContent);
          newItems.push({
            id: resp.file_id,
            sourceName: file.name,
            file,
            dbFileId: resp.file_id,
            status: "waiting",
          });
        } catch (e) {
          newItems.push({
            id: `err-${Date.now()}`,
            sourceName: file.name,
            file,
            status: "error",
            errorMsg: e instanceof Error ? e.message : "上传失败",
          });
        }
      }

      setItems((prev) => [...prev, ...newItems]);
      setUploading(false);
    },
    [kbId, items.length, setItems],
  );

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      if (e.dataTransfer.files?.length) {
        processFiles(e.dataTransfer.files);
      }
    },
    [processFiles],
  );

  const removeItem = (id: string) => {
    setItems((prev) => prev.filter((i) => i.id !== id));
  };

  return (
    <div className="space-y-4">
      {/* Drop zone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed p-8 transition-colors ${
          dragging
            ? "border-primary bg-primary/5"
            : "border-border hover:border-primary/40"
        }`}
      >
        <UploadIcon className="mb-2 size-8 text-muted-foreground" />
        <p className="text-sm font-medium">
          拖拽文件到此处，或 <span className="text-primary">点击选择文件</span>
        </p>
        <p className="mt-1 text-xs text-muted-foreground">
          支持 txt / md / csv / pdf / docx / pptx / xlsx，单文件 ≤ 20MB，最多 {MAX_FILES} 个
        </p>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".txt,.md,.csv,.pdf,.docx,.pptx,.xlsx"
          className="hidden"
          onChange={(e) => {
            if (e.target.files?.length) processFiles(e.target.files);
            e.target.value = "";
          }}
        />
      </div>

      {error && <p className="text-sm text-destructive">{error}</p>}
      {uploading && <p className="text-sm text-muted-foreground">正在上传...</p>}

      {/* File list */}
      {items.length > 0 && (
        <div className="space-y-2">
          {items.map((item) => (
            <div
              key={item.id}
              className="flex items-center justify-between rounded-md border border-border bg-muted/30 px-3 py-2"
            >
              <div className="flex items-center gap-2 min-w-0 flex-1">
                <span className="truncate text-sm font-medium">{item.sourceName}</span>
                {item.file && (
                  <Badge variant="secondary" className="text-[10px] shrink-0">
                    {formatSize(item.file.size)}
                  </Badge>
                )}
                {item.status === "error" && (
                  <span className="text-xs text-destructive shrink-0">{item.errorMsg}</span>
                )}
                {item.dbFileId && (
                  <Badge className="bg-emerald-50 text-emerald-600 border-emerald-200 text-[10px] shrink-0">
                    已上传
                  </Badge>
                )}
              </div>
              <Button
                variant="ghost"
                size="icon-sm"
                onClick={() => removeItem(item.id)}
                className="shrink-0"
              >
                <Trash2Icon className="size-3.5 text-muted-foreground" />
              </Button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
