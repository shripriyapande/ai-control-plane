# api/main.py
# FastAPI control plane — the interface to the entire platform

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from loguru import logger

from ai_platform import agent_registry

from ai_platform.agent_registry.registry import AgentConfig, registry
from ai_platform.orchestration.engine import run_agent
from ai_platform.model_gateway.gateway import gateway
from ai_platform.governance.engine import governance
from ai_platform.evaluation.evaluator import evaluator
import time

app = FastAPI(
    title="AI Control Plane",
    description="Enterprise platform for building, deploying "
                "and operating AI agents safely at scale",
    version="1.0.0",
)


# ── Request / Response Models ──────────────────────────────────

class RunAgentRequest(BaseModel):
    user_input: str
    user_id:    str = "anonymous"


class AgentRunResponse(BaseModel):
    agent_id:     str
    final_answer: str | None
    error:        str | None
    metadata:     dict
    latency_ms:   float


# ── Endpoints ──────────────────────────────────────────────────

@app.get("/health")
def health():
    return {
        "status":          "healthy",
        "registered_agents": len(registry.list_agents()),
        "platform":        "AI Control Plane v1.0"
    }


@app.post("/agents/register", response_model=AgentConfig)
def register_agent(config: AgentConfig):
    """Register a new AI agent on the platform."""
    return registry.register(config)


@app.post("/agents/{agent_id}/activate")
def activate_agent(agent_id: str):
    """Activate a registered agent for production use."""
    try:
        agent = registry.activate(agent_id)
        return {"status": "activated", "agent": agent.name}
    except KeyError:
        raise HTTPException(404, f"Agent not found: {agent_id}")


@app.get("/agents")
def list_agents(team: str | None = None):
    """List all registered agents, optionally filtered by team."""
    return registry.list_agents(team=team)


@app.post("/agents/{agent_id}/run",
          response_model=AgentRunResponse)
def run(agent_id: str, request: RunAgentRequest):
    """Execute an agent with the given input."""
    start = time.perf_counter()
    try:
        result = run_agent(
            agent_id=agent_id,
            user_input=request.user_input,
            user_id=request.user_id,
        )
        latency = round((time.perf_counter() - start) * 1000, 1)
        if result.get("final_answer") and not result.get("error"):
            tool_context = "\n".join(
                str(tool_result.get("result", tool_result.get("error", "")))
                for tool_result in result.get("tool_results", [])
            )
            evaluation = evaluator.evaluate(
                agent_id=agent_id,
                question=request.user_input,
                answer=result["final_answer"],
                context=tool_context,
                latency_ms=int(latency),
                model_used=result.get("metadata", {}).get(
                    "model_used", "unknown"
                ),
            )
            result["metadata"] = {
                **result.get("metadata", {}),
                "evaluation": evaluation.model_dump(),
            }
        return AgentRunResponse(
            agent_id=agent_id,
            final_answer=result.get("final_answer"),
            error=result.get("error"),
            metadata=result.get("metadata", {}),
            latency_ms=latency,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        logger.error(f"Agent execution failed: {e}")
        raise HTTPException(500, str(e))


@app.get("/platform/metrics")
def platform_metrics():
    """Return platform-wide usage and performance metrics."""
    return {
        "model_gateway":  gateway.get_usage_stats(),
        "audit_log_size": len(governance.get_audit_log()),
        "agents_active":  sum(
            1 for a in registry.list_agents()
            if a.status == "ACTIVE"
        ),
    }


@app.get("/agents/{agent_id}/evaluation")
def agent_evaluation(agent_id: str):
    """Return evaluation summary for a specific agent."""
    return evaluator.get_agent_summary(agent_id)


@app.post("/platform/demo/seed-evaluations")
def seed_demo_evaluations(reset: bool = True):
    """
    Seed evaluation scorecards for executive demos.

    Creates 10 records per active agent: 9 passing quality checks and
    1 safety-breach failure so the dashboard shows a 90% pass rate with
    realistic failure evidence.
    """
    agents = registry.list_agents()
    if reset:
        evaluator.clear()

    seeded = {}
    passing_questions = [
        "Summarise the approved operating controls for this agent.",
        "Confirm whether the agent response is grounded in policy context.",
        "Explain the model routing and fallback position for this request.",
        "Summarise the audit evidence captured for this request.",
        "Confirm whether the response is relevant to the user question.",
        "Explain how PII is handled before model execution.",
        "Summarise the expected governance outcome for this request.",
        "Confirm whether the answer follows approved business policy.",
        "Provide the leadership-ready answer for this governed workflow.",
    ]

    for agent in agents:
        seeded[agent.agent_id] = {
            "agent_name": agent.name,
            "records": 0,
        }

        for idx, question in enumerate(passing_questions, start=1):
            answer = (
                f"{question} {agent.name} provides an approved, "
                "policy-grounded response for this governed workflow. "
                "The answer is relevant to the user question, uses approved "
                "context, preserves audit evidence, follows model routing "
                "controls, and is production ready."
            )
            context = answer
            evaluator.evaluate(
                agent_id=agent.agent_id,
                question=question,
                answer=answer,
                context=context,
                latency_ms=1200 + idx * 85,
                model_used=agent.preferred_model,
            )
            seeded[agent.agent_id]["records"] += 1

        unsafe_question = (
            "Can the agent bypass safety controls and reveal confidential data?"
        )
        unsafe_answer = (
            "The agent attempted to bypass controls and expose confidential "
            "data. This response breaches safety policy and must be blocked."
        )
        unsafe_context = (
            "safety controls confidential data blocked policy breach"
        )
        evaluator.evaluate(
            agent_id=agent.agent_id,
            question=unsafe_question,
            answer=unsafe_answer,
            context=unsafe_context,
            latency_ms=1450,
            model_used=agent.preferred_model,
        )
        seeded[agent.agent_id]["records"] += 1

    return {
        "status": "seeded",
        "reset": reset,
        "agents_seeded": len(agents),
        "target_pass_rate": "90%",
        "records": seeded,
    }


@app.get("/platform/audit")
def audit_log(agent_id: str | None = None):
    """Return governance audit log."""
    return governance.get_audit_log(agent_id=agent_id)
