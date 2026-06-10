"use client";

import { ArrowLeftIcon, Database, FlaskConical, Settings } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useKnowledgeBaseDetail } from "@/core/knowledge";

import { CollectionTable } from "./collection-table";
import { ConfigPanel } from "./config-panel";
import { DataCardView } from "./data-card";
import { SearchTestPanel } from "./search-test";

type TabKey = "collections" | "test" | "config";

const tabs: { key: TabKey; label: string; icon: React.ReactNode }[] = [
  { key: "collections", label: "数据集", icon: <Database className="size-4" /> },
  { key: "test", label: "搜索测试", icon: <FlaskConical className="size-4" /> },
  { key: "config", label: "配置", icon: <Settings className="size-4" /> },
];

export function KBDetailLayout({ kbId }: { kbId: string }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const collectionId = searchParams.get("collectionId");
  const [activeTab, setActiveTab] = useState<TabKey>("collections");
  const { data: kb, isLoading, isError } = useKnowledgeBaseDetail(kbId);

  if (isLoading) {
    return (
      <main className="min-h-screen bg-background px-6 py-6">
        <div className="mx-auto max-w-6xl space-y-4">
          <Skeleton className="h-10 w-64" />
          <Skeleton className="h-[500px] w-full rounded-lg" />
        </div>
      </main>
    );
  }

  if (isError || !kb) {
    return (
      <main className="flex min-h-screen flex-col items-center justify-center bg-background px-6 py-6">
        <p className="text-destructive text-sm">加载知识库失败</p>
        <Button variant="outline" className="mt-4" onClick={() => router.push("/workspace/knowledge")}>
          返回列表
        </Button>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-background px-6 py-6 text-foreground">
      <div className="mx-auto max-w-6xl">
        {/* Breadcrumb + Back */}
        <div className="mb-4 flex items-center gap-3">
          <Button
            variant="ghost"
            size="icon-sm"
            onClick={() => router.push("/workspace/knowledge")}
          >
            <ArrowLeftIcon className="size-4" />
          </Button>
          <div className="flex items-center gap-2 text-sm">
            <span
              className="cursor-pointer text-muted-foreground hover:text-foreground"
              onClick={() => router.push("/workspace/knowledge")}
            >
              知识库
            </span>
            <span className="text-muted-foreground">/</span>
            <span className="font-medium">{kb.name}</span>
          </div>
        </div>

        {/* Tab Bar - hidden when viewing data card */}
        {!collectionId && (
          <div className="mb-6 flex items-center gap-1 border-b border-border">
            {tabs.map((tab) => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key)}
                className={`flex items-center gap-2 border-b-2 px-4 py-2.5 text-sm font-medium transition-colors ${
                  activeTab === tab.key
                    ? "border-primary text-primary"
                    : "border-transparent text-muted-foreground hover:text-foreground"
                }`}
              >
                {tab.icon}
                {tab.label}
              </button>
            ))}
          </div>
        )}

        {/* Tab Content */}
        <div className="flex gap-6">
          <div className="min-w-0 flex-1">
            {collectionId ? (
              <DataCardView
                kbId={kbId}
                collectionId={collectionId}
                kb={kb}
                onBack={() => router.push(`/workspace/knowledge/detail/${kbId}`)}
              />
            ) : (
              <>
                {activeTab === "collections" && <CollectionTable kbId={kbId} kb={kb} />}
                {activeTab === "test" && <SearchTestPanel kbId={kbId} />}
                {activeTab === "config" && <ConfigPanel kb={kb} />}
              </>
            )}
          </div>
        </div>
      </div>
    </main>
  );
}
