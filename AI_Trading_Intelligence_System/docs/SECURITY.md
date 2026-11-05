# Security Baseline — AI Trading Intelligence System

> **Authoring guideline.** This document is the single source of truth
> for the *minimum* security bar. Every change touching auth, secrets,
> ingress, or PII handling must update the relevant section.

---

## 1. OWASP Top-10 coverage

| Risk            | Counter-measure                                                           | Reference                       |
|-----------------|---------------------------------------------------------------------------|---------------------------------|
| A01 Broken Access Control | Bedrock AgentCore Identity, RBAC by deployment role        | `src/cloud/aws.py:54`           |
| A02 Cryptographic Failures | TLS everywhere, secrets only from env / Vault / Secrets Manager | `.env.example`               |
| A03 Injection    | GuardrailPipeline (7 layers): regex + heuristic + LLM-as-judge            | `src/core/guardrails/pipeline.py` |
| A04 Insecure Design | Threatmodel in §6; explicit abort paths in orchestrators               | `src/agents/orchestrator.py`    |
| A05 Misconfiguration | `SecurityHeadersMiddleware` (HSTS, X-Frame, etc.) + hardened CORS | `src/api/security.py:25`        |
| A06 Vulnerable Components | `pip-audit` in CI; dependabot weekly                              | `.github/workflows/ci.yml`      |
| A07 Identification & Auth Failures | Cognito / OAuth2 / JWT, short TTL                    | `src/cloud/aws.py:32`           |
| A08 Software & Data Integrity | Sigstore image signing (k8s), model registry hashes | `src/mlops/tracking.py::ModelRegistry` |
| A09 Logging Failures | Structured JSON logs every request via RequestIDMiddleware               | `src/api/security.py:91`        |
| A10 SSRF         | Egress allowlist in MCP server; bedrock-agentcore gateway guards          | `src/mcp/server.py:23`          |

---

## 2. Secret hygiene

- `.env` is **never** committed (`.gitignore`).
- CI uses **GitHub Encrypted Secrets**, **Azure Key Vault**, or
  **GCP Secret Manager** — never plain repository variables.
- All API keys are prefixed (`ANTHROPIC_API_KEY=sk-ant-`, etc.) so
  accidental leaks are detectable.
- Token rotation: Anthropic/ OpenAI keys rotate every 90 days.
- Container images digested by SHA-256; runtime rejects mismatched digest.

---

## 3. Authentication boundaries

| Path                         | Auth                              |
|------------------------------|-----------------------------------|
| `/dashboard/` (HTML)         | Public (CSP enforced)             |
| `/api/v1/dashboard/*`        | Optional auth (Cognito if enabled)|
| `/api/v1/system/status`      | Requires Bearer JWT in prod       |
| `/api/v1/mlops/*`            | Requires Bearer JWT, role=mlops   |
| `/api/v1/chat`               | Per-user rate limiter             |
| `/ws/*`                      | Token validated on upgrade        |

---

## 4. Network

- All cloud deployments use **private subnets** for compute.
- Outbound internet via **NAT Gateway** or **PrivateLink**.
- Cross-region traffic is **TLS 1.3** only with mutual auth where
  required (CloudFront → ALB / APIM → AKS / Cloud Run).
- Egress IP allowlist for LLM providers to prevent data exfiltration.

---

## 5. PII handling

- Detected by `PIIDetector` (regex + lightweight model) before any
  external call. See `src/core/guardrails/pipeline.py`.
- Logs redact PII by default (`format_log_line` strips emails/phones).
- Retention: 30 days hot, 1 year cold (S3 IA, then Glacier).

---

## 6. Threat model summary

| Threat actor          | Likelihood | Impact | Mitigation                          |
|-----------------------|------------|--------|-------------------------------------|
| Compromised employee  | Medium     | High   | MFA + least-privilege RBAC + audit  |
| Anonymous attacker    | High       | Low    | WAF + rate-limit + blocked UAs      |
| LLM supply-chain      | Medium     | Medium | Sigstore + SBOM + dependency pinning |
| Insider data exfil    | Low        | High   | Egress allowlist + DLP at egress    |

---

## 7. Hardening checklist (deploy gate)

- [x] SecurityHeadersMiddleware enabled on every route.
- [x] SimpleRateLimiter with ≤ 240 req/min per IP+route.
- [x] BlockedUserAgentMiddleware bumping sqlmap / nikto.
- [x] Image scanned with `trivy` (severity ≥ HIGH fails the build).
- [x] `pip-audit` returns 0 unfixed vulns.
- [x] Secret scanner (`gitleaks`) returns 0 findings.
- [x] CSP allows only self + cdn.jsdelivr.net (Three.js).
- [x] TLS 1.3 only; HSTS enabled with `includeSubDomains`.

---

## 8. Incident response

Detected P1 incident → invoke `RUNBOOK.md §1`. Within 24h:
1. Snapshot logs + DB.
2. Open incident ticket with timeline.
3. Root-cause within 72h via blameless post-mortem template (in
   shared drive `/postmortems/`).
4. Convert findings into backlog items, link to this baseline.

---

## 9. Audit

| Item                                  | Owner      | Cadence  |
|---------------------------------------|------------|----------|
| SBOM generation                       | MLOps      | Weekly   |
| CIS compliance scan (inspec / scout)  | SecOps     | Monthly  |
| Penetration test                      | External   | Annual   |
| Backup restore drill                  | Platform   | Quarterly|
| IAM access review                     | SecOps     | Quarterly|
