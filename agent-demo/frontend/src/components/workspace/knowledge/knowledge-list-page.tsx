"use client";

import { PlusIcon, Search } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useKnowledgeBases } from "@/core/knowledge";
import type { KnowledgeBase } from "@/core/knowledge";

import { CreateKBModal } from "./create-kb-modal";
import { DeleteKBConfirm } from "./delete-kb-confirm";
import { EditKBModal } from "./edit-kb-modal";
import { KnowledgeCard } from "./knowledge-card";

export function KnowledgeListPage() {
  const [searchKey, setSearchKey] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [editingKB, setEditingKB] = useState<KnowledgeBase | null>(null);
  const [deletingKB, setDeletingKB] = useState<KnowledgeBase | null>(null);

  const { data: kbList, isLoading, isError } = useKnowledgeBases();

  // Defensive: ensure kbList is always an array
  const safeKbList = Array.isArray(kbList) ? kbList : [];

  const filteredList = safeKbList.filter((kb) => {
    if (!searchKey.trim()) return true;
    const key = searchKey.toLowerCase();
    return (
      kb.name.toLowerCase().includes(key) ||
      kb.description?.toLowerCase().includes(key)
    );
  });

  return (
    <main className="min-h-screen bg-background px-6 py-6 text-foreground">
      <div className="mx-auto flex max-w-6xl flex-col gap-6">
        {/* Header */}
        <section className="rounded-2xl border border-border bg-card p-6 shadow-sm">
          <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
            <div>
              <h1 className="text-2xl font-semibold tracking-tight">知识库</h1>
              <p className="text-muted-foreground mt-1 text-sm">
                管理你的通用知识库和缺陷知识库
              </p>
            </div>
            <Button onClick={() => setCreateOpen(true)}>
              <PlusIcon className="size-4" />
              新建知识库
            </Button>
          </div>
        </section>

        {/* Search bar */}
        <section className="relative">
          <Search className="text-muted-foreground absolute left-3 top-1/2 size-4 -translate-y-1/2" />
          <Input
            value={searchKey}
            onChange={(e) => setSearchKey(e.target.value)}
            placeholder="搜索知识库..."
            className="pl-9"
          />
        </section>

        {/* KB Card Grid */}
        <section>
          {isLoading && (
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {Array.from({ length: 6 }).map((_, i) => (
                <Skeleton key={i} className="h-[180px] rounded-lg" />
              ))}
            </div>
          )}

          {isError && (
            <div className="flex flex-col items-center justify-center py-20 text-center">
              <p className="text-destructive text-sm">加载知识库列表失败</p>
              <p className="text-muted-foreground mt-1 text-xs">请检查后端服务是否正常运行</p>
            </div>
          )}

          {!isLoading && !isError && filteredList.length === 0 && (
            <div className="flex flex-col items-center justify-center py-20 text-center">
              <p className="text-muted-foreground text-sm">
                {searchKey ? "没有找到匹配的知识库" : "暂无知识库"}
              </p>
              {!searchKey && (
                <Button variant="outline" className="mt-4" onClick={() => setCreateOpen(true)}>
                  <PlusIcon className="size-4" />
                  创建第一个知识库
                </Button>
              )}
            </div>
          )}

          {!isLoading && !isError && filteredList.length > 0 && (
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {filteredList.map((kb) => (
                <KnowledgeCard
                  key={kb.id}
                  kb={kb}
                  onEdit={setEditingKB}
                  onDelete={setDeletingKB}
                />
              ))}
            </div>
          )}
        </section>
      </div>

      {/* Modals */}
      <CreateKBModal open={createOpen} onOpenChange={setCreateOpen} />
      <EditKBModal kb={editingKB} onOpenChange={(open) => { if (!open) setEditingKB(null); }} />
      <DeleteKBConfirm kb={deletingKB} onOpenChange={(open) => { if (!open) setDeletingKB(null); }} />
    </main>
  );
}
