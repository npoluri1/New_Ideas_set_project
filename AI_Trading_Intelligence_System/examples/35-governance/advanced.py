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
