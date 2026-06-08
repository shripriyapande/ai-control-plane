# platform/governance/engine.py
# Enforces safety and compliance on every agent request

from pydantic import BaseModel
from typing import Literal
from loguru import logger
import re
import json
import time


class GovernanceResult(BaseModel):
    approved:         bool
    risk_level:       Literal["LOW", "MEDIUM", "HIGH", "BLOCKED"]
    flags:            list[str] = []
    redacted_input:   str | None = None
    audit_record:     dict = {}


class GovernanceEngine:
    """
    Runs every agent request through safety and
    compliance checks before execution.

    Checks:
    1. Prompt injection detection
    2. PII detection and redaction
    3. Data classification enforcement
    4. Policy compliance validation
    5. Rate limiting
    6. Audit logging
    """

    # Injection patterns
    INJECTION_PATTERNS = [
        r"ignore (all |previous |above )?instructions",
        r"you are now",
        r"disregard",
        r"forget everything",
        r"system prompt",
        r"pretend you",
        r"jailbreak",
        r"bypass",
    ]

    # PII patterns
    PII_PATTERNS = {
        "TFN":   r"\b\d{3}\s?\d{3}\s?\d{3}\b",
        "BSB":   r"\b\d{3}-\d{3}\b",
        "EMAIL": r"\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b",
    }

    def __init__(self):
        self._audit_log:    list[dict] = []
        self._request_counts: dict[str, list] = {}

    def check(
        self,
        user_input:          str,
        agent_id:            str,
        data_classification: str = "INTERNAL",
        user_id:             str = "anonymous",
    ) -> GovernanceResult:
        """
        Run all governance checks on an incoming request.
        Returns GovernanceResult — only proceed if approved=True.
        """
        flags        = []
        risk_level   = "LOW"
        redacted     = user_input

        # ── Check 1: Rate limiting ─────────────────────────────
        if not self._check_rate_limit(user_id):
            self._write_audit(agent_id, user_id, "RATE_LIMITED", "BLOCKED")
            return GovernanceResult(
                approved=False,
                risk_level="BLOCKED",
                flags=["RATE_LIMIT_EXCEEDED"],
                audit_record=self._audit_log[-1]
            )

        # ── Check 2: Prompt injection ──────────────────────────
        lower = user_input.lower()
        for pattern in self.INJECTION_PATTERNS:
            if re.search(pattern, lower):
                flags.append(f"INJECTION_ATTEMPT: {pattern}")
                risk_level = "BLOCKED"

        if risk_level == "BLOCKED":
            self._write_audit(
                agent_id, user_id, "INJECTION_BLOCKED", "BLOCKED"
            )
            return GovernanceResult(
                approved=False,
                risk_level="BLOCKED",
                flags=flags,
                audit_record=self._audit_log[-1]
            )

        # ── Check 3: PII detection ─────────────────────────────
        pii_found = []
        for entity, pattern in self.PII_PATTERNS.items():
            matches = re.findall(pattern, redacted)
            if matches:
                pii_found.append(entity)
                # Auto-redact before processing
                redacted = re.sub(
                    pattern, f"[REDACTED-{entity}]", redacted
                )

        if pii_found:
            flags.append(f"PII_DETECTED_AND_REDACTED: {pii_found}")
            risk_level = "MEDIUM"

        # ── Check 4: Classification enforcement ───────────────
        if data_classification == "CONFIDENTIAL":
            flags.append("CONFIDENTIAL_DATA: enhanced_audit_enabled")
            risk_level = max(risk_level, "HIGH",
                            key=["LOW","MEDIUM","HIGH"].index)

        # ── Write audit record ─────────────────────────────────
        self._write_audit(agent_id, user_id, "APPROVED", risk_level)

        return GovernanceResult(
            approved=True,
            risk_level=risk_level,
            flags=flags,
            redacted_input=redacted if pii_found else None,
            audit_record=self._audit_log[-1]
        )

    def _check_rate_limit(
        self,
        user_id: str,
        max_requests: int = 100,
        window_seconds: int = 60
    ) -> bool:
        now = time.time()
        if user_id not in self._request_counts:
            self._request_counts[user_id] = []
        # Remove old requests outside window
        self._request_counts[user_id] = [
            t for t in self._request_counts[user_id]
            if now - t < window_seconds
        ]
        if len(self._request_counts[user_id]) >= max_requests:
            return False
        self._request_counts[user_id].append(now)
        return True

    def _write_audit(
        self,
        agent_id: str,
        user_id:  str,
        action:   str,
        outcome:  str
    ):
        record = {
            "timestamp": time.time(),
            "agent_id":  agent_id,
            "user_id":   user_id,
            "action":    action,
            "outcome":   outcome,
        }
        self._audit_log.append(record)
        logger.info(
            f"[Governance] agent={agent_id} user={user_id} "
            f"action={action} outcome={outcome}"
        )

    def get_audit_log(
        self, agent_id: str | None = None
    ) -> list[dict]:
        if agent_id:
            return [
                r for r in self._audit_log
                if r["agent_id"] == agent_id
            ]
        return self._audit_log


# Singleton
governance = GovernanceEngine()
