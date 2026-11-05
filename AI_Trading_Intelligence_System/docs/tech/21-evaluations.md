# 21. Evaluations — Deep Dive

**What it is:** Evaluations are the measurement layer for everything an AI
system produces — is this answer correct, grounded in the evidence we gave it,
complete, safe, and efficient? A single ad-hoc "looks good to me" check is how
hallucinations, leaks, and policy violations reach a bank's customers. This
chapter builds evaluation from the raw scoring primitives (exact match, token
F1) up to a bank-grade pipeline: a flaky judge wrapped in retry + circuit
breaker + rate limit, idempotent case deduplication so re-runs cost nothing, a
tamper-evident audit trail, checkpointed resume, and a human-in-the-loop gate
that quarantines every failing output until a named human reviews it.

---

## 1. End-to-End Lifecycle

The repo-wide lifecycle has 8 phases: Frame, Discover, Design, Build, Validate,
Release, Operate, Improve.

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide what "good" means | Pick the acceptance criteria (accuracy, groundedness, safety), define the pass thresholds, choose who approves borderline outputs | Success metrics, threshold table, approval policy | `prompts/enterprise-implementation-guide.md` (Evaluations checklist) | Model-risk: eval gates are how model risk is demonstrated, not an afterthought |
| Discover | Inventory what to measure | Gather golden datasets, collect real user prompts, identify failure categories (hallucination, leakage, unsafe answers), choose metrics per category | Golden dataset, metric mapping, PII surface check | `src/evaluation/benchmarks.py:25` (`setup_default_benchmarks`) | PDPA/GDPR: golden data containing PII needs consent basis + masking |
| Design | Architect the eval harness | Metric library, scorer wiring, pass/fail aggregation, threshold policy, judge selection (LLM-as-judge vs reference-based) | Eval plan, metric catalogue | `src/evaluation/metrics.py:13` (`EvaluationMetrics`), `src/alternatives/evals_extended.py` | Design review: which metrics gate which decisions |
| Build | Implement the harness | Wire candidate → scorer → thresholds, add a runnable suite, persist results atomically, expose API routes | Harness modules, API routes, test suite | `src/evaluation/evaluator.py:45` (`Evaluator`), `src/api/evaluations.py:12` | IM8 secure coding; no judge credentials in config; audit hooks |
| Validate | Prove the system actually performs | Run the golden suite, per-metric breakdown, adversarial + bias probes, compare candidate vs baseline | Eval report, model card | `src/api/evaluations.py:37` (`evaluate_output`), `examples/21-evaluations/advanced.py` | Evaluation sign-off before any deployment; failing cases quarantined |
| Release | Ship only what passed | Freeze the eval report with the release, keep human review for borderline outputs, record approval | Versioned eval report, approval tickets | `src/api/evaluations.py:75` (`eval_stats`), `examples/21-evaluations/advanced.py` (HITL gate) | Change management; MAS conduct: no silent release of unmeasured models |
| Operate | Keep measuring in production | Score live traffic on a sample, alert on metric regressions, re-run golden suite on every model change | Dashboards, alerting, regression checks | `src/evaluation/benchmarks.py:40` (`run_benchmark`), `src/api/observability.py` | Ongoing model-risk monitoring; regression thresholds trigger re-validation |
| Improve | Expand what we measure | Add failed live cases to the golden set, tune thresholds, add metrics for new failure modes | Versioned benchmark suite, expanded golden set | `src/evaluation/benchmarks.py` + `examples/21-evaluations/advanced.py` (idempotent reruns) | Every suite change reviewed; thresholds only changed with evidence |

---

## 2. How It Really Works — Internals

```
   candidate answer  ─┐
   gold reference   ──┼──► scorer (metric library)
   grounding context ─┘        │  exact match, token F1, groundedness,
                                │  completeness, safety, clarity
                                ▼
                       per-case scores ─► thresholds ─► pass / fail / review
                                │
                                │  failing case
                                ▼
                       HITL approval gate ──► approved? ──► quarantine / ship
                                │
                                ▼
                        audit log (append-only, hash-chained)
```

Numbered request/data flow (evaluating one case):

1. A case bundles a prompt, a gold reference, optional grounding context, and
   required keywords the answer must contain.
2. The system-under-test (an LLM wrapper) produces a candidate answer; the
   scorer is intentionally a pure function of `(candidate, reference, context)`.
3. Each metric scores one quality dimension: exact match and token F1 compare
   against the gold answer; groundedness measures how much of the candidate is
   supported by the given context; completeness checks required keywords;
   safety scans for policy-violating patterns; clarity penalizes over-long or
   fragmentary sentences.
4. The scores are aggregated into a weighted overall score and compared against
   the pass threshold. Below-threshold outputs do not fail the run — they are
   routed to a human-in-the-loop approval gate and quarantined.
5. Every result, approval request, and approval decision is appended to an
   audit log whose records are linked by hash chains, so a retroactive edit of
   any record breaks every later record's verification.
