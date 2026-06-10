"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { useUpdateKB } from "@/core/knowledge";
import type { KnowledgeBase } from "@/core/knowledge";

interface ConfigPanelProps {
  kb: KnowledgeBase;
}

export function ConfigPanel({ kb }: ConfigPanelProps) {
  const [name, setName] = useState(kb.name);
  const [description, setDescription] = useState(kb.description || "");
  const [vectorModel, setVectorModel] = useState(kb.config?.vector_model || "");
  const [agentModel, setAgentModel] = useState(kb.config?.agent_model || "");
  const [chunkSize, setChunkSize] = useState(String(kb.config?.chunk_settings?.chunk_size ?? 500));
  const [overlap, setOverlap] = useState(String(kb.config?.chunk_settings?.overlap ?? 50));
  const [chunkSplitMode, setChunkSplitMode] = useState(kb.config?.chunk_settings?.chunk_split_mode || "smart");

  const updateKB = useUpdateKB();

  const handleSave = () => {
    updateKB.mutate({
      kbId: kb.id,
      name: name.trim(),
      description: description.trim(),
      config: {
        vector_model: vectorModel || undefined,
        agent_model: agentModel || undefined,
        chunk_settings: {
          chunk_size: Number(chunkSize) || 500,
          overlap: Number(overlap) || 50,
          chunk_split_mode: chunkSplitMode,
        },
      },
    });
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div className="rounded-lg border border-border bg-card p-6 shadow-sm">
        <h3 className="mb-4 text-lg font-semibold">基本信息</h3>
        <div className="space-y-4">
          <div className="flex flex-col gap-2">
            <label className="text-sm font-medium">名称</label>
            <Input value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-sm font-medium">描述</label>
            <Textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={3} />
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-sm font-medium">知识库 ID</label>
            <Input value={kb.id} disabled className="opacity-60" />
          </div>
        </div>
      </div>

      <div className="rounded-lg border border-border bg-card p-6 shadow-sm">
        <h3 className="mb-4 text-lg font-semibold">模型配置</h3>
        <div className="space-y-4">
          <div className="flex flex-col gap-2">
            <label className="text-sm font-medium">向量模型</label>
            <Input
              value={vectorModel}
              onChange={(e) => setVectorModel(e.target.value)}
              placeholder="例如: text-embedding-3-small"
            />
            <p className="text-xs text-muted-foreground">用于将文本转换为向量表示</p>
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-sm font-medium">Agent 模型</label>
            <Input
              value={agentModel}
              onChange={(e) => setAgentModel(e.target.value)}
              placeholder="例如: gpt-4o-mini"
            />
            <p className="text-xs text-muted-foreground">用于知识库相关的智能处理</p>
          </div>
        </div>
      </div>

      <div className="rounded-lg border border-border bg-card p-6 shadow-sm">
        <h3 className="mb-4 text-lg font-semibold">分块设置</h3>
        <div className="space-y-4">
          <div className="flex flex-col gap-2">
            <label className="text-sm font-medium">分块模式</label>
            <Select value={chunkSplitMode} onValueChange={setChunkSplitMode}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="smart">智能分块</SelectItem>
                <SelectItem value="fixed">固定长度分块</SelectItem>
                <SelectItem value="sentence">按句子分块</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="flex flex-col gap-2">
              <label className="text-sm font-medium">分块大小</label>
              <Input
                type="number"
                value={chunkSize}
                onChange={(e) => setChunkSize(e.target.value)}
                min={100}
                max={10000}
              />
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-sm font-medium">重叠大小</label>
              <Input
                type="number"
                value={overlap}
                onChange={(e) => setOverlap(e.target.value)}
                min={0}
                max={1000}
              />
            </div>
          </div>
        </div>
      </div>

      <div className="flex justify-end gap-3">
        <Button onClick={handleSave} disabled={updateKB.isPending}>
          {updateKB.isPending ? "保存中..." : "保存配置"}
        </Button>
      </div>
    </div>
  );
}
