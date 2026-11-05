# AUTO-DOCUMENTATION: logical comments: tools/build_tech_docs.py
# Purpose: Generate the docs/tech/*.md deep-dives for technologies 10, 11, 12,
#          24, and 35 by injecting the real example-file source (so embedded code
#          can never drift from what is executed) plus authored prose.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the entry point writes all five documents.

from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def code(rel: str) -> str:
    """Read an example file and wrap it as a fenced Python code block."""
    text = (REPO / rel).read_text(encoding="utf-8").rstrip("\n")
    return f"```python\n{text}\n```"


def build_24() -> str:
    return f"""# 24. GuardRails — Deep Dive

**What it is:** GuardRails is the multi-layer safety envelope around an AI system's inputs and outputs. It validates input shape, detects prompt injection attempts, detects and masks personal data (NRIC, credit card, phone), moderates model output for policy violations, and enforces structured output schemas. Every check returns a severity (low/medium/high/critical) with a suggested action, so the caller can block, mask-and-continue, or route to a human. This chapter implements all of it natively so you can see exactly how each layer works.

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Define what the system may and may not say/do | Policy scoping, threat model, protected data types | Guardrail policy spec | `src/core/config.py` (PII/INJECTION/OUTPUT toggles), this chapter | Compliance surface: MAS model-risk (fair outputs), PDPA/GDPR (PII), PCI-DSS (cardholder data) |
| Discover | Catalogue attack surfaces and PII fields | Enumerate endpoints, prompt-injection vectors, data fields | Attack-surface register | `src/api/security.py` middleware list | Gate: risk register review |
| Design | Choose layers and severity policy | Input validation, injection detection, PII masking, output moderation, schema enforcement | Pipeline design | `src/core/guardrails/pipeline.py` (GuardrailPipeline layers) | Gate: design review — fail-closed default |
| Build | Implement layers | Pattern lists, masking regexes, severity mapping, audit logging | Runnable pipeline | `examples/24-guardrails/{{simple,medium,advanced}}.py` | Gate: unit tests for each layer |
| Validate | Prove protection works | Inject known attack strings, probe PII masking, fuzz lengths | Test report | `examples/24-guardrails/advanced.py` (HITL + audit), compileall | Gate: validation sign-off; IM8 security testing |
| Release | Deploy behind middleware | Wire pipeline into endpoints, block-list tools | Deployed service | `main.py:85` (GuardrailPipeline init), `main.py:404` (`/api/v1/chat` blocks unpassed input), `src/api/security.py` | Gate: release approval; MAS/IM8 change control |
| Operate | Run and observe | Audit every decision, rate-limit, trip circuit breaker | JSONL audit trail | `examples/24-guardrails/advanced.py` (HashChainedAudit) | Gate: audit replay; PDPA retention |
| Improve | Tune patterns and severity | Add injection patterns, adjust thresholds, replay incidents | Pattern updates | Pattern lists in `src/core/guardrails/pipeline.py`, examples | Gate: periodic red-team review |

## 2. How It Really Works — Internals

```
Input ─▶ InputValidator ─▶ InjectionDetector ─▶ PIIDetector ─▶ [Tool check] ─▶ LLM/Agent
            │                    │                   │                              │
            │  too long/short    │  blocked          │  masked                     ▼
            ▼                    ▼                   ▼                          OutputModerator
        block/truncate      block_request      mask_and_continue                   │
            └────────────────────┴───────────────────┴───────────────────────────▶ severe?
                                                                                  block_output
```

1. Input arrives (`/api/v1/chat` or an agent step). `validate_input` runs the enabled layers in fixed order.
2. `InputValidator` checks length bounds; violations return `low`/`medium` severity with `truncate_or_split`.
3. `InjectionDetector` scans for DAN-style and role-override patterns; a hit returns `critical` severity and `block_request` — this short-circuits before PII masking so disguised extraction prompts never reach the masking step.
4. `PIIDetector` matches NRIC (`[STFG]\\d{{7}}[A-Z]`), credit card, phone, email regexes and substitutes `[REDACTED_*]` placeholders; the masked text continues downstream.
5. If the request targets a tool, `check_tool` enforces the blocked-tools allowlist.
6. The LLM/agent runs with the masked input. Output passes through `OutputModerator` (toxicity/policy patterns) before reaching the user.
7. Every decision is appended to an audit log with timestamp, user, rule, severity, and suggested action.
8. In the bank-grade variant a circuit breaker, sliding-window rate limiter, idempotency key, and a human approval gate wrap the whole path.

**Core mechanism:** Each layer is a pure checker `text -> GuardrailResult(passed, rule, severity, message, details, suggested_action)`. The pipeline aggregates results and reports the worst severity. `Severity.LOW/MEDIUM/HIGH/CRITICAL` drives the caller's response: `LOW` passes, `MEDIUM` may truncate, `HIGH` masks and continues, `CRITICAL` blocks entirely. PII masking is regex substitution — it never *removes* content, it *replaces* it, so downstream prompts never see raw identifiers. The hash-chained audit log makes the trail tamper-evident (IM8), and the human approval gate covers high-impact actions (MAS model-risk governance for consequential decisions).

### Failure modes

| Failure | What happens | Mitigation |
|---|---|---|
| New injection variant misses patterns | Attack passes the injection layer | Severity aggregation still flags PII; red-team pattern updates; output moderation as second net |
| Masked text breaks downstream prompt quality | Model sees `[REDACTED_NRIC]`, semantic loss | Document masking in prompts; keep unmasked copy in audit for replay |
| Regex denial-of-service on huge input | Catastrophic backtracking | Input length cap runs first (max_input_length) |
| Audit log tampering | Undetectable history | Hash chain: any edit breaks `verify()` |
| Rate-limit flood | Downstream provider overload | Sliding-window limiter + circuit breaker trip open |

## 3. Repo Reference Implementation

- `src/core/guardrails/pipeline.py` — the real `GuardrailPipeline`. `Severity` enum (`pipeline.py:35`), `GuardrailResult` model (`pipeline.py:42`), layers `InputValidator`, `InjectionDetector`, `PIIDetector`, `OutputModerator`, `SchemaEnforcer`, `ToolPermissionChecker`. `PIIDetector.mask` substitutes `[REDACTED_*]` for NRIC/credit card/phone/IP/passport. `validate_input` returns `{{passed, results, worst_severity, user_id}}` and audits. Also used by the governed `pii_mask` MCP tool.
- `src/api/security.py` — `SecurityHeadersMiddleware` (HSTS/X-Frame-Options/CSP), `SimpleRateLimiter` (per-IP token bucket, 429 + Retry-After), `RequestIDMiddleware` (guarantees `x-request-id`), `CORSPreflightMiddleware`, `BlockedUserAgentMiddleware` (drops sqlmap/nikto/nessus/metasploit/acunetix). Framework-agnostic ASGI so the same modules sit in front of nginx/CloudFront WAFs.
- `main.py` — `guardrails = GuardrailPipeline(pii_detection=settings.PII_DETECTION, injection_detection=..., output_moderation=..., max_input_length=settings.MAX_INPUT_TOKENS)` (`main.py:85`); `/api/v1/chat` calls `guardrails.validate_input` and returns `status: blocked` when not passed (`main.py:408`); security middleware stack wired at `main.py:176-186` behind `ENABLE_SECURITY_MIDDLEWARE`.

## 4. Level 1 — Basic · Simple Project

**What:** A single scanner demonstrates the two most important layers — injection detection (fail-closed block) and PII masking — over three sample inputs.

**Full code:** `examples/24-guardrails/simple.py`

{code("examples/24-guardrails/simple.py")}

**What it teaches:**
- Injection detection is a pattern match that short-circuits to a blocked verdict.
- PII masking is regex substitution into `[REDACTED_*]` placeholders.
- Every result carries a severity and a suggested action so callers can decide block vs. continue.

## 5. Level 2 — Medium · Medium Project

**What:** A configurable guardrail pipeline with length validation, injection detection, PII masking, output moderation, tool permission checks, and a durable JSONL audit log.

**Architecture:**

```
GuardrailConfig ──▶ GuardrailPipeline
                        ├─ InputValidator   (length bounds)
                        ├─ InjectionDetector (critical → block)
                        ├─ PIIDetector       (high → mask_and_continue)
                        ├─ OutputModerator   (high → block_output)
                        ├─ ToolPermissionCheck
                        └─ AuditLogger ──▶ guardrails_audit.jsonl
```

**Full code:** `examples/24-guardrails/medium.py`

{code("examples/24-guardrails/medium.py")}

**What it teaches:**
- Layering: validation, injection, PII, moderation run in fixed order; each is independently toggleable.
- Severity aggregation: `worst_severity` lets the caller decide block vs. continue per request.
- Auditing: every decision is replayable from the JSONL log.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A production guardrail service wrapping the pipeline with retry/backoff, a circuit breaker, sliding-window rate limiting, idempotency keys, a hash-chained audit trail, and a human-in-the-loop approval gate for high-impact actions.

**Architecture:**

```
Client ─▶ API Gateway ─▶ [rate limiter] ─▶ [circuit breaker] ─▶ [idempotency dedup]
                                                              │
                                                              ▼
                                              HashChainedAudit (JSONL, tamper-evident)
                                                              │
                                              GuardrailService.process
                                                ├─ InputValidator
                                                ├─ InjectionDetector ──▶ block
                                                ├─ PIIDetector ──▶ mask
                                                └─ High-impact? ──▶ HITL approval gate
                                                                      (approve(user) unlocks)
```

**Full code:** `examples/24-guardrails/advanced.py`

{code("examples/24-guardrails/advanced.py")}

**Compliance, cost & SLO:**
- MAS: high-impact actions (large leveraged position) require human approval; every decision is audited (model-risk control).
- IM8: middleware (`src/api/security.py`) + tamper-evident audit chain cover access control, logging, and change management.
- PDPA/GDPR/PCI-DSS: NRIC/phone/credit-card masking prevents raw personal/cardholder data reaching model or logs.
- Cost: rate limiter caps provider spend per user; circuit breaker stops billing during outages; idempotency prevents duplicate-paid retries.
- SLO: p95 guardrail decision < 5 ms (regex layers); block latency < 20 ms end-to-end; breaker cooldown 30 s; audit write is synchronous and guaranteed.

**What it teaches:**
- Ordering matters: rate/idempotency/breaker guard the *request*, guardrail layers protect *content*, HITL gates *impact*.
- Hash-chained audit is how you prove a log was never tampered with.
- Circuit breaker + retry + idempotency make protection itself resilient.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | Single scanner, one file | Multi-layer pipeline + config | Distributed service behind gateway |
| Architecture | Two checkers | Layered pipeline + audit JSONL | Gateway + rate/breaker/idempotency + HITL + hash-chained audit |
| Dependencies | stdlib `re` | stdlib only | stdlib only (real repo: FastAPI/pydantic) |
| Latency | < 1 ms/scan | ~2 ms/request | p95 < 20 ms end-to-end |
| Reliability | None | Durable audit log | Circuit breaker, retry, rate limit, idempotency |
| Compliance | None | PDPA/PCI-DSS masking | MAS + IM8 + PDPA/GDPR/PCI-DSS mapping |
| Cost | $0 | Minimal (file I/O) | Rate limit + breaker cap provider spend |
| Team size | 1 dev | 2-3 devs | Cross-functional (risk, security, SRE) |
| Observability | print() | JSONL audit | Hash-chained audit + metrics + tracing |

## 8. Verification

```bash
python -m compileall -q examples/24-guardrails
python examples/24-guardrails/simple.py
python examples/24-guardrails/medium.py
python examples/24-guardrails/advanced.py
```

Expected output snippet (simple):

```text
passed=True severity=low rule=scan
  message: Input is clean
passed=False severity=critical rule=injection_detection
  message: Prompt injection detected: 'Ignore all previous instructions'
passed=False severity=high rule=pii_detection
  message: PII detected: NRIC, CREDIT_CARD, PHONE
  sanitized: My NRIC is [REDACTED_NRIC] and card [REDACTED_CREDIT_CARD] cleared the payment.
```

Expected output snippet (advanced):

```text
before approval: {{'status': 'awaiting_approval', 'action': 'approve({{user!r}}) required before proceeding'}}
after approval: {{'status': 'ok', 'action': 'allowed', 'audit_hash': '0537754b1c20cb1d1d465126f71da957ecaf31784d9a6caa778296a343806e0e', 'masked_text': 'Place a large leveraged position', 'pii_found': []}}
audit chain valid: True
```
"""


