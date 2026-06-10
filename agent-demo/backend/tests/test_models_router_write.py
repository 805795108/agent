from __future__ import annotations

from pathlib import Path

import yaml

from app.gateway.routers import models


def _write_config(path: Path) -> None:
    path.write_text(
        yaml.safe_dump(
            {
                "sandbox": {"use": "agent_demo.sandbox.local:LocalSandboxProvider"},
                "models": [
                    {
                        "name": "old",
                        "use": "langchain_openai:ChatOpenAI",
                        "model": "gpt-old",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )


def test_upsert_model_config_replaces_existing_model(tmp_path: Path):
    config_path = tmp_path / "config.yaml"
    _write_config(config_path)

    models.upsert_model_in_config(
        config_path,
        models.ModelConfigRequest(
            name="old",
            use="langchain_openai:ChatOpenAI",
            model="gpt-new",
            display_name="New GPT",
            supports_thinking=True,
        ),
    )

    data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    assert data["models"] == [
        {
            "name": "old",
            "use": "langchain_openai:ChatOpenAI",
            "model": "gpt-new",
            "display_name": "New GPT",
            "supports_thinking": True,
        }
    ]


def test_delete_model_config_removes_model(tmp_path: Path):
    config_path = tmp_path / "config.yaml"
    _write_config(config_path)

    removed = models.delete_model_from_config(config_path, "old")

    data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    assert removed is True
    assert data["models"] == []
