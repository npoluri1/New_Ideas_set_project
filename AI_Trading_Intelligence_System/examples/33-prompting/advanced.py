# AUTO-DOCUMENTATION: logical comments: examples/33-prompting/advanced.py
# Purpose: A production prompt factory for a bank: versioned templates,
#          guardrails for blocked topics, PII masking before rendering, output
#          format enforcement, multi-step chains, HITL gating for sensitive
#          categories, plus retry/circuit-breaker/rate-limit/audit wrapping of
#          the model call. Prompt handling becomes auditable engineering, not
#          string concatenation.
# Execution guide: primitives (retry/breaker/rate/audit) first, then masker,
#          guardrails, validator, MockModel, then PromptFactory, then main().
from __future__ import annotations

import hashlib
import json
import random
import re
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Pattern

SENSITIVE = {"pii", "market-impact"}


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Backs off on transient failures only; permanent errors propagate
#            so callers can decide (fail over, park, or alert).
class RetryPolicy:
    def __init__(self, max_attempts: int = 3, base_delay: float = 0.02):
        self.max_attempts = max_attempts
        self.base_delay = base_delay

    def run(self, fn: Callable[[], str]) -> str:
        attempt = 0
        while True:
            try:
                return fn()
            except (ConnectionError, TimeoutError, OSError):
                attempt += 1
                if attempt >= self.max_attempts:
                    raise
                time.sleep(self.base_delay * (2 ** (attempt - 1)))


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: Opens after repeated failures and fast-fails until cooldown.
class CircuitBreaker:
    def __init__(self, threshold: int = 3, cooldown: float = 1.0):
        self.threshold, self.cooldown = threshold, cooldown
        self.failures, self.open_until = 0, 0.0

    def allow(self) -> bool:
        return time.time() >= self.open_until

    def record_success(self) -> None:
        self.failures = 0

    def record_failure(self) -> None:
        self.failures += 1
        if self.failures >= self.threshold:
            self.open_until = time.time() + self.cooldown


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Token bucket; protects both the model budget and the vendor SLA.
class RateLimiter:
    def __init__(self, capacity: int = 5, rate: float = 10.0):
        self.capacity, self.rate = float(capacity), rate
        self.tokens, self.updated = float(capacity), time.time()

    def acquire(self) -> bool:
        now = time.time()
        self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)
        self.updated = now
        if self.tokens < 1.0:
            return False
        self.tokens -= 1.0
        return True


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Every mask/block/gate/approval/render is recorded so prompt
#            handling is provably compliant (MAS/GovTech audit expectation).
class AuditLog:
    def __init__(self) -> None:
        self.events: List[Dict[str, Any]] = []

    def record(self, event: Dict[str, Any]) -> None:
        self.events.append({"ts": time.time(), **event})


