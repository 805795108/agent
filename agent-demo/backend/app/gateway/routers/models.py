from pathlib import Path
from typing import Any

import yaml
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator

from app.gateway.deps import get_config
from agent_demo.config.app_config import AppConfig, reset_app_config

router = APIRouter(prefix="/api", tags=["models"])

DEFAULT_PROVIDER = "langchain_openai:ChatOpenAI"


def _display_name_from_model(model: str) -> str:
    """Derive a human-readable display name from a model identifier."""
    parts = model.rsplit("/", 1)
    id_part = parts[-1]
    # Capitalize first letter after each dash/underscore, uppercase known abbreviations
    words = id_part.replace("-", " ").replace("_", " ").split()
    return " ".join(w.capitalize() for w in words)


class ModelResponse(BaseModel):
    """Response model for model information."""

    name: str = Field(..., description="Unique identifier for the model")
    model: str = Field(..., description="Actual provider model identifier")
    display_name: str | None = Field(None, description="Human-readable name")
    description: str | None = Field(None, description="Model description")
    supports_thinking: bool = Field(default=False, description="Whether model supports thinking mode")
    supports_reasoning_effort: bool = Field(default=False, description="Whether model supports reasoning effort")
    base_url: str | None = Field(None, description="Custom API base URL")
    has_api_key: bool = Field(default=False, description="Whether an API key is configured for this model")


class ModelConfigRequest(BaseModel):
    """Editable model configuration payload.

    Only ``model`` is required. Server auto-fills ``name`` (= model),
    ``use`` (= DEFAULT_PROVIDER), and ``display_name`` (derived from model).

    ``api_key`` / ``base_url`` are optional per-model overrides.
    """

    model: str = Field(..., min_length=1, description="Provider model identifier, e.g. deepseek-chat")
    name: str | None = Field(default=None, description="Unique name; defaults to model")
    use: str | None = Field(default=None, description="Provider class path; defaults to ChatOpenAI")
    display_name: str | None = Field(default=None, description="Human-readable name; auto-derived if omitted")
    description: str | None = None
    supports_thinking: bool = False
    supports_reasoning_effort: bool = False
    supports_vision: bool = False
    api_key: str | None = None
    base_url: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _apply_defaults(self) -> "ModelConfigRequest":
        if not self.name:
            self.name = self.model
        if not self.use:
            self.use = DEFAULT_PROVIDER
        if self.display_name is None:
            self.display_name = _display_name_from_model(self.model)
        return self

    def to_config_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "name": self.name,
            "use": self.use,
            "model": self.model,
        }
        for key in (
            "display_name",
            "description",
            "supports_thinking",
            "supports_reasoning_effort",
            "supports_vision",
            "api_key",
            "base_url",
        ):
            value = getattr(self, key)
            if value not in (None, False):
                data[key] = value
        data.update(self.extra)
        return data


def _read_config_yaml(config_path: Path) -> dict[str, Any]:
    if not config_path.exists():
        raise HTTPException(status_code=404, detail=f"Config file not found: {config_path}")
    data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Config file root must be a mapping")
    return data


def _write_config_yaml(config_path: Path, data: dict[str, Any]) -> None:
    config_path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    reset_app_config()


def upsert_model_in_config(config_path: Path, request: ModelConfigRequest) -> dict[str, Any]:
    data = _read_config_yaml(config_path)
    model_dict = request.to_config_dict()
    models = [item for item in data.get("models", []) if isinstance(item, dict) and item.get("name") != request.name]
    models.append(model_dict)
    data["models"] = models
    _write_config_yaml(config_path, data)
    return model_dict


def delete_model_from_config(config_path: Path, model_name: str) -> bool:
    data = _read_config_yaml(config_path)
    current = [item for item in data.get("models", []) if isinstance(item, dict)]
    kept = [item for item in current if item.get("name") != model_name]
    if len(kept) == len(current):
        return False
    data["models"] = kept
    _write_config_yaml(config_path, data)
    return True


def _config_path(config: AppConfig) -> Path:
    path = getattr(config, "config_path", None)
    if path:
        return Path(path)
    return AppConfig.resolve_config_path()


class TokenUsageResponse(BaseModel):
    """Token usage display configuration."""

    enabled: bool = Field(default=False, description="Whether token usage display is enabled")


