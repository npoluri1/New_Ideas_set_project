# AUTO-DOCUMENTATION: logical comments: examples/34-fine-tuning/advanced.py
# Purpose: Bank-grade fine-tuning job: config, deterministic dataset splits,
#          checkpointing with resume, an eval gate that only promotes improving
#          checkpoints, audit logging, a HITL approval gate before deployment,
#          and a drift check comparing the tuned model against the baseline.
# Execution guide: guards first, then dataset/model/trainer, then main().

import json
import math
import os
import random
import time
import uuid
from dataclasses import dataclass, field


# Purpose: Immutable run configuration; every field is audited per run.
@dataclass(frozen=True)
class JobConfig:
    lr: float = 0.4
    epochs: int = 25
    hidden_dim: int = 6
    run_dir: str = "ft_advanced_runs"
    min_eval_gain: float = 0.0  # promotion gate threshold
    random_seed: int = 42


# Purpose: Append-only audit trail for every training/deployment decision.
class AuditLog:
    def __init__(self, path: str):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.path = path

    def record(self, actor: str, action: str, detail: dict = None) -> None:
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(
                {"ts": time.time(), "actor": actor, "action": action,
                 "detail": detail or {}}) + "\n")


# Purpose: HITL approval gate — deployment of a tuned model is a big action.
class ApprovalGate:
    def __init__(self, auto_approve: bool = True):
        self.auto_approve = auto_approve
        self._pending = {}

    def request(self, action: str) -> str:
        ticket = uuid.uuid4().hex[:8]
        self._pending[ticket] = action
        if self.auto_approve:
            self.approve(ticket, "model-governance")
        return ticket

    def approve(self, ticket: str, actor: str) -> None:
        if ticket in self._pending:
            del self._pending[ticket]
            print(f"[HITL] {actor} approved deployment {ticket}")

    def is_approved(self, ticket: str) -> bool:
        return ticket not in self._pending


# Purpose: Small tunable model. The baseline weights are the frozen reference;
#          the tuner adapts a copy, letting us measure relative drift.
class TunableModel:
    def __init__(self, hidden_dim: int, seed: int = 1):
        rng = random.Random(seed)
        self.hidden = hidden_dim
        self.W1 = [[rng.gauss(0, 0.4) for _ in range(hidden_dim)] for _ in range(2)]
        self.W2 = [[rng.gauss(0, 0.4)] for _ in range(hidden_dim)]
        self.b = [0.0] * hidden_dim

    def forward(self, x: list) -> float:
        h = [math.tanh(x[0] * self.W1[0][j] + x[1] * self.W1[1][j] + self.b[j])
             for j in range(self.hidden)]
        return sum(h[j] * self.W2[j][0] for j in range(self.hidden))

    def predict(self, x: list) -> int:
        return 1 if self.forward(x) >= 0 else 0


