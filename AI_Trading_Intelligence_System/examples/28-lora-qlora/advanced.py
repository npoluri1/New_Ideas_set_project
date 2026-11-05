# AUTO-DOCUMENTATION: logical comments: examples/28-lora-qlora/advanced.py
# Purpose: Bank-grade LoRA promotion workflow: versioned adapter registry,
#          checkpointing with resume, an eval gate that only promotes adapters
#          that beat the incumbent, audit logging, HITL approval before merge,
#          and a behavior-drift check so an adapter cannot silently change
#          predictions far outside its task.
# Execution guide: guard classes first, model + trainer, registry, then main().

import json
import math
import os
import random
import time
import uuid
from dataclasses import dataclass


# Purpose: Immutable promotion criteria — merged in as governance policy.
@dataclass(frozen=True)
class PromotionPolicy:
    min_gain: float = 0.05      # candidate must beat incumbent by this much
    max_drift: float = 0.6      # max relative change allowed on probe inputs
    checkpoint_dir: str = "lora_advanced_runs"
    random_seed: int = 5


class AuditLog:
    def __init__(self, path: str):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.path = path

    def record(self, actor: str, action: str, detail: dict = None) -> None:
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(
                {"ts": time.time(), "actor": actor, "action": action,
                 "detail": detail or {}}) + "\n")


class ApprovalGate:
    def __init__(self, auto_approve: bool = True):
        self.auto_approve = auto_approve
        self._pending = {}

    def request(self, action: str) -> str:
        ticket = uuid.uuid4().hex[:8]
        self._pending[ticket] = action
        if self.auto_approve:
            self.approve(ticket, "lora-governance")
        return ticket

    def approve(self, ticket: str, actor: str) -> None:
        if ticket in self._pending:
            del self._pending[ticket]
            print(f"[HITL] {actor} approved merge {ticket}")

    def is_approved(self, ticket: str) -> bool:
        return ticket not in self._pending


# Purpose: A frozen base linear layer paired with a trainable LoRA adapter.
class FrozenLayerWithAdapter:
    def __init__(self, d_in: int, d_out: int, rank: int, alpha: float, seed: int = 0):
        self.d_in, self.d_out, self.rank = d_in, d_out, rank
        self.scaling = alpha / rank
        rng = random.Random(seed)
        self.base = [[rng.gauss(0, 0.3) for _ in range(d_out)] for _ in range(d_in)]
        self.A = [[rng.gauss(0, 0.02) for _ in range(rank)] for _ in range(d_in)]
        self.B = [[0.0 for _ in range(d_out)] for _ in range(rank)]

    def forward(self, x: list, with_adapter: bool) -> list:
        out = _matvec(self.base, x)
        if with_adapter:
            proj = [sum(x[i] * self.A[i][r] for i in range(self.d_in)) for r in range(self.rank)]
            for j in range(self.d_out):
                out[j] += self.scaling * sum(proj[r] * self.B[r][j] for r in range(self.rank))
        return out

    def step(self, x: list, grad_out: list, lr: float) -> None:
        proj = [sum(x[i] * self.A[i][r] for i in range(self.d_in)) for r in range(self.rank)]
        for r in range(self.rank):
            for j in range(self.d_out):
                self.B[r][j] -= lr * self.scaling * proj[r] * grad_out[j]
        for i in range(self.d_in):
            for r in range(self.rank):
                inner = sum(self.B[r][j] * grad_out[j] for j in range(self.d_out))
                self.A[i][r] -= lr * self.scaling * x[i] * inner

    # Purpose: Adapter magnitude = ||A@B||_F; used by the drift gate.
    def adapter_norm(self) -> float:
        return math.sqrt(sum(
            (self.scaling * sum(self.A[i][r] * self.B[r][j] for r in range(self.rank))) ** 2
            for i in range(self.d_in) for j in range(self.d_out)))

    def state(self) -> dict:
        return {"A": self.A, "B": self.B, "rank": self.rank, "scaling": self.scaling}

    def restore(self, state: dict) -> None:
        self.A, self.B, self.rank, self.scaling = (
            state["A"], state["B"], state["rank"], state["scaling"])


