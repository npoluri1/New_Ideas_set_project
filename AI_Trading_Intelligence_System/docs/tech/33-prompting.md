# 33. Prompting — Deep Dive

Prompting is the discipline of controlling a language model through its input.
Done well it is deterministic engineering: versioned templates, variable
validation, priority ordering, guardrails, PII masking and output-contract
enforcement. This doc maps the repository's prompt library (20+ prompt files,
a priority-ordered catalog, a template registry) and rebuilds the whole layer
in pure Python across three levels of sophistication.

## 1. End-to-End Lifecycle

| # | Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|-------|------|----------------|---------------------|--------------|----------------|
| 1 | Frame | Decide what the prompt must do | Role, task, audience, constraints | Prompt brief | `prompts/enterprise-implementation-guide.md` | Model-risk intake |
| 2 | Discover | Gather reference material | Regs, data fields, style guides | Context inventory | `prompts/system-identity-identity.md`, catalog | PDPA (what can enter a prompt) |
| 3 | Design | Structure the prompt | Sections, priority order, variables | Prompt skeleton | `prompts/prompt-catalog.json` (priority field) | Tone/compliance review |
| 4 | Build | Author and version templates | Templates, schema, render tests | Template files | `src/llm/prompt_templates/`, `prompts/*.md` | Peer review |
| 5 | Validate | Check safety and output contract | Injection tests, format checks | Eval reports | `src/evaluation/`, guardrail prompts | Security review (IM8) |
| 6 | Release | Publish the version | Version bump, changelog, rollout | Released prompt version | `src/llm/prompt_templates/__init__.py` | Change management |
| 7 | Operate | Observe prompt health | Refusal rate, format failure rate | Dashboards | `src/observability/` | SLO on format compliance |
| 8 | Improve | Iterate on techniques | Compare CoT vs few-shot etc. | A/B results | `src/evaluation/` | Model-risk re-approval |

## 2. How It Really Works

```
variables ─► PII mask ─► guardrail check ─► template render ─► model
                                              (versioned)         │
                                                                   ▼
                                              output ─► format validator ─► consumer
```

1. Raw inputs are masked first, so personal data never reaches the model or
   the audit trail.
2. Guardrails reject blocked phrases before any template work happens.
3. A versioned template is rendered with validated variables — missing
   variables fail fast with a clear error.
4. The model output is checked against the declared contract (e.g. parseable
   JSON) before any downstream system consumes it.

Core mechanism: prompt engineering is **format control under uncertainty**.
The prompt defines the grammar of behaviour — role, examples, reasoning mode,
output shape — while the surrounding pipeline guarantees that whatever the
model produces fits the contract, is safe to send, and is recorded. Techniques
like few-shot, chain-of-thought and ReAct are just different templates for the
same governed pipeline.

| Failure mode | Symptom | Control |
|--------------|---------|---------|
| Injection | Model obeys hidden instructions | Guardrails + allow-listed tools |
| PII leakage | Personal data in prompt/logs | Mask before render, before audit |
| Broken prompt | Missing variable renders wrongly | Schema validation in render |
| Non-JSON output | Downstream parse crash | Format validator + retry |
| Sensitive use | Unapproved high-impact prompt | HITL category gate |

## 3. Repo Reference Implementation

- `prompts/prompt-catalog.json` — 20+ prompts across 10 categories; each entry
  carries `variables`, `version`, `priority` and a `file`. Priority ordering is
  the same mechanism `examples/33-prompting/simple.py` demonstrates.
- `prompts/*.md` — the actual templates: `system-identity-identity.md`,
  `system-instruction-instruction.md`, `system-constraint-constraint.md`,
  `safety-guardrail-guardrail.md`, `reasoning-chain-chain.md`,
  `rag-instruction-query.md`, plus agent identity/instruction/task files.
- `src/llm/prompt_templates/__init__.py` — `PromptTemplateRegistry` (16):
  `get` (30), `list_templates` (33), `render` (36) — the code surface the
  gateway uses to assemble prompts by name.
- `src/core/gateway.py` — the request path that consumes rendered prompts
  (`AIGateway.process`, line 270).

## 4. Level 1 — Full Code: `examples/33-prompting/simple.py`

`PromptAssembler` builds a market-analysis prompt by ordering sections by
priority (regulatory context first, tone guidance, then market context) and
rendering a fixed skeleton. It makes explicit that a prompt is an *assembled
document* with a reproducible order, not an ad-hoc concatenation.

