"use client";

import {
  FileTextIcon,
  GlobeIcon,
  MoreHorizontal,
  Pencil,
  PlusIcon,
  RefreshCw,
  Search,
  Trash2,
  UploadIcon,
} from "lucide-react";
import { useRouter } from "next/navigation";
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
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import {
  useCreateKBCollection,
  useDeleteKBCollection,
  useKBCollections,
  useRetrainKBCollection,
  useUpdateKBCollection,
} from "@/core/knowledge";
import type { KBCollection, KnowledgeBase } from "@/core/knowledge";

import {
  FileSourceSelector,
  ImportWizard,
  TemplateImportModal,
} from "../import";
import type { ImportSource } from "../import";

interface CollectionTableProps {
  kbId: string;
  kb: KnowledgeBase;
}

function getCollectionIcon(type: string) {
  switch (type) {
    case "link":
      return <GlobeIcon className="size-4 text-blue-500" />;
    default:
      return <FileTextIcon className="size-4 text-green-500" />;
  }
}

function getStatusBadge(status: string) {
  switch (status) {
    case "active":
      return <Badge className="bg-emerald-50 text-emerald-600 border-emerald-200">已就绪</Badge>;
    case "training":
      return <Badge className="bg-amber-50 text-amber-600 border-amber-200">训练中</Badge>;
    case "error":
      return <Badge variant="destructive">错误</Badge>;
    default:
      return <Badge variant="outline">{status}</Badge>;
  }
}

function getTrainingTypeLabel(type?: string) {
  switch (type) {
    case "chunk":
      return "分块存储";
    case "fullText":
      return "全文存储";
    default:
      return "分块存储";
  }
}

function getTypeBadgeLabel(type: string) {
  switch (type) {
    case "link":
      return "LINK";
    case "text":
      return "TXT";
    default:
      return type.toUpperCase().slice(0, 4);
  }
}

