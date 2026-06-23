"use client";

import { DownloadIcon, Loader2Icon, UploadIcon } from "lucide-react";
import { useCallback, useRef, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { uploadKBFile } from "@/core/knowledge/api";
import { useCreateKBCollectionFromTemplate } from "@/core/knowledge/hooks";

interface TemplateImportModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  kbId: string;
}

const CSV_TEMPLATE_CONTENT = `q,a
什么是RAG？,"RAG（Retrieval-Augmented Generation）是一种结合信息检索与文本生成的技术架构。"
如何使用向量检索？,"向量检索通过将文本转换为高维向量，然后计算向量之间的相似度来找到最相关的结果。"
`;

function downloadTemplate() {
  const blob = new Blob([CSV_TEMPLATE_CONTENT], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "kb_template.csv";
  a.click();
  URL.revokeObjectURL(url);
}

export function TemplateImportModal({ open, onOpenChange, kbId }: TemplateImportModalProps) {
  const [name, setName] = useState("");
  const [fileId, setFileId] = useState("");
  const [fileName, setFileName] = useState("");
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  const createFromTemplate = useCreateKBCollectionFromTemplate();

  const handleUpload = useCallback(
    async (files: FileList) => {
      const file = files[0];
      if (!file) return;

      if (!file.name.endsWith(".csv")) {
        setError("请上传 CSV 格式文件");
        return;
      }

      setError("");
      setUploading(true);
      try {
        const textContent = await new Promise<string>((resolve, reject) => {
          const reader = new FileReader();
          reader.onload = () => resolve(reader.result as string);
          reader.onerror = reject;
          reader.readAsText(file, "utf-8");
        });

        const resp = await uploadKBFile(kbId, file.name, textContent);
        setFileId(resp.file_id);
        setFileName(file.name);
        if (!name) setName(file.name.replace(/\.csv$/i, ""));
      } catch (e) {
        setError(e instanceof Error ? e.message : "上传失败");
      } finally {
        setUploading(false);
      }
    },
    [kbId, name],
  );

  const handleCreate = async () => {
    if (!fileId) return;
    try {
      await createFromTemplate.mutateAsync({
        kbId,
        name: name || undefined,
        file_id: fileId,
      });
      setName("");
      setFileId("");
      setFileName("");
      onOpenChange(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : "创建失败");
    }
  };

  const handleOpenChange = (nextOpen: boolean) => {
    if (!nextOpen) {
      setName("");
      setFileId("");
      setFileName("");
      setError("");
    }
    onOpenChange(nextOpen);
  };

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>CSV 模板导入</DialogTitle>
          <DialogDescription>
            下载 CSV 模板，填入 QA 数据后上传，系统将自动创建数据集并建立索引
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          {/* Download template */}
          <div className="rounded-lg border border-border bg-muted/30 p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium">步骤 1: 下载模板</p>
                <p className="text-xs text-muted-foreground">
                  CSV 格式，包含 q（问题）和 a（答案）两列
                </p>
              </div>
              <Button variant="outline" size="sm" onClick={downloadTemplate}>
                <DownloadIcon className="size-4" />
                下载模板
              </Button>
            </div>
          </div>

          {/* Upload CSV */}
          <div>
            <label className="mb-1.5 block text-sm font-medium">步骤 2: 上传 CSV 文件</label>
            <div
              onClick={() => inputRef.current?.click()}
              className="flex cursor-pointer items-center justify-center rounded-lg border-2 border-dashed border-border p-6 transition-colors hover:border-primary/40"
            >
              {uploading ? (
                <Loader2Icon className="size-6 animate-spin text-muted-foreground" />
              ) : fileName ? (
                <div className="flex items-center gap-2">
                  <Badge className="bg-emerald-50 text-emerald-600 border-emerald-200">
                    已上传
                  </Badge>
                  <span className="text-sm">{fileName}</span>
                </div>
              ) : (
                <div className="text-center">
                  <UploadIcon className="mx-auto mb-2 size-6 text-muted-foreground" />
                  <p className="text-sm text-muted-foreground">点击选择 CSV 文件</p>
                </div>
              )}
              <input
                ref={inputRef}
                type="file"
                accept=".csv"
                className="hidden"
                onChange={(e) => {
                  if (e.target.files?.length) handleUpload(e.target.files);
                  e.target.value = "";
                }}
              />
            </div>
          </div>

          {/* Name */}
          <div>
            <label className="mb-1.5 block text-sm font-medium">
              步骤 3: 数据集名称（可选）
            </label>
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="默认使用文件名"
            />
          </div>

          {error && <p className="text-sm text-destructive">{error}</p>}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => handleOpenChange(false)}>
            取消
          </Button>
          <Button
            onClick={handleCreate}
            disabled={!fileId || createFromTemplate.isPending}
          >
            {createFromTemplate.isPending ? (
              <>
                <Loader2Icon className="mr-1 size-4 animate-spin" />
                创建中...
              </>
            ) : (
              "创建数据集"
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
