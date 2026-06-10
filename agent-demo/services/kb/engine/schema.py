"""Knowledge schemas — project-agnostic Pydantic models."""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class IndexLayer(BaseModel):
    problem_summary: str = Field(
        ..., description="Generalized problem description without repo-specific names"
    )
    signals: list[str] = Field(
        ...,
        min_length=5,
        max_length=12,
        description="High-signal keywords covering: error type, symptom, trigger condition, affected component",
    )


class ResolutionLayer(BaseModel):
    root_cause: str
    fix_strategy: str = Field(
        ..., description="Abstract fix approach, decoupled from specific code paths"
    )
    patch_digest: str = Field(
        ..., description="Key code change summary"
    )
    verification_plan: str = Field(
        ..., description="Actionable steps to verify the fix"
    )
    abandoned_approaches: list[str] = Field(
        default_factory=list,
        description="Approaches tried and rejected, with reasons",
    )


class QualityScore(BaseModel):
    """6-dimension quality assessment persisted with each card."""

    signal_clarity: float = Field(..., ge=1, le=5)
    root_cause_depth: float = Field(..., ge=1, le=5)
    fix_portability: float = Field(..., ge=1, le=5)
    patch_digest_quality: float = Field(..., ge=1, le=5)
    verification_plan: float = Field(..., ge=1, le=5)
    infosec: float = Field(..., ge=1, le=5)
    average: float = Field(..., ge=1, le=5)
    passed: bool
    quality_override: bool = Field(
        default=False, description="True when user force-writes despite failing quality gate"
    )
    issues: list[str] = Field(
        default_factory=list, description="Specific improvement suggestions from quality check"
    )