# Purpose: Define the class `PiiMasker` and its public responsibility.
# Important: Regexes catch the standard SG data points (NRIC, email, phone)
#            and substitute placeholders BEFORE a prompt is rendered or logged,
#            so raw PII never enters the model context or the audit trail.
class PiiMasker:
    def __init__(self) -> None:
        self.patterns: List[tuple] = [
            ("nric", re.compile(r"\b[ST]\d{7}[A-Z]\b")),
            ("email", re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")),
            ("phone", re.compile(r"\b\d{4}[ ]\d{4}\b")),
        ]

    def mask(self, text: str) -> Dict[str, Any]:
        masked = text
        hits: List[str] = []
        for kind, pattern in self.patterns:
            masked, count = pattern.subn(f"[REDACTED_{kind.upper()}]", masked)
            if count:
                hits.append(f"{kind}x{count}")
        return {"masked": masked, "redactions": hits}


# Purpose: Define the class `Guardrails` and its public responsibility.
# Important: Blocklist check runs BEFORE any rendering; matches are exact
#            phrases so normal language is never accidentally rejected.
class Guardrails:
    def __init__(self, blocked: Optional[set] = None):
        self.blocked = blocked or {"place unfilled order", "withdraw from client account"}

    def check(self, text: str) -> Optional[str]:
        lowered = text.lower()
        for phrase in self.blocked:
            if phrase in lowered:
                return phrase
        return None


# Purpose: Define the class `FormatValidator` and its public responsibility.
# Important: Enforces the declared output contract so downstream systems never
#            consume malformed model output (json must parse, text must parse
#            as plain, length caps prevent runaway completions).
class FormatValidator:
    def __init__(self, max_chars: int = 400):
        self.max_chars = max_chars

    def validate(self, output: str, expected: str) -> str:
        if len(output) > self.max_chars:
            return f"exceeds {self.max_chars} chars"
        if expected == "json":
            try:
                json.loads(output)
            except ValueError as exc:
                return f"invalid json: {exc}"
        return "ok"


# Purpose: Define the class `MockModel` and its public responsibility.
# Important: Fake LLM endpoint. For "json" tasks it returns real JSON so the
#            validator passes; flakiness lets main() exercise retries.
class MockModel:
    def __init__(self, flakiness: float = 0.0, seed: int = 3):
        self.flakiness = flakiness
        self.rng = random.Random(seed)

    def complete(self, prompt: str) -> str:
        if self.rng.random() < self.flakiness:
            raise ConnectionError("model endpoint down")
        if "### OUTPUT_JSON" in prompt:
            return '{"summary": "Volume rose 3.4%", "confidence": 0.87}'
        return "Volume rose 3.4% week-on-week, consistent with the supplied data."


# Purpose: Define the dataclass `PromptSpec` and its public responsibility.
# Important: A versioned, validated prompt template; `expected_format` drives
#            the post-model validator and the mock model's output style.
@dataclass
class PromptSpec:
    name: str
    version: str
    schema: List[str]
    template: str
    expected_format: str = "text"

    def render(self, **kwargs: Any) -> str:
        missing = [k for k in self.schema if k not in kwargs]
        if missing:
            raise ValueError(f"{self.name} v{self.version}: missing {missing}")
        body = self.template.format(**kwargs)
        if self.expected_format == "json":
            body += "\n\n### OUTPUT_JSON"
        return body


# Purpose: Define the class `PromptFactory` and its public responsibility.
# Important: The single pipeline for prompt requests: mask PII -> guardrails ->
#            HITL gate -> throttle -> breaker -> render -> model call under
#            retry -> format validation -> audit. Versioned specs give the
#            prompt library an audit trail and a rollback point.
class PromptFactory:
    def __init__(self, specs: Dict[str, PromptSpec]):
        self.specs = specs
        self.masker = PiiMasker()
        self.guards = Guardrails()
        self.validator = FormatValidator()
        self.model = MockModel()
        self.retry = RetryPolicy()
        self.breaker = CircuitBreaker()
        self.rate = RateLimiter()
        self.audit = AuditLog()
        self.approvals: Dict[str, str] = {}
        self.pending: Dict[str, Dict[str, Any]] = {}

    def run(self, spec_name: str, category: str, **variables: Any) -> Dict[str, Any]:
        # Purpose: Public entry point; returns a structured result.
        spec = self.specs.get(spec_name)
        if not spec:
            raise KeyError(f"unknown prompt spec {spec_name!r}")

        payload = json.dumps({"spec": spec_name, **variables}, sort_keys=True)
        key = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

        # 1) PII masking happens before anything else touches the data.
        masked_vars = {}
        redactions: List[str] = []
        for k, v in variables.items():
            if isinstance(v, str):
                result = self.masker.mask(v)
                masked_vars[k] = result["masked"]
                redactions.extend(result["redactions"])
            else:
                masked_vars[k] = v
        if redactions:
            self.audit.record({"event": "pii_masked", "key": key, "kinds": redactions})

        # 2) Guardrail blocklist.
        joined = " ".join(str(v) for v in masked_vars.values())
        hit = self.guards.check(joined)
        if hit:
            self.audit.record({"event": "blocked", "key": key, "phrase": hit})
            return {"status": "blocked", "phrase": hit, "key": key}

        # 3) HITL gate for sensitive categories.
        if category in SENSITIVE:
            if key not in self.approvals:
                self.pending.setdefault(key, {"spec": spec_name, "category": category})
                self.audit.record({"event": "gated", "key": key, "category": category})
                return {"status": "awaiting_approval", "key": key}
            self.audit.record({"event": "gated_approved", "key": key, "by": self.approvals[key]})

        # 4) Throttle + breaker.
        if not self.rate.acquire():
            self.audit.record({"event": "rate_limited", "key": key})
            return {"status": "rate_limited", "key": key}
        if not self.breaker.allow():
            self.audit.record({"event": "circuit_open", "key": key})
            return {"status": "circuit_open", "key": key}

        # 5) Render, call the model under retry, validate the output contract.
        prompt = spec.render(**masked_vars)
        try:
            output = self.retry.run(lambda: self.model.complete(prompt))
            self.breaker.record_success()
        except (ConnectionError, TimeoutError, OSError):
            self.breaker.record_failure()
            self.audit.record({"event": "model_failure", "key": key})
            return {"status": "model_failure", "key": key}

        check = self.validator.validate(output, spec.expected_format)
        if check != "ok":
            self.audit.record({"event": "format_rejected", "key": key, "reason": check})
            return {"status": "format_rejected", "reason": check, "key": key}

        self.audit.record({"event": "ok", "key": key, "spec": spec_name, "version": spec.version})
        return {"status": "ok", "output": output, "prompt": prompt, "version": spec.version, "key": key}

    def approve(self, key: str, approver: str) -> str:
        if approver not in ("compliance_officer", "model_risk_officer"):
            return "approval_required"
        if key not in self.pending:
            raise KeyError("no pending request for this key")
        self.approvals[key] = approver
        self.pending.pop(key, None)
        self.audit.record({"event": "approved", "key": key, "by": approver})
        return "approved"


def main() -> None:
    specs = {
        "summarize": PromptSpec(
            name="summarize", version="1.2.0",
            schema=["data"], template="Summarize this market data:\n{data}",
        ),
        "extract_json": PromptSpec(
            name="extract_json", version="2.0.1",
            schema=["data"], template="Extract a JSON summary of:\n{data}",
            expected_format="json",
        ),
    }
    factory = PromptFactory(specs)

    # 1) PII in the input is masked before the prompt is rendered/audited.
    pii = factory.run("summarize", "research", data="Client S1234567D and sally@bank.sg called; ring 6123 4567.")
    print(json.dumps({"call": "pii", "status": pii["status"], "prompt": pii.get("prompt")}, indent=2))

    # 2) A blocked phrase is rejected before any rendering or model call.
    blocked = factory.run("summarize", "research", data="Please place unfilled order now.")
    print(json.dumps({"call": "blocked", "status": blocked["status"], "phrase": blocked.get("phrase")}, indent=2))

    # 3) JSON output contract is enforced by the validator.
    structured = factory.run("extract_json", "research", data="SGX volumes rose 3.4%.")
    print(json.dumps({"call": "json", "status": structured["status"], "output": structured.get("output"),
                      "version": structured.get("version")}, indent=2))

    # 4) A market-impact prompt is gated, approved by the right role, then runs.
    impact = factory.run("summarize", "market-impact", data="Concentrated position in one stock")
    print(json.dumps({"call": "gated", "status": impact["status"], "key": impact.get("key")}, indent=2))
    print(f"approve(wrong)={factory.approve(impact['key'], 'auditor')}")
    print(f"approve(right)={factory.approve(impact['key'], 'compliance_officer')}")
    executed = factory.run("summarize", "market-impact", data="Concentrated position in one stock")
    print(json.dumps({"call": "executed", "status": executed["status"], "output": executed.get("output")}, indent=2))

    print(f"audit entries: {len(factory.audit.events)}")


if __name__ == "__main__":
    main()
