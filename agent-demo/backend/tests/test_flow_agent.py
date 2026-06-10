from __future__ import annotations

from agent_demo.config.agents_config import FlowDefinition


def test_compile_flow_answer_node_returns_messages() -> None:
    from agent_demo.agents.flow_agent.compiler import compile_flow

    flow = FlowDefinition(
        version=1,
        nodes=[
            {"id": "start", "type": "start", "data": {}},
            {"id": "answer", "type": "answer", "data": {"text": "Workflow done"}},
        ],
        edges=[{"source": "start", "target": "answer"}],
    )

    graph = compile_flow(flow)
    result = graph.invoke({"messages": []})

    assert result["messages"][-1].content == "Workflow done"


def test_compile_flow_condition_routes_by_state_value() -> None:
    from agent_demo.agents.flow_agent.compiler import compile_flow

    flow = FlowDefinition(
        version=1,
        nodes=[
            {"id": "start", "type": "start", "data": {}},
            {"id": "condition", "type": "condition", "data": {"key": "approved"}},
            {"id": "yes", "type": "answer", "data": {"text": "yes"}},
            {"id": "no", "type": "answer", "data": {"text": "no"}},
        ],
        edges=[
            {"source": "start", "target": "condition"},
            {"source": "condition", "target": "yes", "condition": "true"},
            {"source": "condition", "target": "no", "condition": "false"},
        ],
    )

    graph = compile_flow(flow)
    assert graph.invoke({"messages": [], "variables": {"approved": True}})["messages"][-1].content == "yes"
    assert graph.invoke({"messages": [], "variables": {"approved": False}})["messages"][-1].content == "no"


def test_resolve_agent_factory_routes_flow_agents(monkeypatch) -> None:
    from agent_demo.config.agents_config import AgentConfig
    from app.gateway import services
    from agent_demo.agents.flow_agent.compiler import make_flow_agent

    monkeypatch.setattr(
        services,
        "load_agent_config",
        lambda assistant_id: AgentConfig(name=assistant_id, type="flow"),
        raising=False,
    )

    assert services.resolve_agent_factory("flow-agent") is make_flow_agent
