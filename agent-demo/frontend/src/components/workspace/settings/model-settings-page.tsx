"use client";

import {
  ChevronDownIcon,
  EyeIcon,
  EyeOffIcon,
  KeyIcon,
  LinkIcon,
  PlugZapIcon,
  SaveIcon,
  Trash2Icon,
} from "lucide-react";
import { useState } from "react";

import {
  useDeleteModel,
  useModels,
  useTestModel,
  useUpsertModel,
} from "@/core/models/hooks";
import { detectBaseUrl } from "@/core/models/provider-detect";

export function ModelSettingsPage() {
  const { models, isLoading } = useModels();
  const upsert = useUpsertModel();
  const remove = useDeleteModel();
  const test = useTestModel();
  const [model, setModel] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [baseUrl, setBaseUrl] = useState("");
  const [showKey, setShowKey] = useState(false);
  const [showAdvanced, setShowAdvanced] = useState(false);

  // Auto-detect base_url from model identifier
  const detectedUrl = detectBaseUrl(model);
  const effectiveUrl = baseUrl ?? detectedUrl ?? "";
  const isAutoDetected = !baseUrl && !!detectedUrl;

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    if (!model.trim()) return;
    upsert.mutate({
      model: model.trim(),
      api_key: apiKey || null,
      base_url: effectiveUrl || null,
    });
  };

  return (
    <section className="space-y-6">
      <div>
        <h2 className="text-lg font-semibold">模型</h2>
        <p className="text-muted-foreground mt-1 text-sm">
          通过 API Key 接入第三方模型服务。只需填写模型标识和 API Key，API 端点自动匹配。
        </p>
      </div>

      <form
        className="grid gap-4 rounded-xl border bg-card p-4 md:grid-cols-2"
        onSubmit={handleSubmit}
      >
        {/* Hidden dummy fields to intercept browser autofill of credentials */}
        <input type="text" style={{ position: "absolute", left: "-9999px", opacity: 0, height: 0 }} tabIndex={-1} autoComplete="username" aria-hidden="true" />
        <input type="password" style={{ position: "absolute", left: "-9999px", opacity: 0, height: 0 }} tabIndex={-1} autoComplete="current-password" aria-hidden="true" />

        <div className="md:col-span-2">
          <label className="text-muted-foreground mb-1 block text-xs font-medium">
            模型标识 <span className="text-red-500">*</span>
          </label>
          <input
            value={model}
            onChange={(event) => setModel(event.target.value)}
            placeholder="例如 deepseek-chat、gpt-4o、qwen-plus"
            autoComplete="off"
            name="model-identifier"
            className="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm"
          />
          <p className="text-muted-foreground mt-0.5 text-xs">
            名称、供应商、显示名称、API 端点均由系统自动填充
          </p>
        </div>

        <div className="md:col-span-2">
          <label className="text-muted-foreground mb-1 block text-xs font-medium">
            API Key
          </label>
          <div className="relative">
            <KeyIcon className="text-muted-foreground pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2" />
            <input
              type={showKey ? "text" : "password"}
              value={apiKey}
              onChange={(event) => setApiKey(event.target.value)}
              placeholder="sk-..."
              className="w-full rounded-lg border border-input bg-background py-2 pr-10 pl-9 text-sm"
            />
            <button
              type="button"
              onClick={() => setShowKey((v) => !v)}
              className="text-muted-foreground hover:text-foreground absolute right-3 top-1/2 -translate-y-1/2"
              tabIndex={-1}
            >
              {showKey ? (
                <EyeOffIcon className="size-4" />
              ) : (
                <EyeIcon className="size-4" />
              )}
            </button>
          </div>
        </div>

        {/* Auto-detected endpoint hint */}
        {isAutoDetected && (
          <div className="md:col-span-2">
            <div className="text-muted-foreground bg-muted/50 flex items-center gap-2 rounded-lg border px-3 py-2 text-xs">
              <LinkIcon className="size-3 shrink-0" />
              <span>API 端点：{detectedUrl}</span>
              <span className="text-muted-foreground/60">（自动匹配）</span>
              <button
                type="button"
                onClick={() => setBaseUrl(detectedUrl)}
                className="hover:text-foreground ml-auto shrink-0 underline underline-offset-2 transition-colors"
              >
                修改
              </button>
            </div>
          </div>
        )}

        {/* Advanced — only show when manually overriding or no match */}
        {!isAutoDetected && (
          <>
            <div className="md:col-span-2">
              <button
                type="button"
                onClick={() => setShowAdvanced((v) => !v)}
                className="text-muted-foreground hover:text-foreground inline-flex items-center gap-1 text-xs transition-colors"
              >
                <ChevronDownIcon
                  className={`size-3 transition-transform ${showAdvanced ? "rotate-180" : ""}`}
                />
                高级选项
              </button>
            </div>

            {showAdvanced && (
              <div className="md:col-span-2">
                <label className="text-muted-foreground mb-1 block text-xs font-medium">
                  API Base URL
                </label>
                <div className="relative">
                  <LinkIcon className="text-muted-foreground pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2" />
                  <input
                    value={baseUrl}
                    onChange={(event) => setBaseUrl(event.target.value)}
                    placeholder="留空使用供应商默认地址"
                    className="w-full rounded-lg border border-input bg-background py-2 pr-3 pl-9 text-sm"
                  />
                </div>
                <p className="text-muted-foreground mt-0.5 text-xs">
                  接入代理、Ollama 等自定义端点时填写
                </p>
              </div>
            )}
          </>
        )}

        <button
          type="submit"
          className="inline-flex items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground md:col-span-2"
        >
          <SaveIcon className="size-4" />
          保存模型
        </button>
      </form>

      {models.length > 0 && (
        <div className="space-y-3">
          {isLoading && (
            <p className="text-muted-foreground text-sm">正在加载模型...</p>
          )}
          {models.map((item) => (
            <div
              key={item.name}
              className="flex flex-col gap-3 rounded-xl border bg-card p-4 md:flex-row md:items-center md:justify-between"
            >
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <span className="font-medium">
                    {item.display_name || item.name}
                  </span>
                  {item.has_api_key && (
                    <span className="bg-muted text-muted-foreground inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-xs">
                      <KeyIcon className="size-3" />
                      API Key
                    </span>
                  )}
                </div>
                <div className="text-muted-foreground mt-0.5 text-sm">
                  {item.model}
                  {item.base_url && (
                    <span className="text-muted-foreground/70 ml-2 text-xs">
                      {item.base_url}
                    </span>
                  )}
                </div>
              </div>
              <div className="flex shrink-0 gap-2">
                <button
                  type="button"
                  onClick={() => test.mutate(item.name)}
                  className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm hover:bg-muted"
                >
                  <PlugZapIcon className="size-4" />
                  测试
                </button>
                <button
                  type="button"
                  onClick={() => remove.mutate(item.name)}
                  className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm text-destructive hover:bg-muted"
                >
                  <Trash2Icon className="size-4" />
                  删除
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {!isLoading && models.length === 0 && (
        <p className="text-muted-foreground py-8 text-center text-sm">
          暂无模型配置，请添加第一个模型
        </p>
      )}

      {test.data && (
        <pre className="overflow-auto rounded-lg bg-muted p-3 text-xs">
          {JSON.stringify(test.data, null, 2)}
        </pre>
      )}
    </section>
  );
}
