"""Configuration for the defect-kb knowledge bridge.

AgentDemo does not implement its own RAG engine here. The knowledge subsystem is
a thin bridge to the standalone defect-kb service, which owns card storage,
hybrid retrieval, CrossEncoder reranking, LLM-as-Judge quality gates, and
governance. Keeping the heavy engine out-of-process avoids pulling Chroma and
sentence-transformers into the AgentDemo harness.
"""

from pydantic import BaseModel, Field


class KnowledgeSearchConfig(BaseModel):
    """Default search settings forwarded to the defect-kb service."""

    top_k: int = Field(default=5, ge=1, le=50, description="Number of cards/chunks to return.")
    hybrid: bool = Field(default=True, description="Whether to use defect-kb hybrid semantic+keyword retrieval.")
    rerank: bool = Field(default=True, description="Whether to ask defect-kb to apply CrossEncoder reranking.")
    min_similarity: float = Field(default=0.3, ge=0.0, le=1.0, description="Minimum similarity threshold.")
    semantic_weight: float = Field(default=0.7, ge=0.0, le=1.0, description="Semantic score weight for hybrid search.")
    keyword_weight: float = Field(default=0.3, ge=0.0, le=1.0, description="Keyword score weight for hybrid search.")


class KnowledgeConfig(BaseModel):
    """Configuration for the defect-kb bridge."""

    enabled: bool = Field(
        default=False,
        description="Whether the knowledge base subsystem and knowledge_search tool are active.",
    )
    service_url: str = Field(
        default="http://localhost:8765/api/v1",
        description="Base URL of the defect-kb HTTP service.",
    )
    timeout: float = Field(
        default=30.0,
        gt=0,
        description="HTTP timeout in seconds for defect-kb service calls.",
    )
    default_layers: list[str] = Field(
        default_factory=lambda: ["project", "team", "tech-wiki"],
        description="Default defect-kb governance layers searched by AgentDemo.",
    )
    sop_stage_map: dict[str, str] = Field(
        default_factory=lambda: {
            "chat": "development",
            "plan": "start-iteration",
            "review": "review",
            "post_fix": "post-fix",
        },
        description="Mapping from AgentDemo contexts to defect-kb SOP hook stages.",
    )
    search: KnowledgeSearchConfig = Field(default_factory=KnowledgeSearchConfig, description="Default search options.")


# Global configuration singleton
_knowledge_config: KnowledgeConfig = KnowledgeConfig()


def get_knowledge_config() -> KnowledgeConfig:
    """Get the current knowledge configuration."""
    return _knowledge_config


def set_knowledge_config(config: KnowledgeConfig) -> None:
    """Set the knowledge configuration."""
    global _knowledge_config
    _knowledge_config = config


def load_knowledge_config_from_dict(config_dict: dict) -> None:
    """Load knowledge configuration from a dictionary."""
    global _knowledge_config
    _knowledge_config = KnowledgeConfig(**config_dict)
