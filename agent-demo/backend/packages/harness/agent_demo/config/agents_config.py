"""Configuration and loaders for custom agents.

Custom agents are stored per-user under ``{base_dir}/users/{user_id}/agents/{name}/``.
A legacy shared layout at ``{base_dir}/agents/{name}/`` is still readable so that
installations that pre-date user isolation continue to work until they run the
``scripts/migrate_user_isolation.py`` migration. New writes always target the
per-user layout.
"""

import json
import logging
import re
from enum import StrEnum
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from agent_demo.config.paths import get_paths
from agent_demo.runtime.user_context import get_effective_user_id

logger = logging.getLogger(__name__)

SOUL_FILENAME = "SOUL.md"
FLOW_FILENAME = "flow.json"
AGENT_NAME_PATTERN = re.compile(r"^[A-Za-z0-9-]+$")


# ── Enumerations (FastGPT-compatible) ──────────────────────────────────────

class FlowNodeTypeEnum(StrEnum):
    """Workflow node type enumeration."""
    # System
    SYSTEM_CONFIG = "systemConfig"
    WORKFLOW_START = "workflowStart"
    # AI capabilities
    AI_CHAT = "aiChat"
    DATASET_SEARCH = "datasetSearch"
    CLASSIFY_QUESTION = "classifyQuestion"
    CONTENT_EXTRACT = "contentExtract"
    TOOL_CALL = "toolCall"
    # Interactive
    USER_SELECT = "userSelect"
    FORM_INPUT = "formInput"
    # Tools
    TEXT_EDITOR = "textEditor"
    ANSWER = "answer"
    HTTP_REQUEST = "httpRequest"
    IF_ELSE = "ifElse"
    VARIABLE_UPDATE = "variableUpdate"
    CODE = "code"
    PARALLEL_RUN = "parallelRun"
    LOOP_RUN = "loopRun"
    READ_FILES = "readFiles"
    # System Tools
    WEB_SCRAPER = "webScraper"
    GET_TIME = "getTime"
    HOT_TOPICS = "hotTopics"
    DATABASE_OP = "databaseOp"
    MARKDOWN_CONVERT = "markdownConvert"
    BASE64_PARSE = "base64Parse"
    DALLE3 = "dalle3"
    DOC2X = "doc2x"
    PERPLEXITY = "perplexity"
    ALIYUN_BAILIAN = "aliyunBailian"
    YOUTUBE = "youtube"
    ARXIV = "arxiv"
    METAX_SEARCH = "metaxSearch"
    WECOM_AUTH = "wecomAuth"
    WECOM_SMART_TABLE = "wecomSmartTable"
    DINGTALK_WEBHOOK = "dingtalkWebhook"
    WECOM_WEBHOOK = "wecomWebhook"


class WorkflowIOValueTypeEnum(StrEnum):
    """Node I/O value types."""
    STRING = "string"
    NUMBER = "number"
    BOOLEAN = "boolean"
    OBJECT = "object"
    ARRAY_STRING = "arrayString"
    ARRAY_NUMBER = "arrayNumber"
    ARRAY_BOOLEAN = "arrayBoolean"
    ARRAY_OBJECT = "arrayObject"
    ARRAY_ANY = "arrayAny"
    ANY = "any"
    CHAT_HISTORY = "chatHistory"
    DATASET_QUOTE = "datasetQuote"


class FlowNodeInputTypeEnum(StrEnum):
    """Input rendering types."""
    REFERENCE = "reference"
    INPUT = "input"
    TEXTAREA = "textarea"
    NUMBER_INPUT = "numberInput"
    SWITCH = "switch"
    SELECT = "select"
    JSON_EDITOR = "jsonEditor"
    SELECT_LLM_MODEL = "selectLLMModel"
    SELECT_DATASET = "selectDataset"
    HIDDEN = "hidden"


class FlowNodeOutputTypeEnum(StrEnum):
    """Output types."""
    SOURCE = "source"
    STATIC = "static"
    DYNAMIC = "dynamic"


# ── v2 Data Models ─────────────────────────────────────────────────────────

class FlowNodeInput(BaseModel):
    """Node input item (FastGPT FlowNodeInputItemType)."""
    model_config = ConfigDict(populate_by_name=True)

    key: str
    label: str
    render_type_list: list[FlowNodeInputTypeEnum]
    value_type: WorkflowIOValueTypeEnum = WorkflowIOValueTypeEnum.ANY
    required: bool = False
    value: Any = None
    description: str = ""
    placeholder: str = ""
    default_value: Any = None
    selected_type_index: int = 0
    can_edit: bool = False
    list_items: list[dict[str, str]] | None = Field(default=None, alias="list")
    reference_placeholder: str = ""


class FlowNodeOutput(BaseModel):
    """Node output item (FastGPT FlowNodeOutputItemType)."""
    id: str
    key: str
    label: str
    type: FlowNodeOutputTypeEnum = FlowNodeOutputTypeEnum.SOURCE
    value_type: WorkflowIOValueTypeEnum = WorkflowIOValueTypeEnum.ANY
    value: Any = None
    description: str = ""
    required: bool = False