```python
# AUTO-DOCUMENTATION: logical comments: examples/33-prompting/simple.py
# Purpose: Show what a prompt actually is before any model is involved: a
#          deterministic assembly job. Orders prompt sections (system, context,
#          examples, task, user) by a priority field, exactly like the repo's
#          prompts/prompt-catalog.json, and renders a final instruction block.
# Execution guide: PromptSection/PromptAssembler declarations first, then
#          main() builds a market-analysis prompt and prints the assembled text.
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class PromptSection:
    # Purpose: One ordered piece of the final prompt.
    # Important: `priority` is a small number; lower wins. Regulatory context
    #            must dominate model behavior, so it is placed first.
    role: str
    content: str
    priority: int


# Purpose: Define the class `PromptAssembler` and its public responsibility.
# Important: Keeps the assembly policy in one place: context sections are
#            sorted by priority, then the fixed skeleton is applied, so the
#            prompt is reproducible and testable rather than string-concatenated
#            ad hoc at every call site.
class PromptAssembler:
    def __init__(self, system: str):
        self.system = system
        self.sections: List[PromptSection] = []

    def add(self, role: str, content: str, priority: int = 100) -> "PromptAssembler":
        self.sections.append(PromptSection(role, content, priority))
        return self

    def assemble(self, task: str, user_input: str) -> str:
        ordered = sorted(self.sections, key=lambda s: (s.priority, s.role))
        context = "\n".join(f"## {s.role}\n{s.content}" for s in ordered)
        return (
            f"## System\n{self.system}\n\n{context}\n\n"
            f"## Task\n{task}\n\n## User input\n{user_input}\n\n"
            f"## Constraints\nAnswer using only the context above."
        )


def main() -> None:
    assembler = PromptAssembler(
        system="You are a MAS-compliant market analyst for a Singapore bank."
    )
    assembler.add("Regulatory context", "Capital-market recommendations require a basis in published data and a stated risk disclaimer.", priority=1)
    assembler.add("Market context", "SGX reported volume up 3.4% week-on-week.", priority=10)
    assembler.add("Tone guidance", "Be concise, cite figures, and never invent prices.", priority=5)

    prompt = assembler.assemble(
        task="Summarize this week's local equity activity and flag any concentration risk.",
        user_input="What moved in Singapore equities this week?",
    )
    print(prompt)


if __name__ == "__main__":
    main()
```

## 5. Level 2 — Key Code: `examples/33-prompting/medium.py`

`PromptRegistry` mirrors `src/llm/prompt_templates/`: seven techniques
(zero-shot, few-shot, instruction, chain-of-thought, tree-of-thought, ReAct,
self-consistency) as versioned, schema-validated templates that render only
when every declared variable is supplied, and that persist to/from JSON.