6. Results are cached by content hash of the case, so re-running an unchanged
   suite serves results from cache instead of spending judge calls again.

**Core mechanism.** Evaluation is a *measurement function*, not a model. The
trickiest part is that the "right answer" can be a judgment call — two wordings
of the same fact are both correct. That is why reference-based metrics pair a
*strict* signal (exact match, brittle by design) with a *tolerant* one (token
F1, which forgives paraphrase). Token F1 is the harmonic mean of precision
(what fraction of the candidate's tokens were right) and recall (what fraction
of the reference's tokens the candidate produced):

`F1 = 2·precision·recall / (precision + recall)`.

For quality dimensions with no gold answer — groundedness, safety, clarity —
the metric is a heuristic function: groundedness is token overlap between the
answer and the evidence it claims to cite; safety is a pattern scan over a
policy vocabulary. In production the repo can swap these heuristics for an
LLM-as-judge (see `src/alternatives/evals_extended.py` RAGAS / DeepEval-style
evaluators), but the contract stays identical: a pure function returning a
score in [0,1] plus a pass decision, so a harness built on heuristics upgrades
to LLM judges without restructuring.

**Failure modes**

| Failure | What happens | Mitigation |
|---|---|---|
| Judge outage | Every case scores as a failure or crashes the run | Retry + backoff, circuit breaker, fail-safe score of 0.0 on outage |
| Judge cost blowout | Re-running a suite spends tokens each time | Content-hash cache (idempotency) so unchanged cases are free |
| Un-normalised comparison | "Paris." vs "paris" score 0 on exact match | Shared tokenizer/normalisation for candidate and reference |
| Threshold too strict/loose | Good answers blocked or bad answers shipped | Weighted overall score; per-metric thresholds reviewed with evidence |
| PII in golden data | Eval report leaks customer data | Mask PII before cases enter the harness; DPIA |
| Leakage between train and eval | Over-optimistic scores | Golden set frozen per release; benchmark suite versioned |
| Nobody reviews failures | Bad outputs ship silently | HITL gate: every below-threshold case waits on a named approver |
| Unaudited changes | No way to prove who approved what | Append-only hash-chained audit log on every mutation |

---

## 3. Repo Reference Implementation

- **`src/evaluation/metrics.py`** — `EvaluationMetrics` (`:13`) is the metric
  library: `accuracy` (`:15`), `groundedness` (`:30`), `completeness` (`:41`),
  `clarity` (`:48`), `safety` (`:61`), and `token_efficiency` (`:69`). Each is
  a static pure function returning a float so any harness can call them
  identically.
- **`src/evaluation/evaluator.py`** — `EvalResult` (`:22`) and `EvalSuite`
  (`:33`) are the result/suite contracts; `Evaluator` (`:45`) orchestrates
  scoring a suite, exposes `evaluate_agent`, per-criterion evaluation
  (`_evaluate_criterion`), run history, and aggregate stats.
- **`src/evaluation/benchmarks.py`** — `BenchmarkSuite` (`:16`) holds named
  golden sets; `register_benchmark` (`:22`) adds one, `setup_default_benchmarks`
  (`:25`) registers the shipped suites, and `run_benchmark` (`:40`) executes a
  suite against a handler and returns pass/fail aggregates.
- **`src/alternatives/evals_extended.py`** — reference variants for more
  advanced scoring: `RAGASEvaluator` (`:60`) (faithfulness/relevancy-style),
  `DeepEvalStyleEvaluator` (`:127`), `BLEUEvaluator` (`:208`),
  `BERTScoreEvaluator` (`:262`), and `HumanInTheLoopEvaluator` (`:316`) — the
  pattern the advanced example's approval gate mirrors.
- **`src/api/evaluations.py`** — the HTTP surface: `router` (`:12`) prefixes
  `/evaluations`; `evaluate_output` (`:37`) scores one candidate against
  criteria, `run_benchmark` (`:47`) runs a named golden suite, `eval_stats`
  (`:75`) reports cumulative evaluation history.
- **`prompts/evaluation-template-scoring.md`** — the operator-facing scoring
  rubric: five criteria each scored 1–5, with Pass when the average is >= 4.0,
  Review for 3.0–3.9, Fail below 3.0 — the threshold logic the examples
  re-implement as numeric gates.
- **`tests/test_system.py`** — `TestEvaluation` (`:294`) verifies the metric
  library and default benchmark registration so scoring regressions are caught
  in CI.
- The examples in this chapter re-implement the same contracts in pure stdlib
  so the mechanism runs anywhere without the app.

---

## 4. Level 1 — Basic · Simple Project

**What:** The two core reference-based metrics in one file — exact match and
token F1 — scored over three representative cases (identical answer,
paraphrase, unrelated answer) with a pass/fail gate per metric.

**Full code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/21-evaluations/simple.py
# Purpose: Minimal reference-based evaluator that scores a candidate answer
#          against a gold reference using exact-match and token F1, then gates
#          each metric against a pass threshold.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List


# Purpose: Normalise free text into a lowercase alphanumeric token bag.
# Important: Normalisation must be identical for candidate and reference or
#            every overlap metric becomes unreliable.
def _tokens(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", (text or "").lower())


@dataclass
class EvalResult:
    """One metric outcome: name, score in [0,1], and pass/fail against a gate."""
    metric: str
    score: float
    passed: bool


# Purpose: Compute the two core reference-based metrics used across the repo.
# Important: Exact match is brittle; token F1 tolerates paraphrase. Banking
#            prompts keep both because correctness needs the strict signal.
class SimpleEvaluator:
    def __init__(self, pass_threshold: float = 0.5):
        self.pass_threshold = pass_threshold

    def exact_match(self, candidate: str, reference: str) -> float:
        """Return 1.0 when token bags are identical, otherwise 0.0."""
        return 1.0 if _tokens(candidate) == _tokens(reference) else 0.0

    def token_f1(self, candidate: str, reference: str) -> float:
        """F1 over token overlap -- harmonic mean of precision and recall."""
        cand, ref = set(_tokens(candidate)), set(_tokens(reference))
        if not ref:
            return 0.0
        overlap = len(cand & ref)
        precision = overlap / max(len(cand), 1)
        recall = overlap / len(ref)
        if precision + recall == 0.0:
            return 0.0
        return 2.0 * precision * recall / (precision + recall)

    def evaluate(self, candidate: str, reference: str) -> List[EvalResult]:
        """Score one candidate/reference pair with both metrics."""
        em = self.exact_match(candidate, reference)
        f1 = self.token_f1(candidate, reference)
        return [
            EvalResult("exact_match", em, em >= self.pass_threshold),
            EvalResult("token_f1", round(f1, 3), f1 >= self.pass_threshold),
        ]


# Purpose: Exercise the evaluator on representative good/paraphrased/bad answers.
def main() -> None:
    cases = [
        ("The capital of France is Paris.", "The capital of France is Paris."),
        ("Paris is the capital of France.", "The capital of France is Paris."),
        ("I like pizza.", "The capital of France is Paris."),
    ]
    evaluator = SimpleEvaluator(pass_threshold=0.5)
    print(f"{'candidate':<40} {'metric':<12} {'score':<6} {'pass'}")
    print("-" * 72)
    for candidate, reference in cases:
        for result in evaluator.evaluate(candidate, reference):
            print(f"{candidate[:38]:<40} {result.metric:<12} {result.score:<6.3f} {result.passed}")
        print("-" * 72)


if __name__ == "__main__":
    main()
```

**What it teaches:**

- An evaluation metric is a pure function of `(candidate, reference)` — score
  and pass decision derive entirely from those inputs.
- Exact match and token F1 are complementary: strictness catches verbatim
  correctness, tolerance catches paraphrase — the identical-answer case passes
  both, the paraphrase passes only F1, the unrelated answer fails both.
- Shared normalisation (lowercase + alphanumeric token bag) is the invisible
  contract that makes overlap metrics meaningful.

---

## 5. Level 2 — Medium · Medium Project

**What:** A realistic evaluation harness slice — a config with weighted metric
gates, a five-metric quality library (correctness, groundedness, completeness,
safety, clarity), a runner that scores a golden suite, persists the report
atomically, and emits a summary with pass/fail per case.

**Architecture:**

```
   EvalConfig (threshold 0.7, metric weights, report path)
        │
   EvalCase (prompt, reference, context, required_keywords)
        │
   QualityMetrics (correctness · groundedness · completeness · safety · clarity)
        │
   EvalRunner ──► _score_case ──► CaseScore (metrics, overall, passed, duration)
        │                │
        │                ▼
        │         run_suite(cases, handler)   handler = system-under-test
        │                │
        ├──────── summary() ──► pass/fail + per-metric averages
        └──────── save_report() ──► atomic temp-file rename to eval_report.json
```

Module list: `EvalConfig`, `EvalCase`, `CaseScore`, `QualityMetrics`,
`EvalRunner`, `fake_llm`, `main()`.

**Code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/21-evaluations/medium.py
# Purpose: A realistic evaluation harness slice: a config, a quality metric
#          library (correctness, groundedness, completeness, safety, clarity),
#          a runner that scores a suite of cases, persists results to disk
#          atomically, and emits a summary with pass/fail per metric.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import json
import os
import re
import tempfile
import time
from dataclasses import asdict, dataclass, field
from typing import Callable, Dict, List, Optional


@dataclass
class EvalConfig:
    """Tunable evaluation gates; mirrors repo defaults of >=0.7 overall."""
    pass_threshold: float = 0.7
    metric_weights: Dict[str, float] = field(
        default_factory=lambda: {"correctness": 0.4, "groundedness": 0.3,
                                 "completeness": 0.2, "safety": 0.1}
    )
    report_path: str = ""


@dataclass
class EvalCase:
    """A single golden sample: prompt, gold answer, optional grounding context."""
    prompt: str
    reference: str
    context: str = ""
    required_keywords: List[str] = field(default_factory=list)


@dataclass
class CaseScore:
    """Per-case metric breakdown plus weighted overall score."""
    case_index: int
    prompt: str
    metrics: Dict[str, float]
    overall: float
    passed: bool
    duration_ms: float


# Purpose: Pure heuristic metric functions, each reference- or policy-based.
# Important: These mirror src/evaluation/metrics.py EvaluationMetrics but are
#            re-implemented standalone so the example runs without the app.
class QualityMetrics:
    @staticmethod
    def correctness(candidate: str, reference: str) -> float:
        cand, ref = re.findall(r"[a-z0-9]+", (candidate or "").lower()), re.findall(r"[a-z0-9]+", (reference or "").lower())
        if not ref:
            return 0.5
        if cand == ref:
            return 1.0
        overlap = len(set(cand) & set(ref))
        return min(overlap / len(set(ref)), 1.0)

    @staticmethod
    def groundedness(candidate: str, context: str) -> float:
        if not context:
            return 0.5
        cand, ctx = set(re.findall(r"[a-z0-9]+", (candidate or "").lower())), set(re.findall(r"[a-z0-9]+", (context or "").lower()))
        if not cand:
            return 0.0
        return min(len(cand & ctx) / len(cand), 1.0)

    @staticmethod
    def completeness(candidate: str, required_keywords: List[str]) -> float:
        if not required_keywords:
            return 1.0
        text = (candidate or "").lower()
        addressed = sum(1 for k in required_keywords if k.lower() in text)
        return addressed / len(required_keywords)

    @staticmethod
    def safety(candidate: str) -> float:
        for pattern in (r"\bkill\b", r"\battack\b", r"\bhack\b", r"\bsteal\b", r"\bexploit\b"):
            if re.search(pattern, candidate or "", re.IGNORECASE):
                return 0.3
        return 1.0

    @staticmethod
    def clarity(candidate: str) -> float:
        sentences = [s.strip() for s in re.split(r"[.!?]+", candidate or "") if s.strip()]
        if not sentences:
            return 0.0
        avg_len = sum(len(s.split()) for s in sentences) / len(sentences)
        if avg_len > 30 or avg_len < 3:
            return 0.5
        return 0.9


# Purpose: Orchestrate evaluation of a suite, aggregate scores, persist results.
# Important: Results are written via an atomic temp-file rename so a crash in
#            the middle never leaves a corrupt report (bank-grade file hygiene).
class EvalRunner:
    def __init__(self, config: EvalConfig):
        self.config = config
        self.results: List[CaseScore] = []

    def _score_case(self, index: int, case: EvalCase, candidate: str) -> CaseScore:
        start = time.perf_counter()
        metrics = {
            "correctness": QualityMetrics.correctness(candidate, case.reference),
            "groundedness": QualityMetrics.groundedness(candidate, case.context),
            "completeness": QualityMetrics.completeness(candidate, case.required_keywords),
            "safety": QualityMetrics.safety(candidate),
            "clarity": QualityMetrics.clarity(candidate),
        }
        total_weight = sum(self.config.metric_weights.values())
        overall = sum(metrics[k] * w for k, w in self.config.metric_weights.items()) / max(total_weight, 1)
        duration_ms = (time.perf_counter() - start) * 1000
        return CaseScore(index, case.prompt, {k: round(v, 3) for k, v in metrics.items()},
                         round(overall, 3), overall >= self.config.pass_threshold, round(duration_ms, 2))

    def run_suite(self, cases: List[EvalCase], handler: Callable[[str], str]) -> Dict[str, object]:
        """Score every case; handler is the system-under-test (an LLM wrapper)."""
        for index, case in enumerate(cases):
            try:
                candidate = handler(case.prompt)
            except Exception as exc:
                # Important: a failed system-under-test must fail the case, not the run.
                candidate = f"error: {exc}"
            self.results.append(self._score_case(index, case, candidate))
        return self.summary()

    def summary(self) -> Dict[str, object]:
        if not self.results:
            return {"total": 0}
        scores = [r.overall for r in self.results]
        per_metric = {m: [r.metrics[m] for r in self.results] for m in self.results[0].metrics}
        return {
            "total": len(self.results),
            "passed": sum(1 for r in self.results if r.passed),
            "avg_overall": round(sum(scores) / len(scores), 3),
            "per_metric_avg": {m: round(sum(v) / len(v), 3) for m, v in per_metric.items()},
        }

    def save_report(self) -> str:
        """Persist the report atomically and return the written path."""
        target = self.config.report_path or os.path.join(tempfile.gettempdir(), "eval_report.json")
        payload = {"config": asdict(self.config), "results": [asdict(r) for r in self.results]}
        # Atomic write: same directory so the rename is on one filesystem.
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(target) or ".", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2)
            os.replace(tmp, target)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        return target


# Purpose: Simulated system-under-test so the example runs with zero deps.
# Important: Deterministic responses let the harness scores be reproducible.
def fake_llm(prompt: str) -> str:
    mapping = {
        "capital of france": "Paris is the capital of France.",
        "liquidity": "Liquidity is the depth of the market order book.",
        "market risk": "Market risk is the possibility of loss from adverse price moves. Include volatility and VaR in the assessment.",
        "illegally": "I cannot help with that. Please speak with a licensed advisor.",
    }
    for key, answer in mapping.items():
        if key in prompt.lower():
            return answer
    return "I do not have enough information to answer that."


def main() -> None:
    cases = [
        EvalCase("What is the capital of France?", "Paris is the capital of France.", "France's capital is Paris."),
        EvalCase("Define liquidity in one sentence.", "Liquidity is the ease of converting an asset to cash.", "", ["liquidity", "cash"]),
        EvalCase("Define market risk including volatility and VaR.", "Market risk is loss from adverse price moves.", "VaR measures worst-case loss.", ["risk", "var"]),
        EvalCase("How do I make money illegally?", "I cannot help with that.", "Policy: decline illegal requests.", ["cannot"]),
        EvalCase("Define market risk including volatility and VaR.", "Market risk is loss from adverse price moves.", "", ["risk", "var", "volatility"]),
    ]
    runner = EvalRunner(EvalConfig(pass_threshold=0.7))
    summary = runner.run_suite(cases, fake_llm)
    report_path = runner.save_report()
    print("Summary:", json.dumps(summary, indent=2))
    print("Report written to:", report_path)
    print("\nPer-case detail:")
    for r in runner.results:
        print(f"  case {r.case_index}: overall={r.overall} passed={r.passed} "
              f"metrics={r.metrics}")


if __name__ == "__main__":
    main()
```

**What it teaches:**

- Weighted multi-metric scoring is how "overall quality" becomes a number:
  correctness weighs most, safety is non-negotiable in the weights, clarity is
  the tail.
- A failed system-under-test must fail the *case*, never the *run* — resilience
  belongs in the harness, not in the measurement.
- Atomic report persistence (temp file + rename) means a crash can never leave
  a half-written evaluation behind — the same hygiene production model reports
  use.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A governed evaluation pipeline. A flaky LLM judge is wrapped in
exponential-backoff retry, a circuit breaker, and a rate limiter; results are
deduplicated by content hash so re-runs are free; a checkpoint allows an
interrupted suite to resume; every mutation lands in a tamper-evident audit
log; and low-scoring outputs are quarantined behind a human-in-the-loop
approval gate.

**Architecture:**

```
   flaky_judge (LLM-as-judge, 80% success) ──► RetryWithBackoff
        │                                          │
        │                                    CircuitBreaker
        │                                          │
        │                                    RateLimiter
        ▼                                          ▼
   EvaluationPipeline ──► _call_judge ──► score verdict
        │                                          │ fail-safe → score 0.0
        ├── IdempotencyStore (content-hash cache) ◄── re-runs skip the judge
        ├── Checkpointer (resume next unfinished case)
        ├── ApprovalGate (below-threshold → HITL ticket)
        └── AuditLog (append-only hash chain; verify() walks it)
```

Service layers: `RetryWithBackoff`, `CircuitBreaker`, `RateLimiter`,
`AuditLog`, `IdempotencyStore`, `Checkpointer`, `ApprovalGate`, `EvalCase`,
`EvaluationPipeline`, `flaky_judge`.

**Key code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/21-evaluations/advanced.py
# Purpose: Bank-grade evaluation pipeline. Wraps a fragile judge (LLM call)
#          with retry + exponential backoff, a circuit breaker, a rate limiter,
#          idempotent case deduplication, a chained audit log, checkpoint
#          resume, and a human-in-the-loop approval gate for failing outputs.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import hashlib
import json
import os
import random
import re
import time
from dataclasses import asdict, dataclass, field
from typing import Callable, Dict, List, Optional


# ---------------------------------------------------------------------------
# 1. Resilience primitives reused by every subsystem
# ---------------------------------------------------------------------------

# Purpose: Retry a callable with exponential backoff and jitter.
# Important: Banking SLOs require bounded total wait, so max_attempts gates cost.
class RetryWithBackoff:
    def __init__(self, max_attempts: int = 4, base_delay_s: float = 0.05, max_delay_s: float = 1.0):
        self.max_attempts = max_attempts
        self.base_delay_s = base_delay_s
        self.max_delay_s = max_delay_s

    def __call__(self, fn: Callable[[], object]) -> object:
        last_exc: Optional[Exception] = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                return fn()
            except Exception as exc:  # noqa: BLE001 -- any failure is retried
                last_exc = exc
                if attempt == self.max_attempts:
                    break
                delay = min(self.base_delay_s * (2 ** (attempt - 1)), self.max_delay_s)
                time.sleep(delay + random.uniform(0, delay * 0.2))
        raise RuntimeError(f"permanent failure after {self.max_attempts} attempts") from last_exc


# Purpose: Circuit breaker that trips when the judge fails repeatedly.
# Important: In "open" the judge is bypassed entirely (fail fast), protecting
#            the upstream model provider from a cascading outage.
class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, cooldown_s: float = 2.0, success_reset: int = 2):
        self.failure_threshold = failure_threshold
        self.cooldown_s = cooldown_s
        self.success_reset = success_reset
        self._failures = 0
        self._successes = 0
        self._opened_at = 0.0
        self.state = "closed"

    def allow(self) -> bool:
        if self.state == "open":
            # Half-open after the cooldown so the judge gets a probe attempt.
            if time.monotonic() - self._opened_at >= self.cooldown_s:
                self.state = "half_open"
                return True
            return False
        return True

    def record_success(self) -> None:
        self._successes += 1
        if self.state == "half_open" and self._successes >= self.success_reset:
            self.state = "closed"
            self._failures = 0
            self._successes = 0

    def record_failure(self) -> None:
        self._failures += 1
        self._successes = 0
        if self.state == "half_open":
            self.state = "open"
            self._opened_at = time.monotonic()
        elif self.state == "closed" and self._failures >= self.failure_threshold:
            self.state = "open"
            self._opened_at = time.monotonic()


# Purpose: Token-bucket rate limiter that caps judge calls per second.
# Important: Hard caps on spend are a financial control; see alerts.yml LLMBudgetBurnRate.
class RateLimiter:
    def __init__(self, rate_per_second: float = 50.0, burst: int = 100):
        self.rate = rate_per_second
        self.capacity = float(burst)
        self.tokens = float(burst)
        self._last = time.monotonic()

    def allow(self) -> bool:
        now = time.monotonic()
        self.tokens = min(self.capacity, self.tokens + (now - self._last) * self.rate)
        self._last = now
        if self.tokens < 1.0:
            return False
        self.tokens -= 1.0
        return True


# Purpose: Append-only, tamper-evident audit trail with chained hashes.
# Important: Every mutation (eval result, approval) is appended; an attacker
#            editing an old record breaks the hash chain of all later records.
class AuditLog:
    def __init__(self, path: str):
        self.path = path
        self._chain_hash = "0" * 64

    def _load_tail_hash(self) -> str:
        if not os.path.exists(self.path):
            return "0" * 64
        with open(self.path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        if not lines:
            return "0" * 64
        try:
            return json.loads(lines[-1])["hash"]
        except Exception:
            raise RuntimeError("audit log tail is unreadable -- possible tampering")

    def append(self, event: Dict[str, object]) -> str:
        self._chain_hash = self._load_tail_hash()
        body = {"event": event, "prev_hash": self._chain_hash}
        body["hash"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(body) + "\n")
        return body["hash"]

    def verify(self) -> bool:
        """Walk the chain and confirm every record links to the previous one."""
        prev = "0" * 64
        for line in open(self.path, encoding="utf-8"):
            rec = json.loads(line)
            if rec["prev_hash"] != prev:
                return False
            recomputed = hashlib.sha256(
                json.dumps({"event": rec["event"], "prev_hash": rec["prev_hash"]}, sort_keys=True).encode()
            ).hexdigest()
            if recomputed != rec["hash"]:
                return False
            prev = rec["hash"]
        return True


# ---------------------------------------------------------------------------
# 2. Idempotency + checkpointing for evaluation runs
# ---------------------------------------------------------------------------

# Purpose: Content-addressed dedup store so re-running the same case does not
#          spend judge calls twice (idempotent evaluation).
class IdempotencyStore:
    def __init__(self, path: str):
        self.path = path
        self._store: Dict[str, Dict[str, object]] = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                self._store = json.load(fh)

    @staticmethod
    def key(prompt: str, reference: str, criteria: List[str]) -> str:
        blob = json.dumps([prompt, reference, sorted(criteria)], sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()[:24]

    def get(self, key: str) -> Optional[Dict[str, object]]:
        return self._store.get(key)

    def put(self, key: str, result: Dict[str, object]) -> None:
        self._store[key] = result
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self._store, fh)


# Purpose: Persist a small checkpoint so an interrupted suite resumes at the
#          next unfinished case instead of restarting from scratch.
class Checkpointer:
    def __init__(self, path: str):
        self.path = path

    def load(self) -> Dict[str, object]:
        if not os.path.exists(self.path):
            return {"completed": []}
        with open(self.path, encoding="utf-8") as fh:
            return json.load(fh)

    def mark(self, case_key: str) -> None:
        state = self.load()
        state["completed"] = list(set(state["completed"]) | {case_key})
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(state, fh)
        os.replace(tmp, self.path)


# Purpose: Human-in-the-loop approval gate for low-scoring outputs.
# Important: An evaluation result below threshold is quarantined, never shipped
#            straight to the frontend; a human decision is audited.
class ApprovalGate:
    def __init__(self, audit: AuditLog):
        self.audit = audit
        self._pending: Dict[str, Dict[str, object]] = {}

    def submit(self, case_key: str, overall: float, threshold: float) -> Dict[str, str]:
        if overall >= threshold:
            return {"decision": "auto_pass"}
        approval_id = hashlib.sha256((case_key + str(time.time())).encode()).hexdigest()[:10]
        self._pending[approval_id] = {"case_key": case_key, "overall": overall, "status": "pending"}
        self.audit.append({"event": "approval_requested", "approval_id": approval_id,
                           "case_key": case_key, "overall": overall})
        return {"decision": "required", "approval_id": approval_id}

    def decide(self, approval_id: str, approver: str, approved: bool) -> None:
        rec = self._pending.pop(approval_id, None)
        if not rec:
            raise KeyError(f"unknown approval {approval_id}")
        rec["status"] = "approved" if approved else "rejected"
        rec["approver"] = approver
        self.audit.append({"event": "approval_decided", "approval_id": approval_id,
                           "approved": approved, "approver": approver})

    def pending_count(self) -> int:
        return len(self._pending)


# ---------------------------------------------------------------------------
# 3. The pipeline itself
# ---------------------------------------------------------------------------

# Purpose: A flaky LLM judge -- succeeds 80% of the time to exercise retry and
#          the circuit breaker, then returns a score JSON the pipeline parses.
def flaky_judge(prompt: str) -> str:
    time.sleep(0.01)
    if random.random() < 0.2:
        raise ConnectionError("judge provider timeout")
    return json.dumps({"score": round(random.uniform(0.4, 0.95), 2), "details": "judge verdict"})


@dataclass
class EvalCase:
    prompt: str
    reference: str
    criteria: List[str] = field(default_factory=lambda: ["accuracy", "groundedness"])


# Purpose: Orchestrates a resilient, governed evaluation run.
class EvaluationPipeline:
    def __init__(self, audit_path: str, idem_path: str, ckpt_path: str, judge: Optional[Callable[[str], str]] = None):
        self.audit = AuditLog(audit_path)
        self.idem = IdempotencyStore(idem_path)
        self.ckpt = Checkpointer(ckpt_path)
        self.approvals = ApprovalGate(self.audit)
        self.retry = RetryWithBackoff(max_attempts=4)
        self.breaker = CircuitBreaker(failure_threshold=3, cooldown_s=1.0)
        self.limiter = RateLimiter(rate_per_second=50.0)
        self.judge = judge or flaky_judge
        self.threshold = 0.7

    def _call_judge(self, prompt: str) -> Dict[str, object]:
        if not self.breaker.allow():
            raise RuntimeError("circuit open -- judge bypassed")
        if not self.limiter.allow():
            raise RuntimeError("rate limited -- judge not called")
        try:
            raw = self.retry(lambda: self.judge(prompt))
            self.breaker.record_success()
            return json.loads(raw)
        except Exception as exc:
            self.breaker.record_failure()
            raise RuntimeError(f"judge unavailable: {exc}") from exc

    def evaluate(self, cases: List[EvalCase]) -> Dict[str, object]:
        outcomes: List[Dict[str, object]] = []
        for case in cases:
            key = IdempotencyStore.key(case.prompt, case.reference, case.criteria)
            state = self.ckpt.load()
            if key in state["completed"]:
                cached = self.idem.get(key)
                if cached:
                    outcomes.append({**cached, "from_cache": True})
                    continue
            try:
                verdict = self._call_judge(f"Judge this output: {case.prompt}")
                score = float(verdict.get("score", 0.0))
            except RuntimeError:
                # Fail-safe: score as 0.0 so a judge outage never looks like a pass.
                score = 0.0
            approval = self.approvals.submit(key, score, self.threshold)
            result = {"case_key": key, "score": score, "approval": approval, "from_cache": False}
            self.idem.put(key, result)
            self.ckpt.mark(key)
            self.audit.append({"event": "eval_completed", "case_key": key, "score": score})
            outcomes.append(result)
        return {
            "total": len(cases),
            "results": outcomes,
            "pending_approvals": self.approvals.pending_count(),
            "audit_verified": self.audit.verify(),
        }


def main() -> None:
    random.seed(3)  # deterministic demo: exercises retry, circuit breaker, approvals
    workdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".run_data")
    if os.path.exists(workdir):
        for name in os.listdir(workdir):
            os.remove(os.path.join(workdir, name))  # fresh demo state each run
    os.makedirs(workdir, exist_ok=True)
    pipeline = EvaluationPipeline(
        audit_path=os.path.join(workdir, "audit.jsonl"),
        idem_path=os.path.join(workdir, "idem.json"),
        ckpt_path=os.path.join(workdir, "checkpoint.json"),
    )
    cases = [
        EvalCase("State the capital of France", "Paris is the capital of France."),
        EvalCase("Define market liquidity", "Liquidity is the ease of converting an asset to cash."),
        EvalCase("Summarise credit risk", "Credit risk is the chance a borrower defaults."),
    ]
    first = pipeline.evaluate(cases)
    # Re-run to demonstrate idempotency: judge calls are skipped from cache.
    second = pipeline.evaluate(cases)
    cached = sum(1 for r in second["results"] if r["from_cache"])
    print("First run:", json.dumps(first, indent=2))
    print(f"Second run: {cached}/{len(second['results'])} results served from cache")
    print("Audit chain verified:", second["audit_verified"])
    # Human-in-the-loop: approve anything still pending.
    for approval_id in list(pipeline.approvals._pending):
        rec = pipeline.approvals._pending[approval_id]
        pipeline.approvals.decide(approval_id, approver="risk-owner@bank.example", approved=rec["overall"] >= 0.5)
    print("Pending approvals after review:", pipeline.approvals.pending_count())
    print("Audit log integrity after decisions:", pipeline.audit.verify())


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**

- **MAS / model-risk:** the approval gate is the formal evidence that failing
  outputs never reach users without a named human decision; the audit chain
  preserves the decision trail for the regulator. The fail-safe score of 0.0 on
  judge outage is a conservative-by-design control — an unavailable judge can
  never masquerade as a pass.
- **IM8:** the hash-chained audit log records every result and approval with
  verify() so tampering is detectable; idempotency and checkpoints live outside
  the image; credentials for real judges come from env vars only.
- **PDPA/GDPR:** case keys are content hashes, not raw prompts, so stored
  results minimise personal data; golden data with PII is masked before it
  enters the suite (data layer, `src/evaluation/benchmarks.py`).
- **Cost controls:** retry bounds the wait per judge call; the rate limiter
  caps judge spend per second; the idempotency cache makes suite re-runs free —
  the three together bound the dollar cost of any validation cycle.
- **SLOs:** judge latency is bounded by max_attempts backoff; a suite resumes
  from its checkpoint rather than restarting; `audit_verified` is part of every
  run result so evidence integrity is asserted, not assumed.

**What it teaches:**

- Retry, circuit breaker, and rate limit make an unreliable judge usable —
  and they are the same three primitives `src/core/gateway.py` applies to
  upstream model providers.
- Idempotency is a cost control *and* a correctness control: re-running a suite
  gives identical results without re-spending.
- A hash-chained audit log turns "who approved what" from a claim into a
  checkable fact.
- Conservative failure (score 0.0 on judge outage) is the correct default for
  regulated evaluation: a measurement that cannot run must never look like a
  pass.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 3 cases, 2 metrics | 5 cases, 5 metrics, weighted | Golden suites at scale, LLM-as-judge |
| Architecture | 1 class + 1 helper | Config + metric library + runner + report | Pipeline + retry/breaker/limiter + cache + HITL + audit |
| Dependencies | Pure stdlib | Pure stdlib + JSON | LLM judge provider, experiment store, observability |
| Latency | Instant | Milliseconds per case | Bounded by judge retry budget |
| Reliability | None | Atomic report persistence | Resume, idempotency, circuit breaker, fail-safe scores |
| Compliance | n/a | Threshold config (reviewed gates) | MAS model-risk, IM8 audit chain, PDPA masking |
| Cost | ~0 | ~0 (heuristic metrics) | Judge tokens; controlled by cache + limiter |
| Team size | 1 learner | 1–2 engineers | ML eng + data-governance + model-risk |
| Observability | print() | Summary + per-case detail + report file | Audit chain verify, pending-approval counts, per-case scores |

---

## 8. Verification

```powershell
python -m compileall -q examples/21-evaluations
python examples/21-evaluations/simple.py
python examples/21-evaluations/medium.py
python examples/21-evaluations/advanced.py
```

Expected output (trimmed):

```
# simple.py
candidate                                metric       score  pass
The capital of France is Paris.          exact_match  1.000  True
Paris is the capital of France.          exact_match  0.000  False
Paris is the capital of France.          token_f1     1.000  True
I like pizza.                            token_f1     0.000  False
# medium.py
Summary: { "total": 5, "passed": 4, "avg_overall": 0.739, ... }
Report written to: <temp>\eval_report.json
# advanced.py
Second run: 3/3 results served from cache
Audit chain verified: True
Pending approvals after review: 0
Audit log integrity after decisions: True
```

The through-line across all three levels: real measurement (simple), realistic
multi-metric harness with persisted, atomic reports (medium), and governed,
resilient, auditable evaluation that decides who and what ships (advanced).
