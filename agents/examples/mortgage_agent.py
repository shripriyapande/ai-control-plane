# agents/examples/mortgage_agent.py
# Example: Mortgage Q&A agent built on the platform
# Shows how any team uses the platform with 10 lines of code

from ai_platform.agent_registry.registry import AgentConfig, registry
from ai_platform.orchestration.engine import run_agent

# Register the agent — that is all teams need to do
config = AgentConfig(
    name="Mortgage Q&A Agent",
    description="Answers mortgage policy and product questions "
                "using the knowledge base and financial calculators.",
    owner_team="mortgage-platform",
    preferred_model="llama3.2",
    tools_required=[
        "search_knowledge_base",
        "calculate_financial_metric",
        "check_compliance_rules",
    ],
    data_classification="INTERNAL",
    pii_handling=True,
    audit_required=True,
    requires_human_review=False,
)

# Register and activate
registered = registry.register(config)
registry.activate(registered.agent_id)
MORTGAGE_AGENT_ID = registered.agent_id


def ask_mortgage_question(question: str, user_id: str) -> dict:
    """Any team calls this function — platform handles the rest."""
    return run_agent(
        agent_id=MORTGAGE_AGENT_ID,
        user_input=question,
        user_id=user_id,
    )


# Test it
if __name__ == "__main__":
    result = ask_mortgage_question(
        question="What is the maximum LVR for a first home buyer?",
        user_id="banker_001"
    )
    print(f"Answer: {result['final_answer']}")
    print(f"Model:  {result['metadata'].get('model_used')}")
