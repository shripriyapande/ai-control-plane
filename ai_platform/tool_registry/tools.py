# platform/tool_registry/tools.py
# Shared tools available to ALL agents on the platform
# Teams do not rebuild tools — they use these

from langchain.tools import tool
from loguru import logger
import httpx
import json
import re
from datetime import datetime


# ── TOOL 1: Web Search ─────────────────────────────────────────
@tool
def search_knowledge_base(query: str) -> str:
    """
    Search the organisation's internal knowledge base.
    Use for: policy documents, procedures, FAQs.
    """
    logger.info(f"[Tool] search_knowledge_base: {query[:50]}")
    # In production: call Confluence, SharePoint, or Elastic
    return f"Knowledge base results for '{query}': [results would appear here]"


# ── TOOL 2: Data Lookup ────────────────────────────────────────
@tool
def lookup_customer_data(customer_id: str) -> str:
    """
    Look up customer data from CRM system.
    Returns: name, account type, relationship manager.
    NEVER returns: TFN, full account numbers, passwords.
    """
    logger.info(f"[Tool] lookup_customer_data: {customer_id}")
    # PII safe — returns only non-sensitive fields
    return json.dumps({
        "customer_id":    customer_id,
        "account_type":   "MORTGAGE",
        "status":         "ACTIVE",
        "segment":        "RETAIL",
        "relationship_manager": "Branch Sydney CBD",
    })


# ── TOOL 3: Calculator ─────────────────────────────────────────
@tool
def calculate_financial_metric(
    metric: str,
    loan_amount: float,
    annual_income: float,
    property_value: float = 0.0
) -> str:
    """
    Calculate standard banking financial metrics.
    Metrics: DTI (debt-to-income), LVR (loan-to-value),
             serviceability, repayment estimate.
    """
    results = {}
    if metric in ["DTI", "ALL"]:
        results["dti"] = round(loan_amount / annual_income, 2)
        results["dti_compliant"] = results["dti"] < 9.0

    if metric in ["LVR", "ALL"] and property_value > 0:
        results["lvr"] = round(loan_amount / property_value, 3)
        results["lmi_required"] = results["lvr"] > 0.80

    if metric in ["REPAYMENT", "ALL"]:
        monthly_rate = 0.0629 / 12  # 6.29% variable rate
        n = 360  # 30-year loan
        payment = loan_amount * (
            monthly_rate * (1 + monthly_rate) ** n
        ) / ((1 + monthly_rate) ** n - 1)
        results["monthly_repayment"] = round(payment, 2)

    logger.info(f"[Tool] calculate_financial_metric: {metric}")
    return json.dumps(results)


# ── TOOL 4: Compliance Check ───────────────────────────────────
@tool
def check_compliance_rules(
    action: str,
    data_classification: str = "INTERNAL"
) -> str:
    """
    Check whether a proposed action complies with
    organisational policies and regulatory requirements.
    Returns: approved/blocked with reason.
    """
    blocked_actions = [
        "share_customer_pii_externally",
        "bypass_credit_check",
        "override_aml_flag",
        "disable_audit_log",
    ]

    is_blocked = any(b in action.lower() for b in blocked_actions)

    result = {
        "action":       action,
        "approved":     not is_blocked,
        "classification": data_classification,
        "checked_at":   datetime.utcnow().isoformat(),
        "reason":       "Blocked by compliance policy" if is_blocked
                        else "Approved — no policy violations found",
    }
    logger.info(
        f"[Tool] compliance_check: {action} → "
        f"{'BLOCKED' if is_blocked else 'APPROVED'}"
    )
    return json.dumps(result)


# ── TOOL 5: PII Detector ───────────────────────────────────────
@tool
def detect_and_redact_pii(text: str) -> str:
    """
    Detect and redact Australian PII before processing.
    Patterns: TFN, BSB, account numbers, DOB, email, phone.
    """
    patterns = {
        "TFN":     r"\b\d{3}\s?\d{3}\s?\d{3}\b",
        "BSB":     r"\b\d{3}-\d{3}\b",
        "EMAIL":   r"\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b",
        "PHONE":   r"\b(?:\+?61|0)[2-478](?:[ -]?\d){8}\b",
        "DOB":     r"\b\d{1,2}[\/\-]\d{1,2}[\/\-]\d{4}\b",
    }
    redacted = text
    found    = []
    for entity, pattern in patterns.items():
        matches = re.findall(pattern, redacted)
        if matches:
            found.append({"type": entity, "count": len(matches)})
            redacted = re.sub(pattern, f"[REDACTED-{entity}]", redacted)

    logger.info(
        f"[Tool] pii_redaction: found {len(found)} PII types"
    )
    return json.dumps({
        "original_length": len(text),
        "redacted_text":   redacted,
        "pii_found":       found,
        "is_clean":        len(found) == 0,
    })


# Tool catalogue — all registered tools
TOOL_CATALOGUE = {
    "search_knowledge_base":     search_knowledge_base,
    "lookup_customer_data":      lookup_customer_data,
    "calculate_financial_metric": calculate_financial_metric,
    "check_compliance_rules":    check_compliance_rules,
    "detect_and_redact_pii":     detect_and_redact_pii,
}


def get_tools_for_agent(tool_names: list[str]) -> list:
    """Return tool instances for a given list of tool names."""
    tools = []
    for name in tool_names:
        if name in TOOL_CATALOGUE:
            tools.append(TOOL_CATALOGUE[name])
            logger.info(f"Tool loaded for agent: {name}")
        else:
            logger.warning(f"Unknown tool requested: {name}")
    return tools