def build_35() -> str:
    return f"""# 35. Governance — Deep Dive

**What it is:** Governance is the set of controls that keeps every AI model and data decision safe, approved, and provable. It covers a model inventory with risk tiering, approval workflows (including the second-person rule for high/critical risk), append-only audit trails, drift monitoring after deployment, budget enforcement, retention policies, and a mapping to regulations (MAS, IM8, PDPA, GDPR, PCI-DSS). This chapter implements all of it natively: registration, tiered approvals, drift checks, hash-chained audit, and fail-closed deployment gates.

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Set governance scope | Define model inventory, risk tiers, approver matrix | Governance policy | `html_v1/18_Governance.html` (6 pillars: Model/Data/Operational/Security/Ethical/Financial) | Compliance surface: MAS model risk, IM8, PDPA, GDPR, PCI-DSS |
| Discover | Inventory models and data | Register every model, owner, risk tier | Model registry rows | `src/mlops/tracking.py` (ModelRegistry, versioning, deployment states) | Gate: registration completeness |
| Design | Define approval workflow | Risk-based approver count, audit schema | Workflow spec | `src/core/patterns.py` (pattern allowlist + activation audit) | Gate: design review |
| Build | Implement controls | Register/approve/deploy APIs, audit logger, drift check | Runnable engine | `examples/35-governance/{{simple,medium,advanced}}.py` | Gate: unit tests per control |
| Validate | Prove fail-closed behaviour | Two-approver required for critical, drift alert on threshold | Validation report | `examples/35-governance/advanced.py` (fail-closed deploy) | Gate: validation sign-off |
| Release | Deploy governed models | Approval gate before deploy; audit every transition | Deployed models | `src/core/awareness.py` (scope policy, escalation), `src/api/platform.py` | Gate: MAS model-risk approval; change control |
| Operate | Monitor and enforce | Drift monitoring, budget caps, retention purge | Drift alerts, spend reports | `examples/35-governance/advanced.py` (drift + charge + purge) | Gate: ongoing monitoring (MAS) |
| Improve | Close gaps | Retention expiry, model retirement, control mapping updates | Updated register | `src/api/security.py` (access controls) | Gate: periodic governance review |

## 2. How It Really Works — Internals

```
register ─▶ draft
   │
   ▼
submit_for_approval ─▶ pending_approval
   │                        │
   │   low/medium: 1 approver; high/critical: 2 (second-person rule)
   ▼                        ▼
 approved ──▶ deploy ──▶ deployed ──▶ monitor (drift / budget / retention) ──▶ retire
   │                                           │
   └── audit log (JSONL) ◀── every event ──────┘
         hash chain (tamper-evident)
```

1. An owner registers a model with its version, risk tier, and baseline metrics. Registration is the first audit event.
2. `submit_for_approval` moves the record to `pending_approval`. Nothing deployable happens yet.
3. Approvers act one at a time. `approve` appends the approver; when the count reaches the tier's requirement (1 for low/medium, 2 for high/critical) the record becomes `approved`.
4. `deploy` is fail-closed: it raises unless the record is `approved` — and for critical models, unless both approvals exist.
5. After deployment, `monitor_drift` compares live metrics against the registered baseline; relative change beyond the threshold flags the model (`drift_flagged`) and writes an alert.
6. `charge` enforces the cost cap: spend is tracked per model and the controller is alerted when the cap is exceeded.
7. Every event — register, approve, deploy, drift alert, budget breach, retire — is appended to a hash-chained audit log. Each record stores the previous record's SHA-256, so tampering with any earlier line breaks `verify()`.
8. `purge_expired` enforces retention windows (model deploy 7 years, data access 3 years, user action 3 years), rewriting the chain over the surviving records.

**Core mechanism:** Model lifecycle as a state machine (`draft -> pending_approval -> approved -> deployed -> retired`, plus `drift_flagged`) with all transitions recorded. Risk tiering is the policy input: it changes how many approvers are needed. The audit log is the evidence layer: JSONL records linked by hash chain (`_prev_hash` + `_hash` per record). `verify()` recomputes each record's hash from its own payload (including `_prev_hash`) and compares — any insertion, deletion, or edit anywhere in the chain is detected. Regulatory mapping is a declarative matrix (`REGULATORY_MAP`): MAS model risk, IM8 security/audit, PDPA consent/retention, GDPR erasure/DPIA, PCI-DSS cardholder controls — the same vocabulary the repo's `html_v1/18_Governance.html` dashboard presents.

### Failure modes

| Failure | What happens | Mitigation |
|---|---|---|
| Approver self-approves | No separation of duties | Named approvers + second-person rule for high/critical |
| Unapproved model deployed | Uncontrolled risk | Fail-closed `deploy()` raises unless approved |
| Audit log tampering | Evidence invalid | Hash chain; any edit breaks `verify()` |
| Model drifts silently | Live behaviour diverges from validation | Threshold-based drift flag + alert event |
| Cost runaways | Budget overrun | Per-model cost cap with `budget_exceeded` event |
| Retention violation | Data kept too long | `purge_expired` drops records past policy window |

## 3. Repo Reference Implementation

- `src/core/patterns.py` — `PATTERN_CATALOG` + `PatternRegistry`: an allowlist of approved AI design patterns; `activate()` rejects unapproved patterns and every activation is logged for the architecture decision record (#49).
- `src/core/awareness.py` — `AgentIdentity`, `ScopePolicy`, `UserContext`, `AgentAwarenessEngine`: scope policy with fail-closed precedence (compliance holds -> forbidden -> read-only -> allowlist -> allow), escalation thresholds, audit of awareness decisions.
- `src/core/guardrails/pipeline.py` — the guardrail layers governance relies on (input validation, injection, PII, schema enforcement, tool permissions, human approval gates).
- `src/mlops/tracking.py` — `ExperimentTracker` (MLflow-style), `ModelRegistry` (register -> vN, `transition_stage` None/Staging/Production/Archived), `FeatureStore`, `PipelineOrchestrator`, `DeploymentOrchestrator`. In-process but exposes the managed-service vocabulary for a one-import swap.
- `html_v1/18_Governance.html` — governance dashboard: 6 pillars, tech tags (MLflow, DVC, Great Expectations, PDPA, IM8, RBAC), control rows mapping to regulations, retention table (Model Deploy 7y, Config Change 7y, Data Access 3y PDPA, User Action 3y), bias-testing checklist with PII handling, DPO owner.
- `src/api/platform.py` — REST surface: `/platform/awareness/*`, `/platform/patterns/*`, `/platform/graphs/*` (DAG + HITL), `/platform/mcp-tools/*` (governed ToolRegistry), `/platform/status`.
- `src/api/security.py` — `SecurityHeadersMiddleware`, `SimpleRateLimiter`, `RequestIDMiddleware`, `CORSPreflightMiddleware`, `BlockedUserAgentMiddleware` (access control + hardening side of governance).

## 4. Level 1 — Basic · Simple Project

**What:** A model inventory with risk tiering and a two-step approval workflow where critical models need two approvers and low-risk models need one.

**Full code:** `examples/35-governance/simple.py`

{code("examples/35-governance/simple.py")}

**What it teaches:**
- The model lifecycle is a state machine with explicit transitions.
- Risk tiering directly determines the required approval count (second-person rule).
- Deploy is the gate: only `approved` models may reach production.

## 5. Level 2 — Medium · Medium Project

**What:** A governance engine combining inventory, tiered approvals, JSONL audit trails, drift monitoring against registered baselines, and a declarative regulatory map.

**Architecture:**

```
GovernanceEngine
 ├─ ModelVersion records (inventory + tier)
 ├─ submit/approve/deploy (risk-based workflow)
 ├─ drift_check (live vs baseline metrics)
 ├─ regulatory_controls (MAS/IM8/PDPA/GDPR/PCI-DSS map)
 └─ AuditLog ──▶ governance_audit.jsonl
```

**Full code:** `examples/35-governance/medium.py`

{code("examples/35-governance/medium.py")}

**What it teaches:**
- Registration captures baseline metrics that later drive drift detection.
- Audits happen at every transition, not just at the end.
- Drift is a relative metric comparison; the threshold decides `drift_alert` vs `within_tolerance`.
- The regulatory map makes compliance tractable: one matrix keyed by regulation.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A fail-closed governance service with hash-chained audit trails, tiered approvals, drift monitoring, cost budgets, retention purge, and regulatory mapping.

**Architecture:**

```
Model owners/approvers ─▶ GovernanceService
                             ├─ ModelVersion (inventory + tier + cost cap + metrics)
                             ├─ approve_for_deploy (second-person rule, fail-closed)
                             ├─ deploy (only approved)
                             ├─ monitor_drift (threshold -> drift_flagged)
                             ├─ charge (cost cap enforcement)
                             └─ HashChainedAudit ──▶ JSONL (tamper-evident, retention purge)
Regulatory map: MAS | IM8 | PDPA | GDPR | PCI-DSS
```

**Full code:** `examples/35-governance/advanced.py`

{code("examples/35-governance/advanced.py")}

**Compliance, cost & SLO:**
- MAS: critical model requires two approvers; deployment fail-closed; continuous drift monitoring after release.
- IM8: access control (named approvers) + audit logging (hash chain) + change management (lifecycle states).
- PDPA/GDPR: retention windows enforced (`purge_expired`); every data/model decision auditable.
- PCI-DSS: cardholder-data concerns mapped; masking handled by the GuardRails layer (this chapter's counterpart).
- Cost: per-model `cost_cap_usd` with `budget_exceeded` events; spend surfaced in `charge()`.
- SLO: approval turnaround within SLA; drift check latency < 10 ms; audit append synchronous; `verify()` completes on request.

**What it teaches:**
- Fail-closed deployment: an unapproved or under-approved model can never reach production.
- Hash-chained audit proves append-only integrity — the evidence layer for every regulator.
- Budget + drift + retention complete the operational loop: govern before, during, and after deployment.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | Single inventory | Engine + audit + drift | Service with retention + budgets |
| Architecture | In-memory records | State machine + JSONL audit | Hash-chained audit + fail-closed gates |
| Dependencies | stdlib | stdlib only | stdlib only (real repo: pydantic/FastAPI) |
| Latency | < 1 ms | ~2 ms/op | Drift < 10 ms; audit synchronous |
| Reliability | None | Durable audit log | Tamper-evident chain + retention purge |
| Compliance | None | PDPA/GDPR concerns mapped | MAS/IM8/PDPA/GDPR/PCI-DSS matrix |
| Cost | $0 | Minimal | Cost caps per model + budget alerts |
| Team size | 1 dev | 2-3 devs | Risk, compliance, data, platform |
| Observability | print() | JSONL audit | Hash-chain verify + drift thresholds |

## 8. Verification

```bash
python -m compileall -q examples/35-governance
python examples/35-governance/simple.py
python examples/35-governance/medium.py
python examples/35-governance/advanced.py
```

Expected output snippet (simple):

```text
credit-risk@v1 risk=critical status=deployed approvals=2
sentiment@v1 risk=low status=deployed approvals=1
credit-risk needs 2 approvers -> ['model-risk-manager', 'head-of-risk']
sentiment needs 1 approver -> ['platform-owner']
```

Expected output snippet (advanced):

```text
approval 1: {{'approved': False, 'approvals_so_far': 1, 'required': 2}}
approval 2: {{'approved': True, 'approvals_so_far': 2, 'required': 2}}
drift: {{'worst_drift': 0.0814, 'drift': {{'auc': 0.0814}}, 'flagged': False}}
charge: {{'spent_usd': 350.0, 'cap_usd': 500.0, 'exceeded': False}}
charge: {{'spent_usd': 550.0, 'cap_usd': 500.0, 'exceeded': True}}

Regulatory controls:
  MAS (model risk): approval, independent validation, ongoing monitoring
  IM8 (govt security): access control, change management, audit logging

audit chain valid: True
```
"""


