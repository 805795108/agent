export interface Model {
  id: string;
  name: string;
  model: string;
  display_name: string;
  description?: string | null;
  supports_thinking?: boolean;
  supports_reasoning_effort?: boolean;
  base_url?: string | null;
  /** Whether this model has an api_key configured (key value is never exposed) */
  has_api_key?: boolean;
}

export interface ModelConfigRequest {
  /** Provider model identifier — the only required field */
  model: string;
  /** Unique name — server defaults to model if omitted */
  name?: string | null;
  /** Provider class path — server defaults to langchain_openai:ChatOpenAI if omitted */
  use?: string | null;
  /** Human-readable name — server auto-derives from model if omitted */
  display_name?: string | null;
  description?: string | null;
  supports_thinking?: boolean;
  supports_reasoning_effort?: boolean;
  supports_vision?: boolean;
  api_key?: string | null;
  base_url?: string | null;
  extra?: Record<string, unknown>;
}

export interface TokenUsageSettings {
  enabled: boolean;
}

export interface ModelsResponse {
  models: Model[];
  token_usage: TokenUsageSettings;
}