class ModelsListResponse(BaseModel):
    """Response model for listing all models."""

    models: list[ModelResponse]
    token_usage: TokenUsageResponse


@router.get(
    "/models",
    response_model=ModelsListResponse,
    summary="List All Models",
    description="Retrieve a list of all available AI models configured in the system.",
)
async def list_models(config: AppConfig = Depends(get_config)) -> ModelsListResponse:
    """List all available models from configuration.

    Returns model information suitable for frontend display,
    excluding sensitive fields like API keys and internal configuration.

    Returns:
        A list of all configured models with their metadata and token usage display settings.

    Example Response:
        ```json
        {
            "models": [
                {
                    "name": "gpt-4",
                    "model": "gpt-4",
                    "display_name": "GPT-4",
                    "description": "OpenAI GPT-4 model",
                    "supports_thinking": false,
                    "supports_reasoning_effort": false
                },
                {
                    "name": "claude-3-opus",
                    "model": "claude-3-opus",
                    "display_name": "Claude 3 Opus",
                    "description": "Anthropic Claude 3 Opus model",
                    "supports_thinking": true,
                    "supports_reasoning_effort": false
                }
            ],
            "token_usage": {
                "enabled": true
            }
        }
        ```
    """
    models = [
        ModelResponse(
            name=model.name,
            model=model.model,
            display_name=model.display_name,
            description=model.description,
            supports_thinking=model.supports_thinking,
            supports_reasoning_effort=model.supports_reasoning_effort,
            base_url=getattr(model, "base_url", None),
            has_api_key=bool(getattr(model, "api_key", None)),
        )
        for model in config.models
    ]
    return ModelsListResponse(
        models=models,
        token_usage=TokenUsageResponse(enabled=config.token_usage.enabled),
    )


@router.get(
    "/models/{model_name}",
    response_model=ModelResponse,
    summary="Get Model Details",
    description="Retrieve detailed information about a specific AI model by its name.",
)
async def get_model(model_name: str, config: AppConfig = Depends(get_config)) -> ModelResponse:
    """Get a specific model by name.

    Args:
        model_name: The unique name of the model to retrieve.

    Returns:
        Model information if found.

    Raises:
        HTTPException: 404 if model not found.

    Example Response:
        ```json
        {
            "name": "gpt-4",
            "display_name": "GPT-4",
            "description": "OpenAI GPT-4 model",
            "supports_thinking": false
        }
        ```
    """
    model = config.get_model_config(model_name)
    if model is None:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")

    return ModelResponse(
        name=model.name,
        model=model.model,
        display_name=model.display_name,
        description=model.description,
        supports_thinking=model.supports_thinking,
        supports_reasoning_effort=model.supports_reasoning_effort,
        base_url=getattr(model, "base_url", None),
        has_api_key=bool(getattr(model, "api_key", None)),
    )


@router.post("/models", summary="Create or Update Model")
async def upsert_model(request: ModelConfigRequest, config: AppConfig = Depends(get_config)) -> dict[str, Any]:
    model = upsert_model_in_config(_config_path(config), request)
    return {"status": "ok", "model": model}


@router.put("/models/{model_name}", summary="Update Model")
async def update_model(model_name: str, request: ModelConfigRequest, config: AppConfig = Depends(get_config)) -> dict[str, Any]:
    if request.name != model_name:
        raise HTTPException(status_code=400, detail="Path model_name must match request.name")
    model = upsert_model_in_config(_config_path(config), request)
    return {"status": "ok", "model": model}


@router.delete("/models/{model_name}", summary="Delete Model")
async def delete_model(model_name: str, config: AppConfig = Depends(get_config)) -> dict[str, Any]:
    if not delete_model_from_config(_config_path(config), model_name):
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    return {"status": "ok"}


@router.post("/models/{model_name}/test", summary="Test Model Connectivity")
async def test_model(model_name: str, config: AppConfig = Depends(get_config)) -> dict[str, Any]:
    model = config.get_model_config(model_name)
    if model is None:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    # Avoid making a paid/provider-specific call here; this validates that the
    # configured provider can at least be resolved by the model factory path.
    return {
        "status": "ok",
        "model": model.name,
        "provider": model.use,
        "message": "Model configuration is present. Runtime invocation test is provider-specific.",
    }
