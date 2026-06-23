"use client";

import { Pencil, Settings2, User } from "lucide-react";
import { useState } from "react";

import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Switch } from "@/components/ui/switch";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { useUpdateKB } from "@/core/knowledge";
import type { KnowledgeBase } from "@/core/knowledge";

import { EditKBModal } from "../edit-kb-modal";
import { KBTypeBadge } from "../kb-type-badge";

/* ---------- 模型选项（硬编码 MVP，后续可改 API 获取） ---------- */

const EMBEDDING_MODELS = [
  { value: "text-embedding-3-small", label: "text-embedding-3-small" },
  { value: "text-embedding-3-large", label: "text-embedding-3-large" },
  { value: "text-embedding-ada-002", label: "text-embedding-ada-002" },
];

const LLM_MODELS = [
  { value: "gpt-4o-mini", label: "gpt-4o-mini" },
  { value: "gpt-4o", label: "gpt-4o" },
  { value: "gpt-5.4-mini", label: "gpt-5.4-mini" },
  { value: "gpt-5.4", label: "gpt-5.4" },
];

/* ---------- Component ---------- */

interface InfoSidebarProps {
  kb: KnowledgeBase;
}

export function InfoSidebar({ kb }: InfoSidebarProps) {
  const [editOpen, setEditOpen] = useState(false);

  const [vectorModel, setVectorModel] = useState(
    kb.config?.vector_model ?? "text-embedding-3-small",
  );
  const [agentModel, setAgentModel] = useState(
    kb.config?.agent_model ?? "gpt-4o-mini",
  );
  const [vlmModel, setVlmModel] = useState(
    kb.config?.vlm_model ?? "gpt-4o-mini",
  );
  const [autoSync, setAutoSync] = useState(false);

  const updateKB = useUpdateKB();

  const handleModelChange = (field: "vector_model" | "agent_model" | "vlm_model", value: string) => {
    if (field === "vector_model") setVectorModel(value);
    else if (field === "agent_model") setAgentModel(value);
    else setVlmModel(value);
    updateKB.mutate({ kbId: kb.id, config: { [field]: value } });
  };

  return (
    <div className="flex h-full flex-col p-5 text-sm">
      {/* ---- Header: Avatar + Name + Edit ---- */}
      <div className="flex items-center gap-2">
        <Avatar className="size-5 shrink-0 rounded-sm">
          <AvatarFallback className="rounded-sm bg-primary/80 text-[10px] text-white">
            {kb.name.slice(0, 1)}
          </AvatarFallback>
        </Avatar>
        <span className="flex-1 truncate font-semibold text-foreground">
          {kb.name}
        </span>
        <button
          type="button"
          className="text-muted-foreground transition-colors hover:text-primary"
          onClick={() => setEditOpen(true)}
        >
          <Pencil className="size-3.5" />
        </button>
      </div>

      {/* ---- Type Badge ---- */}
      <div className="mt-2">
        <KBTypeBadge type={kb.type} />
      </div>

      {/* ---- Description ---- */}
      <p className="mt-3 line-clamp-3 text-xs text-muted-foreground break-all">
        {kb.description || "暂无描述"}
      </p>

      <Separator className="my-4" />

      {/* ---- KB ID ---- */}
      <Field label="知识库 ID">
        <span className="break-all font-mono text-xs text-muted-foreground select-all">
          {kb.id}
        </span>
      </Field>

      {/* ---- 索引模型 ---- */}
      <div className="mt-5">
        <Field label="索引模型">
          <Select
            value={vectorModel}
            onValueChange={(v) => handleModelChange("vector_model", v)}
          >
            <SelectTrigger className="h-8 w-full text-xs">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {EMBEDDING_MODELS.map((m) => (
                <SelectItem key={m.value} value={m.value}>
                  {m.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </Field>
      </div>

      {/* ---- 文本理解模型 ---- */}
      <div className="mt-5">
        <Field label="文本理解模型">
          <Select
            value={agentModel}
            onValueChange={(v) => handleModelChange("agent_model", v)}
          >
            <SelectTrigger className="h-8 w-full text-xs">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {LLM_MODELS.map((m) => (
                <SelectItem key={m.value} value={m.value}>
                  {m.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </Field>
      </div>

      {/* ---- 图片理解模型 ---- */}
      <div className="mt-5">
        <Field label="图片理解模型">
          <Select
            value={vlmModel}
            onValueChange={(v) => handleModelChange("vlm_model", v)}
          >
            <SelectTrigger className="h-8 w-full text-xs">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {LLM_MODELS.map((m) => (
                <SelectItem key={m.value} value={m.value}>
                  {m.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </Field>
      </div>

      {/* ---- 定时同步 ---- */}
      <div className="mt-5 flex items-center justify-between">
        <div className="flex items-center gap-1">
          <span className="text-xs font-medium">定时同步</span>
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <button type="button" className="text-muted-foreground">
                  <Settings2 className="size-3" />
                </button>
              </TooltipTrigger>
              <TooltipContent side="top" className="max-w-48 text-xs">
                开启后系统将自动同步数据源变更到知识库
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        </div>
        <Switch
          checked={autoSync}
          onCheckedChange={setAutoSync}
          className="scale-90"
        />
      </div>

      <Separator className="my-4" />

      {/* ---- 协作者 ---- */}
      <Field label="协作者">
        <div className="flex items-center gap-2 rounded-md border border-border bg-muted/40 px-2.5 py-1.5">
          <User className="size-4 text-green-600" />
          <span className="flex-1 truncate text-xs">暂无协作者</span>
          <button
            type="button"
            className="text-muted-foreground transition-colors hover:text-foreground"
          >
            <Settings2 className="size-3.5" />
          </button>
        </div>
      </Field>

      {/* ---- Edit Modal ---- */}
      <EditKBModal kb={editOpen ? kb : null} onOpenChange={setEditOpen} />
    </div>
  );
}

/* ---------- Helper ---------- */

function Field({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  return (
    <div className="flex flex-col gap-1.5">
      <span className="text-xs font-medium text-foreground">{label}</span>
      {children}
    </div>
  );
}