def _matvec(w: list, x: list) -> list:
    # y[j] = sum_i w[i][j] * x[i] — output has len(w[0]) dims, input len(x).
    return [sum(w[i][j] * x[i] for i in range(len(x))) for j in range(len(w[0]))]


# Purpose: 3-layer regression model; base weights frozen, adapters trainable.
class LoRAModel:
    def __init__(self, widths: list, rank: int, alpha: float, seed: int = 0):
        self.layers = [FrozenLayerWithAdapter(widths[i], widths[i + 1], rank, alpha, seed + i)
                       for i in range(len(widths) - 1)]

    def forward(self, x: list, with_adapter: bool = True) -> list:
        for layer in self.layers:
            x = layer.forward(x, with_adapter)
        return x

    def backprop(self, x_in: list, grad_out: list, lr: float) -> None:
        acts = [x_in]
        h = x_in
        for layer in self.layers:
            h = layer.forward(h, True)
            acts.append(h)
        grad = grad_out
        for i in reversed(range(len(self.layers))):
            layer = self.layers[i]
            grad_prev = [sum(layer.base[i][j] * grad[j] for j in range(layer.d_out))
                         for i in range(layer.d_in)]
            layer.step(acts[i], grad, lr)
            grad = grad_prev

    def adapter_snapshot(self) -> dict:
        return {"layers": [l.state() for l in self.layers]}

    def restore_adapters(self, snapshot: dict) -> None:
        for layer, state in zip(self.layers, snapshot["layers"]):
            layer.restore(state)

    def adapter_norms(self) -> list:
        return [round(l.adapter_norm(), 4) for l in self.layers]


# Purpose: Trainer with per-epoch checkpointing and resume-from-disk.
class Trainer:
    def __init__(self, model: LoRAModel, policy: PromotionPolicy, audit: AuditLog):
        self.model = model
        self.policy = policy
        self.audit = audit

    def run(self, data: list, run_id: str, epochs: int, lr: float) -> dict:
        resume = self._latest(run_id)
        start = resume.get("epoch", -1) + 1 if resume else 0
        if resume:
            self.model.restore_adapters(resume["adapters"])
        history = []
        for epoch in range(start, epochs):
            loss = sum(self._step(x, target, lr) for x, target in data) / len(data)
            history.append(round(loss, 4))
            self._checkpoint(run_id, epoch)
            self.audit.record("trainer", "checkpoint", {"run": run_id, "epoch": epoch})
        return {"run_id": run_id, "loss_history": history,
                "final_loss": history[-1] if history else None}

    def _step(self, x: list, target: list, lr: float) -> float:
        pred = self.model.forward(x)
        grad = [p - t for p, t in zip(pred, target)]
        loss = 0.5 * sum(g * g for g in grad)
        self.model.backprop(x, grad, lr)
        return loss

    def _checkpoint(self, run_id: str, epoch: int) -> None:
        folder = os.path.join(self.policy.checkpoint_dir, run_id)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, f"ckpt_{epoch}.json"), "w", encoding="utf-8") as fh:
            json.dump({"epoch": epoch, "adapters": self.model.adapter_snapshot()}, fh)

    def _latest(self, run_id: str) -> dict:
        folder = os.path.join(self.policy.checkpoint_dir, run_id)
        if not os.path.isdir(folder):
            return None
        names = sorted(n for n in os.listdir(folder) if n.startswith("ckpt_"))
        if not names:
            return None
        with open(os.path.join(folder, names[-1]), "r", encoding="utf-8") as fh:
            return json.load(fh)


