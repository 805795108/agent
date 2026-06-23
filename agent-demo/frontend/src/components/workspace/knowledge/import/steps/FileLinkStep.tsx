"use client";

import { PlusIcon, Trash2Icon } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import type { ImportSourceItem } from "../types";

interface FileLinkStepProps {
  items: ImportSourceItem[];
  setItems: React.Dispatch<React.SetStateAction<ImportSourceItem[]>>;
}

export function FileLinkStep({ items, setItems }: FileLinkStepProps) {
  const [bulkText, setBulkText] = useState("");

  const addLinks = () => {
    const lines = bulkText
      .split("\n")
      .map((l) => l.trim())
      .filter((l) => l && /^https?:\/\//i.test(l));

    if (!lines.length) return;

    const newItems: ImportSourceItem[] = lines.map((url, i) => ({
      id: `link-${Date.now()}-${i}`,
      sourceName: new URL(url).hostname + new URL(url).pathname.slice(0, 30),
      link: url,
      status: "waiting",
    }));

    setItems((prev) => [...prev, ...newItems]);
    setBulkText("");
  };

  const addSingleLink = () => {
    const url = bulkText.trim();
    if (!url || !/^https?:\/\//i.test(url)) return;

    let name: string;
    try {
      const u = new URL(url);
      name = u.hostname + u.pathname.slice(0, 30);
    } catch {
      name = url.slice(0, 40);
    }

    setItems((prev) => [
      ...prev,
      {
        id: `link-${Date.now()}`,
        sourceName: name,
        link: url,
        status: "waiting",
      },
    ]);
    setBulkText("");
  };

  const removeItem = (id: string) => {
    setItems((prev) => prev.filter((i) => i.id !== id));
  };

  return (
    <div className="space-y-4">
      <div>
        <label className="mb-1.5 block text-sm font-medium">输入网页链接</label>
        <div className="flex gap-2">
          <Input
            value={bulkText}
            onChange={(e) => setBulkText(e.target.value)}
            placeholder="https://example.com/article ..."
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                addSingleLink();
              }
            }}
          />
          <Button size="sm" onClick={addSingleLink} disabled={!bulkText.trim()}>
            <PlusIcon className="size-4" />
            添加
          </Button>
        </div>
        <p className="mt-1 text-xs text-muted-foreground">
          输入 URL 后按 Enter 或点击添加，支持添加多个链接
        </p>
      </div>

      {/* Bulk add */}
      <div>
        <label className="mb-1.5 block text-xs font-medium text-muted-foreground">
          批量添加（每行一个 URL）
        </label>
        <textarea
          value={bulkText}
          onChange={(e) => setBulkText(e.target.value)}
          placeholder={"https://example.com/page1\nhttps://example.com/page2"}
          rows={4}
          className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-primary"
        />
        <Button
          variant="outline"
          size="sm"
          className="mt-1"
          onClick={addLinks}
          disabled={!bulkText.trim()}
        >
          批量导入链接
        </Button>
      </div>

      {/* Link list */}
      {items.length > 0 && (
        <div className="space-y-2">
          <p className="text-xs text-muted-foreground">已添加 {items.length} 个链接</p>
          {items.map((item) => (
            <div
              key={item.id}
              className="flex items-center justify-between rounded-md border border-border bg-muted/30 px-3 py-2"
            >
              <div className="min-w-0 flex-1">
                <div className="truncate text-sm font-medium">{item.sourceName}</div>
                <div className="truncate text-xs text-muted-foreground">{item.link}</div>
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
