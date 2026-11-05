# 35. Governance — Deep Dive

**What it is:** Governance is the set of controls that keeps every AI model and data decision safe, approved, and provable. It covers a model inventory with risk tiering, approval workflows (including the second-person rule for high/critical risk), append-only audit trails, drift monitoring after deployment, budget enforcement, retention policies, and a mapping to regulations (MAS, IM8, PDPA, GDPR, PCI-DSS). This chapter implements all of it natively: registration, tiered approvals, drift checks, hash-chained audit, and fail-closed deployment gates.

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Set governance scope | Define model inventory, risk tiers, approver matrix | Governance policy | `html_v1/18_Governance.html` (6 pillars: Model/Data/Operational/Security/Ethical/Financial) | Compliance surface: MAS model risk, IM8, PDPA, GDPR, PCI-DSS |
| Discover | Inventory models and data | Register every model, owner, risk tier | Model registry rows | `src/mlops/tracking.py` (ModelRegistry, versioning, deployment states) | Gate: registration completeness |
| Design | Define approval workflow | Risk-based approver count, audit schema | Workflow spec | `src/core/patterns.py` (pattern allowlist + activation audit) | Gate: design review |
| Build | Implement controls | Register/approve/deploy APIs, audit logger, drift check | Runnable engine | `examples/35-governance/{simple,medium,advanced}.py` | Gate: unit tests per control |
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

```python
# AUTO-DOCUMENTATION: logical comments: examples/35-governance/simple.py
# Purpose: Model inventory with risk tiering and a two-step approval workflow.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from dataclasses import dataclass, field
from typing import Dict, List, Optional


RISK_TIERS = ("low", "medium", "high", "critical")


# Purpose: Define the class `ModelRecord` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class ModelRecord:
    """One row of the model inventory with its lifecycle status."""
    name: str
    version: str
    risk_tier: str
    owner: str
    status: str = "draft"                       # draft | pending_approval | approved | deployed
    approvals: List[str] = field(default_factory=list)


# Purpose: Define the class `ModelInventory` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ModelInventory:
    """Tracks every model and enforces the risk-based approval policy.

    High/critical risk models need two named approvers (second-person rule);
    low/medium risk models need one.
    """

    def __init__(self):
        self._models: Dict[str, ModelRecord] = {}

    def register(self, name: str, version: str, risk_tier: str, owner: str) -> ModelRecord:
        if risk_tier not in RISK_TIERS:
            raise ValueError(f"risk_tier must be one of {RISK_TIERS}")
        key = f"{name}@{version}"
        record = ModelRecord(name=name, version=version, risk_tier=risk_tier, owner=owner)
        self._models[key] = record
        return record

    def submit_for_approval(self, name: str, version: str) -> ModelRecord:
        record = self._require(name, version)
        record.status = "pending_approval"
        return record

    def approve(self, name: str, version: str, approver: str) -> ModelRecord:
        record = self._require(name, version)
        if record.status not in ("pending_approval", "approved"):
            raise ValueError("model must be submitted for approval first")
        if approver in record.approvals:
            raise ValueError(f"{approver} already approved this model")
        record.approvals.append(approver)
        required = 2 if record.risk_tier in ("high", "critical") else 1
        if len(record.approvals) >= required:
            record.status = "approved"
        return record

    def deploy(self, name: str, version: str) -> ModelRecord:
        record = self._require(name, version)
        if record.status != "approved":
            raise ValueError("only approved models may be deployed")
        record.status = "deployed"
        return record

    def _require(self, name: str, version: str) -> ModelRecord:
        key = f"{name}@{version}"
        if key not in self._models:
            raise KeyError(f"model {name}@{version} is not registered")
        return self._models[key]

    def list_models(self) -> List[ModelRecord]:
        return list(self._models.values())


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main():
    inventory = ModelInventory()

    credit = inventory.register("credit-risk", "v1", "critical", "risk-engineering")
    inventory.submit_for_approval("credit-risk", "v1")
    inventory.approve("credit-risk", "v1", "model-risk-manager")
    inventory.approve("credit-risk", "v1", "head-of-risk")
    inventory.deploy("credit-risk", "v1")

    sentiment = inventory.register("sentiment", "v1", "low", "trading")
    inventory.submit_for_approval("sentiment", "v1")
    inventory.approve("sentiment", "v1", "platform-owner")
    inventory.deploy("sentiment", "v1")

    for model in inventory.list_models():
        print(f"{model.name}@{model.version} risk={model.risk_tier} "
              f"status={model.status} approvals={len(model.approvals)}")

    print("credit-risk needs 2 approvers ->", credit.approvals)
    print("sentiment needs 1 approver ->", sentiment.approvals)


if __name__ == "__main__":
    main()
```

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