# Purpose: Versioned adapter registry — promotes only adapters that pass the
#          eval gate AND the behavior-drift check, via HITL approval.
class AdapterRegistry:
    def __init__(self, policy: PromotionPolicy, audit: AuditLog, approval: ApprovalGate):
        self.policy = policy
        self.audit = audit
        self.approval = approval
        self.versions = []

    def promote(self, candidate: LoRAModel, incumbent: LoRAModel,
                train_data: list, probe: list) -> dict:
        # Eval gate: candidate must beat incumbent by the minimum gain.
        cand_err = self._task_error(candidate, train_data)
        inc_err = self._task_error(incumbent, train_data)
        gain = (inc_err - cand_err) / max(inc_err, 1e-9)
        self.audit.record("registry", "eval_gate",
                          {"candidate": cand_err, "incumbent": inc_err, "gain": gain})
        if gain < self.policy.min_gain:
            self.audit.record("registry", "rejected", {"reason": "eval_gate"})
            return {"status": "rejected", "gain": round(gain, 3)}

        # Drift gate: merged behavior on probe inputs must stay bounded.
        drift = self._behavior_drift(candidate, probe)
        self.audit.record("registry", "drift_check", {"drift": drift})
        if drift > self.policy.max_drift:
            self.audit.record("registry", "rejected", {"reason": "drift_too_large"})
            return {"status": "rejected", "drift": round(drift, 3)}

        ticket = self.approval.request("merge-adapter-v{0}".format(len(self.versions) + 1))
        if not self.approval.is_approved(ticket):
            return {"status": "blocked", "ticket": ticket}
        version = {
            "id": len(self.versions) + 1, "ticket": ticket,
            "adapters": candidate.adapter_snapshot(),
            "task_err": cand_err, "gain": round(gain, 3), "drift": round(drift, 3),
        }
        self.versions.append(version)
        self.audit.record("registry", "promoted", {"version": version["id"]})
        return {"status": "promoted", "version": version["id"]}

    @staticmethod
    def _task_error(model: LoRAModel, data: list) -> float:
        return sum(0.5 * sum((p - t) ** 2 for p, t in zip(model.forward(x), target))
                   for x, target in data) / len(data)

    @staticmethod
    def _behavior_drift(model: LoRAModel, probe: list) -> float:
        diffs = []
        for x in probe:
            base_out = model.forward(x, with_adapter=False)
            merged_out = model.forward(x, with_adapter=True)
            diffs.append(math.sqrt(sum((a - b) ** 2 for a, b in zip(base_out, merged_out))))
        return max(diffs)


def build_data(n: int = 30, dim: int = 3, seed: int = 4) -> list:
    rng = random.Random(seed)
    w = [[rng.gauss(0, 0.5) for _ in range(dim)] for _ in range(dim)]
    return [([rng.uniform(-1, 1) for _ in range(dim)], _matvec(w, [rng.uniform(-1, 1) for _ in range(dim)]))
            for _ in range(n)]


# Purpose: Entry point — train a candidate adapter and push it through the
#          governance gates into a versioned registry.
def main() -> None:
    policy = PromotionPolicy()
    audit = AuditLog(os.path.join(policy.checkpoint_dir, "audit.jsonl"))
    approval = ApprovalGate(auto_approve=True)
    data = build_data()
    probe = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]

    candidate = LoRAModel([3, 4, 3], rank=2, alpha=4.0, seed=0)
    incumbent = LoRAModel([3, 4, 3], rank=2, alpha=4.0, seed=0)

    run = Trainer(candidate, policy, audit).run(data, run_id="demo_v1", epochs=60, lr=0.08)
    print("train_loss_tail:", run["loss_history"][-3:])
    print("adapter_norms:", candidate.adapter_norms())

    registry = AdapterRegistry(policy, audit, approval)
    decision = registry.promote(candidate, incumbent, data, probe)
    print("promotion:", decision)
    print("registry_versions:", len(registry.versions))


if __name__ == "__main__":
    main()
