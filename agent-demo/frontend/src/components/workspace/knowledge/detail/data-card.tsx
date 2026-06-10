"use client";

import { ArrowLeftIcon, MoreHorizontal, Pencil, PlusIcon, Search, Trash2 } from "lucide-react";
import { useState } from "react";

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
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import {
  useDeleteKBData,
  useInsertKBData,
  useKBData,
  useKBCollectionDetail,
  useUpdateKBData,
} from "@/core/knowledge";
import type { KBData, KnowledgeBase } from "@/core/knowledge";

interface DataCardViewProps {
  kbId: string;
  collectionId: string;
  onBack: () => void;
  kb: KnowledgeBase;
}

export function DataCardView({ kbId, collectionId, onBack, kb }: DataCardViewProps) {
  const [searchKey, setSearchKey] = useState("");
  const [page, setPage] = useState(1);
  const [insertOpen, setInsertOpen] = useState(false);
  const [editingData, setEditingData] = useState<KBData | null>(null);
  const [deletingData, setDeletingData] = useState<KBData | null>(null);
  const [newQ, setNewQ] = useState("");
  const [newA, setNewA] = useState("");
  const [editQ, setEditQ] = useState("");
  const [editA, setEditA] = useState("");

  const { data: collection } = useKBCollectionDetail(kbId, collectionId);
  const { data, isLoading } = useKBData(kbId, collectionId, { search_key: searchKey, page, page_size: 20 });
  const insertData = useInsertKBData();
  const updateData = useUpdateKBData();
  const deleteData = useDeleteKBData();

  const dataList = data?.list ?? [];
  const total = data?.total ?? 0;

  const handleInsert = async () => {
    if (!newQ.trim()) return;
    await insertData.mutateAsync({
      kbId,
      colId: collectionId,
      q: newQ.trim(),
      a: newA.trim() || undefined,
    });
    setNewQ("");
    setNewA("");
    setInsertOpen(false);
  };

  const handleEditSave = async () => {
    if (!editingData) return;
    await updateData.mutateAsync({
      kbId,
      colId: collectionId,
      id: editingData.id,
      q: editQ.trim(),
      a: editA.trim() || undefined,
    });
    setEditingData(null);
  };

  const handleDelete = async () => {
    if (!deletingData) return;
    await deleteData.mutateAsync({
      kbId,
      colId: collectionId,
      dataId: deletingData.id,
    });
    setDeletingData(null);
  };

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="icon-sm" onClick={onBack}>
            <ArrowLeftIcon className="size-4" />
          </Button>
          <div>
            <h3 className="text-sm font-semibold">{collection?.name || "数据集"}</h3>
            <p className="text-xs text-muted-foreground">
              {total} 条数据 · {collection?.training_type || "分块"}模式
            </p>
          </div>
        </div>
        <Button size="sm" onClick={() => setInsertOpen(true)}>
          <PlusIcon className="size-4" />
          插入数据
        </Button>
      </div>

      {/* Search */}
      <div className="relative max-w-xs">
        <Search className="text-muted-foreground absolute left-3 top-1/2 size-4 -translate-y-1/2" />
        <Input
          value={searchKey}
          onChange={(e) => { setSearchKey(e.target.value); setPage(1); }}
          placeholder="搜索数据..."
          className="pl-9"
        />
      </div>

      {/* Data Cards */}
      <div className="space-y-3">
        {isLoading && (
          <div className="space-y-3">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-24 w-full rounded-lg" />
            ))}
          </div>
        )}

        {!isLoading && dataList.length === 0 && (
          <div className="flex flex-col items-center justify-center py-16 text-center">
            <p className="text-muted-foreground text-sm">暂无数据</p>
            <Button variant="outline" className="mt-4" onClick={() => setInsertOpen(true)}>
              <PlusIcon className="size-4" />
              插入第一条数据
            </Button>
          </div>
        )}

        {dataList.map((item) => (
          <div
            key={item.id}
            className="group rounded-lg border border-border bg-card p-4 shadow-sm transition-colors hover:border-primary/30"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <Badge variant="outline" className="text-[10px]">
                    #{item.chunk_index}
                  </Badge>
                  <span className="text-[10px] text-muted-foreground font-mono">
                    {item.id.slice(0, 8)}
                  </span>
                </div>
                <div className="mt-2">
                  <p className="whitespace-pre-wrap text-sm">{item.q}</p>
                  {item.a && (
                    <div className="mt-2 rounded-md bg-muted/50 p-3">
                      <p className="text-xs font-medium text-muted-foreground">A:</p>
                      <p className="mt-1 whitespace-pre-wrap text-sm text-muted-foreground">{item.a}</p>
                    </div>
                  )}
                </div>
              </div>

              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button
                    variant="ghost"
                    size="icon-sm"
                    className="shrink-0 opacity-0 transition-opacity group-hover:opacity-100"
                  >
                    <MoreHorizontal className="size-4" />
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem
                    onClick={() => {
                      setEditingData(item);
                      setEditQ(item.q);
                      setEditA(item.a || "");
                    }}
                  >
                    <Pencil className="size-4" />
                    编辑
                  </DropdownMenuItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem
                    variant="destructive"
                    onClick={() => setDeletingData(item)}
                  >
                    <Trash2 className="size-4" />
                    删除
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          </div>
        ))}
      </div>

      {/* Pagination */}
      {total > 20 && (
        <div className="flex items-center justify-between text-sm text-muted-foreground">
          <span>共 {total} 条数据</span>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
              上一页
            </Button>
            <span className="flex items-center px-2">第 {page} 页 / 共 {Math.ceil(total / 20)} 页</span>
            <Button
              variant="outline"
              size="sm"
              disabled={page >= Math.ceil(total / 20)}
              onClick={() => setPage((p) => p + 1)}
            >
              下一页
            </Button>
          </div>
        </div>
      )}

      {/* Insert Data Dialog */}
      <Dialog open={insertOpen} onOpenChange={setInsertOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>插入数据</DialogTitle>
            <DialogDescription>向数据集添加新的数据条目</DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="flex flex-col gap-2">
              <label className="text-sm font-medium">问题 (Q)</label>
              <Textarea
                value={newQ}
                onChange={(e) => setNewQ(e.target.value)}
                placeholder="输入问题或文本内容"
                rows={4}
                autoFocus
              />
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-sm font-medium">答案 (A) - 可选</label>
              <Textarea
                value={newA}
                onChange={(e) => setNewA(e.target.value)}
                placeholder="输入答案（可选）"
                rows={3}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setInsertOpen(false)}>取消</Button>
            <Button onClick={handleInsert} disabled={!newQ.trim() || insertData.isPending}>
              {insertData.isPending ? "插入中..." : "插入"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit Data Dialog */}
      <Dialog open={!!editingData} onOpenChange={(open) => { if (!open) setEditingData(null); }}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>编辑数据</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div className="flex flex-col gap-2">
              <label className="text-sm font-medium">问题 (Q)</label>
              <Textarea value={editQ} onChange={(e) => setEditQ(e.target.value)} rows={4} />
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-sm font-medium">答案 (A)</label>
              <Textarea value={editA} onChange={(e) => setEditA(e.target.value)} rows={3} />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditingData(null)}>取消</Button>
            <Button onClick={handleEditSave} disabled={updateData.isPending}>
              {updateData.isPending ? "保存中..." : "保存"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Data Confirm */}
      <Dialog open={!!deletingData} onOpenChange={(open) => { if (!open) setDeletingData(null); }}>
        <DialogContent className="sm:max-w-sm">
          <DialogHeader>
            <DialogTitle>确认删除</DialogTitle>
            <DialogDescription>
              确定要删除这条数据吗？此操作不可恢复。
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeletingData(null)}>取消</Button>
            <Button variant="destructive" onClick={handleDelete} disabled={deleteData.isPending}>
              {deleteData.isPending ? "删除中..." : "确认删除"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