class FlowNode(BaseModel):
    """Workflow node (FastGPT StoreNodeItemType)."""
    id: str
    flow_node_type: FlowNodeTypeEnum
    name: str
    position: dict[str, float] = {"x": 0, "y": 0}
    avatar: str = ""
    intro: str = ""
    tool_id: str = ""
    inputs: list[FlowNodeInput] = []
    outputs: list[FlowNodeOutput] = []
    show_status: bool = False
    children_node_ids: list[str] = []
    version: str = "1.0"


class FlowEdge(BaseModel):
    """Workflow edge (FastGPT StoreEdgeItemType)."""
    source: str
    source_handle: str = "default"
    target: str
    target_handle: str = "default"


class ChatConfig(BaseModel):
    """System / app chat configuration (FastGPT AppChatConfigType)."""
    welcome_text: str = ""
    variables: list[dict[str, Any]] = []
    file_select_config: dict[str, Any] = {}
    tts_config: dict[str, Any] = {}
    voice_input: bool = False
    question_guide: dict[str, Any] = {}
    chat_input_guide: dict[str, Any] = {}
    scheduled_execute: dict[str, Any] = {}
    instruction: str = ""
    auto_execute: dict[str, Any] = {}


class FlowDefinition(BaseModel):
    """Complete workflow definition (v2)."""
    version: int = 2
    nodes: list[FlowNode]
    edges: list[FlowEdge] = []
    chat_config: ChatConfig = ChatConfig()

    @classmethod
    def migrate_v1(cls, data: dict[str, Any]) -> "FlowDefinition":
        """Migrate a v1 flow definition to v2 format."""
        v1_nodes = data.get("nodes", [])
        v1_edges = data.get("edges", [])

        type_map: dict[str, FlowNodeTypeEnum] = {
            "start": FlowNodeTypeEnum.WORKFLOW_START,
            "answer": FlowNodeTypeEnum.ANSWER,
            "condition": FlowNodeTypeEnum.IF_ELSE,
            "llm": FlowNodeTypeEnum.AI_CHAT,
            "dataset_search": FlowNodeTypeEnum.DATASET_SEARCH,
            "tool_call": FlowNodeTypeEnum.TOOL_CALL,
            "http": FlowNodeTypeEnum.HTTP_REQUEST,
            "code": FlowNodeTypeEnum.CODE,
            "loop": FlowNodeTypeEnum.LOOP_RUN,
            "parallel": FlowNodeTypeEnum.PARALLEL_RUN,
        }

        v2_nodes: list[FlowNode] = []
        for n in v1_nodes:
            raw_type = n.get("type", "")
            node_type = type_map.get(raw_type, FlowNodeTypeEnum.ANSWER)
            label = n.get("data", {}).get("label", "") or node_type.value
            v2_nodes.append(FlowNode(
                id=n["id"],
                flow_node_type=node_type,
                name=label,
                position={"x": 200, "y": 200},
                inputs=[],
                outputs=[],
            ))

        v2_edges: list[FlowEdge] = []
        for e in v1_edges:
            v2_edges.append(FlowEdge(
                source=e["source"],
                source_handle=e.get("source_handle") or "default",
                target=e["target"],
                target_handle=e.get("target_handle") or "default",
            ))

        return cls(version=2, nodes=v2_nodes, edges=v2_edges)


# ── Agent Configuration ────────────────────────────────────────────────────

class AgentConfig(BaseModel):
    """Configuration for a custom agent."""

    name: str
    type: Literal["agent", "flow"] = "agent"
    description: str = ""
    avatar: str = ""
    model: str | None = None
    tool_groups: list[str] | None = None
    # skills controls which skills are loaded into the agent's prompt:
    # - None (or omitted): load all enabled skills (default fallback behavior)
    # - [] (explicit empty list): disable all skills
    # - ["skill1", "skill2"]: load only the specified skills
    skills: list[str] | None = None


def validate_agent_name(name: str | None) -> str | None:
    """Validate a custom agent name before using it in filesystem paths."""
    if name is None:
        return None
    if not isinstance(name, str):
        raise ValueError("Invalid agent name. Expected a string or None.")
    if not AGENT_NAME_PATTERN.fullmatch(name):
        raise ValueError(f"Invalid agent name '{name}'. Must match pattern: {AGENT_NAME_PATTERN.pattern}")
    return name


def resolve_agent_dir(name: str, *, user_id: str | None = None) -> Path:
    """Return the on-disk directory for an agent, preferring the per-user layout.

    Resolution order:
    1. ``{base_dir}/users/{user_id}/agents/{name}/`` (per-user, current layout).
    2. ``{base_dir}/agents/{name}/`` (legacy shared layout — read-only fallback).

    If neither exists, the per-user path is returned so callers that intend to
    create the agent write into the new layout.

    Args:
        name: Validated agent name.
        user_id: Owner of the agent. Defaults to the effective user from the
            request context (or ``"default"`` in no-auth mode).
    """
    paths = get_paths()
    effective_user = user_id or get_effective_user_id()
    user_path = paths.user_agent_dir(effective_user, name)
    if user_path.exists():
        return user_path

    legacy_path = paths.agent_dir(name)
    if legacy_path.exists():
        return legacy_path

    return user_path


