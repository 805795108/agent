"use client";

import { ActivityIcon } from "lucide-react";
import { useState } from "react";

import { fetch } from "@/core/api/fetcher";
import { getBackendBaseURL } from "@/core/config";

export default function TracePage() {
  const [threadId, setThreadId] = useState("");
  const [runId, setRunId] = useState("");
  const [trace, setTrace] = useState<Record<string, unknown> | null>(null);
  const timeline = (trace?.timeline ?? []) as Array<Record<string, unknown>>;

  return (
    <main className="min-h-screen bg-background px-6 py-6">
      <div className="mx-auto max-w-5xl space-y-6">
        <section className="rounded-2xl border bg-card p-6 shadow-sm">
          <div className="flex items-center gap-2">
            <ActivityIcon className="size-5 text-primary" />
            <p className="text-primary text-sm font-semibold">调用链面板</p>
          </div>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">
            运行事件时间线
          </h1>
          <div className="mt-5 grid gap-2 md:grid-cols-[1fr_1fr_auto]">
            <input
              value={threadId}
              onChange={(event) => setThreadId(event.target.value)}
              placeholder="会话 ID"
              className="rounded-lg border border-input bg-background px-3 py-2 text-sm"
            />
            <input
              value={runId}
              onChange={(event) => setRunId(event.target.value)}
              placeholder="运行 ID"
              className="rounded-lg border border-input bg-background px-3 py-2 text-sm"
            />
            <button
              className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground"
              onClick={async () => {
                const response = await fetch(
                  `${getBackendBaseURL()}/api/trace/${threadId}/runs/${runId}`,
                );
                setTrace(await response.json());
              }}
            >
              加载
            </button>
          </div>
        </section>
        <section className="rounded-2xl border bg-card p-5 shadow-sm">
          <h2 className="text-lg font-semibold">时间线</h2>
          <div className="mt-4 space-y-3">
            {timeline.map((event, index) => (
              <div key={`${event.event_type ?? "event"}-${index}`} className="rounded-lg border bg-muted/40 p-4">
                <div className="flex items-center justify-between gap-3">
                  <div className="font-medium">{String(event.name ?? event.event_type ?? "event")}</div>
                  <span className="rounded-full bg-primary/10 px-2 py-1 text-xs text-primary">
                    {String(event.kind ?? "event")}
                  </span>
                </div>
                <div className="text-muted-foreground mt-1 text-xs">
                  {String(event.event_type ?? "")} · {String(event.ts ?? "")}
                </div>
              </div>
            ))}
            {!timeline.length && (
              <p className="text-muted-foreground text-sm">加载一次运行调用链以查看事件。</p>
            )}
          </div>
        </section>
        <details className="rounded-2xl border bg-card p-4 text-xs shadow-sm">
          <summary className="cursor-pointer text-sm font-medium">原始事件 JSON</summary>
          <pre className="mt-3 overflow-auto">
            {trace ? JSON.stringify(trace, null, 2) : "{}"}
          </pre>
        </details>
      </div>
    </main>
  );
}