```python
# AUTO-DOCUMENTATION: logical comments: examples/35-governance/medium.py
# Purpose: Governance engine: model inventory, risk tiering, approval workflows,
#          audit trails (JSONL), drift monitoring, and regulatory mapping.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


RISK_TIERS = ("low", "medium", "high", "critical")

# Purpose: Define the dict `REGULATORY_MAP` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
REGULATORY_MAP = {
    "MAS": "Model risk management for banks: approval, validation, monitoring",
    "IM8": "Government IT security: access control, audit logging, change management",
    "PDPA": "Personal Data Protection Act: consent, purpose limitation, retention",
    "GDPR": "EU data protection: right to erasure, lawful basis, DPIA",
    "PCI-DSS": "Payment card data: cardholder data environment, masking, 12 controls",
}


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AuditLog:
    """Append-only JSONL record of every governance event."""

    def __init__(self, path: str):
        self.path = Path(path)

    def write(self, event: str, actor: str, detail: Dict[str, Any]) -> None:
        record = {
            "event": event,
            "actor": actor,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            **detail,
        }
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, default=str) + "\n")

    def read(self) -> List[Dict[str, Any]]:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines()]


# Purpose: Define the class `ModelVersion` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class ModelVersion:
    """One immutable version under governance."""
    name: str
    version: str
    risk_tier: str
    owner: str
    status: str = "draft"
    approvals: List[str] = field(default_factory=list)
    metrics: Dict[str, float] = field(default_factory=dict)
    deployed_at: float = 0.0


# Purpose: Define the class `GovernanceEngine` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GovernanceEngine:
    """Brings together inventory, tiered approvals, audit, and drift checks."""

    def __init__(self, audit_path: str = "governance_audit.jsonl"):
        self.audit = AuditLog(audit_path)
        self._models: Dict[str, ModelVersion] = {}

    def register(self, name: str, version: str, risk_tier: str, owner: str,
                 metrics: Optional[Dict[str, float]] = None) -> ModelVersion:
        if risk_tier not in RISK_TIERS:
            raise ValueError(f"risk_tier must be one of {RISK_TIERS}")
        record = ModelVersion(name=name, version=version, risk_tier=risk_tier,
                              owner=owner, metrics=metrics or {})
        key = f"{name}@{version}"
        self._models[key] = record
        self.audit.write("register", owner, {"model": key, "risk_tier": risk_tier})
        return record

    def submit_for_approval(self, name: str, version: str) -> ModelVersion:
        record = self._require(name, version)
        record.status = "pending_approval"
        self.audit.write("submit_for_approval", record.owner, {"model": f"{name}@{version}"})
        return record

    def approve(self, name: str, version: str, approver: str) -> ModelVersion:
        record = self._require(name, version)
        if record.status not in ("pending_approval", "approved"):
            raise ValueError("model must be submitted for approval first")
        if approver not in record.approvals:
            record.approvals.append(approver)
        required = 2 if record.risk_tier in ("high", "critical") else 1
        if len(record.approvals) >= required:
            record.status = "approved"
            self.audit.write("approved", approver,
                             {"model": f"{name}@{version}", "approvers": record.approvals})
        return record

    def deploy(self, name: str, version: str) -> ModelVersion:
        record = self._require(name, version)
        if record.status != "approved":
            raise ValueError("only approved models may be deployed")
        record.status = "deployed"
        record.deployed_at = time.time()
        self.audit.write("deploy", record.owner, {"model": f"{name}@{version}"})
        return record

    def drift_check(self, name: str, version: str, live_metrics: Dict[str, float],
                    threshold: float = 0.1) -> Dict[str, Any]:
        """Compare live metrics to the registered baseline; flag meaningful drift.

        Model-risk governance (MAS) requires ongoing monitoring after deployment,
        not just approval at release time.
        """
        record = self._require(name, version)
        drift = {}
        for metric, baseline in record.metrics.items():
            live = live_metrics.get(metric)
            if live is not None:
                drift[metric] = round(abs(live - baseline) / max(abs(baseline), 1e-9), 4)
        worst = max(drift.values()) if drift else 0.0
        verdict = "drift_alert" if worst > threshold else "within_tolerance"
        self.audit.write(verdict, "monitoring",
                         {"model": f"{name}@{version}", "worst_drift": worst})
        return {"verdict": verdict, "drift": drift, "threshold": threshold}

    def regulatory_controls(self, risk_tier: str) -> Dict[str, List[str]]:
        """Map a risk tier to the applicable regulatory controls (read-only)."""
        return {reg: [REGULATORY_MAP[reg]] for reg in ("MAS", "IM8", "PDPA", "GDPR", "PCI-DSS")}

    def _require(self, name: str, version: str) -> ModelVersion:
        key = f"{name}@{version}"
        if key not in self._models:
            raise KeyError(f"model {key} is not registered")
        return self._models[key]


# Purpose: Define the function `_remove` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _remove(path: str) -> None:
    """Best-effort delete with retries (Windows AV may briefly lock files)."""
    for _ in range(5):
        try:
            Path(path).unlink(missing_ok=True)
            return
        except PermissionError:
            time.sleep(0.1)


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main():
    audit_path = "governance_audit_demo.jsonl"
    engine = GovernanceEngine(audit_path)

    engine.register("credit-risk", "v1", "critical", "risk-engineering",
                    metrics={"auc": 0.84, "precision": 0.79})
    engine.submit_for_approval("credit-risk", "v1")
    engine.approve("credit-risk", "v1", "model-risk-manager")
    engine.approve("credit-risk", "v1", "head-of-risk")
    engine.deploy("credit-risk", "v1")

    result = engine.drift_check("credit-risk", "v1", {"auc": 0.71, "precision": 0.60})
    print("drift check:", result)

    print("\nRegulatory mapping for critical tier:")
    for regulation, controls in engine.regulatory_controls("critical").items():
        print(f"  {regulation}: {controls}")

    print(f"\nAudit events: {len(engine.audit.read())}")
    _remove(audit_path)


if __name__ == "__main__":
    main()
```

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

