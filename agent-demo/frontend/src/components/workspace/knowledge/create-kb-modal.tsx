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
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { useCreateKB } from "@/core/knowledge";
import type { KBType } from "@/core/knowledge";

interface CreateKBModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

const defaultAvatars: Record<KBType, string> = {
  general: "📚",
  defect: "🐛",
};

export function CreateKBModal({ open, onOpenChange }: CreateKBModalProps) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [kbType, setKbType] = useState<KBType>("general");
  const createKB = useCreateKB();

  const handleCreate = async () => {
    if (!name.trim()) return;
    await createKB.mutateAsync({
      type: kbType,
      name: name.trim(),
      avatar: defaultAvatars[kbType],
      description: description.trim(),
    });
    setName("");
    setDescription("");
    setKbType("general");
    onOpenChange(false);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>新建知识库</DialogTitle>
          <DialogDescription>创建一个新的知识库来管理你的知识数据</DialogDescription>
        </DialogHeader>

        <div className="flex flex-col gap-4">
          {/* Type selection */}
          <div className="flex flex-col gap-2">
            <label className="text-sm font-medium">知识库类型</label>
            <Select value={kbType} onValueChange={(v) => setKbType(v as KBType)}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="general">
                  <div className="flex items-center gap-2">
                    <span>📚</span>
                    <span>通用知识库</span>
                  </div>
                </SelectItem>
                <SelectItem value="defect">
                  <div className="flex items-center gap-2">
                    <span>🐛</span>
                    <span>缺陷知识库</span>
                  </div>
                </SelectItem>
              </SelectContent>
            </Select>
            <p className="text-xs text-muted-foreground">
              {kbType === "general"
                ? "支持文档、网页等多种数据源的导入与管理"
                : "用于管理缺陷知识卡片"}
            </p>
          </div>

          {/* Name */}
          <div className="flex flex-col gap-2">
            <label className="text-sm font-medium">名称</label>
            <div className="flex items-center gap-3">
              <div className="flex size-9 shrink-0 items-center justify-center rounded-md bg-muted text-lg">
                {defaultAvatars[kbType]}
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

          {/* Description */}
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
            onClick={handleCreate}
            disabled={!name.trim() || createKB.isPending}
          >
            {createKB.isPending ? "创建中..." : "创建"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
