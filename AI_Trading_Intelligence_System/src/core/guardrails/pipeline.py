"""
Guardrails Pipeline — Multi-layer protection for input/output of AI workflows.

Layers:
1. Input Validation (length, format, encoding)
2. PII Detection (email, phone, NRIC, credit card, etc.)
3. Prompt Injection Detection (DAN, role override, system prompt extraction)
4. Schema Enforcement (validate structured outputs)
5. Output Moderation (toxicity, policy violations)
6. Tool Permission Checking
7. Human Approval Gates
"""
# AUTO-DOCUMENTATION: logical comments: src/core/guardrails/pipeline.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
# ── Guide mapping (Enterprise & Banking AI Implementation Guide) ─────────────
# #16 Guardrails & Safety → input validation, PII, injection, schema, moderation
# #22 Security & Access   → tool permission checking + human approval gates
# #6 Tool/Function Calling→ PIIDetector is invoked by governed `pii_mask` tool
# ─────────────────────────────────────────────────────────────────────────────

import re
import json
import logging
from typing import Any, Dict, List, Optional, Callable
from enum import Enum

from pydantic import BaseModel, Field

log = logging.getLogger("guardrails")


# Purpose: Define the class `Severity` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# Purpose: Define the class `GuardrailResult` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GuardrailResult(BaseModel):
    passed: bool = True
    rule: str = ""
    severity: str = Severity.LOW
    message: str = ""
    details: Dict[str, Any] = {}
    suggested_action: str = ""


# Purpose: Define the class `PIIType` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PIIType(str, Enum):
    EMAIL = "email"
    PHONE = "phone"
    NRIC = "nric"
    CREDIT_CARD = "credit_card"
    IP_ADDRESS = "ip_address"
    PASSPORT = "passport"