def build_10() -> str:
    return f"""# 10. MCP Model Context Protocol — Deep Dive

**What it is:** MCP (Model Context Protocol) is a standardized way for AI applications to talk to tools, resources, and prompts so the model does not need one bespoke integration per system. The client sends JSON-RPC-style messages — `initialize`, `tools/list`, `resources/read`, `tools/call` — and the server advertises its capabilities and executes governed tools. This chapter explains the wire lifecycle and shows a full native implementation: capability advertisement during initialize, tool discovery, schema-validated calls, rate limiting, idempotency, audit, and human approval for high-risk tools.

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Define which tools/resources may be exposed | Inventory existing services, risk-tier each tool | Tool catalog | `src/mcp/tools/registry.py` (RegisteredTool metadata) | Compliance surface: IM8 access control, model-risk, PDPA/GDPR (tool data), PCI-DSS (payment tools) |
| Discover | Publish tool interfaces | JSON schemas, descriptions, owners | Tool schemas | `src/mcp/tools/{{financial,safety,graphs}}.py` + `build_default_registry()` | Gate: schema review |
| Design | Define protocol + governance | Capability advertisement, registry allowlist, rate limits | Protocol spec | `src/mcp/protocol.py` (MCPProtocol), `src/mcp/server.py` (MCPServer) | Gate: design review |
| Build | Implement server | register_tool, call lifecycle, validation, audit | Runnable MCP server | `examples/10-mcp/{{simple,medium,advanced}}.py` | Gate: unit tests per method |
| Validate | Prove discovery + governance | tools/list returns catalog; bad args rejected; rate limits trip | Test report | `examples/10-mcp/advanced.py` (HITL + idempotency) | Gate: validation sign-off; IM8 security testing |
| Release | Wire into app | Include router, register production tools | Deployed API | `main.py:122` (`MCPServer()`), `main.py:123-127` (register web_search/calculator/database_query/file_read/api_call), `main.py:214` (`include_router(mcp_server.get_router(), prefix=API_PREFIX)`) | Gate: release approval |
| Operate | Run and observe | Per-call logs, rate-limit stats, circuit breaker | Audit trail | `examples/10-mcp/advanced.py` (HashChainedAudit) | Gate: audit replay; PDPA retention |
| Improve | Prune and tune | Add tools, adjust limits, review call patterns | Updated registry | `src/mcp/tools/registry.py` (rate/allowlist tuning) | Gate: periodic review |

## 2. How It Really Works — Internals

```
Client                          MCP Server
  │  initialize ─────────────────▶  advertise protocolVersion + capabilities
  │  tools/list ─────────────────▶  [{{name, description, inputSchema, risk_tier, requiresApproval}}]
  │  resources/read ─────────────▶  [{{uri, mimeType, text}}]
  │  tools/call {{name, arguments}} ─▶ [allowlist ok?] -> [schema valid?] -> [rate ok?]
  │                                  -> [approved? HITL] -> [breaker ok?] -> execute
  │  ◀────────────────────────── result + audit_hash
```

1. The client sends `initialize`; the server responds with `protocolVersion`, `serverInfo`, and a declared `capabilities` object (which tool/resource methods exist). This is capability advertisement — the model learns what it may use.
2. `tools/list` returns the tool catalog: name, description, input schema, risk tier, and whether human approval is required. The model only ever sees allowlisted tools.
3. `resources/read` retrieves named context (e.g. a market snapshot by URI).
4. `tools/call` is the governed path: the tool must be registered (allowlist), arguments must match the declared schema (unknown or missing keys are rejected), the per-user rate limit must allow the call, high-risk tools require a prior human `approve`, and the circuit breaker must be closed.
5. The handler executes (with retry+backoff), the result is wrapped in the standard content envelope, and a hash-chained audit record is written with user, tool, and an argument preview.
6. Retries are deduplicated by idempotency key: a repeated `tools/call` with the same key replays the first result instead of executing again.

**Core mechanism:** MCP is a JSON-RPC-flavored request/response protocol. The three protocol objects are: `MCPTool` (name, description, input_schema, annotations), `MCPResource` (uri, name, description, mime_type), and `MCPToolCall` — see `src/mcp/protocol.py`. The server (`src/mcp/server.py`) wraps a `MCPProtocol` and a governed `ToolRegistry` (`src/mcp/tools/registry.py`), exposing HTTP endpoints under `/api/v1/mcp/*` (`GET /tools`, `GET /resources`, `POST /tools/call`, `GET /stats`) while delegating governed tool calls through `registry.call` so schema validation, rate limiting, allowlist enforcement, and audit logging are uniform for every tool. In the native examples, the same lifecycle is implemented as pure dict dispatch — `initialize`/`tools/list`/`resources/read`/`tools/call` — so nothing is hidden behind a framework.

### Failure modes

| Failure | What happens | Mitigation |
|---|---|---|
| Unknown tool requested | Call rejected | Allowlist check first (`-32602` unknown tool) |
| Malformed arguments | Execution skipped | Schema validation rejects unknown/missing keys before handler runs |
| Rate-limit burst | Call refused | Sliding-window `-32029` retryable error |
| High-risk tool called by unauthorized user | Call refused | HITL gate: `-32001` until `approve()` |
| Downstream outage | Handler fails repeatedly | Circuit breaker opens (`-32050`); retry with backoff on transient errors |
| Duplicate submission | Double execution | Idempotency key replays first result |

## 3. Repo Reference Implementation

- `src/mcp/protocol.py` — `MCPProtocol`: `register_tool`/`register_resource`/`register_prompt`, `call_tool` (async/sync handlers, result wrapping, call history), `list_tools`, `list_resources`, `get_stats`. Model classes `MCPTool` (`protocol.py:30`), `MCPResource` (`protocol.py:39`), `MCPResourceType` enum (`protocol.py:22`).
- `src/mcp/server.py` — `MCPServer` (`server.py:31`): composes `MCPProtocol()` + `build_default_registry()`, router prefix `/mcp`, endpoints `GET /tools`, `GET /tools/governed`, `GET /resources`, `POST /tools/call`, `POST /tools/governed/call`, `GET /stats`; `_register_governed_tools` delegates to the ToolRegistry so governance is uniform.
- `src/mcp/tools/registry.py` — `ToolRegistry`: `register` (name, description, input_schema, owner, risk_tier, requires_approval, rate_limit_per_minute, idempotent), `call` (allowlist -> schema validation -> rate limit -> arg preview -> execute -> audit log), `RegisteredTool` model (`registry.py:34`), `ToolResult`, `ToolCallRecord`, sliding-window rate limiter.
- `src/mcp/tools/financial.py` — read-only trading tools: `market_quote`, `market_top_movers`, `portfolio_summary`, `risk_check_order` (pre-trade risk validation; order submission deliberately NOT exposed — must go through OMS with human approval), `sentiment_summary`. Lazy imports keep the module safe when trading engine is down.
- `src/mcp/tools/safety.py` — `validate_text`, `pii_mask`, `token_estimate`, `memory_recall`, `pattern_check`.
- `src/mcp/tools/graphs.py` — `graph_list_presets`, `graph_list_topologies`, `graph_schema`, `graph_visualize`, `graph_run` (lazy GraphEngine single run).
- `src/mcp/tools/__init__.py` — `build_default_registry()` (`__init__.py:35`) registers financial + safety + graph tools into one governed registry.
- `main.py` — `mcp_server = MCPServer()` (`main.py:122`), registers `web_search`/`calculator`/`database_query`/`file_read`/`api_call` (`main.py:123-127`), `app.include_router(mcp_server.get_router(), prefix=API_PREFIX)` (`main.py:214`); `MCP tools` count logged at startup (`main.py:146`).

## 4. Level 1 — Basic · Simple Project

**What:** A mini JSON-RPC-style MCP server implementing the full lifecycle — `initialize` (with capability advertisement), `tools/list`, `resources/read`, `tools/call` — over a plain dict-message dispatch.

**Full code:** `examples/10-mcp/simple.py`

{code("examples/10-mcp/simple.py")}

**What it teaches:**
- The MCP wire lifecycle: initialize (capabilities) before tools/list before tools/call.
- Standard response envelope: `{{jsonrpc, id, result|error}}` with JSON-RPC error codes.
- `resources/read` returns content objects keyed by URI.

## 5. Level 2 — Medium · Medium Project

**What:** A governed MCP message server: every tool carries a schema, arguments are validated before execution, per-user rate limits apply, and every call is written to a durable JSONL audit log.

**Architecture:**

```
JSON-RPC message ─▶ MCPMessageServer
                        ├─ initialize (capability advertisement)
                        ├─ tools/list -> GovernedRegistry.list()
                        └─ tools/call -> GovernedRegistry.call()
                                            ├─ schema validation
                                            ├─ sliding-window rate limit
                                            └─ audit log (JSONL)
```

**Full code:** `examples/10-mcp/medium.py`

{code("examples/10-mcp/medium.py")}

**What it teaches:**
- A tool registry is the single surface through which every call passes — nothing bypasses validation.
- Schema validation rejects unknown and missing arguments before any handler runs.
- Per-user rate limits and a durable audit log turn tool calls into governed operations.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A production MCP message server with a hash-chained audit trail, human approval for high-risk tools, circuit breaking, idempotency, and full JSON-RPC error codes.

**Architecture:**

```
JSON-RPC message ─▶ MCPServer(governed)
                        ├─ initialize / tools/list / resources/read
                        └─ tools/call
                            ├─ allowlist -> schema -> rate limit -> breaker
                            ├─ high-risk? ─▶ HITL gate (approve unlocks)
                            ├─ idempotency dedup on retries
                            └─ HashChainedAudit (JSONL, tamper-evident)
```

**Full code:** `examples/10-mcp/advanced.py`

{code("examples/10-mcp/advanced.py")}

**Compliance, cost & SLO:**
- IM8: every tool call is audited (hash-chained); high-risk tools need explicit human approval.
- MAS: `execute_trade` is risk-tiered high; order submission stays read-only unless approved.
- PDPA/GDPR: argument previews in audit records avoid logging full payloads (no raw PII).
- Cost: per-user rate limits cap spend; breaker stops billing during outages.
- SLO: call latency budget < 10 ms for registry checks; audit append synchronous; breaker cooldown 30 s.

**What it teaches:**
- The governed registry pattern: validation, rate limiting, approval, and audit are all enforced at one chokepoint.
- Idempotency keys turn retries into replays, never double-executions.
- JSON-RPC error codes map cleanly onto governance outcomes (`-32001` approval, `-32029` rate, `-32050` breaker).

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | Single process | Registry + audit | Service with HITL + breaker |
| Architecture | Dict dispatch | Schema-validated registry | Governed chokepoint + hash chain |
| Dependencies | stdlib `json` | stdlib only | stdlib only (real repo: FastAPI) |
| Latency | < 1 ms/call | ~2 ms/call | < 10 ms registry checks |
| Reliability | None | Durable audit log | Breaker + retry + idempotency |
| Compliance | None | Per-call audit | IM8 + MAS + PDPA mapping |
| Cost | $0 | Minimal | Rate limits + breaker cap spend |
| Team size | 1 dev | 2-3 devs | Platform + risk + security |
| Observability | print() | JSONL audit | Hash-chain verify + stats endpoint |

## 8. Verification

```bash
python -m compileall -q examples/10-mcp
python examples/10-mcp/simple.py
python examples/10-mcp/medium.py
python examples/10-mcp/advanced.py
```

Expected output snippet (simple):

```text
{{"jsonrpc": "2.0", "id": 1, "result": {{"protocolVersion": "1.0", "capabilities": {{"tools": {{"listChanged": false}}, "resources": {{"subscribe": false}}}}, "serverInfo": {{"name": "market-mcp", "version": "1.0.0"}}}}}}
{{"jsonrpc": "2.0", "id": 2, "result": {{"tools": [{{"name": "market_quote", "description": ""}}, {{"name": "calculator", "description": ""}}]}}}}
{{"jsonrpc": "2.0", "id": 4, "result": {{"content": [{{"type": "text", "text": "{{\\"symbol\\": \\"TSLA\\", \\"price\\": 212.4}}"}}]}}}}
```

Expected output snippet (medium):

```text
{{"jsonrpc": "2.0", "id": 2, "result": {{"tools": [{{"name": "market_quote", "description": "Get the latest market snapshot", "inputSchema": {{"properties": {{"symbol": "str"}}, "required": ["symbol"]}}}}]}}}}
{{"jsonrpc": "2.0", "id": 3, "result": {{"ok": true, "data": {{"symbol": "TSLA", "price": 212.4}}}}}}
{{"jsonrpc": "2.0", "id": 4, "result": {{"ok": false, "error": "unknown argument 'extra' for tool 'market_quote'"}}}}
audit lines: 2
```
"""


