import { fetch } from "../api/fetcher";
import { getBackendBaseURL } from "../config";
import { isStaticWebsiteOnly } from "../static-mode";

import type { ModelConfigRequest, ModelsResponse } from "./types";

const STATIC_MODELS_RESPONSE: ModelsResponse = {
  models: [],
  token_usage: { enabled: false },
};

export async function loadModels(): Promise<ModelsResponse> {
  if (isStaticWebsiteOnly()) {
    return STATIC_MODELS_RESPONSE;
  }

  const res = await fetch(`${getBackendBaseURL()}/api/models`);
  const data = (await res.json()) as Partial<ModelsResponse>;
  return {
    models: data.models ?? [],
    token_usage: data.token_usage ?? { enabled: false },
  };
}

export async function upsertModel(request: ModelConfigRequest) {
  const response = await fetch(`${getBackendBaseURL()}/api/models`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(request),
  });
  return response.json();
}

export async function deleteModel(name: string) {
  const response = await fetch(`${getBackendBaseURL()}/api/models/${name}`, {
    method: "DELETE",
  });
  return response.json();
}

export async function testModel(name: string) {
  const response = await fetch(`${getBackendBaseURL()}/api/models/${name}/test`, {
    method: "POST",
  });
  return response.json();
}
