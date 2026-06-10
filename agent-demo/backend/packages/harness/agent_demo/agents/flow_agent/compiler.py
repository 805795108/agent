"""Flow compiler v2 — compiles a FlowDefinition into a LangGraph StateGraph.

Uses a handler registry pattern: each node type registers a handler function
that returns a LangGraph-compatible runnable.  The compiler wires nodes
together based on edges, handling conditional branches (ifElse), terminal
nodes (answer), and the start node specially.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import Annotated, Any, Callable, TypedDict

import httpx
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from agent_demo.config.agents_config import (
    FlowDefinition,
    FlowEdge,
    FlowNode,
    FlowNodeTypeEnum,
    load_agent_flow,
)

logger = logging.getLogger(__name__)


# ── FlowState ──────────────────────────────────────────────────────────────

class FlowState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    variables: dict[str, Any]
    node_outputs: dict[str, dict[str, Any]]
    files: list[dict[str, Any]]


# ── Handler Registry ───────────────────────────────────────────────────────

_NodeHandler = Callable[[FlowNode, dict[str, FlowNode], list[FlowEdge]], Callable[[FlowState], Any]]

_NODE_HANDLERS: dict[FlowNodeTypeEnum, _NodeHandler] = {}


def register_handler(node_type: FlowNodeTypeEnum):
    """Decorator to register a node handler."""
    def decorator(fn: _NodeHandler):
        _NODE_HANDLERS[node_type] = fn
        return fn
    return decorator


# ── Variable Reference Resolution ──────────────────────────────────────────

def resolve_value(raw: Any, state: FlowState) -> Any:
    """Resolve a node input value, handling [nodeId, outputKey] references."""
    if isinstance(raw, list) and len(raw) == 2 and isinstance(raw[0], str) and isinstance(raw[1], str):
        node_id, output_key = raw
        return (state.get("node_outputs") or {}).get(node_id, {}).get(output_key)
    if isinstance(raw, str):
        def _replace(m: re.Match) -> str:
            nid, okey = m.group(1), m.group(2)
            val = (state.get("node_outputs") or {}).get(nid, {}).get(okey)
            return str(val) if val is not None else ""
        return re.sub(r"\{\{(\w+)\.(\w+)\}\}", _replace, raw)
    return raw


def get_input_value(node: FlowNode, input_key: str, state: FlowState) -> Any:
    """Get the resolved value of a node input by key."""
    for inp in node.inputs:
        if inp.key == input_key:
            return resolve_value(inp.value, state)
    return None


# ── Compile ────────────────────────────────────────────────────────────────

def compile_flow(flow: FlowDefinition):
    """Compile a v2 FlowDefinition into a compiled LangGraph graph."""
    graph = StateGraph(FlowState)
    nodes_map: dict[str, FlowNode] = {n.id: n for n in flow.nodes}

    # Add all non-system nodes
    for node in flow.nodes:
        if node.flow_node_type in (FlowNodeTypeEnum.SYSTEM_CONFIG, FlowNodeTypeEnum.WORKFLOW_START):
            continue
        handler = _NODE_HANDLERS.get(node.flow_node_type)
        if handler is None:
            logger.warning(f"No handler for node type: {node.flow_node_type}, using passthrough")
            handler = _make_passthrough(node)
        graph.add_node(node.id, handler(node, nodes_map, flow.edges))

    # Wire edges
    for node in flow.nodes:
        outgoing = [e for e in flow.edges if e.source == node.id]

        if node.flow_node_type == FlowNodeTypeEnum.WORKFLOW_START:
            for edge in outgoing:
                graph.add_edge(START, edge.target)
            continue

        if node.flow_node_type == FlowNodeTypeEnum.IF_ELSE:
            path_map: dict[str, str] = {}
            for edge in outgoing:
                branch = edge.source_handle or "true"
                path_map[branch] = edge.target
            graph.add_conditional_edges(node.id, _make_condition_router(node), path_map)
            continue

        if node.flow_node_type == FlowNodeTypeEnum.ANSWER:
            for edge in outgoing:
                graph.add_edge(node.id, edge.target)
            if not outgoing:
                graph.add_edge(node.id, END)
            continue

        # Default: connect to next nodes or END
        if outgoing:
            for edge in outgoing:
                graph.add_edge(node.id, edge.target)
        else:
            graph.add_edge(node.id, END)

    return graph.compile()


def _make_condition_router(node: FlowNode):
    """Create a conditional edge router for ifElse nodes."""
    def _route(state: FlowState) -> str:
        condition_val = get_input_value(node, "condition", state)
        # Also check variables for backward compatibility
        if condition_val is None:
            variables = state.get("variables") or {}
            key = next((inp.value for inp in node.inputs if inp.key == "condition" and isinstance(inp.value, str)), "")
            condition_val = bool(variables.get(key))
        return "true" if bool(condition_val) else "false"
    return _route


def _make_passthrough(node: FlowNode):
    """Create a passthrough handler for unsupported node types."""
    def _handler(state: FlowState) -> FlowState:
        return state
    return _handler


# ── make_flow_agent ───────────────────────────────────────────────────────

def make_flow_agent(config: RunnableConfig):
    """LangGraph-compatible factory used by the gateway runtime."""
    configurable = (config or {}).get("configurable", {}) if isinstance(config, dict) else {}
    context = (config or {}).get("context", {}) if isinstance(config, dict) else {}
    agent_name = configurable.get("agent_name") or context.get("agent_name")
    if not agent_name:
        raise ValueError("flow agent requires configurable.agent_name")
    return compile_flow(load_agent_flow(agent_name))


# ── Node Handlers ──────────────────────────────────────────────────────────

@register_handler(FlowNodeTypeEnum.ANSWER)
def _handle_answer(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    def _answer(state: FlowState) -> FlowState:
        text = str(get_input_value(node, "text", state) or "")
        outputs = _get_outputs(state, node.id, {"text": text})
        return {"messages": [AIMessage(content=text)], "node_outputs": outputs}
    return _answer


@register_handler(FlowNodeTypeEnum.AI_CHAT)
def _handle_ai_chat(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    def _ai_chat(state: FlowState) -> FlowState:
        from langchain_openai import ChatOpenAI

        model_name = get_input_value(node, "model", state) or "gpt-4o-mini"
        system_prompt = get_input_value(node, "systemPrompt", state) or ""
        user_input = get_input_value(node, "userChatInput", state) or ""
        history = get_input_value(node, "history", state) or []

        messages: list[AnyMessage] = []
        if system_prompt:
            messages.append(AIMessage(content=system_prompt) if False else _system_msg(system_prompt))
        if isinstance(history, list):
            messages.extend(history)
        if user_input:
            messages.append(HumanMessage(content=user_input))

        if not messages:
            messages.append(HumanMessage(content="Hello"))

        llm = ChatOpenAI(model=model_name, temperature=0.7)
        response = llm.invoke(messages)
        answer_text = response.content if isinstance(response.content, str) else str(response.content)

        outputs = _get_outputs(state, node.id, {"answerText": answer_text})
        return {"messages": [AIMessage(content=answer_text)], "node_outputs": outputs}
    return _ai_chat


def _system_msg(content: str) -> AnyMessage:
    """Create a system message."""
    from langchain_core.messages import SystemMessage
    return SystemMessage(content=content)


@register_handler(FlowNodeTypeEnum.TEXT_EDITOR)
def _handle_text_editor(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    def _text_editor(state: FlowState) -> FlowState:
        template = str(get_input_value(node, "text", state) or "")
        result = resolve_value(template, state)
        outputs = _get_outputs(state, node.id, {"text": result})
        return {"node_outputs": outputs}
    return _text_editor


@register_handler(FlowNodeTypeEnum.VARIABLE_UPDATE)
def _handle_variable_update(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    def _variable_update(state: FlowState) -> FlowState:
        var_name = str(get_input_value(node, "variableName", state) or "")
        new_value = get_input_value(node, "value", state)
        variables = dict(state.get("variables") or {})
        if var_name:
            variables[var_name] = new_value
        outputs = _get_outputs(state, node.id, {"value": new_value})
        return {"variables": variables, "node_outputs": outputs}
    return _variable_update


@register_handler(FlowNodeTypeEnum.HTTP_REQUEST)
def _handle_http_request(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    async def _http_request(state: FlowState) -> FlowState:
        url = str(get_input_value(node, "url", state) or "")
        method = str(get_input_value(node, "method", state) or "GET").upper()
        headers = get_input_value(node, "headers", state) or {}
        body = get_input_value(node, "body", state)

        if not url:
            outputs = _get_outputs(state, node.id, {"statusCode": 0, "body": "No URL provided", "respHeaders": {}})
            return {"node_outputs": outputs}

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.request(method, url, headers=headers, json=body if isinstance(body, (dict, list)) else None)
            result = {
                "statusCode": resp.status_code,
                "body": resp.json() if resp.headers.get("content-type", "").startswith("application/json") else resp.text,
                "respHeaders": dict(resp.headers),
            }
        outputs = _get_outputs(state, node.id, result)
        return {"node_outputs": outputs}
    return _http_request


@register_handler(FlowNodeTypeEnum.CODE)
def _handle_code(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    def _code(state: FlowState) -> FlowState:
        code = str(get_input_value(node, "code", state) or "")
        language = str(get_input_value(node, "language", state) or "python")

        if language == "python" and code:
            try:
                local_vars: dict[str, Any] = {"state": state}
                exec(code, {}, local_vars)  # noqa: S102
                result = local_vars.get("result")
            except Exception as e:
                result = f"Error: {e}"
        else:
            result = f"[{language}] code execution not available"

        outputs = _get_outputs(state, node.id, {"result": result})
        return {"node_outputs": outputs}
    return _code


@register_handler(FlowNodeTypeEnum.DATASET_SEARCH)
def _handle_dataset_search(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    def _dataset_search(state: FlowState) -> FlowState:
        query = str(get_input_value(node, "query", state) or "")
        limit = get_input_value(node, "limit", state) or 5
        # Placeholder: in production, call the knowledge base service
        results = [{"text": f"[KB search] No knowledge base connected. Query: {query}", "score": 1.0}]
        text = "\n".join(r.get("text", "") for r in results)
        outputs = _get_outputs(state, node.id, {"results": results, "text": text})
        return {"node_outputs": outputs}
    return _dataset_search


@register_handler(FlowNodeTypeEnum.CLASSIFY_QUESTION)
def _handle_classify_question(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    def _classify(state: FlowState) -> FlowState:
        user_input = str(get_input_value(node, "userChatInput", state) or "")
        classes_raw = str(get_input_value(node, "classes", state) or "")
        classes = [c.strip() for c in classes_raw.split("\n") if c.strip()]
        # Simple keyword-based classification as placeholder
        result = classes[0] if classes else "unknown"
        outputs = _get_outputs(state, node.id, {"result": result})
        return {"node_outputs": outputs}
    return _classify


@register_handler(FlowNodeTypeEnum.CONTENT_EXTRACT)
def _handle_content_extract(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    def _extract(state: FlowState) -> FlowState:
        text = str(get_input_value(node, "text", state) or "")
        keys_raw = str(get_input_value(node, "extractKeys", state) or "")
        keys = [k.strip() for k in keys_raw.split("\n") if k.strip()]
        fields = {k: "" for k in keys}
        outputs = _get_outputs(state, node.id, {"fields": fields})
        return {"node_outputs": outputs}
    return _extract


@register_handler(FlowNodeTypeEnum.TOOL_CALL)
def _handle_tool_call(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    def _tool_call(state: FlowState) -> FlowState:
        user_input = str(get_input_value(node, "userChatInput", state) or "")
        system_prompt = str(get_input_value(node, "systemPrompt", state) or "You are a helpful assistant with tool calling capabilities.")
        # Placeholder: in production, use LangChain tools
        answer = f"[ToolCall] Received: {user_input}"
        outputs = _get_outputs(state, node.id, {"answerText": answer})
        return {"messages": [AIMessage(content=answer)], "node_outputs": outputs}
    return _tool_call


@register_handler(FlowNodeTypeEnum.USER_SELECT)
def _handle_user_select(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    def _user_select(state: FlowState) -> FlowState:
        # Placeholder: in production, use LangGraph interrupt/resume
        options_raw = str(get_input_value(node, "options", state) or "")
        options = [o.strip() for o in options_raw.split("\n") if o.strip()]
        result = options[0] if options else ""
        outputs = _get_outputs(state, node.id, {"result": result})
        return {"node_outputs": outputs}
    return _user_select


@register_handler(FlowNodeTypeEnum.FORM_INPUT)
def _handle_form_input(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    def _form_input(state: FlowState) -> FlowState:
        # Placeholder: in production, use LangGraph interrupt/resume
        outputs = _get_outputs(state, node.id, {"formData": {}})
        return {"node_outputs": outputs}
    return _form_input


@register_handler(FlowNodeTypeEnum.PARALLEL_RUN)
def _handle_parallel_run(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    def _parallel_run(state: FlowState) -> FlowState:
        # Placeholder: collect results from parallel branches
        outputs = _get_outputs(state, node.id, {"results": []})
        return {"node_outputs": outputs}
    return _parallel_run


@register_handler(FlowNodeTypeEnum.LOOP_RUN)
def _handle_loop_run(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    def _loop_run(state: FlowState) -> FlowState:
        # Placeholder: loop execution
        outputs = _get_outputs(state, node.id, {"loopOutput": []})
        return {"node_outputs": outputs}
    return _loop_run


@register_handler(FlowNodeTypeEnum.READ_FILES)
def _handle_read_files(node: FlowNode, nodes_map: dict, edges: list[FlowEdge]):
    def _read_files(state: FlowState) -> FlowState:
        files = state.get("files") or []
        text = "\n".join(f.get("content", "") for f in files)
        outputs = _get_outputs(state, node.id, {"text": text})
        return {"node_outputs": outputs}
    return _read_files


# ── Helpers ────────────────────────────────────────────────────────────────

def _get_outputs(state: FlowState, node_id: str, values: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Merge new node outputs into the state's node_outputs dict."""
    existing = dict(state.get("node_outputs") or {})
    existing[node_id] = values
    return existing