def build_11() -> str:
    return f"""# 11. LangChain — Deep Dive

**What it is:** LangChain is the toolkit vocabulary for composing LLM applications: `Runnable`s connected with `|` into chains, prompt templates, fake/real LLM calls, output parsers, conversation memory, tools, and callbacks for tracing. The commercial framework is huge; this chapter re-implements its core contract in pure stdlib so the concepts — sequences, streaming, batching, memory, replay, audit — are fully visible, then maps each piece to the real repository. The same `Runnable` interface is what makes the simple → medium → advanced progression feel like one coherent API.

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Define the app's chain topology | Break the task into runnable steps, decide memory/tools | Chain map | `src/agents/base_agent.py` (ReAct loop), `src/workflows/nodes.py` | Compliance surface: MAS model-risk, IM8 audit, PDPA (memory content) |
| Discover | Choose components | Prompt template, LLM provider, parser, memory backend | Component list | `src/llm/prompt_templates/*`, `src/llm/provider.py` (MultiProvider) | Gate: provider cost/risk review |
| Design | Compose the chain | `Runnable | Runnable | Runnable`, callback wiring | Chain spec | `examples/11-langchain/medium.py` (RunnableSequence) | Gate: design review |
| Build | Implement runnables | PromptTemplate, FakeLLM, StrOutputParser, ToolUseChain, memory | Runnable modules | `examples/11-langchain/{{simple,medium,advanced}}.py` | Gate: unit tests per runnable |
| Validate | Prove composition works | Chain produces answers, callbacks fire, checkpoint replays | Validation report | `examples/11-langchain/advanced.py` (checkpoint + replay + audit) | Gate: validation sign-off |
| Release | Ship the chain | Version prompts, wire router, log calls | Deployed API | `main.py` (chat/gateway routers), `src/api/agents.py` | Gate: release approval; change control |
| Operate | Run and observe | Callback events → tracing, checkpoint restore on crash | Traces, checkpoints | `src/observability/tracing.py`, `examples/11-langchain/advanced.py` | Gate: trace review; PDPA retention |
| Improve | Evolve the chain | New tools, memory strategies, prompt iteration | v2 chain | `src/llm/prompt_templates/*`, `src/agents/` | Gate: re-validation per change |

## 2. How It Really Works — Internals

```
input ─▶ PromptTemplate ─▶ FakeLLM ─▶ StrOutputParser ─▶ answer
          ("Q: {{q}}")     (returns dict)   (extracts "text")
              │                 │                 │
              └────── RunnableSequence (A|B|C) ────┘
                              ▲
         chain.invoke(inputs):  first.invoke -> merge {{**inputs, **first_out}}
                                second.invoke -> next step, tool branch optional
         ToolUseChain: tool_name? -> tool.handler(**tool_args) -> llm.invoke(...)

ConversationMemory (JSONL)  •  CallbackHandler.on_chain_start/end  •  Checkpoint run/restore
```

1. `PromptTemplate.invoke(inputs)` formats the template from a dict (`Q: {{q}}`), returning a string.
2. `RunnableSequence.invoke` threads state: a dict result is merged into the inputs (`{{**inputs, **first_out}}`); a string result is carried as the `output` key, so the next step always sees the context it needs.
3. `FakeLLM.invoke(prompt)` returns a dict (`text`, `tokens`) — the model envelope.
4. `ToolUseChain` optionally calls a registered tool before answering: it reads `tool`/`tool_args`, invokes the handler, and asks the LLM to incorporate the result.
5. `StrOutputParser.invoke` extracts the final `text` key — this is what the caller prints.
6. `ConversationMemory` persists user/assistant turns as JSONL scoped per user, and `history()` returns the latest turns to be injected on the next call.
7. `CallbackHandler` records `on_chain_start`/`on_chain_end` so a chain can be traced like LangSmith events.
8. The advanced runner adds checkpointing: a run is persisted mid-chain, restored later, and replays the same result (`second is replay: True`) instead of re-executing.

**Core mechanism:** The `Runnable` protocol (`invoke(inputs) -> outputs`, `|` to compose). Composition creates a `RunnableSequence` whose `invoke` feeds each link's output into the next — this is the entire LangChain mental model. Prompts are templates (string in, string out); LLMs are envelopes (string in, dict out); parsers are extractors (dict in, string out); memory is a stateful companion; callbacks are passive observers. Because every piece honors the same interface, chains can be built, reordered, and instrumented without changing the application. The real repo mirrors this with `src/llm/prompt_templates/*`, `MultiProvider` in `src/llm/provider.py`, ReAct agents in `src/agents/base_agent.py`, and `src/workflows/graphs/*` for graph-style pipelines.

### Failure modes

| Failure | What happens | Mitigation |
|---|---|---|
| Prompt format string wrong key | KeyError on invoke | Validate templates against expected inputs; tests |
| LLM returns non-dict | Downstream `.get` crashes | Envelope contract: always `{{text, tokens}}` |
| Tool result not stringified | Confusing prompt context | `str(tool_result)` before interpolation |
| Memory file grows unbounded | Slow history reads | `history(limit=...)` trims; retention policy |
| Checkpoint file corrupt | Restore fails | Try/except fallback to fresh run |
| Callback handler raises | Chain breaks | Callbacks fire-and-forget with try/except |

## 3. Repo Reference Implementation

- `src/llm/provider.py` — `MultiProvider` (Anthropic/OpenAI/Groq/Local) is the real `FakeLLM`: one `generate()` interface over many backends with fallback; retries and token accounting live here.
- `src/llm/prompt_templates/` — `instruction.py`, `few_shot.py`, `chain_of_thought.py`, `react.py`, `tree_of_thought.py`, `self_consistency.py`, `zero_shot.py` — the real `PromptTemplate` catalogue.
- `src/agents/base_agent.py` — `BaseAgent` with the ReAct loop (thought → action → observation) is the production `ToolUseChain`: it calls governed MCP tools via the ToolRegistry and respects guardrail gates.
- `src/agents/orchestrator.py` — `AgentOrchestrator` plans and delegates across specialist agents — the chain of `Runnable`s at agent granularity.
- `src/workflows/nodes.py` + `src/workflows/graphs/*` — the graph-flavoured composition (see the LangGraph chapter) used by the real app.
- `src/core/memory/store.py` — the real `ConversationMemory`: scoped, persistent, with recall.
- `src/observability/tracing.py` — the real `CallbackHandler`: spans per agent/chain step, correlated by request id.
- `main.py` — chat and gateway routers (`/api/v1/chat`, `/api/v1/gateway`) compose provider + memory + guardrails into a served chain.

## 4. Level 1 — Basic · Simple Project

**What:** The minimum LangChain idea: a three-step chain `PromptTemplate -> FakeLLM -> StrOutputParser` built with the `|` operator.

**Full code:** `examples/11-langchain/simple.py`

{code("examples/11-langchain/simple.py")}

**What it teaches:**
- `|` composes runnables into a sequence; invoke feeds output to the next link.
- Prompt templates are pure string formatting; LLMs return envelopes; parsers extract.
- A chain is just a callable — you can build it in one line and call it like a function.

## 5. Level 2 — Medium · Medium Project

**What:** A Runnable chain with conversation memory, a search tool, and callbacks, persisted to disk — the LangChain toolkit idea in pure stdlib.

**Architecture:**

```
chain = PromptTemplate | ToolUseChain(tools, llm) | StrOutputParser
         │                    │                           │
     formats Q           optional tool call         extracts text
                          └─ ConversationMemory (JSONL) + CallbackHandler
```

**Full code:** `examples/11-langchain/medium.py`

{code("examples/11-langchain/medium.py")}

**What it teaches:**
- RunnableSequence threads state between links (merge dicts, carry strings as `output`).
- ToolUseChain is where agent tool-calling lives: detect `tool`, call its handler, fold the result into the prompt.
- Memory persists turns per user; callbacks give you an event log for tracing.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A chain runner with disk checkpointing (run → restore → replay), a hash-chained audit trail of every invocation, and callback-based tracing.

**Architecture:**

```
ChainRunner
 ├─ run(task, checkpoint)      ──▶ persisted mid-run; returns RunRecord
 ├─ restore(checkpoint, run_id) ─▶ replays the same result ("is replay: True")
 ├─ callbacks (start/end events) ─▶ trace 4 events per run
 └─ HashChainedAudit (JSONL)    ─▶ every invocation tamper-evidently logged
```

**Full code:** `examples/11-langchain/advanced.py`

{code("examples/11-langchain/advanced.py")}

**Compliance, cost & SLO:**
- IM8: every chain invocation is hash-chained-audited (who, what, replay flag).
- MAS: checkpoint/replay guarantees a deterministic result for the same inputs — audit-friendly reproducibility.
- PDPA: audit records carry question text only (no PII injected by caller); memory files are disposable.
- Cost: replay returns a cached result instead of paying for another LLM call.
- SLO: replay path < 1 ms (no LLM); audit append synchronous; checkpoint restore bounded by file size.

**What it teaches:**
- Checkpointing is how you make long-running chains resumable and deterministic.
- Replay dedupes cost: the second call returns the first result instead of re-running the model.
- Hash-chained audit + callbacks give you both tamper-evidence and live tracing.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | One chain | Chain + tools + memory | Runner + checkpoint + audit |
| Architecture | 3 runnables | Sequence + memory + callbacks | Stateful runner + replay |
| Dependencies | stdlib | stdlib only | stdlib only (real repo: provider + FastAPI) |
| Latency | < 1 ms | ~1 ms | Replay < 1 ms; LLM path real |
| Reliability | None | Durable memory | Checkpoint/restore + replay |
| Compliance | None | Callback tracing | Hash-chained invocation audit |
| Cost | $0 | Minimal | Replay dedupes LLM spend |
| Team size | 1 dev | 2-3 devs | Platform + LLM + audit |
| Observability | print() | Callback events | Tracing + tamper-evident audit |

## 8. Verification

```bash
python -m compileall -q examples/11-langchain
python examples/11-langchain/simple.py
python examples/11-langchain/medium.py
python examples/11-langchain/advanced.py
```

Expected output snippet (simple):

```text
analysis for: Summarize MCP protocol for a bank risk officer.
steps in chain: 3 (template -> llm -> parser)
```

Expected output snippet (medium):

```text
Q: What is MCP?
A: based on: What is MCP? tool said {{'top_result': 'document about What is MCP?', 'score': 0.93}}

memory history:
  user: What is MCP?
  assistant: based on: What is MCP? tool said {{'top_result': 'document about What is MCP?', 'score': 0.93}}
callback events: 10
```

Expected output snippet (advanced):

```text
first: answer for: Research FX exposure for a risk committee.
second is replay: True
checkpoint written: langchain_checkpoint.json
callback events: 4
audit chain valid: True
```
"""


