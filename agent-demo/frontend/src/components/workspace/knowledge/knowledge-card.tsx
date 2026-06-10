"use client";

import { MoreHorizontal, Pencil, Trash2, Database } from "lucide-react";
import { useRouter } from "next/navigation";

import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import type { KnowledgeBase } from "@/core/knowledge";

import { KBTypeBadge } from "./kb-type-badge";

interface KnowledgeCardProps {
  kb: KnowledgeBase;
  onEdit: (kb: KnowledgeBase) => void;
  onDelete: (kb: KnowledgeBase) => void;
}

function getInitials(name: string) {
  return name.slice(0, 2);
}

function getAvatarColor(name: string) {
  const colors = [
    "bg-blue-500",
    "bg-green-500",
    "bg-purple-500",
    "bg-orange-500",
    "bg-pink-500",
    "bg-teal-500",
    "bg-indigo-500",
    "bg-cyan-500",
  ];
  let hash = 0;
  for (let i = 0; i < name.length; i++) {
    hash = name.charCodeAt(i) + ((hash << 5) - hash);
  }
  return colors[Math.abs(hash) % colors.length];
}

export function KnowledgeCard({ kb, onEdit, onDelete }: KnowledgeCardProps) {
  const router = useRouter();

  const handleClick = () => {
    if (kb.type === "general") {
      router.push(`/workspace/knowledge/detail/${kb.id}`);
    } else {
      router.push(`/workspace/knowledge/defect`);
    }
  };

  return (
    <div
      onClick={handleClick}
      className="group relative flex cursor-pointer flex-col rounded-lg border border-border bg-card p-5 shadow-sm transition-all hover:border-primary/40 hover:shadow-md"
    >
      {/* Header: Avatar + Name + Type Badge */}
      <div className="flex items-start gap-3">
        <Avatar className="size-8 shrink-0 rounded-md">
          <AvatarFallback className={`rounded-md text-xs text-white ${getAvatarColor(kb.name)}`}>
            {getInitials(kb.name)}
          </AvatarFallback>
        </Avatar>
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span className="truncate text-sm font-medium text-foreground">{kb.name}</span>
          </div>
          <div className="mt-1">
            <KBTypeBadge type={kb.type} />
          </div>
        </div>

        {/* More menu */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button
              variant="ghost"
              size="icon-sm"
              className="shrink-0 opacity-0 transition-opacity group-hover:opacity-100"
              onClick={(e) => e.stopPropagation()}
            >
              <MoreHorizontal className="size-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem onClick={(e) => { e.stopPropagation(); onEdit(kb); }}>
              <Pencil className="size-4" />
              编辑
            </DropdownMenuItem>
            {kb.type !== "defect" && (
              <>
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  variant="destructive"
                  onClick={(e) => { e.stopPropagation(); onDelete(kb); }}
                >
                  <Trash2 className="size-4" />
                  删除
                </DropdownMenuItem>
              </>
            )}
          </DropdownMenuContent>
        </DropdownMenu>
      </div>

      {/* Description */}
      <p className="mt-3 line-clamp-3 flex-1 text-xs text-muted-foreground">
        {kb.description || "暂无描述"}
      </p>

      {/* Footer: Stats */}
      <div className="mt-4 flex items-center justify-between text-xs text-muted-foreground">
        <div className="flex items-center gap-1">
          <Database className="size-3" />
          <span>{kb.stats?.total_collections ?? 0} 数据集</span>
          <span className="mx-1">·</span>
          <span>{kb.stats?.total_chunks ?? 0} 数据</span>
        </div>
        {kb.config?.vector_model && (
          <span className="truncate max-w-[120px]">{kb.config.vector_model}</span>
        )}
      </div>
    </div>
  );
}