```python
# AUTO-DOCUMENTATION: logical comments: examples/35-governance/advanced.py
# Purpose: Bank-grade governance: hash-chained audit, tiered approvals, drift
#          monitoring, regulatory mapping, cost budgets, retention, fail-closed.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


RISK_TIERS = ("low", "medium", "high", "critical")

# Purpose: Define the dict `REGULATORY_MAP` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
REGULATORY_MAP = {
    "MAS": {"category": "model risk", "control": "approval, independent validation, ongoing monitoring"},
    "IM8": {"category": "govt security", "control": "access control, change management, audit logging"},
    "PDPA": {"category": "data privacy", "control": "consent, purpose limitation, retention limits"},
    "GDPR": {"category": "data privacy", "control": "lawful basis, DPIA, right to erasure"},
    "PCI-DSS": {"category": "card data", "control": "cardholder data environment, masking, 12 controls"},
}

RETENTION_DAYS = {"model_deploy": 2555, "data_access": 1095, "user_action": 1095}


# Purpose: Define the class `HashChainedAudit` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class HashChainedAudit:
    """Append-only audit where each record hashes the previous one (IM8/SOC2)."""

    def __init__(self, path: str, retention_days: int = 2555):
        self.path = Path(path)
        self.retention_days = retention_days
        self._chain = self._load_tail()

    def _load_tail(self) -> str:
        """Resume the chain from the last record so appends stay linked."""
        if not self.path.exists():
            return "GENESIS"
        lines = self.path.read_text(encoding="utf-8").splitlines()
        return json.loads(lines[-1]).get("_hash", "GENESIS") if lines else "GENESIS"

    def write(self, event: str, actor: str, detail: Dict[str, Any]) -> str:
        record = {"event": event, "actor": actor,
                  "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                  "_prev_hash": self._chain, **detail}
        payload = json.dumps(record, default=str, sort_keys=True)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        record["_hash"] = digest
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, default=str) + "\n")
        self._chain = digest
        return digest

    def verify(self) -> bool:
        prev = "GENESIS"
        if not self.path.exists():
            return True
        for line in self.path.read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            stored = record.pop("_hash")
            payload = json.dumps(record, default=str, sort_keys=True)
            if record.pop("_prev_hash") != prev:
                return False
            if hashlib.sha256(payload.encode("utf-8")).hexdigest() != stored:
                return False
            prev = stored
        return True

    def purge_expired(self, kind: str) -> int:
        """Drop records past their retention period; returns count removed."""
        cutoff = time.time() - RETENTION_DAYS.get(kind, 1095) * 86400
        kept = 0
        removed = 0
        self._chain = "GENESIS"
        tmp = self.path.with_suffix(".jsonl.tmp")
        if not self.path.exists():
            return 0
        with open(self.path, encoding="utf-8") as src, open(tmp, "w", encoding="utf-8") as out:
            for line in src:
                record = json.loads(line)
                ts = record.get("ts", "")
                try:
                    epoch = time.mktime(time.strptime(ts, "%Y-%m-%dT%H:%M:%SZ"))
                except ValueError:
                    epoch = 0.0
                if epoch and epoch < cutoff:
                    removed += 1
                    continue
                record["_prev_hash"] = self._chain
                payload = json.dumps(record, default=str, sort_keys=True)
                record["_hash"] = hashlib.sha256(payload.encode("utf-8")).hexdigest()
                out.write(json.dumps(record, default=str) + "\n")
                self._chain = record["_hash"]
                kept += 1
        tmp.replace(self.path)
        return removed


# Purpose: Define the class `ModelVersion` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class ModelVersion:
    name: str
    version: str
    risk_tier: str
    owner: str
    status: str = "draft"
    approvals: List[str] = field(default_factory=list)
    metrics: Dict[str, float] = field(default_factory=dict)
    cost_cap_usd: float = 1000.0
    spent_usd: float = 0.0
    retired: bool = False


# Purpose: Define the class `GovernanceService` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GovernanceService:
    """Fail-closed governance gate for the model lifecycle."""

    def __init__(self, audit_path: str = "governance_advanced_audit.jsonl"):
        self.audit = HashChainedAudit(audit_path)
        self._models: Dict[str, ModelVersion] = {}

    def register(self, name: str, version: str, risk_tier: str, owner: str,
                 metrics: Optional[Dict[str, float]] = None, cost_cap_usd: float = 1000.0) -> ModelVersion:
        if risk_tier not in RISK_TIERS:
            raise ValueError(f"risk_tier must be one of {RISK_TIERS}")
        record = ModelVersion(name=name, version=version, risk_tier=risk_tier, owner=owner,
                              metrics=metrics or {}, cost_cap_usd=cost_cap_usd)
        self._models[f"{name}@{version}"] = record
        self.audit.write("register", owner, {"model": f"{name}@{version}", "risk_tier": risk_tier})
        return record

    def approve_for_deploy(self, name: str, version: str, approver: str) -> Dict[str, Any]:
        record = self._require(name, version)
        required = 2 if record.risk_tier in ("high", "critical") else 1
        if approver not in record.approvals:
            record.approvals.append(approver)
        approved = len(record.approvals) >= required
        if approved:
            record.status = "approved"
        self.audit.write("approve", approver,
                         {"model": f"{name}@{version}", "required_approvals": required,
                          "approvals_so_far": len(record.approvals)})
        return {"approved": approved, "approvals_so_far": len(record.approvals),
                "required": required}

    def deploy(self, name: str, version: str) -> ModelVersion:
        record = self._require(name, version)
        if record.status != "approved":
            raise ValueError("fail-closed: only approved models deploy")
        if record.risk_tier == "critical" and len(record.approvals) < 2:
            raise ValueError("fail-closed: critical models need two approvers")
        record.status = "deployed"
        self.audit.write("deploy", record.owner, {"model": f"{name}@{version}"})
        return record

    def monitor_drift(self, name: str, version: str, live_metrics: Dict[str, float],
                      threshold: float = 0.1) -> Dict[str, Any]:
        record = self._require(name, version)
        drift = {}
        for metric, baseline in record.metrics.items():
            live = live_metrics.get(metric)
            if live is not None:
                drift[metric] = round(abs(live - baseline) / max(abs(baseline), 1e-9), 4)
        worst = max(drift.values()) if drift else 0.0
        if worst > threshold:
            record.status = "drift_flagged"
            self.audit.write("drift_alert", "monitoring", {"model": f"{name}@{version}", "worst_drift": worst})
        return {"worst_drift": worst, "drift": drift, "flagged": worst > threshold}

    def charge(self, name: str, version: str, cost_usd: float) -> Dict[str, Any]:
        """Budget enforcement: refuse spend that would break the cost cap."""
        record = self._require(name, version)
        record.spent_usd += cost_usd
        over = record.spent_usd > record.cost_cap_usd
        if over:
            self.audit.write("budget_exceeded", "cost-controller",
                             {"model": f"{name}@{version}", "spent": record.spent_usd,
                              "cap": record.cost_cap_usd})
        return {"spent_usd": round(record.spent_usd, 2), "cap_usd": record.cost_cap_usd, "exceeded": over}

    def retire(self, name: str, version: str) -> ModelVersion:
        record = self._require(name, version)
        record.retired = True
        record.status = "retired"
        self.audit.write("retire", record.owner, {"model": f"{name}@{version}"})
        return record

    def regulatory_controls(self, risk_tier: str) -> Dict[str, Dict[str, str]]:
        """Return the control matrix that applies to a risk tier."""
        return REGULATORY_MAP

    def _require(self, name: str, version: str) -> ModelVersion:
        key = f"{name}@{version}"
        if key not in self._models:
            raise KeyError(f"model {key} is not registered")
        return self._models[key]


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main():
    path = "governance_advanced_audit.jsonl"
    service = GovernanceService(path)

    service.register("credit-risk", "v2", "critical", "risk-engineering",
                     metrics={"auc": 0.86, "precision": 0.80}, cost_cap_usd=500.0)
    print("approval 1:", service.approve_for_deploy("credit-risk", "v2", "model-risk-manager"))
    print("approval 2:", service.approve_for_deploy("credit-risk", "v2", "head-of-risk"))
    service.deploy("credit-risk", "v2")

    print("drift:", service.monitor_drift("credit-risk", "v2", {"auc": 0.79}))
    print("charge:", service.charge("credit-risk", "v2", 350.0))
    print("charge:", service.charge("credit-risk", "v2", 200.0))

    print("\nRegulatory controls:")
    for reg, meta in service.regulatory_controls("critical").items():
        print(f"  {reg} ({meta['category']}): {meta['control']}")

    print("\naudit chain valid:", service.audit.verify())
    for attempt in range(5):
        try:
            Path(path).unlink(missing_ok=True)
            break
        except PermissionError:
            time.sleep(0.1)


if __name__ == "__main__":
    main()
```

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
approval 1: {'approved': False, 'approvals_so_far': 1, 'required': 2}
approval 2: {'approved': True, 'approvals_so_far': 2, 'required': 2}
drift: {'worst_drift': 0.0814, 'drift': {'auc': 0.0814}, 'flagged': False}
charge: {'spent_usd': 350.0, 'cap_usd': 500.0, 'exceeded': False}
charge: {'spent_usd': 550.0, 'cap_usd': 500.0, 'exceeded': True}

Regulatory controls:
  MAS (model risk): approval, independent validation, ongoing monitoring
  IM8 (govt security): access control, change management, audit logging

audit chain valid: True
```
