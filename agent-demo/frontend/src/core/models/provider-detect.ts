/**
 * Auto-detect API base URL from model identifier.
 *
 * Matches common providers via model name patterns.
 * Returns null for OpenAI (uses the SDK default).
 * Returns empty string when no match is found (user may fill manually).
 */

const PROVIDER_PATTERNS: [RegExp, string][] = [
  // DeepSeek
  [/^deepseek/i, "https://api.deepseek.com"],
  // Qwen / DashScope (Alibaba)
  [/^qwen/i, "https://dashscope.aliyuncs.com/compatible-mode/v1"],
  // Moonshot / Kimi
  [/^(moonshot|kimi)/i, "https://api.moonshot.cn/v1"],
  // Zhipu / GLM
  [/^(glm|chatglm|zhipu)/i, "https://open.bigmodel.cn/api/paas/v4"],
  // ByteDance / Volcengine / Doubao
  [/^(doubao|ep-)/i, "https://ark.cn-beijing.volces.com/api/v3"],
  // Anthropic
  [/^claude/i, "https://api.anthropic.com"],
  // OpenAI-compatible (default) — no base_url needed
  [/^(gpt|o1|o3|o4|text-embedding|dall-e|whisper)/i, ""],
  // Groq
  [/^(llama|mixtral|gemma)/i, "https://api.groq.com/openai/v1"],
  // Mistral
  [/^mistral/i, "https://api.mistral.ai"],
  // XAI / Grok
  [/^grok/i, "https://api.x.ai"],
  // Yi / LingYiWanWu
  [/^yi-/i, "https://api.lingyiwanwu.com/v1"],
  // Stepfun
  [/^step-/i, "https://api.stepfun.com/v1"],
  // Minimax
  [/^(abab|minimax)/i, "https://api.minimax.chat/v1"],
];

export function detectBaseUrl(model: string): string | null {
  if (!model) return null;

  for (const [pattern, url] of PROVIDER_PATTERNS) {
    if (pattern.test(model)) {
      return url || null; // empty string → null (no override needed)
    }
  }

  return null;
}