```python
# AUTO-DOCUMENTATION: logical comments: examples/33-prompting/medium.py
# Purpose: A template registry mirroring src/llm/prompt_templates/: each
#          prompting technique (zero-shot, few-shot, instruction, chain-of-
#          thought, tree-of-thought, ReAct, self-consistency) is a first-class,
#          versioned template with variable interpolation and validation, and
#          the registry can persist to JSON like a real prompt library.
# Execution guide: templates dict + PromptTemplate + PromptRegistry first, then
#          main() renders every technique for one question and prints results.
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List

# Purpose: The template library. `schema` declares required variables so the
#          registry can validate before rendering (fail fast, not mid-prompt).
TEMPLATES: Dict[str, Dict[str, Any]] = {
    "zero_shot": {
        "description": "No examples; the model answers from prior knowledge.",
        "schema": ["task", "input"],
        "template": "## Task\n{task}\n## Input\n{input}\nAnswer directly.",
    },
    "few_shot": {
        "description": "Two worked examples teach the expected format.",
        "schema": ["task", "examples", "input"],
        "template": "## Task\n{task}\n## Examples\n{examples}\n## Input\n{input}\nAnswer in the same format as the examples.",
    },
    "instruction": {
        "description": "Explicit style and audience constraints.",
        "schema": ["role", "instruction", "input"],
        "template": "## Role\n{role}\n## Instruction\n{instruction}\n## Input\n{input}",
    },
    "chain_of_thought": {
        "description": "Asks for step-by-step reasoning before the conclusion.",
        "schema": ["task", "input"],
        "template": "## Task\n{task}\n## Input\n{input}\nThink step by step, then state a final conclusion on a line starting with 'Answer:'.",
    },
    "tree_of_thought": {
        "description": "Branches multiple reasoning paths and evaluates each.",
        "schema": ["task", "input", "branches"],
        "template": "## Task\n{task}\n## Input\n{input}\nExplore {branches} distinct reasoning branches, critique each, and pick the strongest.",
    },
    "react": {
        "description": "Reason -> Act -> Observation loop for tool use.",
        "schema": ["task", "input", "tools"],
        "template": "## Task\n{task}\n## Available tools\n{tools}\n## Input\n{input}\nReason about the next step, then use a tool, then observe and iterate.",
    },
    "self_consistency": {
        "description": "Sample several reasoning paths and majority-vote the answer.",
        "schema": ["task", "input", "samples"],
        "template": "## Task\n{task}\n## Input\n{input}\nProduce {samples} independent chains of thought, then answer with the majority conclusion.",
    },
}


# Purpose: Define the dataclass `PromptTemplate` and its public responsibility.
# Important: Rendering validates that every declared variable is present so a
#            typo surfaces as a clear error instead of a broken prompt.
@dataclass
class PromptTemplate:
    name: str
    description: str
    schema: List[str]
    template: str

    def render(self, **kwargs: Any) -> str:
        missing = [k for k in self.schema if k not in kwargs]
        if missing:
            raise ValueError(f"{self.name}: missing variables {missing}")
        return self.template.format(**kwargs)


# Purpose: Define the class `PromptRegistry` and its public responsibility.
# Important: A shared, queryable library: build from the TEMPLATES table,
#            look up by name or category, and persist so versioning and review
#            can happen outside the code (this is the prompt-governance story).
class PromptRegistry:
    def __init__(self, templates: Dict[str, Dict[str, Any]]):
        self._templates = {name: PromptTemplate(name=name, **spec) for name, spec in templates.items()}

    def get(self, name: str) -> PromptTemplate:
        if name not in self._templates:
            raise KeyError(f"unknown template {name!r}; have {sorted(self._templates)}")
        return self._templates[name]

    def names(self) -> List[str]:
        return sorted(self._templates)

    def save(self, path: str) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = {name: t.__dict__ for name, t in self._templates.items()}
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
        os.replace(tmp, path)

    @classmethod
    def load(cls, path: str) -> "PromptRegistry":
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        templates = {name: {k: v for k, v in spec.items() if k != "name"} for name, spec in data.items()}
        return cls(templates)


def main() -> None:
    registry = PromptRegistry(TEMPLATES)
    registry.save("data/prompting_medium/registry.json")
    loaded = PromptRegistry.load("data/prompting_medium/registry.json")
    print(f"registry: {loaded.names()}\n")

    question = "Did SGX volumes rise this week?"
    for name in loaded.names():
        tpl = loaded.get(name)
        rendered = tpl.render(task="Answer a market data question.",
                              input=question,
                              examples="Q: Did STI rise? A: No.\nQ: Did turnover fall? A: No.",
                              role="Bank research analyst",
                              instruction="Use only supplied data; state uncertainty.",
                              tools="market_data_lookup(symbol, date)",
                              branches="3",
                              samples="5")
        print(f"--- {name}: {tpl.description}")
        print(rendered)
        print()


if __name__ == "__main__":
    main()
```

## 6. Level 3 — Key Code: `examples/33-prompting/advanced.py`

`PromptFactory` is the bank-grade prompt pipeline: `PiiMasker` (SG NRIC,
email, phone regexes) masks inputs before rendering; `Guardrails` blocklist
rejects dangerous phrases; `PromptSpec` versioning gives rollback; the
`FormatValidator` enforces JSON/text contracts on model output; and sensitive
categories wait for a compliance-officer approval. Retry, circuit breaker and
rate limiter protect the model call; every event is audited.


```python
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
```

- Compliance: PII is redacted before rendering and before audit; blocked
  phrases are recorded; sensitive prompts are gated and approved by role.
- Cost: rate limiting bounds model calls; blocking and masking happen before
  any provider spend.
- SLO: retry + breaker keep the pipeline responsive under model failures.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very big (real bank) |
|-----------|--------|--------|----------------------|
| Scale | One assembled prompt | One template registry | Many teams, thousands of prompts |
| Architecture | Assembler | Registry + persistence | Prompt platform + CI for prompts |
| Dependencies | stdlib | stdlib + JSON | Model gateways, evals, git |
| Latency | ms | ms | ms + eval gating |
| Reliability | None | Render validation | Versioned rollback, A/B |
| Compliance | None | Versioned templates | IM8, PDPA, prompt-registry audit |
| Cost | Negligible | Negligible | Eval + prompt-tuning compute |
| Team size | 1 | 1-2 | Prompt engineers + risk + platform |
| Observability | Prints | Registry JSON | Refusal/format-failure dashboards |

## 8. Verification

```
python -m compileall -q examples/33-prompting
python examples/33-prompting/simple.py
python examples/33-prompting/medium.py
python examples/33-prompting/advanced.py
```

All three run clean under pure Python 3.11 stdlib. The advanced example shows
PII masking, a blocked phrase, a validated JSON output, a gated
market-impact prompt, wrong-approver rejection, and the approved execution.
