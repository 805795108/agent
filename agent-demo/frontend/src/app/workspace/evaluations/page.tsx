"use client";

import { useState } from "react";

import { fetch } from "@/core/api/fetcher";
import { getBackendBaseURL } from "@/core/config";

export default function EvaluationsPage() {
  const [report, setReport] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(false);

  const runEval = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${getBackendBaseURL()}/api/evaluations/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dataset: "evals/datasets/golden.jsonl" }),
      });
      setReport(await response.json());
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-background px-6 py-6 text-foreground">
      <div className="mx-auto flex max-w-5xl flex-col gap-6">
        <section className="rounded-2xl border border-border bg-card p-6 shadow-sm">
          <p className="text-primary text-sm font-semibold">应用评测</p>
          <h1 className="mt-1 text-3xl font-semibold tracking-tight">
            Evaluation 工作台
          </h1>
          <p className="text-muted-foreground mt-2 text-sm">
            管理 golden 数据集、运行回归评测，并沉淀分数、缺失关键词与 LLM-as-Judge 结果。
          </p>
        </section>
        <section className="rounded-xl border border-border bg-card p-5 shadow-sm">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold">Golden Eval</h2>
              <p className="text-muted-foreground text-sm">默认数据集：evals/datasets/golden.jsonl</p>
            </div>
            <button
              type="button"
              onClick={runEval}
              disabled={loading}
              className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-60"
            >
              {loading ? "运行中..." : "运行评测"}
            </button>
          </div>
          <pre className="mt-4 max-h-[520px] overflow-auto rounded-lg bg-muted p-4 text-xs">
            {report ? JSON.stringify(report, null, 2) : "暂无报表"}
          </pre>
        </section>
      </div>
    </main>
  );
}
