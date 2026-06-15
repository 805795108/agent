"use client";

import { format } from "date-fns";
import { useState, useMemo } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { SettingsSection } from "@/components/workspace/settings/settings-section";
import { useI18n } from "@/core/i18n/hooks";
import { useRunTokenUsage, useThreads } from "@/core/threads/hooks";
import type { RunTokenUsageItem } from "@/core/threads/types";
import { cn } from "@/lib/utils";

const PAGE_SIZE = 20;

type TimeRange = "7d" | "30d" | "all";

function getDateRange(range: TimeRange): { startDate?: string; endDate?: string } {
  if (range === "all") return {};
  const end = new Date();
  const start = new Date();
  start.setDate(start.getDate() - (range === "7d" ? 7 : 30));
  return {
    startDate: start.toISOString(),
    endDate: end.toISOString(),
  };
}

function formatNumber(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(2)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`;
  return n.toLocaleString();
}

export function BillingSettingsPage() {
  const { t } = useI18n();
  const [timeRange, setTimeRange] = useState<TimeRange>("7d");
  const [offset, setOffset] = useState(0);
  const [selectedRun, setSelectedRun] = useState<RunTokenUsageItem | null>(null);

  const dateRange = useMemo(() => getDateRange(timeRange), [timeRange]);
  const { data, isLoading } = useRunTokenUsage({
    ...dateRange,
    offset,
    limit: PAGE_SIZE,
  });
  const { data: threads } = useThreads();

  const threadTitleMap = useMemo(() => {
    const map = new Map<string, string>();
    if (threads) {
      for (const thread of threads) {
        const title =
          (thread.values as Record<string, unknown>)?.title as string | undefined;
        if (title) map.set(thread.thread_id, title);
      }
    }
    return map;
  }, [threads]);

  const items = data?.items ?? [];
  const total = data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const currentPage = Math.floor(offset / PAGE_SIZE) + 1;

  const handleTimeRangeChange = (range: TimeRange) => {
    setTimeRange(range);
    setOffset(0);
  };

  return (
    <SettingsSection
      title={t.settings.billing.title}
      description={t.settings.billing.description}
    >
      {/* Time range filter */}
      <div className="mb-4 flex items-center gap-2">
        {([
          ["7d", t.settings.billing.last7Days],
          ["30d", t.settings.billing.last30Days],
          ["all", t.settings.billing.all],
        ] as const).map(([key, label]) => (
          <Button
            key={key}
            variant={timeRange === key ? "default" : "outline"}
            size="sm"
            onClick={() => handleTimeRangeChange(key)}
          >
            {label}
          </Button>
        ))}
      </div>

      {/* Table */}
      {isLoading ? (
        <div className="text-muted-foreground py-8 text-center text-sm">
          {t.common.loading}
        </div>
      ) : items.length === 0 ? (
        <div className="text-muted-foreground py-8 text-center text-sm">
          {t.settings.billing.noData}
        </div>
      ) : (
        <div className="overflow-x-auto rounded-lg border">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b bg-muted/50">
                <th className="px-4 py-3 text-left font-medium">
                  {t.settings.billing.time}
                </th>
                <th className="px-4 py-3 text-left font-medium">
                  {t.settings.billing.type}
                </th>
                <th className="px-4 py-3 text-left font-medium">
                  {t.settings.billing.projectName}
                </th>
                <th className="px-4 py-3 text-right font-medium">
                  {t.settings.billing.tokenConsumption}
                </th>
                <th className="px-4 py-3 text-center font-medium">
                  {t.settings.billing.detail}
                </th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => {
                const isOnline = item.lead_agent_tokens > 0;
                const threadTitle =
                  threadTitleMap.get(item.thread_id) ?? item.thread_id.slice(0, 8);
                return (
                  <tr key={item.run_id} className="border-b last:border-b-0">
                    <td className="px-4 py-3 whitespace-nowrap">
                      {format(new Date(item.created_at), "yyyy/MM/dd HH:mm:ss")}
                    </td>
                    <td className="px-4 py-3">
                      <Badge
                        variant={isOnline ? "default" : "secondary"}
                        className="text-xs"
                      >
                        {isOnline
                          ? t.settings.billing.onlineUsage
                          : t.settings.billing.subagentUsage}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 max-w-[200px] truncate" title={threadTitle}>
                      {threadTitle}
                    </td>
                    <td className="px-4 py-3 text-right font-mono">
                      {formatNumber(item.total_tokens)}
                    </td>
                    <td className="px-4 py-3 text-center">
                      <Button
                        variant="ghost"
                        size="sm"
                        className="text-xs"
                        onClick={() => setSelectedRun(item)}
                      >
                        {t.settings.billing.detail}
                      </Button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Pagination */}
      {total > 0 && (
        <div className="mt-4 flex items-center justify-between">
          <span className="text-muted-foreground text-sm">
            {offset + 1}-{Math.min(offset + PAGE_SIZE, total)} / {total}
          </span>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={currentPage <= 1}
              onClick={() => setOffset((o) => Math.max(0, o - PAGE_SIZE))}
            >
              ←
            </Button>
            <span className="text-sm">
              {currentPage} / {totalPages}
            </span>
            <Button
              variant="outline"
              size="sm"
              disabled={currentPage >= totalPages}
              onClick={() => setOffset((o) => o + PAGE_SIZE)}
            >
              →
            </Button>
          </div>
        </div>
      )}

      {/* Detail Dialog */}
      <Dialog open={!!selectedRun} onOpenChange={(open) => !open && setSelectedRun(null)}>
        <DialogContent className="sm:max-w-[480px]">
          <DialogHeader>
            <DialogTitle>{t.settings.billing.detailTitle}</DialogTitle>
          </DialogHeader>
          {selectedRun && (
            <div className="space-y-4">
              {/* Basic info */}
              <div className="grid grid-cols-2 gap-3 text-sm">
                <div>
                  <div className="text-muted-foreground">{t.settings.billing.time}</div>
                  <div className="mt-1">
                    {format(new Date(selectedRun.created_at), "yyyy/MM/dd HH:mm:ss")}
                  </div>
                </div>
                <div>
                  <div className="text-muted-foreground">{t.settings.billing.modelName}</div>
                  <div className="mt-1">{selectedRun.model_name ?? "—"}</div>
                </div>
                <div>
                  <div className="text-muted-foreground">{t.settings.billing.status}</div>
                  <div className="mt-1">
                    <Badge
                      variant={selectedRun.status === "success" ? "default" : "destructive"}
                      className="text-xs"
                    >
                      {selectedRun.status}
                    </Badge>
                  </div>
                </div>
                <div>
                  <div className="text-muted-foreground">{t.settings.billing.llmCalls}</div>
                  <div className="mt-1">{selectedRun.llm_call_count}</div>
                </div>
              </div>

              {/* Token breakdown */}
              <div className="rounded-lg border p-3">
                <div className="mb-2 text-sm font-medium">
                  {t.settings.billing.totalTokens}
                </div>
                <div className="text-2xl font-bold font-mono">
                  {formatNumber(selectedRun.total_tokens)}
                </div>
                <div className="text-muted-foreground mt-1 flex gap-4 text-xs">
                  <span>
                    {t.settings.billing.inputTokens}:{" "}
                    {formatNumber(selectedRun.total_input_tokens)}
                  </span>
                  <span>
                    {t.settings.billing.outputTokens}:{" "}
                    {formatNumber(selectedRun.total_output_tokens)}
                  </span>
                </div>
              </div>

              {/* Caller breakdown */}
              <div className="rounded-lg border p-3">
                <div className="mb-2 text-sm font-medium">
                  {t.settings.billing.callerBreakdown}
                </div>
                <div className="space-y-2">
                  {[
                    {
                      label: t.settings.billing.onlineUsage,
                      value: selectedRun.lead_agent_tokens,
                    },
                    {
                      label: t.settings.billing.subagentUsage,
                      value: selectedRun.subagent_tokens,
                    },
                    {
                      label: "Middleware",
                      value: selectedRun.middleware_tokens,
                    },
                  ].map(({ label, value }) => {
                    const pct =
                      selectedRun.total_tokens > 0
                        ? (value / selectedRun.total_tokens) * 100
                        : 0;
                    return (
                      <div key={label} className="flex items-center gap-2 text-sm">
                        <span className="w-20 shrink-0">{label}</span>
                        <div className="bg-muted h-2 flex-1 overflow-hidden rounded-full">
                          <div
                            className={cn(
                              "h-full rounded-full bg-primary transition-all",
                              pct === 0 && "w-0",
                            )}
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <span className="w-16 text-right font-mono text-xs">
                          {formatNumber(value)}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </SettingsSection>
  );
}