def load_agent_config(name: str | None, *, user_id: str | None = None) -> AgentConfig | None:
    """Load the custom or default agent's config from its directory.

    Reads from the per-user layout first; falls back to the legacy shared layout
    for installations that have not yet been migrated.

    Args:
        name: The agent name.
        user_id: Owner of the agent. Defaults to the effective user from the
            current request context.

    Returns:
        AgentConfig instance, or ``None`` if ``name`` is ``None``.

    Raises:
        FileNotFoundError: If the agent directory or config.yaml does not exist.
        ValueError: If config.yaml cannot be parsed.
    """

    if name is None:
        return None

    name = validate_agent_name(name)
    agent_dir = resolve_agent_dir(name, user_id=user_id)
    config_file = agent_dir / "config.yaml"

    if not agent_dir.exists():
        raise FileNotFoundError(f"Agent directory not found: {agent_dir}")

    if not config_file.exists():
        raise FileNotFoundError(f"Agent config not found: {config_file}")

    try:
        with open(config_file, encoding="utf-8") as f:
            data: dict[str, Any] = yaml.safe_load(f) or {}
    except yaml.YAMLError as e:
        raise ValueError(f"Failed to parse agent config {config_file}: {e}") from e

    # Ensure name is set from directory name if not in file
    if "name" not in data:
        data["name"] = name

    # Strip unknown fields before passing to Pydantic (e.g. legacy prompt_file)
    known_fields = set(AgentConfig.model_fields.keys())
    data = {k: v for k, v in data.items() if k in known_fields}

    return AgentConfig(**data)


def load_agent_soul(agent_name: str | None, *, user_id: str | None = None) -> str | None:
    """Read the SOUL.md file for a custom agent, if it exists.

    SOUL.md defines the agent's personality, values, and behavioral guardrails.
    It is injected into the lead agent's system prompt as additional context.

    Args:
        agent_name: The name of the agent or None for the default agent.
        user_id: Owner of the agent. Defaults to the effective user from the
            current request context.

    Returns:
        The SOUL.md content as a string, or None if the file does not exist.
    """
    if agent_name:
        agent_dir = resolve_agent_dir(agent_name, user_id=user_id)
    else:
        agent_dir = get_paths().base_dir
    soul_path = agent_dir / SOUL_FILENAME
    if not soul_path.exists():
        return None
    content = soul_path.read_text(encoding="utf-8").strip()
    return content or None


def load_agent_flow(agent_name: str, *, user_id: str | None = None) -> FlowDefinition:
    """Load a visual workflow definition from an agent directory.

    Automatically migrates v1 flow definitions to v2 format.
    """

    agent_name = validate_agent_name(agent_name)
    agent_dir = resolve_agent_dir(agent_name, user_id=user_id)
    flow_path = agent_dir / FLOW_FILENAME
    if not flow_path.exists():
        raise FileNotFoundError(f"Agent flow definition not found: {flow_path}")
    try:
        data = json.loads(flow_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Failed to parse agent flow {flow_path}: {exc}") from exc

    version = data.get("version", 1)
    if version == 1:
        logger.info(f"Migrating flow v1 → v2 for agent '{agent_name}'")
        return FlowDefinition.migrate_v1(data)
    return FlowDefinition(**data)


def list_custom_agents(*, user_id: str | None = None) -> list[AgentConfig]:
    """Scan the agents directory and return all valid custom agents.

    Returns the union of agents in the per-user layout and the legacy shared
    layout, so that pre-migration installations remain visible until they are
    migrated. Per-user entries shadow legacy entries with the same name.

    Args:
        user_id: Owner whose agents to list. Defaults to the effective user
            from the current request context.

    Returns:
        List of AgentConfig for each valid agent directory found.
    """
    paths = get_paths()
    effective_user = user_id or get_effective_user_id()

    seen: set[str] = set()
    agents: list[AgentConfig] = []

    user_root = paths.user_agents_dir(effective_user)
    legacy_root = paths.agents_dir

    for root in (user_root, legacy_root):
        if not root.exists():
            continue
        for entry in sorted(root.iterdir()):
            if not entry.is_dir():
                continue
            if entry.name in seen:
                continue
            config_file = entry / "config.yaml"
            if not config_file.exists():
                logger.debug(f"Skipping {entry.name}: no config.yaml")
                continue

            try:
                agent_cfg = load_agent_config(entry.name, user_id=effective_user)
                if agent_cfg is None:
                    continue
                agents.append(agent_cfg)
                seen.add(entry.name)
            except Exception as e:
                logger.warning(f"Skipping agent '{entry.name}': {e}")

    agents.sort(key=lambda a: a.name)
    return agents
