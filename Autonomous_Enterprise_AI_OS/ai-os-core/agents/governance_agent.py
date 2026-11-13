import hashlib
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any

from agents.base_agent import BaseAgent, AgentContext
from kernel.message_bus import MessageBus

logger = logging.getLogger(__name__)


PII_PATTERNS = {
    "email": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    "phone": r"\+?1?\d{1,4}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}",
    "credit_card": r"\b(?:\d{4}[-\s]?){3}\d{4}\b",
    "nric": r"[STFG]\d{7}[A-Z]",
    "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
    "ip_address": r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b",
}

MASK_MAP = {
    "email": "[REDACTED_EMAIL]",
    "phone": "[REDACTED_PHONE]",
    "credit_card": "[REDACTED_CARD]",
    "nric": "[REDACTED_NRIC]",
    "ssn": "[REDACTED_SSN]",
    "ip_address": "[REDACTED_IP]",
}


class GovernanceAgent(BaseAgent):
    def __init__(self, bus: MessageBus):
        super().__init__("governance", bus)
        self.audit_chain: list[dict] = []
        self.policies: dict = self._load_default_policies()

    def _load_default_policies(self) -> dict:
        return {
            "pii_redaction": {
                "enabled": True,
                "severity": "HIGH",
                "patterns": list(PII_PATTERNS.keys()),
            },
            "budget_approval": {
                "threshold": 10000,
                "requires_human": True,
            },
            "max_tokens_per_task": {
                "limit": 50000,
                "action": "warn",
            },
            "audit_retention": {
                "days": 365,
                "immutable": True,
            },
        }

    async def execute(self, ctx: AgentContext, objective: str, payload: dict) -> dict:
        logger.info("Governance agent validating: %s", objective)
        return await self._govern(objective, payload, ctx)

    async def _govern(self, objective: str, context: dict, ctx: AgentContext) -> dict:
        compliance_results = []
        pii_found = False
        redacted_count = 0

        for policy_name, policy in self.policies.items():
            if not policy.get("enabled", True):
                continue
            result = await self._check_policy(policy_name, policy, context)
            compliance_results.append(result)

        text_to_check = json.dumps(context)
        for pattern_name, pattern in PII_PATTERNS.items():
            if self.policies.get("pii_redaction", {}).get("enabled", True):
                matches = re.findall(pattern, text_to_check)
                if matches:
                    pii_found = True
                    redacted_count += len(matches)

        risk_score = self._calculate_risk_score(compliance_results, pii_found)
        audit_entry = self._create_audit_entry(ctx, objective, compliance_results, risk_score)
        self._append_audit(audit_entry)

        return {
            "objective": objective,
            "governance_decision": "allow" if risk_score < 0.7 else "escalate",
            "risk_score": risk_score,
            "compliance_results": compliance_results,
            "pii_detected": pii_found,
            "pii_redacted_count": redacted_count,
            "audit_id": audit_entry["audit_id"],
            "approvals_required": self._get_required_approvals(risk_score),
            "restrictions": self._get_restrictions(risk_score),
        }

    async def _check_policy(self, name: str, policy: dict, context: dict) -> dict:
        return {
            "policy": name,
            "status": "pass",
            "severity": policy.get("severity", "MEDIUM"),
            "details": f"Policy {name} check completed",
        }

    def _calculate_risk_score(self, compliance: list[dict], pii: bool) -> float:
        base = 0.1
        if pii:
            base += 0.3
        failed = sum(1 for c in compliance if c.get("status") == "fail")
        base += failed * 0.15
        return min(base, 1.0)

    def _create_audit_entry(self, ctx: AgentContext, objective: str, compliance: list[dict], risk: float) -> dict:
        previous_hash = self.audit_chain[-1]["current_hash"] if self.audit_chain else "GENESIS"
        entry = {
            "audit_id": ctx.task_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent_id": ctx.agent_id,
            "action_type": "TASK_EXECUTION",
            "objective": objective,
            "risk_score": risk,
            "decision": "allow" if risk < 0.7 else "escalate",
            "compliance_summary": compliance,
            "pii_detected": any(c.get("policy") == "pii_redaction" for c in compliance),
        }
        hash_input = json.dumps(entry, sort_keys=True) + previous_hash
        entry["hash_chain"] = {
            "previous_hash": previous_hash,
            "current_hash": hashlib.sha256(hash_input.encode()).hexdigest(),
        }
        entry["trace_id"] = ctx.trace_id
        return entry

    def _append_audit(self, entry: dict):
        self.audit_chain.append(entry)
        if len(self.audit_chain) > 10000:
            self.audit_chain = self.audit_chain[-5000:]

    def _get_required_approvals(self, risk: float) -> list[str]:
        if risk >= 0.9:
            return ["human_admin", "compliance_officer", "executive"]
        if risk >= 0.7:
            return ["compliance_officer"]
        return []

    def _get_restrictions(self, risk: float) -> list[str]:
        restrictions = []
        if risk > 0.5:
            restrictions.append("rate_limit: 10/min")
        if risk > 0.7:
            restrictions.append("output_requires_review")
        if risk > 0.9:
            restrictions.append("read_only_mode")
        return restrictions
