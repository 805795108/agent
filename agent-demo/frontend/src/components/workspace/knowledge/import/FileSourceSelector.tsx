"use client";

import { FileTextIcon, GlobeIcon, PenLineIcon } from "lucide-react";

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

import type { ImportSource } from "./types";

interface FileSourceSelectorProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSelect: (source: ImportSource) => void;
}

const sources: {
  key: ImportSource;
  icon: React.ReactNode;
  title: string;
  desc: string;
}[] = [
  {
    key: "fileLocal",
    icon: <FileTextIcon className="size-6 text-blue-500" />,
    title: "本地文件",
    desc: "上传 txt、md、csv、pdf、docx 等文件",
  },
  {
    key: "fileLink",
    icon: <GlobeIcon className="size-6 text-emerald-500" />,
    title: "网页链接",
    desc: "输入网页 URL，自动抓取内容",
  },
  {
    key: "fileCustom",
    icon: <PenLineIcon className="size-6 text-purple-500" />,
    title: "自定义文本",
    desc: "手动输入或粘贴文本内容",
  },
];

export function FileSourceSelector({ open, onOpenChange, onSelect }: FileSourceSelectorProps) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>选择数据来源</DialogTitle>
          <DialogDescription>选择一种方式导入数据到知识库</DialogDescription>
        </DialogHeader>
        <div className="grid gap-3">
          {sources.map((s) => (
            <button
              key={s.key}
              type="button"
              onClick={() => {
                onSelect(s.key);
                onOpenChange(false);
              }}
              className="flex items-center gap-4 rounded-lg border border-border p-4 text-left transition-colors hover:border-primary hover:bg-primary/5"
            >
              <div className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-muted">
                {s.icon}
              </div>
              <div>
                <div className="text-sm font-medium">{s.title}</div>
                <div className="text-xs text-muted-foreground">{s.desc}</div>
              </div>
            </button>
          ))}
        </div>
      </DialogContent>
    </Dialog>
  );
}
