"use client";

import { ArrowLeftIcon, Database, FlaskConical } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useKnowledgeBaseDetail } from "@/core/knowledge";

import { CollectionTable } from "./collection-table";
import { DataCardView } from "./data-card";
import { InfoSidebar } from "./info-sidebar";
import { SearchTestPanel } from "./search-test";

type TabKey = "collections" | "test";

const tabs: { key: TabKey; label: string; icon: React.ReactNode }[] = [
  { key: "collections", label: "数据集", icon: <Database className="size-4" /> },
  { key: "test", label: "搜索测试", icon: <FlaskConical className="size-4" /> },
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
    <main className="min-h-screen bg-background px-4 py-4 text-foreground">
      <div className="mx-auto max-w-[1400px]">
        {/* Breadcrumb + Back */}
        <div className="mb-3 flex items-center gap-3">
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
              根目录
            </span>
            <span className="text-muted-foreground">/</span>
            <span className="font-medium">{kb.name}</span>
          </div>
        </div>

        {/* Tab Bar - centered, hidden when viewing data card */}
        {!collectionId && (
          <div className="relative mb-3 flex items-center border-b border-border">
            <div className="absolute left-1/2 flex -translate-x-1/2 items-center gap-1">
              {tabs.map((tab) => (
                <button
                  key={tab.key}
                  onClick={() => setActiveTab(tab.key)}
                  className={`flex items-center gap-1.5 rounded-t-md border-b-2 px-5 py-2 text-sm font-medium transition-colors ${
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
          </div>
        )}

        {/* Main: Left content + Right Info sidebar */}
        <div className="flex gap-3">
          {/* Left content area */}
          <div className="min-w-0 flex-1 overflow-hidden rounded-lg border border-border bg-card shadow-sm">
            {collectionId ? (
              <div className="p-4">
                <DataCardView
                  kbId={kbId}
                  collectionId={collectionId}
                  kb={kb}
                  onBack={() => router.push(`/workspace/knowledge/detail/${kbId}`)}
                />
              </div>
            ) : (
              <div className="p-4">
                {activeTab === "collections" && <CollectionTable kbId={kbId} kb={kb} />}
                {activeTab === "test" && <SearchTestPanel kbId={kbId} />}
              </div>
            )}
          </div>

          {/* Right Info sidebar - hidden in DataCardView and on small screens */}
          {!collectionId && (
            <aside className="hidden lg:block w-[17rem] shrink-0 overflow-y-auto rounded-lg border border-border bg-card shadow-sm">
              <InfoSidebar kb={kb} />
            </aside>
          )}
        </div>
      </div>
    </main>
  );
}