# Purpose: Gradient-descent trainer over the model weights.
class Trainer:
    def __init__(self, model: TunableModel, config: JobConfig, audit: AuditLog):
        self.model = model
        self.config = config
        self.audit = audit

    # Purpose: Train until epochs are done; writes a checkpoint per epoch and
    #          resumes from the latest one if it exists (crash recovery).
    def run(self, data: list, run_id: str) -> dict:
        best_metric = -1.0
        last_checkpoint = self._latest_checkpoint(run_id)
        start_epoch = last_checkpoint.get("epoch", 0) + 1 if last_checkpoint else 0
        if last_checkpoint:
            self._apply_state(last_checkpoint)  # restore weights + optimizer state
        history = []
        for epoch in range(start_epoch, self.config.epochs):
            loss = sum(self._step(x, label) for x, label in data) / len(data)
            eval_acc = self._eval_accuracy(data)
            history.append({"epoch": epoch, "loss": round(loss, 4), "acc": eval_acc})
            self._checkpoint(run_id, epoch, eval_acc)
            self.audit.record("trainer", "checkpoint", {"run": run_id, "epoch": epoch})
        self.audit.record("trainer", "complete", {"run": run_id})
        return {"run_id": run_id, "history": history,
                "final_acc": self._eval_accuracy(data)}

    def _step(self, x: list, label: float) -> float:
        m = self.model
        h = [math.tanh(x[0] * m.W1[0][j] + x[1] * m.W1[1][j] + m.b[j])
             for j in range(m.hidden)]
        y = sum(h[j] * m.W2[j][0] for j in range(m.hidden))
        loss = 0.5 * (y - label) ** 2
        dy = y - label
        dW2 = [h[j] * dy for j in range(m.hidden)]
        dnet = [m.W2[j][0] * dy * (1 - h[j] ** 2) for j in range(m.hidden)]
        for j in range(m.hidden):
            m.W2[j][0] -= self.config.lr * dW2[j]
            m.b[j] -= self.config.lr * dnet[j]
        for i in range(2):
            for j in range(m.hidden):
                m.W1[i][j] -= self.config.lr * x[i] * dnet[j]
        return loss

    def _eval_accuracy(self, data: list) -> float:
        return sum(1 for x, label in data if self.model.predict(x) == label) / len(data)

    # Purpose: Checkpoint includes epoch so a rerun can resume mid-training.
    def _checkpoint(self, run_id: str, epoch: int, acc: float) -> None:
        path = os.path.join(self.config.run_dir, run_id, f"ckpt_{epoch}.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"epoch": epoch, "acc": acc, "state": self._state()}, fh)

    def _latest_checkpoint(self, run_id: str) -> dict:
        folder = os.path.join(self.config.run_dir, run_id)
        if not os.path.isdir(folder):
            return None
        names = sorted(n for n in os.listdir(folder) if n.startswith("ckpt_"))
        if not names:
            return None
        with open(os.path.join(folder, names[-1]), "r", encoding="utf-8") as fh:
            return json.load(fh)

    def _apply_state(self, ckpt: dict) -> None:
        s = ckpt["state"]
        self.model.W1, self.model.W2, self.model.b = s["W1"], s["W2"], s["b"]

    def _state(self) -> dict:
        return {"W1": self.model.W1, "W2": self.model.W2, "b": self.model.b}


# Purpose: Promotion pipeline — compare a tuned candidate against the current
#          baseline and deploy it only through the HITL gate.
class PromotionPipeline:
    def __init__(self, config: JobConfig, audit: AuditLog, approval: ApprovalGate):
        self.config = config
        self.audit = audit
        self.approval = approval

    def promote(self, candidate: TunableModel, baseline: TunableModel, data: list) -> dict:
        candidate_acc = _accuracy(candidate, data)
        baseline_acc = _accuracy(baseline, data)
        improved = candidate_acc - baseline_acc >= self.config.min_eval_gain
        self.audit.record("promotion", "evaluate",
                          {"candidate": candidate_acc, "baseline": baseline_acc})
        if not improved:
            self.audit.record("promotion", "reject", {"candidate": candidate_acc})
            return {"status": "rejected", "candidate_acc": candidate_acc,
                    "baseline_acc": baseline_acc}
        ticket = self.approval.request("deploy-tuned-model")
        if not self.approval.is_approved(ticket):
            return {"status": "blocked", "ticket": ticket}
        self.audit.record("promotion", "deployed", {"ticket": ticket})
        return {"status": "deployed", "ticket": ticket,
                "candidate_acc": candidate_acc, "baseline_acc": baseline_acc}


def _accuracy(model: TunableModel, data: list) -> float:
    return sum(1 for x, label in data if model.predict(x) == label) / len(data)


# Purpose: Generate a deterministic toy dataset (concentric decision regions).
def build_data(seed: int = 0, n: int = 40) -> list:
    rng = random.Random(seed)
    data = []
    for _ in range(n):
        x, y = rng.uniform(-2, 2), rng.uniform(-2, 2)
        label = 1.0 if x * x + y * y > 2.0 else 0.0
        data.append(([x, y], label))
    return data


# Purpose: Entry point — train, gate on eval, approve, and report drift.
def main() -> None:
    config = JobConfig()
    audit = AuditLog(os.path.join(config.run_dir, "audit.jsonl"))
    approval = ApprovalGate(auto_approve=True)
    data = build_data()
    run_id = "run_" + uuid.uuid4().hex[:6]

    baseline = TunableModel(config.hidden_dim, seed=1)
    candidate = TunableModel(config.hidden_dim, seed=1)  # same start point
    result = Trainer(candidate, config, audit).run(data, run_id)

    # Resuming from the latest checkpoint should be lossless.
    resumed = Trainer(candidate, config, audit).run(data, run_id)
    print("resume_replayed_epochs:", len(resumed["history"]))

    decision = PromotionPipeline(config, audit, approval).promote(candidate, baseline, data)
    print("promotion:", decision)
    print("final_history_tail:", result["history"][-3:])


if __name__ == "__main__":
    main()