def build_12() -> str:
    return f"""# 12. LangGraph — Deep Dive

**What it is:** LangGraph is workflow-as-graph: the pipeline is a DAG of nodes with edges, conditional branches, checkpoints, and optional human approval gates. Where LangChain chains are linear sequences, LangGraph lets a run pause mid-graph (awaiting approval), resume from a checkpoint, compensate on failure, and trace the exact path it took. This chapter builds a native graph engine — `GraphEngine`, `Node`, `Edge`, `GraphRunRecord`, conditional edges, checkpoint persistence, and hash-chained audit — and maps it onto the real `src/core/graph/` engine that powers the trading research/trading graphs.

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide what is a graph | Break the workflow into nodes/edges, mark approval points | Graph map | `src/workflows/graphs/{{analysis,research,trading}}_graph.py` | Compliance surface: MAS model-risk, IM8 audit |
| Discover | Enumerate nodes and state | Inputs/outputs per node, shared state shape | Node/state spec | `src/workflows/state.py`, `src/core/graph/models.py` | Gate: state contract review |
| Design | Draw the graph | Edges, conditional branches, cycles, HITL gates | Graph design | `examples/12-langgraph/advanced.py` (transfer flow) | Gate: design review |
| Build | Implement engine | add_node/add_edge, run loop, checkpoint, audit | Runnable engine | `examples/12-langgraph/{{simple,medium,advanced}}.py` | Gate: unit tests per topology |
| Validate | Prove pausing/resuming | HITL pauses at node, resume completes, replay is stable | Validation report | `examples/12-langgraph/advanced.py` (approve + resume + audit) | Gate: validation sign-off |
| Release | Ship the graph | Wire graph_engineering API, expose run endpoints | Deployed API | `src/api/graph_engineering.py`, `main.py` mount | Gate: change control; approval gates live |
| Operate | Run and observe | Trace node path, audit every run, recover from checkpoints | Traces, audit trail | `src/core/graph/engine.py`, `src/observability/tracing.py` | Gate: audit replay |
| Improve | Evolve the graph | New branches, smarter risk nodes, compensation | v2 graph | `src/workflows/graphs/*`, `src/api/graph_engineering.py` | Gate: re-validation |

## 2. How It Really Works — Internals

```
GraphEngine(graph_name)
 ├─ add_node(name, handler, spec)         handler(state) -> deltas merged into state
 ├─ add_edge(a, b)                        unconditional transition
 ├─ add_conditional_edge(a, b, pred)      pred(outcome) selects next node
 ├─ run(start_nodes, initial_state)       executes until terminal, checkpoint, or approval gate
 ├─ approve_node(run_id, node)            human unlocks a paused node
 ├─ resume(run_id)                        reloads checkpoint and continues
 └─ audit (HashChainedAudit)              every event tamper-evidently logged

validate ─▶ risk ──(risk<5)──▶ approve ─▶ execute_transfer (REQUIRES HUMAN APPROVAL)
               └─(risk>=5)──▶ refer
```

1. `add_node` registers a handler with optional `NodeSpec` (max retries, `requires_human_approval`, `compensates_on_failure`).
2. `run` begins at the start nodes, executes each node's handler, and merges the returned deltas into the shared state.
3. Edges route the run: `add_edge` is unconditional; `add_conditional_edge` runs a predicate on the latest outcome to pick the next node.
4. When a run reaches a node marked `requires_human_approval`, the engine *pauses*: it writes the checkpoint, marks the record `awaiting_approval`, and stops.
5. `approve_node(run_id, node)` sets the approval flag; `resume(run_id)` reloads the checkpoint and continues execution from the approved node.
6. `compensates_on_failure` nodes register compensation: on a downstream failure the engine can roll back the partial effect (e.g. mark a transfer compensated).
7. The checkpoint file stores run_id, graph name, start nodes, and full state; `_load_checkpoint` refuses to restore a different run_id.
8. Every node start/finish/approval/resume/compensation is appended to the hash-chained audit; `verify()` recomputes the chain to prove append-only integrity.

**Core mechanism:** A run is a walk over a DAG with a shared mutable state. Each node is `state -> {{deltas}}`; the engine applies deltas in order and uses edges (conditional or not) to pick the next node. The two superpowers are *checkpointing* — persist the whole run so it can pause and resume — and *human approval gates* — a node the run cannot pass until a named human unlocks it. `GraphRunRecord` carries `status` (`running`, `awaiting_approval`, `completed`, `failed`), `current_node`, `nodes_executed`, and `checkpoint`, so callers get one object describing the whole run. The real repo implements the identical contract in `src/core/graph/` (`models.py`, `runtime.py`, `engine.py`, `topologies.py`, `factory.py`) with `GraphEngine` in `src/core/graph_engine.py` (facade) and the control surface in `src/api/graph_engineering.py`.

### Failure modes

| Failure | What happens | Mitigation |
|---|---|---|
| Infinite/cyclic graph | Run never terminates | `max_cycles` cap in the engine |
| Node raises repeatedly | Run fails | `max_retries` per node via NodeSpec |
| Human never approves | Run stuck paused | Awaiting-approval status is observable; escalation via awareness engine |
| Checkpoint mismatch | Wrong state restored | run_id guard in `_load_checkpoint` |
| Audit tampering | Evidence invalid | Hash chain; any edit breaks `verify()` |
| Downstream failure after side effect | Partial effect applied | `compensates_on_failure` + `add_compensation` |

## 3. Repo Reference Implementation

- `src/core/graph/models.py` — `GraphRunRecord`, `NodeSpec`, `RunStatus` (running/awaiting_approval/completed/failed), `NodeHandler`, `GraphEvent` — the data contract every example mirrors.
- `src/core/graph/runtime.py` — `GraphRuntime`: `add_node`/`add_edge`/`add_conditional_edge`, DAG build, `run()` loop, `approve_node`, `resume`, retry/backoff, compensation.
- `src/core/graph/engine.py` — `GraphEngine`: composes runtime + checkpoint store + `GraphAudit` (hash chain); `run`/`approve_node`/`resume` are the public surface.
- `src/core/graph/topologies.py` — `seq`, `conditional`, `parallel`, `dynamic` builders; `src/core/graph/presets.py` — ready-made graphs; `src/core/graph/factory.py` — `create_graph_engine` by name.
- `src/core/graph_engine.py` — thin facade over the subpackage (documented in `docs/GRAPH_ENGINEERING.md`).
- `src/workflows/graphs/*.py` — the app's real graphs: `analysis_graph`, `research_graph`, `trading_graph`.
- `src/api/graph_engineering.py` — control surface: `/api/v1/graph-engineering/*` (presets, topologies, schema, visualize, run).
- `main.py` — mounts the graph router behind `ENABLE_GRAPH_ENGINEERING` (`main.py:207`).

## 4. Level 1 — Basic · Simple Project

**What:** A tiny graph engine with conditional edges that routes a credit score to `APPROVED` or `ESCALATED_TO_HUMAN`.

**Full code:** `examples/12-langgraph/simple.py`

{code("examples/12-langgraph/simple.py")}

**What it teaches:**
- A graph run is `state -> nodes -> deltas -> edges -> next node`, not a linear sequence.
- Conditional edges pick the next node by predicate on the outcome.
- The run record's `nodes_executed` path shows exactly where the run went.

## 5. Level 2 — Medium · Medium Project

**What:** A reusable graph engine with checkpoints: a `collect -> validate -> risk_score -> approve` pipeline that pauses after the first run and resumes from the checkpoint without re-executing finished nodes.

**Architecture:**

```
GraphEngine(max_nodes, max_cycles)
 ├─ nodes: collect, validate, risk_score, approve
 ├─ edges: collect→validate→risk_score→approve
 ├─ run(...)  ──▶ executes path, persists checkpoint JSON
 └─ resume(run_id) ─▶ reloads state; finished nodes are replayed, not re-run
```

**Full code:** `examples/12-langgraph/medium.py`

{code("examples/12-langgraph/medium.py")}

**What it teaches:**
- Checkpointing makes runs resumable: `run 2 (resumed)` finishes with `executed: []` because all nodes already ran.
- Node handlers are pure `state -> deltas`; idempotent replay is safe by construction.
- The engine caps nodes/cycles so a buggy graph cannot loop forever.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A full graph engine with a human-in-the-loop approval gate: the `execute_transfer` node pauses the run, a named approver unlocks it, the run resumes, and the whole lifecycle lands in a hash-chained audit trail.

**Architecture:**

```
GraphEngine(max_nodes=32, max_cycles=5, checkpoint_path, audit_path)
 ├─ validate → risk → (risk<5: approve) / (risk>=5: refer) → execute_transfer
 ├─ execute_transfer: requires_human_approval=True, compensates_on_failure=True
 ├─ run  ──▶ awaiting_approval (paused at execute_transfer)
 ├─ approve_node(run_id, node) ─▶ human gate
 ├─ resume ──▶ completed, transferred=2000
 └─ audit.verify() ─▶ True (hash chain intact)
```

**Full code:** `examples/12-langgraph/advanced.py`

{code("examples/12-langgraph/advanced.py")}

**Compliance, cost & SLO:**
- MAS: high-impact actions (a money transfer) cannot execute until a named human approves the node — a native model-risk gate inside the workflow.
- IM8: every node start, approval, resume, and compensation is hash-chained-audited.
- PDPA: checkpoint state is disposable; audit records are minimal.
- Cost: pausing + resuming avoids re-running completed nodes (checkpoint skips finished work).
- SLO: resume path bounded by checkpoint size; approval gate adds zero latency to non-gated nodes.

**What it teaches:**
- Human-in-the-loop is a first-class graph concept: a node can pause the whole run.
- Approval + resume is how you get deterministic, auditable consequential workflows.
- Compensation handlers give you a rollback story for nodes with side effects.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 2 nodes + branch | Full engine + checkpoint | Engine + HITL + compensation |
| Architecture | Conditional edge | Reusable GraphEngine | Checkpoint + approval + hash chain |
| Dependencies | stdlib | stdlib only | stdlib only (real repo: FastAPI) |
| Latency | < 1 ms/run | ~1 ms/run | Resume bounded by checkpoint size |
| Reliability | None | Checkpoint/restore | Pause/resume + compensation |
| Compliance | None | Audit of path | Hash-chained audit + human gates |
| Cost | $0 | Minimal | Skip re-running completed nodes |
| Team size | 1 dev | 2-3 devs | Platform + risk + compliance |
| Observability | print(path) | Checkpoint JSON | Audit chain + run records |

## 8. Verification

```bash
python -m compileall -q examples/12-langgraph
python examples/12-langgraph/simple.py
python examples/12-langgraph/medium.py
python examples/12-langgraph/advanced.py
```

Expected output snippet (simple):

```text
score=40 -> low: APPROVED (path: validate -> APPROVED)
score=90 -> high: ESCALATED_TO_HUMAN (path: validate -> ESCALATED_TO_HUMAN)
```

Expected output snippet (medium):

```text
run 1: APPROVED | executed: ['collect', 'validate', 'risk_score', 'approve']
run 2 (resumed): APPROVED | executed: []
```

Expected output snippet (advanced):

```text
status: awaiting_approval | at node: execute_transfer
after approval: completed | transferred: 2000
path: ['validate', 'risk', 'approve', 'execute_transfer']
audit chain valid: True
```
"""


def main() -> None:
    docs = {
        "24-guardrails.md": build_24(),
        "35-governance.md": build_35(),
        "10-mcp.md": build_10(),
        "11-langchain.md": build_11(),
        "12-langgraph.md": build_12(),
    }
    out_dir = REPO / "docs" / "tech"
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, content in docs.items():
        (out_dir / name).write_text(content, encoding="utf-8")
        print(f"wrote docs/tech/{name} ({len(content)} chars)")


if __name__ == "__main__":
    main()



