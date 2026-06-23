"use client";

import { Input } from "@/components/ui/input";

import type { ImportChunkSettings } from "../types";

interface DataProcessStepProps {
  settings: ImportChunkSettings;
  setSettings: React.Dispatch<React.SetStateAction<ImportChunkSettings>>;
}

const CHUNK_MODES = [
  { value: "chunk", label: "分块训练", desc: "将文本按大小切分为多个块，适合长文档" },
  { value: "fullText", label: "全文训练", desc: "将整段文本作为一个数据条目" },
  { value: "qa", label: "QA 问答对", desc: "从文本中自动提取问答对（需要格式化输入）" },
];

export function DataProcessStep({ settings, setSettings }: DataProcessStepProps) {
  return (
    <div className="space-y-5">
      <div>
        <label className="mb-2 block text-sm font-medium">训练模式</label>
        <div className="grid gap-2">
          {CHUNK_MODES.map((mode) => (
            <button
              key={mode.value}
              type="button"
              onClick={() =>
                setSettings((prev) => ({ ...prev, training_type: mode.value }))
              }
              className={`flex flex-col rounded-lg border p-3 text-left transition-colors ${
                settings.training_type === mode.value
                  ? "border-primary bg-primary/5"
                  : "border-border hover:border-primary/30"
              }`}
            >
              <span className="text-sm font-medium">{mode.label}</span>
              <span className="text-xs text-muted-foreground">{mode.desc}</span>
            </button>
          ))}
        </div>
      </div>

      {settings.training_type === "chunk" && (
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="mb-1.5 block text-sm font-medium">分块大小</label>
            <Input
              type="number"
              min={100}
              max={10000}
              step={100}
              value={settings.chunk_size ?? 1000}
              onChange={(e) =>
                setSettings((prev) => ({
                  ...prev,
                  chunk_size: Math.max(100, Math.min(10000, Number(e.target.value) || 1000)),
                }))
              }
            />
            <p className="mt-1 text-xs text-muted-foreground">每个文本块的字符数</p>
          </div>
          <div>
            <label className="mb-1.5 block text-sm font-medium">重叠大小</label>
            <Input
              type="number"
              min={0}
              max={1000}
              step={10}
              value={settings.overlap ?? 120}
              onChange={(e) =>
                setSettings((prev) => ({
                  ...prev,
                  overlap: Math.max(0, Math.min(1000, Number(e.target.value) || 0)),
                }))
              }
            />
            <p className="mt-1 text-xs text-muted-foreground">相邻块之间的重叠字符数</p>
          </div>
        </div>
      )}
    </div>
  );
}