class Metadata(BaseModel):
    id: str = Field(..., pattern=r"^DEF-\d{8}-\d{3}$")
    date: str
    project: str
    platform: str
    module: str
    source: Literal[
        "pitfalls",
        "github-issue",
        "yunxiao-issue",
        "gitlab-issue",
        "git-history",
        "code-comment",
        "agent-transcript",
        "manual",
        "ai-proactive",
        "static-analysis",
    ]
    severity: Literal["P0", "P1", "P2"]
    related_files: list[str] = Field(default_factory=list)
    github_refs: list[str] = Field(default_factory=list)
    issue_refs: list[str] = Field(
        default_factory=list,
        description="Platform-agnostic issue/workitem references (URLs or IDs)",
    )
    confidence: Optional[Literal["confirmed", "likely", "hypothesis"]] = None
    discovery_method: Optional[
        Literal[
            "code-review",
            "business-rule-audit",
            "brainstorm-edge-case",
            "pmd",
            "checkstyle",
            "spotbugs",
            "swiftlint",
            "eslint",
            "ktlint",
        ]
    ] = None
    defect_category: Optional[
        Literal[
            "ai-hallucination",
            "ai-antipattern",
            "ai-security",
            "ai-edge-case",
            "framework-pitfall",
            "framework-deprecation",
            "team-pattern",
        ]
    ] = None
    framework_info: Optional[dict] = Field(
        default=None,
        description="Framework/library context: {name, version_constraint, deprecated_api}",
    )
    quality: Optional[QualityScore] = Field(
        default=None, description="Quality gate assessment scores"
    )
    usage_count: int = Field(
        default=0,
        ge=0,
        description="Times this card was returned in search top-k results (auto-maintained)",
    )
    last_hit_at: Optional[str] = Field(
        default=None,
        description="ISO timestamp of the most recent search hit (auto-maintained)",
    )
    seed: bool = Field(
        default=False,
        description="True for seed cards bundled with the skill (imported via init --import-seeds). "
        "Surfaced separately in INDEX.md / stats dashboard so they don't dilute project-specific signal.",
    )
    quick: bool = Field(
        default=False,
        description="True for cards captured via 'cli.py quick' — minimal one-liner notes that "
        "skip the 6-dimension quality gate. Can be promoted via 'cli.py upgrade --id'.",
    )
    upgraded_at: Optional[str] = Field(
        default=None,
        description="ISO timestamp of when a 'quick' card was promoted to a full card. "
        "When set, 'quick' remains true (history-preserving) but the card is treated as full-grade.",
    )
    kind: Literal["defect-card", "doc-chunk", "qa-pair", "web-page", "note"] = Field(
        default="defect-card",
        description="Generic knowledge item kind. defect-card preserves the historical ExperienceCard path.",
    )
    dataset_id: str = Field(
        default="defect-kb",
        description="Logical dataset that owns this item, aligned with FastGPT's dataset layer.",
    )
    collection_id: str = Field(
        default="default",
        description="Collection/document group inside a dataset.",
    )
    collection: Optional[str] = Field(
        default=None,
        description="Legacy alias retained for existing doc ingestion and UI filters.",
    )
    source_doc_id: Optional[str] = Field(
        default=None,
        description="Source document identifier for doc chunks or QA pairs.",
    )
    chunk_index: Optional[int] = Field(
        default=None,
        ge=0,
        description="Zero-based chunk index inside the source document.",
    )

    # ── Governance layer (knowledge lifecycle) ──
    # NOTE: distinct from `confidence` (which captures *source* trustworthiness).
    # `maturity` is usage-driven: a card earns trust by being adopted in real fixes.
    maturity: Literal["draft", "verified", "proven"] = Field(
        default="draft",
        description="Usage-driven lifecycle: draft (new) -> verified (adopted >=1) -> "
        "proven (adopted >=3 across distinct queries). Promoted by the feedback loop, "
        "NOT by source confidence. proven cards are immune to decay.",
    )
    layer: Literal["personal", "team", "tech-wiki", "biz-wiki", "project"] = Field(
        default="project",
        description="Knowledge layer for cross-project promotion. Cards start project-local "
        "and can be promoted to team/tech-wiki as they generalize.",
    )
    sop_stage: list[str] = Field(
        default_factory=list,
        description="AI-coding SOP stages this card is relevant to: any of "
        "iteration / prd / design / development / review. Drives stage-aware injection "
        "(e.g. inject proven design pitfalls at system-design time).",
    )
    adopted_count: int = Field(
        default=0,
        ge=0,
        description="Times this card was actually applied in a fix (aggregated from "
        "events.jsonl search_outcome.outcome=applied). Drives maturity promotion. "
        "Distinct from usage_count, which only counts search-hit appearances (heat, not efficacy).",
    )
    decay_score: Optional[float] = Field(
        default=None,
        ge=0,
        le=1,
        description="Time-decay score in [0,1], recomputed by 'govern --decay' "
        "(exp(-days_since_last_hit / half_life)). Reset to 1.0 on hit. "
        "Low score + draft maturity triggers archival.",
    )
    archived: bool = Field(
        default=False,
        description="True when a stale low-value card is archived by decay governance. "
        "Archived cards are excluded from Auto-RAG injection but remain searchable "
        "explicitly and are never deleted (reversible).",
    )
    references: list[str] = Field(
        default_factory=list,
        description="IDs of cards this card builds on / derives from (knowledge lineage).",
    )
    superseded_by: Optional[str] = Field(
        default=None,
        description="ID of the card that replaces this one (set on merge/upgrade). "
        "Superseded cards drop out of injection but stay for audit history.",
    )
    contradicts: list[str] = Field(
        default_factory=list,
        description="IDs of cards flagged by 'lint' as conflicting (similar signals but "
        "incompatible fix_strategy). Requires human adjudication; not auto-resolved.",
    )


class ExperienceCard(BaseModel):
    index_layer: IndexLayer
    resolution_layer: ResolutionLayer
    metadata: Metadata


class KnowledgeItem(BaseModel):
    """Generic knowledge item used by the document RAG layer.

    ExperienceCard remains the defect-specific schema. This lightweight model is
    the common shape for dataset chunks, QA pairs, web pages, notes, and defect
    cards before they are indexed into the retrieval engine.
    """

    id: str
    kind: Literal["defect-card", "doc-chunk", "qa-pair", "web-page", "note"]
    dataset_id: str = Field(..., min_length=1)
    collection_id: str = Field(default="default", min_length=1)
    source_doc_id: Optional[str] = None
    chunk_index: Optional[int] = Field(default=None, ge=0)
    title: str = Field(default="")
    content: str = Field(..., min_length=1)
    summary: str = Field(default="")
    signals: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def search_text(self) -> str:
        """Text embedded and reranked for retrieval."""

        parts = [self.summary.strip(), self.content.strip()]
        return "\n".join(part for part in parts if part)