function formatDateTime(iso?: string) {
  if (!iso) return "-";
  const d = new Date(iso);
  return d.toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function CollectionTable({ kbId, kb }: CollectionTableProps) {
  const router = useRouter();
  const [searchKey, setSearchKey] = useState("");
  const [page, setPage] = useState(1);
  const [createOpen, setCreateOpen] = useState(false);
  const [editingCol, setEditingCol] = useState<KBCollection | null>(null);
  const [deletingCol, setDeletingCol] = useState<KBCollection | null>(null);
  const [newColName, setNewColName] = useState("");
  const [newColText, setNewColText] = useState("");
  const [editName, setEditName] = useState("");
  const [wizardOpen, setWizardOpen] = useState(false);
  const [wizardSource, setWizardSource] = useState<ImportSource>("fileLocal");
  const [sourceSelectorOpen, setSourceSelectorOpen] = useState(false);
  const [templateOpen, setTemplateOpen] = useState(false);

  const { data, isLoading } = useKBCollections(kbId, { search_key: searchKey, page, page_size: 20 });
  const createCol = useCreateKBCollection();
  const updateCol = useUpdateKBCollection();
  const deleteCol = useDeleteKBCollection();
  const retrainCol = useRetrainKBCollection();

  const collections = data?.list ?? [];
  const total = data?.total ?? 0;

  const handleCreate = async () => {
    if (!newColName.trim()) return;
    await createCol.mutateAsync({
      kbId,
      name: newColName.trim(),
      text: newColText.trim() || undefined,
      type: newColText.trim() ? "text" : "empty",
    });
    setNewColName("");
    setNewColText("");
    setCreateOpen(false);
  };

  const handleEditSave = async () => {
    if (!editingCol || !editName.trim()) return;
    await updateCol.mutateAsync({
      kbId,
      colId: editingCol.id,
      name: editName.trim(),
    });
    setEditingCol(null);
  };

  const handleDelete = async () => {
    if (!deletingCol) return;
    await deleteCol.mutateAsync({ kbId, colId: deletingCol.id });
    setDeletingCol(null);
  };

  const handleToggleForbid = async (col: KBCollection) => {
    await updateCol.mutateAsync({
      kbId,
      colId: col.id,
      forbid: !col.forbid,
    });
  };

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between gap-4">
        <div className="relative flex-1 max-w-xs">
          <Search className="text-muted-foreground absolute left-3 top-1/2 size-4 -translate-y-1/2" />
          <Input
            value={searchKey}
            onChange={(e) => { setSearchKey(e.target.value); setPage(1); }}
            placeholder="搜索数据集..."
            className="pl-9"
          />
        </div>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button size="sm">
              <PlusIcon className="size-4" />
              新建/导入
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem
              onClick={() => setSourceSelectorOpen(true)}
            >
              <FileTextIcon className="size-4" />
              文本数据集
            </DropdownMenuItem>
            <DropdownMenuItem
              onClick={() => setCreateOpen(true)}
            >
              <PlusIcon className="size-4" />
              空白数据集
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem
              onClick={() => setTemplateOpen(true)}
            >
              <UploadIcon className="size-4" />
              CSV 模板导入
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>

      {/* Table */}
      <div className="rounded-lg border border-border">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border bg-muted/50">
                <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground">名称</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground">处理模式</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground">数据量</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground">创建/更新时间</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground">状态</th>
                <th className="px-4 py-3 text-left text-xs font-medium text-muted-foreground">启用</th>
                <th className="px-4 py-3 text-right text-xs font-medium text-muted-foreground">操作</th>
              </tr>
            </thead>
            <tbody>
              {isLoading && (
                <tr>
                  <td colSpan={7} className="px-4 py-8">
                    <div className="space-y-2">
                      {Array.from({ length: 3 }).map((_, i) => (
                        <Skeleton key={i} className="h-8 w-full" />
                      ))}
                    </div>
                  </td>
                </tr>
              )}

              {!isLoading && collections.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-4 py-12 text-center text-muted-foreground">
                    暂无数据集，点击“新建/导入”开始添加数据
                  </td>
                </tr>
              )}

              {collections.map((col) => (
                <tr
                  key={col.id}
                  className="border-b border-border last:border-0 hover:bg-muted/30 cursor-pointer transition-colors"
                  onClick={() => {
                    router.push(`/workspace/knowledge/detail/${kbId}?collectionId=${col.id}`);
                  }}
                >
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      {getCollectionIcon(col.type)}
                      <span className="font-medium">{col.name}</span>
                      <Badge variant="secondary" className="text-[10px] px-1.5 py-0 leading-tight">
                        {getTypeBadgeLabel(col.type)}
                      </Badge>
                      {col.tags?.length > 0 && (
                        <div className="flex gap-1">
                          {col.tags.slice(0, 2).map((tag) => (
                            <Badge key={tag} variant="secondary" className="text-[10px] px-1.5 py-0">
                              {tag}
                            </Badge>
                          ))}
                          {col.tags.length > 2 && (
                            <Badge variant="secondary" className="text-[10px] px-1.5 py-0">
                              +{col.tags.length - 2}
                            </Badge>
                          )}
                        </div>
                      )}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">
                    {getTrainingTypeLabel(col.training_type)}
                  </td>
                  <td className="px-4 py-3 text-muted-foreground">{col.data_count}</td>
                  <td className="px-4 py-3 text-xs text-muted-foreground">
                    <div className="flex flex-col gap-0.5">
                      <span>{formatDateTime(col.created_at)}</span>
                      <span className="text-muted-foreground/70">{formatDateTime(col.updated_at)}</span>
                    </div>
                  </td>
                  <td className="px-4 py-3">{getStatusBadge(col.status)}</td>
                  <td className="px-4 py-3">
                    <Switch
                      checked={!col.forbid}
                      onCheckedChange={() => handleToggleForbid(col)}
                      onClick={(e) => e.stopPropagation()}
                    />
                  </td>
                  <td className="px-4 py-3 text-right">
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button
                          variant="ghost"
                          size="icon-sm"
                          onClick={(e) => e.stopPropagation()}
                        >
                          <MoreHorizontal className="size-4" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem
                          onClick={(e) => {
                            e.stopPropagation();
                            setEditingCol(col);
                            setEditName(col.name);
                          }}
                        >
                          <Pencil className="size-4" />
                          重命名
                        </DropdownMenuItem>
                        <DropdownMenuItem
                          onClick={(e) => {
                            e.stopPropagation();
                            retrainCol.mutate({ kbId, colId: col.id });
                          }}
                        >
                          <RefreshCw className="size-4" />
                          重新训练
                        </DropdownMenuItem>
                        <DropdownMenuSeparator />
                        <DropdownMenuItem
                          variant="destructive"
                          onClick={(e) => {
                            e.stopPropagation();
                            setDeletingCol(col);
                          }}
                        >
                          <Trash2 className="size-4" />
                          删除
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Pagination */}
      {total > 20 && (
        <div className="flex items-center justify-between text-sm text-muted-foreground">
          <span>共 {total} 个数据集</span>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
            >
              上一页
            </Button>
            <span className="flex items-center px-2">
              第 {page} 页 / 共 {Math.ceil(total / 20)} 页
            </span>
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

      {/* Create Collection Dialog */}
      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>创建数据集</DialogTitle>
            <DialogDescription>为知识库 {kb.name} 创建一个新的数据集</DialogDescription>
          </DialogHeader>
          <div className="flex flex-col gap-4">
            <div className="flex flex-col gap-2">
              <label className="text-sm font-medium">名称</label>
              <Input
                value={newColName}
                onChange={(e) => setNewColName(e.target.value)}
                placeholder="输入数据集名称"
                autoFocus
              />
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-sm font-medium">文本内容（可选）</label>
              <Textarea
                value={newColText}
                onChange={(e) => setNewColText(e.target.value)}
                placeholder="粘贴或输入文本内容，留空则创建空数据集"
                rows={6}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateOpen(false)}>取消</Button>
            <Button
              onClick={handleCreate}
              disabled={!newColName.trim() || createCol.isPending}
            >
              {createCol.isPending ? "创建中..." : "创建"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit Collection Dialog */}
      <Dialog open={!!editingCol} onOpenChange={(open) => { if (!open) setEditingCol(null); }}>
        <DialogContent className="sm:max-w-sm">
          <DialogHeader>
            <DialogTitle>重命名数据集</DialogTitle>
          </DialogHeader>
          <Input
            value={editName}
            onChange={(e) => setEditName(e.target.value)}
            placeholder="输入新名称"
            autoFocus
          />
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditingCol(null)}>取消</Button>
            <Button
              onClick={handleEditSave}
              disabled={!editName.trim() || updateCol.isPending}
            >
              {updateCol.isPending ? "保存中..." : "保存"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Collection Confirm */}
      <Dialog open={!!deletingCol} onOpenChange={(open) => { if (!open) setDeletingCol(null); }}>
        <DialogContent className="sm:max-w-sm">
          <DialogHeader>
            <DialogTitle>确认删除</DialogTitle>
            <DialogDescription>
              确定要删除数据集 <strong className="text-foreground">{deletingCol?.name}</strong> 吗？
              所有关联的数据将被永久删除。
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeletingCol(null)}>取消</Button>
            <Button variant="destructive" onClick={handleDelete} disabled={deleteCol.isPending}>
              {deleteCol.isPending ? "删除中..." : "确认删除"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      {/* File Source Selector & Import Wizard */}
      <FileSourceSelector
        open={sourceSelectorOpen}
        onOpenChange={setSourceSelectorOpen}
        onSelect={(source) => {
          setWizardSource(source);
          setWizardOpen(true);
        }}
      />
      <ImportWizard
        open={wizardOpen}
        onOpenChange={setWizardOpen}
        source={wizardSource}
        kbId={kbId}
      />
      <TemplateImportModal
        open={templateOpen}
        onOpenChange={setTemplateOpen}
        kbId={kbId}
      />
    </div>
  );
}
