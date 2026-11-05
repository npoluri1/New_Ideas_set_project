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
