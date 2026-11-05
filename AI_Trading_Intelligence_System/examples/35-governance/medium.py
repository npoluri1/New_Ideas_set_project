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
