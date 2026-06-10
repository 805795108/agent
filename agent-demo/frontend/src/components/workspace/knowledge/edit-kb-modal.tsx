"use client";

import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useUpdateKB } from "@/core/knowledge";
import type { KnowledgeBase } from "@/core/knowledge";

interface EditKBModalProps {
  kb: KnowledgeBase | null;
  onOpenChange: (open: boolean) => void;
}

export function EditKBModal({ kb, onOpenChange }: EditKBModalProps) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const updateKB = useUpdateKB();

  useEffect(() => {
    if (kb) {
      setName(kb.name);
      setDescription(kb.description || "");
    }
  }, [kb]);

  const handleSave = async () => {
    if (!kb || !name.trim()) return;
    await updateKB.mutateAsync({
      kbId: kb.id,
      name: name.trim(),
      description: description.trim(),
    });
    onOpenChange(false);
  };

  return (
    <Dialog open={!!kb} onOpenChange={(open) => { if (!open) onOpenChange(false); }}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>编辑知识库</DialogTitle>
        </DialogHeader>

        <div className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <label className="text-sm font-medium">名称</label>
            <div className="flex items-center gap-3">
              <div className="flex size-9 shrink-0 items-center justify-center rounded-md bg-muted text-lg">
                {kb?.avatar || "📚"}
              </div>
              <Input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="输入知识库名称"
                maxLength={30}
                autoFocus
              />
            </div>
          </div>

          <div className="flex flex-col gap-2">
            <label className="text-sm font-medium">描述</label>
            <Textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="输入知识库描述（可选）"
              rows={3}
            />
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            取消
          </Button>
          <Button
            onClick={handleSave}
            disabled={!name.trim() || updateKB.isPending}
          >
            {updateKB.isPending ? "保存中..." : "保存"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
