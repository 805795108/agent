"use client";

import { PlusIcon, Trash2Icon } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import type { ImportSourceItem } from "../types";

interface FileCustomTextStepProps {
  items: ImportSourceItem[];
  setItems: React.Dispatch<React.SetStateAction<ImportSourceItem[]>>;
}

export function FileCustomTextStep({ items, setItems }: FileCustomTextStepProps) {
  const [name, setName] = useState("");
  const [text, setText] = useState("");

  const addItem = () => {
    const trimmedText = text.trim();
    const trimmedName = name.trim();
    if (!trimmedText) return;

    setItems((prev) => [
      ...prev,
      {
        id: `text-${Date.now()}`,
        sourceName: trimmedName || `自定义文本-${prev.length + 1}`,
        rawText: trimmedText,
        status: "waiting",
      },
    ]);
    setName("");
    setText("");
  };

  const removeItem = (id: string) => {
    setItems((prev) => prev.filter((i) => i.id !== id));
  };

  return (
    <div className="space-y-4">
      <div>
        <label className="mb-1.5 block text-sm font-medium">数据集名称</label>
        <Input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="例如：产品 FAQ、技术规范"
        />
      </div>

      <div>
        <label className="mb-1.5 block text-sm font-medium">文本内容</label>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="粘贴或输入文本内容..."
          rows={8}
          className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-primary"
        />
        <div className="mt-1 flex items-center justify-between">
          <span className="text-xs text-muted-foreground">
            {text.length > 0 ? `${text.length} 字符` : ""}
          </span>
          <Button size="sm" onClick={addItem} disabled={!text.trim()}>
            <PlusIcon className="size-4" />
            添加到列表
          </Button>
        </div>
      </div>

      {/* Items list */}
      {items.length > 0 && (
        <div className="space-y-2">
          <p className="text-xs text-muted-foreground">已添加 {items.length} 个文本数据集</p>
          {items.map((item) => (
            <div
              key={item.id}
              className="flex items-center justify-between rounded-md border border-border bg-muted/30 px-3 py-2"
            >
              <div className="min-w-0 flex-1">
                <div className="truncate text-sm font-medium">{item.sourceName}</div>
                <div className="truncate text-xs text-muted-foreground">
                  {item.rawText?.slice(0, 80)}...
                </div>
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
