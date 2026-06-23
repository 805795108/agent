"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { useDeleteKB } from "@/core/knowledge";
import type { KnowledgeBase } from "@/core/knowledge";

interface DeleteKBConfirmProps {
  kb: KnowledgeBase | null;
  onOpenChange: (open: boolean) => void;
}

export function DeleteKBConfirm({ kb, onOpenChange }: DeleteKBConfirmProps) {
  const deleteKB = useDeleteKB();
  const [error, setError] = useState("");

  const handleDelete = async () => {
    if (!kb) return;
    setError("");
    try {
      await deleteKB.mutateAsync(kb.id);
      onOpenChange(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : "删除失败");
    }
  };

  return (
    <Dialog open={!!kb} onOpenChange={(open) => { if (!open) onOpenChange(false); }}>
      <DialogContent className="sm:max-w-sm">
        <DialogHeader>
          <DialogTitle>确认删除</DialogTitle>
          <DialogDescription>
            确定要删除知识库 <strong className="text-foreground">{kb?.name}</strong> 吗？此操作不可恢复，所有数据集和数据将被永久删除。
          </DialogDescription>
        </DialogHeader>

        {error && <p className="text-sm text-destructive">{error}</p>}

        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            取消
          </Button>
          <Button
            variant="destructive"
            onClick={handleDelete}
            disabled={deleteKB.isPending}
          >
            {deleteKB.isPending ? "删除中..." : "确认删除"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
