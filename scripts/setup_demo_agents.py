# Run this script once to pre-register all agents
# scripts/setup_demo_agents.py

import httpx

API = "http://localhost:8000"

agents = [

    # ── AGENT 1: Mortgage Policy ──────────────────────────────
    {
        "name":               "Mortgage Policy Assistant",
        "description":        "Answers mortgage policy and product "
                              "questions. Retrieves current rates, "
                              "LVR limits, serviceability rules, "
                              "and lending criteria from the "
                              "knowledge base.",
        "owner_team":         "mortgage-platform",
        "preferred_model":    "llama3.2",
        "fallback_model":     "phi3:mini",
        "data_classification": "INTERNAL",
        "tools_required": [
            "search_knowledge_base",
            "calculate_financial_metric",
            "check_compliance_rules",
        ],
        "pii_handling":        False,
        "audit_required":      True,
        "requires_human_review": False,
    },

    # ── AGENT 2: AML Compliance Checker ──────────────────────
    {
        "name":               "AML Compliance Checker",
        "description":        "Checks transactions and customer "
                              "activities against AML/CTF policies. "
                              "Flags suspicious patterns, verifies "
                              "reporting thresholds, and escalates "
                              "high-risk cases for human review.",
        "owner_team":         "financial-crime-compliance",
        "preferred_model":    "mistral:7b",
        "fallback_model":     "llama3.2",
        "data_classification": "CONFIDENTIAL",
        "tools_required": [
            "search_knowledge_base",
            "check_compliance_rules",
            "detect_and_redact_pii",
        ],
        "pii_handling":        True,
        "audit_required":      True,
        "requires_human_review": True,
    },

    # ── AGENT 3: Customer Serviceability Calculator ───────────
    {
        "name":               "Serviceability Calculator",
        "description":        "Calculates mortgage serviceability "
                              "for customer applications. Computes "
                              "DTI ratio, LVR, monthly repayments, "
                              "and provides APPROVE, REFER, or "
                              "DECLINE recommendations.",
        "owner_team":         "home-lending",
        "preferred_model":    "phi3:mini",
        "fallback_model":     "llama3.2",
        "data_classification": "CONFIDENTIAL",
        "tools_required": [
            "calculate_financial_metric",
            "check_compliance_rules",
            "detect_and_redact_pii",
        ],
        "pii_handling":        True,
        "audit_required":      True,
        "requires_human_review": False,
    },

    # ── AGENT 4: Risk Policy Q&A ──────────────────────────────
    {
        "name":               "Risk & Policy Q&A Agent",
        "description":        "Answers questions about enterprise risk "
                              "policies, regulatory requirements, "
                              "APRA guidelines, and internal "
                              "governance frameworks for the "
                              "risk and compliance teams.",
        "owner_team":         "enterprise-risk",
        "preferred_model":    "llama3.2",
        "fallback_model":     "mistral:7b",
        "data_classification": "INTERNAL",
        "tools_required": [
            "search_knowledge_base",
            "check_compliance_rules",
        ],
        "pii_handling":        False,
        "audit_required":      True,
        "requires_human_review": False,
    },
]

# Register all agents
print("Registering demo agents...")
agent_ids = {}

for agent_config in agents:
    # Register
    r = httpx.post(f"{API}/agents/register", json=agent_config)
    agent = r.json()
    agent_id = agent["agent_id"]

    # Activate immediately
    httpx.post(f"{API}/agents/{agent_id}/activate")

    agent_ids[agent_config["name"]] = agent_id
    print(f"  ✅ {agent_config['name']} — {agent_id}")

print("\nAll agents registered and activated.")
print("\nAgent IDs for reference:")
for name, aid in agent_ids.items():
    print(f"  {name}: {aid}")
