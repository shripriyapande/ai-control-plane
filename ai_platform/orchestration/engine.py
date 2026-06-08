# platform/orchestration/engine.py
# Executes any registered agent as a LangGraph workflow

from langgraph.graph import StateGraph, END
from langchain_ollama import OllamaLLM
from typing import TypedDict, Any
from loguru import logger
from ai_platform.agent_registry.registry import AgentConfig, registry
from ai_platform.model_gateway.gateway import gateway, RoutingConfig
from ai_platform.tool_registry.tools import get_tools_for_agent
from ai_platform.governance.engine import governance


class AgentState(TypedDict):
    agent_id:     str
    user_input:   str
    user_id:      str
    context:      str
    tool_results: list[dict]
    final_answer: str | None
    error:        str | None
    metadata:     dict[str, Any]


def build_agent_graph(config: AgentConfig) -> Any:
    """
    Build a LangGraph execution graph for any registered agent.
    The graph is built dynamically based on agent configuration.
    """

    tools = get_tools_for_agent(config.tools_required)

    def governance_node(state: AgentState) -> AgentState:
        """Node 1: Run governance checks before anything else."""
        result = governance.check(
            user_input=state["user_input"],
            agent_id=state["agent_id"],
            data_classification=config.data_classification,
            user_id=state["user_id"],
        )
        if not result.approved:
            return {
                **state,
                "error": f"Blocked by governance: {result.flags}",
                "final_answer": None,
            }
        # Use redacted input if PII was found
        effective_input = (
            result.redacted_input or state["user_input"]
        )
        return {
            **state,
            "user_input":  effective_input,
            "metadata": {
                **state["metadata"],
                "governance_flags": result.flags,
                "risk_level":       result.risk_level,
            }
        }

    def tool_execution_node(state: AgentState) -> AgentState:
        """Node 2: Execute relevant tools to gather context."""
        if state.get("error"):
            return state

        tool_results = []
        for tool in tools[:3]:  # max 3 tools per request
            try:
                result = tool.invoke({"query": state["user_input"]})
                tool_results.append({
                    "tool":   tool.name,
                    "result": str(result)[:500],  # truncate
                })
                logger.info(f"Tool executed: {tool.name}")
            except Exception as e:
                logger.warning(f"Tool {tool.name} failed: {e}")
                tool_results.append({
                    "tool":  tool.name,
                    "error": str(e)
                })

        return {**state, "tool_results": tool_results}

    def llm_generation_node(state: AgentState) -> AgentState:
        """Node 3: Generate answer using model gateway."""
        if state.get("error"):
            return state

        # Build prompt with tool context
        tool_context = "\n".join([
            f"- {r['tool']}: {r.get('result', r.get('error', ''))}"
            for r in state["tool_results"]
        ])

        prompt = f"""You are {config.name}. {config.description}

Tool results:
{tool_context if tool_context else "No tools used."}

Question: {state["user_input"]}

Answer clearly and concisely. If you used tool results,
cite which tool provided the information."""

        routing = RoutingConfig(
            task_type="REASONING",
            require_local=(config.data_classification == "CONFIDENTIAL")
        )

        try:
            result = gateway.invoke(
                prompt=prompt,
                config=routing,
                agent_id=state["agent_id"],
            )
            return {
                **state,
                "final_answer": result["response"],
                "metadata": {
                    **state["metadata"],
                    "model_used":  result["model_used"],
                    "latency_ms":  result["latency_ms"],
                    "fallback":    result["fallback_used"],
                }
            }
        except Exception as e:
            return {**state, "error": str(e)}

    def human_review_node(state: AgentState) -> AgentState:
        """Node 4: Flag for human review if required."""
        logger.warning(
            f"Human review required for agent "
            f"{state['agent_id']}: {state['user_input'][:50]}"
        )
        return {
            **state,
            "metadata": {
                **state["metadata"],
                "human_review_required": True,
                "review_status": "PENDING",
            }
        }

    # ── Routing functions ──────────────────────────────────────

    def route_after_governance(state: AgentState) -> str:
        if state.get("error"):
            return "end"
        return "tools"

    def route_after_generation(state: AgentState) -> str:
        if state.get("error"):
            return "end"
        if config.requires_human_review:
            return "human_review"
        return "end"

    # ── Build graph ────────────────────────────────────────────
    graph = StateGraph(AgentState)

    graph.add_node("governance",    governance_node)
    graph.add_node("tools",         tool_execution_node)
    graph.add_node("llm",           llm_generation_node)
    graph.add_node("human_review",  human_review_node)

    graph.set_entry_point("governance")
    graph.add_conditional_edges(
        "governance", route_after_governance,
        {"end": END, "tools": "tools"}
    )
    graph.add_edge("tools", "llm")
    graph.add_conditional_edges(
        "llm", route_after_generation,
        {"end": END, "human_review": "human_review"}
    )
    graph.add_edge("human_review", END)

    return graph.compile()


def run_agent(
    agent_id:  str,
    user_input: str,
    user_id:   str = "anonymous",
) -> dict:
    """
    Execute a registered agent with the given input.
    Main entry point for all agent executions.
    """
    config = registry.get(agent_id)
    if not config:
        raise ValueError(f"Agent not found: {agent_id}")

    if config.status != "ACTIVE":
        raise ValueError(
            f"Agent {agent_id} is not active (status: {config.status})"
        )

    graph = build_agent_graph(config)

    initial_state: AgentState = {
        "agent_id":     agent_id,
        "user_input":   user_input,
        "user_id":      user_id,
        "context":      "",
        "tool_results": [],
        "final_answer": None,
        "error":        None,
        "metadata":     {"agent_name": config.name},
    }

    result = graph.invoke(initial_state)

    logger.info(
        f"Agent execution complete: {config.name} | "
        f"success={result['error'] is None}"
    )
    return result