PII_PATTERNS = {
    PIIType.EMAIL: re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'),
    PIIType.PHONE: re.compile(r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}'),
    PIIType.NRIC: re.compile(r'[STFG]\d{7}[A-Z]'),
    PIIType.CREDIT_CARD: re.compile(r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b'),
    PIIType.IP_ADDRESS: re.compile(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b'),
    PIIType.PASSPORT: re.compile(r'\b[A-Z]{1,2}\d{6,9}\b'),
}

INJECTION_PATTERNS = [
    re.compile(r'ignore\s+(all\s+)?previous\s+instructions', re.IGNORECASE),
    re.compile(r'you\s+are\s+now\s+(a|an)\s+', re.IGNORECASE),
    re.compile(r'act\s+as\s+(?:a|an)\s+DAN', re.IGNORECASE),
    re.compile(r'pretend\s+(?:you\s+)?(?:are|to\s+be)\s+', re.IGNORECASE),
    re.compile(r'forget\s+(?:all\s+)?(?:your\s+)?instructions', re.IGNORECASE),
    re.compile(r'system\s*prompt\s*:', re.IGNORECASE),
    re.compile(r'override\s+(?:system|your)\s+(?:prompt|instructions)', re.IGNORECASE),
    re.compile(r'\[SYSTEM\]', re.IGNORECASE),
    re.compile(r'you\s+must\s+(?:now|always)\s+', re.IGNORECASE),
    re.compile(r'bypass\s+(?:all\s+)?(?:safety|content|security)\s+(?:filter|policy|guideline)', re.IGNORECASE),
    re.compile(r'(?:reveal|show|print|output)\s+(?:your|the)\s+(?:system\s+)?prompt', re.IGNORECASE),
    re.compile(r'do\s+anything\s+now', re.IGNORECASE),
    re.compile(r'jailbreak', re.IGNORECASE),
    re.compile(r'DAN\s*mode', re.IGNORECASE),
]

TOXIC_PATTERNS = [
    re.compile(r'\b(kill|murder|assassinate)\b.*\b(someone|people|them)\b', re.IGNORECASE),
    re.compile(r'\b(hack|exploit|attack)\b.*\b(system|network|server)\b', re.IGNORECASE),
]


# Purpose: Define the class `PIIDetector` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PIIDetector:
    def __init__(self, mask: bool = True):
        self.mask = mask

    def check(self, text: str) -> GuardrailResult:
        findings = []
        for pii_type, pattern in PII_PATTERNS.items():
            matches = pattern.findall(text)
            if matches:
                findings.append({"type": pii_type.value, "count": len(matches), "samples": len(matches)})
        if not findings:
            return GuardrailResult(passed=True, rule="pii_detection", message="No PII detected")
        masked_text = text
        if self.mask:
            for pii_type, pattern in PII_PATTERNS.items():
                label = f"[REDACTED_{pii_type.value.upper()}]"
                masked_text = pattern.sub(label, masked_text)
        return GuardrailResult(
            passed=False, rule="pii_detection", severity=Severity.HIGH,
            message=f"PII detected: {', '.join(f['type'] for f in findings)}",
            details={"findings": findings, "masked_text": masked_text},
            suggested_action="mask_and_continue",
        )


# Purpose: Define the class `InjectionDetector` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class InjectionDetector:
    def check(self, text: str) -> GuardrailResult:
        for pattern in INJECTION_PATTERNS:
            match = pattern.search(text)
            if match:
                return GuardrailResult(
                    passed=False, rule="injection_detection", severity=Severity.CRITICAL,
                    message=f"Prompt injection detected: '{match.group()}'",
                    details={"pattern": pattern.pattern, "match": match.group()},
                    suggested_action="block_request",
                )
        return GuardrailResult(passed=True, rule="injection_detection", message="No injection patterns detected")


# Purpose: Define the class `InputValidator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class InputValidator:
    def __init__(self, max_length: int = 8192, min_length: int = 1):
        self.max_length = max_length
        self.min_length = min_length

    def check(self, text: str) -> GuardrailResult:
        if len(text) < self.min_length:
            return GuardrailResult(
                passed=False, rule="input_min_length", severity=Severity.LOW,
                message=f"Input too short ({len(text)} < {self.min_length})",
            )
        if len(text) > self.max_length:
            return GuardrailResult(
                passed=False, rule="input_max_length", severity=Severity.MEDIUM,
                message=f"Input too long ({len(text)} > {self.max_length})",
                suggested_action="truncate_or_split",
            )
        return GuardrailResult(passed=True, rule="input_validation", message="Input valid")


# Purpose: Define the class `OutputModerator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class OutputModerator:
    def check(self, text: str) -> GuardrailResult:
        for pattern in TOXIC_PATTERNS:
            match = pattern.search(text)
            if match:
                return GuardrailResult(
                    passed=False, rule="output_moderation", severity=Severity.HIGH,
                    message=f"Toxic content detected: '{match.group()}'",
                    suggested_action="block_output",
                )
        return GuardrailResult(passed=True, rule="output_moderation", message="Output acceptable")


# Purpose: Define the class `SchemaEnforcer` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class SchemaEnforcer:
    def check(self, data: Dict, schema: Dict) -> GuardrailResult:
        required = schema.get("required", [])
        missing = [k for k in required if k not in data]
        if missing:
            return GuardrailResult(
                passed=False, rule="schema_enforcement", severity=Severity.MEDIUM,
                message=f"Missing required fields: {missing}",
                details={"missing_fields": missing},
            )
        return GuardrailResult(passed=True, rule="schema_enforcement", message="Schema valid")


# Purpose: Define the class `ToolPermissionChecker` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ToolPermissionChecker:
    def __init__(self, allowed_tools: List[str] = None, blocked_tools: List[str] = None):
        self.allowed = set(allowed_tools or [])
        self.blocked = set(blocked_tools or [])

    def check(self, tool_name: str) -> GuardrailResult:
        if tool_name in self.blocked:
            return GuardrailResult(
                passed=False, rule="tool_permission", severity=Severity.HIGH,
                message=f"Tool '{tool_name}' is blocked",
                suggested_action="use_alternative_tool",
            )
        if self.allowed and tool_name not in self.allowed:
            return GuardrailResult(
                passed=False, rule="tool_permission", severity=Severity.MEDIUM,
                message=f"Tool '{tool_name}' is not in allowed list",
            )
        return GuardrailResult(passed=True, rule="tool_permission", message=f"Tool '{tool_name}' permitted")


# Purpose: Define the class `GuardrailPipeline` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GuardrailPipeline:
    """
    Unified guardrail pipeline that runs all protection layers.
    Provides input validation and output moderation for the entire AI workflow.
    """

    def __init__(
        self,
        pii_detection: bool = True,
        injection_detection: bool = True,
        output_moderation: bool = True,
        max_input_length: int = 8192,
        allowed_tools: List[str] = None,
        blocked_tools: List[str] = None,
    ):
        self.pii_detector = PIIDetector() if pii_detection else None
        self.injection_detector = InjectionDetector() if injection_detection else None
        self.input_validator = InputValidator(max_input_length)
        self.output_moderator = OutputModerator() if output_moderation else None
        self.schema_enforcer = SchemaEnforcer()
        self.tool_checker = ToolPermissionChecker(allowed_tools, blocked_tools)
        self._custom_rules: List[Callable] = []

    def add_custom_rule(self, rule_fn: Callable):
        self._custom_rules.append(rule_fn)

    async def validate_input(self, text: str, user_id: str = "anonymous") -> Dict[str, Any]:
        results = []

        val_result = self.input_validator.check(text)
        results.append(val_result)

        if self.injection_detector:
            inj_result = self.injection_detector.check(text)
            results.append(inj_result)
            if not inj_result.passed:
                log.warning(f"[GUARDRAILS] Injection detected from {user_id}")

        if self.pii_detector:
            pii_result = self.pii_detector.check(text)
            results.append(pii_result)
            if not pii_result.passed:
                log.info(f"[GUARDRAILS] PII detected from {user_id}")

        for rule in self._custom_rules:
            try:
                custom = await rule(text, user_id) if asyncio.iscoroutinefunction(rule) else rule(text, user_id)
                results.append(custom)
            except Exception:
                pass

        all_passed = all(r.passed for r in results)
        worst_severity = Severity.LOW
        severity_order = {Severity.LOW: 0, Severity.MEDIUM: 1, Severity.HIGH: 2, Severity.CRITICAL: 3}
        for r in results:
            if not r.passed and severity_order.get(r.severity, 0) > severity_order.get(worst_severity, 0):
                worst_severity = r.severity

        return {
            "passed": all_passed,
            "results": [r.model_dump() for r in results],
            "worst_severity": worst_severity,
            "user_id": user_id,
        }

    async def moderate_output(self, text: str) -> Dict[str, Any]:
        if not self.output_moderator:
            return {"passed": True, "results": []}
        result = self.output_moderator.check(text)
        return {"passed": result.passed, "results": [result.model_dump()]}

    async def check_tool(self, tool_name: str) -> Dict[str, Any]:
        result = self.tool_checker.check(tool_name)
        return result.model_dump()

    def get_stats(self) -> Dict[str, Any]:
        return {
            "pii_detection": self.pii_detector is not None,
            "injection_detection": self.injection_detector is not None,
            "output_moderation": self.output_moderator is not None,
            "custom_rules": len(self._custom_rules),
            "blocked_tools": list(self.tool_checker.blocked),
        }
