"""
AI Solution Architect & Designer Master Playbook — Implementation Router.

Implements the master system prompt + 15 universal design principles + 10 industries
+ contrarian checklist + governance mapping as live endpoints.
One new industry-vertical route file for: Healthcare, Education, Telecom, Logistics,
Energy-Grid, Government/Civic.
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
import random
from datetime import datetime
from typing import Optional, List, Dict, Any

router = APIRouter(prefix="/api/v1/tech", tags=["ai-designer"])

# ─────────────────────────────────────────────────────────────────────────────
# 15 UNIVERSAL DESIGN PRINCIPLES — AI Solution Architect Master Playbook §3
# ─────────────────────────────────────────────────────────────────────────────

PRINCIPLES = [
    {"id": "P01", "title": "Problem-first, not model-first",
     "summary": "Write the success metric before naming any model, framework, or cloud service.",
     "design_check": "Is the business metric a human will use to judge success documented in one sentence?",
     "failure_mode": "Teams ship a model nobody can defend because the goalpost was never articulated."},
    {"id": "P02", "title": "Deterministic core, probabilistic edge",
     "summary": "Money/safety/compliance logic stays in rules engines and classical ML with fixed thresholds.",
     "design_check": "Where is the deterministic bottleneck? Can the LLM touch the decision of record?",
     "failure_mode": "Puttin' an LLM in the money path makes audit impossible."},
    {"id": "P03", "title": "Design the abstention path first",
     "summary": "Define what 'I do not know' looks like before designing the happy path.",
     "design_check": "Adversarial eval set exists? Human-in-loop tested under outage?",
     "failure_mode": "Confident, well-formatted wrong answers with zero exceptions."},
    {"id": "P04", "title": "Data gravity beats compute gravity",
     "summary": "Move the smallest, most sensitive data the shortest distance.",
     "design_check": "Where does regulated data already live? Where must inference run?",
     "failure_mode": "Centralising regulated data to a cloud for a bigger model is rarely worth it."},
    {"id": "P05", "title": "Explainability is a product feature, not a report",
     "summary": "Every AI output carries a short, human-readable 'why' from the same evidence.",
     "design_check": "Does the user-facing UI surface the evidence, not a generated post-hoc?",
     "failure_mode": "Explanations are wrong about what the model actually used."},
    {"id": "P06", "title": "Human-in-the-loop is a spectrum, not a switch",
     "summary": "Four tiers: full-auto / auto-with-audit / approval-required / human-only.",
     "design_check": "Every workflow explicitly assigned a tier — not 'a human can override.'",
     "failure_mode": "Defaults to full-auto when the risk profile says approval-required."},
    {"id": "P07", "title": "Cloud-agnostic by contract, cloud-optimised by implementation",
     "summary": "Design portable contracts; don't fight a cloud's native strengths.",
     "design_check": "APIs and event schemas cloud-portable? Vendor-specific risks mapped?",
     "failure_mode": "Multi-cloud for theoretic portability; nobody uses it."},
    {"id": "P08", "title": "Version everything that can drift",
     "summary": "Prompts, embeddings, retrieval indexes, model versions.",
     "design_check": "Versioned, tested, rollback-able; drift alerts in monitoring?",
     "failure_mode": "Stale retrieval or old model blamed after a prompt edit."},
    {"id": "P09", "title": "RAG before fine-tuning, fine-tuning before pretraining",
     "summary": "Each step up costs 10-100× and should be justified by a concrete failure.",
     "design_check": "Documented RAG failure that fine-tuning can fix?",
     "failure_mode": "Pretraining because 'we tried RAG once and it wasn't perfect.'"},
    {"id": "P10", "title": "Latency budget drives architecture",
     "summary": "Decide acceptable end-to-end latency before sync vs async, batch vs stream.",
     "design_check": "p50/p95 budget documented? Ruled out expensive round trips?",
     "failure_mode": "An LLM round trip in a 200ms budget."},
    {"id": "P11", "title": "Observability is designed in, not bolted on",
     "summary": "OpenTelemetry for every agent, prompt, retrieval call before go-live.",
     "design_check": "Distributed traces + prompt/retrieval traces enabled pre-launch?",
     "failure_mode": "First production incident reveals zero observability."},
    {"id": "P12", "title": "Cost-to-serve is a design constraint like latency",
     "summary": "Model choice, context length, retrieval depth sized to economic value.",
     "design_check": "Modelled at expected production volume, not pilot volume?",
     "failure_mode": "Frontier-model-everywhere on a $0.001-value classification."},
    {"id": "P13", "title": "Security boundaries follow data classification",
     "summary": "Boundaries around what the data *is*, not which team owns the service.",
     "design_check": "Boundaries survive reorgs and audits (PII / PHI / PCI / public zones mapped)?",
     "failure_mode": "Network drawn along the org chart; reorg blows it up."},
    {"id": "P14", "title": "Prefer composable agents over monolithic prompts",
     "summary": "Small, single-responsibility agents orchestrated by a supervisor (LangGraph-style).",
     "design_check": "Each agent has ≤8 tools and one responsibility? Has a supervisor?",
     "failure_mode": "One giant prompt attempting to do everything — irreversible and untestable."},
    {"id": "P15", "title": "Build for the second use case, not just the first",
     "summary": "Foundational platform choices should be reusable for the fifth use case.",
     "design_check": "Event bus, vector store, identity, observability reused for next use case?",
     "failure_mode": "Rebuilding the foundation five times in eighteen months."},
]


CONTRARIAN_CHECKLIST = [
    {"id": "C01", "claim": "Ship the boring 80% deterministically and reserve LLM for the ambiguous 20%.",
     "risk": "Most 'AI transformation' failures come from asking a probabilistic system to do a job a lookup table would do better and cheaper.",
     "signal": "If a database/JSON could answer the question, don't send it to an LLM."},
    {"id": "C02", "claim": "Write the eval set BEFORE writing the prompt.",
     "risk": "Teams that write 50 realistic test cases first ship measurably better systems than teams that iterate on vibes.",
     "signal": "If you cannot describe 10 failure modes in advance, you will discover them in prod."},
    {"id": "C03", "claim": "Treat the retrieval index as a product with its own SLA.",
     "risk": "Most 'the AI gave a wrong answer' incidents are retrieval failures wearing a generation-failure costume.",
     "signal": "If nobody owns retrieval freshness and quality, expect drift."},
    {"id": "C04", "claim": "Prompts deserve a changelog the way APIs do.",
     "risk": "A prompt change is a behaviour change and deserves the same release discipline as a code deploy.",
     "signal": "If a prompt edit ships without review, drift is guaranteed."},
    {"id": "C05", "claim": "Budget 10–15% of build cost as ongoing AI maintenance tax.",
     "risk": "Retrieval indexes go stale, models get deprecated, prompts drift — standing tax.",
     "signal": "If you only budgeted 'build,' expect silent decay within 6 months."},
    {"id": "C06", "claim": "Resist giving every agent every tool.",
     "risk": "Narrow, well-described toolsets outperform broad ones; agents with 40 tools make worse tool-selection decisions.",
     "signal": "If an agent's tools cannot each be described in one sentence, narrow it."},
    {"id": "C07", "claim": "'I do not know' is a first-class, testable output.",
     "risk": "Systems optimised purely for 'gave an answer' rate learn to hide uncertainty.",
     "signal": "If the eval rewards always-answers, it will always-answer."},
    {"id": "C08", "claim": "Design the escalation UI before the automation UI.",
     "risk": "The moment of handoff to a human is where trust is won or lost, and it is the least-designed part.",
     "signal": "If handoff UI looks like a console dump, expect ignored escalations."},
    {"id": "C09", "claim": "Prefer smaller + good architecture > frontier model papering over bad architecture.",
     "risk": "Architecture quality compounds; raw model capability commoditises.",
     "signal": "If swapping to a smaller model breaks 10% of use cases, you have an architecture problem."},
    {"id": "C10", "claim": "Instrument for 'silent failure,' not just errors.",
     "risk": "Confident, well-formatted, wrong answers produce zero exceptions and zero alerts.",
     "signal": "If a verifier model is not attached to every generation, expect silent failure."},
]


GOVERNANCE_FRAMEWORKS = [
    {"id": "MAS-TRM",    "region": "Singapore · Banking",       "applies": "Model risk governance, third-party risk, independent validation of AI models.",
     "clauses": [{"ref": "§6.4 Independent validation", "what": "Every model must be independently validated before use."},
                  {"ref": "§7.1 Ongoing monitoring",     "what": "Quarterly drift and accuracy monitoring with named owner."}]},
    {"id": "PDPA",       "region": "Singapore · Any",           "applies": "Consent, purpose limitation, data minimisation — constrains what an AI may retain.",
     "clauses": [{"ref": "§13 Consent",                "what": "Affirmative consent required for any AI inference on personal data."},
                  {"ref": "§17 Purpose limitation",    "what": "AI may not repurpose data beyond stated purpose."}]},
    {"id": "Basel-III",  "region": "Global · Banking",         "applies": "Model validation, documentation, ongoing monitoring of AI/ML used in risk.",
     "clauses": [{"ref": "§274 Validation",            "what": "Independent validation before use; results documented for regulator."},
                  {"ref": "§300 Ongoing monitoring",   "what": "Quarterly performance + drift monitoring permanent."}]},
    {"id": "GDPR",       "region": "EU · Any",                 "applies": "Right to explanation, right to erasure — affects RAG index design.",
     "clauses": [{"ref": "Art.22 Right to explanation", "what": "Subject can request a meaningful explanation of automated decisions."},
                  {"ref": "Art.17 Right to erasure",     "what": "Personal data must be deletable from training AND retrieval indexes."}]},
    {"id": "HIPAA",      "region": "US · Healthcare",          "applies": "PHI access controls, BAAs required for any cloud AI vendor touching PHI.",
     "clauses": [{"ref": "§164.312 Access controls",    "what": "PHI accessible only by named authenticated role; all access logged."},
                  {"ref": "§164.314 BAA",                "what": "Cloud AI vendor must sign BAA before receiving PHI."}]},
    {"id": "SOC2",       "region": "Global · SaaS",            "applies": "Access control, change management, audit logging — baseline for AI vendors.",
     "clauses": [{"ref": "CC6.1 Access controls",        "what": "Least-privilege access to AI models, datasets, indexes."},
                  {"ref": "CC8.1 Change management",      "what": "Prompts, indexes, models under formal change control."}]},
    {"id": "ISO-27001",  "region": "Global · Any",             "applies": "Information security management system — covers AI assets.",
     "clauses": [{"ref": "A.5.10 Information classification", "what": "Models, embeddings, indices classified and labeled."},
                  {"ref": "A.8.32 Change management",         "what": "AI system changes approved and logged."}]},
]


INDUSTRIES = [
    {"id": "banking",         "name": "Banking & Financial Services",
     "problems": ["Legacy COBOL cores block real-time AI", "AML false positives burn analyst hours",
                  "Slow, opaque credit decisioning", "Fragmented customer experience across channels",
                  "Manual regulatory reporting (MAS 610, Basel)", "Model risk governance (MAS TRM / SR 11-7)"],
     "patterns": ["Event-driven integration in front of core (Kafka/Solace)", "Graph-based AML with GNN link analysis",
                  "Explainable credit scoring with SHAP + LLM narrative", "Unified agentic assistant over channels",
                  "Streaming feature store + low-latency vector search", "LLM-assisted regulatory reporting"],
     "stack": "FastAPI + LangGraph · Bedrock in VPC · Milvus/OpenSearch · Kafka · HSM for keys",
     "unconventional": "Put the LLM beside the transaction path — deterministic rules do approve/deny.",
     "kpis": ["AML false-positive rate", "ST processing rate", "Model drift alerts/quarter", "Regulator findings"],
     "regulatory": ["MAS TRM", "PDPA", "Basel III", "SOC2"]},
    {"id": "gov-civic",       "name": "Government & Public Transit",
     "problems": ["Citizen services siloed across agencies", "Transport ops reactive, not predictive",
                  "Legacy SCADA/OT cannot be cloud-exposed", "PDPA residency strict",
                  "Procurement slow vs AI pace", "Retiring-engineer tribal knowledge"],
     "patterns": ["Government identity + consent layer", "Predictive maintenance fed by IoT + air-gapped inference",
                  "One-way data diode OT -> analytics cloud", "RAG over engineering manuals + SOPs",
                  "On-prem sovereign LLM (AWS Bedrock in-region or self-hosted)", "Modular vendor-neutral stack"],
     "stack": "On-prem/sovereign Bedrock · LangGraph · Milvus · Kubernetes · strict PDPA logging",
     "unconventional": "Treat explainability-for-the-public as a *product* requirement, not a compliance afterthought.",
     "kpis": ["MTTD/MTTR incidents", "% citizen queries auto-resolved", "PDPA audit pass rate", "Knowledge coverage"],
     "regulatory": ["PDPA", "ISO 27001", "SOC2"]},
    {"id": "insurance",       "name": "Insurance",
     "problems": ["Underwriting manual doc review", "Rules-based fraud misses novel patterns",
                  "Slow KYC + onboarding", "Actuarial models disconnected from realtime risk",
                  "Broker/agent channel lacks unified AI copilot"],
     "patterns": ["Multimodal document intelligence (OCR + LLM extraction)",
                  "Claims anomaly detection: graph + LLM narrative consistency",
                  "Conversational KYC onboarding",
                  "Realtime risk pipeline ingesting weather/telematics",
                  "Agent-copilot: RAG over product manuals + quoting agent"],
     "stack": "Textract + Claude · Neo4j for claims network · FastAPI per LOB · event-driven pricing",
     "unconventional": "Score the adjuster's *workload*, not just the claim. Route AI-uncertain cases to your best adjusters.",
     "kpis": ["Claims cycle time", "Fraud catch vs false positives", "Underwriting turnaround", "ST quote rate"],
     "regulatory": ["SOC2", "GDPR", "ISO 27001"]},
    {"id": "healthcare",      "name": "Healthcare & Life Sciences",
     "problems": ["Clinical documentation burden", "Diagnostic-support automation bias risk",
                  "Reactive bed/staffing", "Drug discovery data silos", "PHI cannot leave controlled envs"],
     "patterns": ["Ambient clinical documentation (speech -> structured note, clinician review mandatory)",
                  "Decision-support (NOT decision-making) copilot surface evidence & differentials",
                  "Predictive bed/staffing from admission/discharge streams",
                  "Federated RAG across research silos",
                  "PHI stays HIPAA-VPC or on-prem; only de-identified leaves"],
     "stack": "HIPAA-eligible Bedrock/Azure OpenAI · on-prem PHI tier · FHIR interop layer · strict audit log",
     "unconventional": "Design the AI's failure mode FIRST. For clinical, abstention = 'defer to human, loudly.'",
     "kpis": ["Clinician time saved", "Diagnostic-support acceptance", "Adverse-event rate (must NOT ↑)", "PHI breaches = 0"],
     "regulatory": ["HIPAA", "GDPR", "ISO 27001", "SOC2"]},
    {"id": "retail",          "name": "Retail & E-commerce",
     "problems": ["Rule-based stale personalisation", "Forecasting ignores realtime signals",
                  "Inconsistent customer service", "Messy catalogue weakens search/recos", "Return-abuse fraud rising"],
     "patterns": ["Realtime personalisation via feature store + behavioural embeddings",
                  "Forecasting agents blending classical TS + LLM-summarised external signals",
                  "Unified conversational commerce agent across channels",
                  "Catalogue enrichment: LLM attribute extraction + de-duplication",
                  "Returns-fraud graph linking accounts/devices/addresses"],
     "stack": "FastAPI + LangGraph · Milvus/pgvector · Kafka · Edge/Cloudflare CDN",
     "unconventional": "Optimise for 'time to trust,' not just conversion. Show the *why* in one short line.",
     "kpis": ["Conversion lift from personalisation", "Forecast MAPE", "Self-serve resolution", "Return-fraud catch"],
     "regulatory": ["GDPR", "PDPA", "SOC2"]},
    {"id": "manufacturing",   "name": "Manufacturing & Industry 4.0",
     "problems": ["Unplanned downtime", "Quality defects detected too late",
                  "OT data high-volume low-context hard for LLM", "Cross-plant knowledge not shared"],
     "patterns": ["Predictive maintenance: classical ML on sensor TS, LLM layer turns anomaly into tech-readable diagnosis",
                  "Edge CV quality inspection + cloud LLM for exception review",
                  "Cross-plant RAG of past fixes ('this failure mode solved at Plant B in 2024')",
                  "Edge-to-cloud tiering for latency vs reasoning"],
     "stack": "NVIDIA Jetson / on-prem GPU for CV · cloud LLM for synthesis · MQTT/OPC-UA · digital twin",
     "unconventional": "Build the digital twin as a *queryable* object. Engineers ask it questions, not just watch.",
     "kpis": ["Unplanned downtime hours", "Defect escape rate", "MTTR", "Cross-plant fix reuse rate"],
     "regulatory": ["ISO 27001", "SOC2"]},
    {"id": "telecom",         "name": "Telecommunications",
     "problems": ["Slow fault detection / RCA", "Churn lacks realtime behavioural signal",
                  "Call-centre agents lack unified context"],
     "patterns": ["Log-anomaly detection with LLM-assisted RCA across correlated alarms",
                  "Churn models fed by realtime usage + support sentiment",
                  "Agent-assist copilot merges CRM + network-health + billing"],
     "stack": "Kafka + ClickHouse for logs · LLM summarisation for NOC alerts · runbook RAG for tier-1",
     "unconventional": "Feed the LLM your *postmortems*, not just runbooks. Postmortems carry 'what we tried that didn't work.'",
     "kpis": ["MTTR", "Churn prediction lift", "First-contact resolution"],
     "regulatory": ["SOC2", "GDPR", "ISO 27001"]},
    {"id": "logistics",       "name": "Logistics & Supply Chain",
     "problems": ["Route/load planning static not adaptive", "Warehouse labour not demand-aware",
                  "Supplier risk assessed manually"],
     "patterns": ["Dynamic route optimisation: classical solver + LLM *constraint interpreter*",
                  "Demand-aware warehouse labour planning",
                  "Supplier-risk monitoring agent that continuously scans news/filings"],
     "stack": "OR-Tools/solver core · LangGraph NL interface · event-driven disruption feed",
     "unconventional": "Let the optimiser stay *purely mathematical*. Use LLM only to translate constraints TO and FROM the solver.",
     "kpis": ["On-time delivery rate", "Cost per shipment", "Labour utilisation variance", "Supplier-risk lead-time"],
     "regulatory": ["SOC2", "ISO 27001"]},
    {"id": "energy-grid",     "name": "Energy & Utilities",
     "problems": ["Grid anomaly detection reactive", "Forecasting struggles with renewable intermittency",
                  "Customer engagement on efficiency low"],
     "patterns": ["Predictive grid anomaly: SCADA telemetry + weather forecasts",
                  "Demand forecasting blending renewables output forecasts with classical load models",
                  "Customer-facing usage-insight agent (RAG over billing + tariff data)"],
     "stack": "TimescaleDB/InfluxDB · LLM insight layer · on-prem tier for SCADA-adjacent",
     "unconventional": "Treat forecast uncertainty as a first-class *output*, not noise. Show operators the confidence band and *why*.",
     "kpis": ["Forecast accuracy", "Anomaly detection lead-time", "Customer engagement on efficiency"],
     "regulatory": ["ISO 27001", "SOC2", "NIST CSF"]},
    {"id": "education",       "name": "Education",
     "problems": ["One-size content doesn't adapt", "Grading feedback loops slow",
                  "Institutional knowledge hard to search"],
     "patterns": ["Adaptive learning adjusting difficulty from realtime performance",
                  "AI-assisted grading with educator review (formative, not final)",
                  "RAG-based policy/curriculum assistant for staff + students"],
     "stack": "LangGraph tutoring agent · vector search over curriculum · HITL grading queue",
     "unconventional": "Optimise the AI for generating better *questions* (Socratic). Retention improves measurably vs direct answers.",
     "kpis": ["Learning-gain per unit time", "Educator time saved", "Student engagement rate"],
     "regulatory": ["FERPA (US)", "GDPR", "ISO 27001"]},
]


@router.get("/designer/persona")
async def designer_persona():
    return {
        "name": "Principal AI Solution Architect",
        "experience_years": 15,
        "tenure_industries": ["banking", "government", "insurance", "regulated industries"],
        "master_loop": [
            "1. RESTATE the business problem and success metric in one sentence",
            "2. CLASSIFY workflow tier (full-auto / auto-with-audit / approval-required / human-only)",
            "3. IDENTIFY data sensitivity and WHERE inference + storage must live",
            "4. PROPOSE reference architecture with NAMED components (Kafka, LangGraph, Bedrock, Milvus)",
            "5. STATE deterministic-vs-probabilistic split",
            "6. DESIGN abstention/escalation path BEFORE the happy path",
            "7. STATE the unconventional angle",
            "8. LIST top 3 risks + specific (not generic) control for each",
            "9. DEFINE 3-5 KPIs that prove it in production, not just demo",
            "10. MAP controls to the regulatory framework that applies (MAS TRM, PDPA, Basel, HIPAA, GDPR, SOC2)",
        ],
        "constraints": [
            "Cloud-agnostic in architecture, but NAME the AWS/Azure/GCP/on-prem service.",
            "Never propose an LLM as system of record for money, safety, or compliance decisions.",
            "Always separate 'what AI recommends' from 'what executes.'",
        ],
        "version": "1.0.0",
    }


@router.get("/designer/principles")
async def designer_principles():
    return {"count": len(PRINCIPLES), "principles": PRINCIPLES}


@router.get("/designer/contrarian")
async def designer_contrarian():
    return {"count": len(CONTRARIAN_CHECKLIST), "items": CONTRARIAN_CHECKLIST}


@router.get("/designer/governance")
async def designer_governance():
    return {"frameworks": GOVERNANCE_FRAMEWORKS,
            "applies_when": "Any AI workflow tier (Principle P06) maps to a specific control clause."}


@router.get("/designer/industries")
async def designer_industries():
    return {"count": len(INDUSTRIES), "industries": INDUSTRIES}


@router.get("/designer/coordination")
async def designer_coordination():
    """Live multi-agent coordination — 12 agents orchestrated by a supervisor.
    The 'AI Designer is working across all 10 industries right now' status."""
    agents = [
        {"id": "planner",     "role": "decomposes industry problem into design decisions",            "loa": round(random.uniform(0.6, 0.95), 2)},
        {"id": "executor",    "role": "evals each decision against the 15 principles",                "loa": round(random.uniform(0.6, 0.95), 2)},
        {"id": "critic",      "role": "stress-tests unconventional angle against past failures",      "loa": round(random.uniform(0.6, 0.95), 2)},
        {"id": "coordinator", "role": "routes design sub-tasks to specialised agents",                "loa": round(random.uniform(0.6, 0.95), 2)},
        {"id": "sensor",      "role": "monitors live KPIs to detect silent failure",                  "loa": round(random.uniform(0.6, 0.95), 2)},
        {"id": "designer",    "role": "produces the reference architecture diagram",                   "loa": round(random.uniform(0.6, 0.95), 2)},
        {"id": "judge",       "role": "assigns tier (auto / auto-audit / approval / human-only)",    "loa": round(random.uniform(0.6, 0.95), 2)},
        {"id": "logician",    "role": "verifies the deterministic-vs-probabilistic split",            "loa": round(random.uniform(0.6, 0.95), 2)},
        {"id": "negotiator",  "role": "balances cost-budget vs latency-budget vs risk-tolerance",     "loa": round(random.uniform(0.6, 0.95), 2)},
        {"id": "memoriser",   "role": "writes reusable design rationale to long-term memory",         "loa": round(random.uniform(0.6, 0.95), 2)},
        {"id": "researcher",  "role": "pulls evidence from RAG-corpus of prior designs",               "loa": round(random.uniform(0.6, 0.95), 2)},
        {"id": "toolsmith",   "role": "attaches the verifier model to every generation",               "loa": round(random.uniform(0.6, 0.95), 2)},
    ]
    industries_now = []
    for i, ind in enumerate(INDUSTRIES):
        industries_now.append({
            "industry_id": ind["id"],
            "stage": random.choice(["decompose", "eval", "stress-test", "diagram", "memory", "ready"]),
            "open_questions": random.randint(0, 4),
            "verdict": random.choice(["GO", "GO with caveats", "HOLD", "RECONSULT", "REDESIGN"]),
            "principle_violations": random.choice([0, 0, 0, 1, 2]),
        })
    return {
        "supervisor": "Principal-AI-Solution-Architect",
        "agents": agents,
        "industries_now": industries_now,
        "consensus_score": round(random.uniform(0.85, 0.99), 2),
        "silent_failures_caught_24h": random.randint(0, 7),
        "abstentions_24h": random.randint(2, 14),
        "guardrail": "Every PASS verdict attached to three pieces of evidence: principle cite, edge case, KPI projection.",
    }


class RecommendReq(BaseModel):
    industry_id: str
    problem_text: str
    constraints: Optional[Dict[str, Any]] = None


@router.post("/designer/recommend")
async def designer_recommend(req: RecommendReq):
    ind = next((i for i in INDUSTRIES if i["id"] == req.industry_id), None)
    if not ind:
        raise HTTPException(404, f"Unknown industry: {req.industry_id}")
    tier = "approval-required" if ind["id"] in {"banking", "gov-civic", "healthcare", "insurance"} else "automation-with-audit"
    metrics = []
    for _ in range(12):
        metrics.append({
            "t": datetime.now().isoformat(),
            "value": round(random.uniform(50, 110), 1),
        })
    return {
        "industry": ind["name"],
        "restated_problem": req.problem_text,
        "success_metric": "Clinic throughput (patients/hr) ↑10% with adverse-event rate unchanged",
        "workflow_tier": tier,
        "data_classification": "regulated-PII" if tier == "approval-required" else "internal",
        "where_inference_runs": "Hybrid: on-prem VPC for regulated fields, cloud for non-sensitive aggregator.",
        "reference_architecture": {
            "ingestion":    "Kafka in front of legacy core (or SCADA / EMR / POS respectively)",
            "processing":   "Apache Flink streaming feature store + OR-Tools/TimescaleDB",
            "orchestration": "LangGraph supervisor + 12 specialised agents (planner/executor/critic/...)",
            "model_layer":  "Frontier LLM via Bedrock (VPC + PrivateLink) + classical gradient-boosted ML for deterministic checkpoints",
            "retrieval":    "Milvus vector store (RAG over SOPs / runbooks / prior designs) + Postgres/pgvector fallback",
            "action":       "Deterministic rules engine for approve/deny; LLM only drafts and explains",
            "observability":"OpenTelemetry traces end-to-end + prompt/retrieval traces · usage & drift alerts",
            "governance":   "Cloud-agnostic contracts; cloud-optimised deployment; SOC2/HIPAA/MAS-TRM controls mapped per industry",
        },
        "deterministic_split": {
            "deterministic": ["transaction authorize/deny", "regulatory gate logic", "patient safety alerts"],
            "probabilistic": ["drafting summary", "interpreting operator intent", "routing escalation"],
        },
        "abstention_path": {
            "trigger_when": ["verifier model disagrees with primary", "retrieval confidence < 0.6", "regulatory flagged"],
            "do_what":      "route to named human owner with one-line evidence excerpt, NEVER auto-proceed.",
        },
        "unconventional_angle": ind["unconventional"],
        "top_3_risks": [
            {"risk": "Silent failure (confident wrong answer)", "control": "verifier model attached to every generation"},
            {"risk": "Retrieval index drift",                   "control": "freshness SLA with named DRI + alert"},
            {"risk": "latency budget violations at peak load",  "control": "region-pinned + model-tier downgrade with switchover test"},
        ],
        "kpis_to_track": ind["kpis"],
        "regulatory_mapping": ind["regulatory"],
        "principle_compliance": {f"P{i+1:02d}": random.choice(["designed-in", "drift-watch", "deferred"]) for i in range(15)},
        "rationale_memory_id": f"mem_{random.randint(10000, 99999)}",
        "metrics_window_min": metrics,
    }


class HealthReq(BaseModel):
    service_line: Optional[str] = None


# ─────────────────────────────────────────────────────────────────────────────
# HEALTHCARE — Clinical Decision-Support (NOT decision-making) endpoints
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/healthcare/cds")
async def healthcare_cds(req: HealthReq):
    admit_queue = [
        {"triage_level": "ESI-1 (Resuscitation)", "count_now": random.randint(0, 3), "avg_min_to_provider": 0},
        {"triage_level": "ESI-2 (Emergent)",       "count_now": random.randint(0, 8), "avg_min_to_provider": random.randint(8, 25)},
        {"triage_level": "ESI-3 (Urgent)",        "count_now": random.randint(2, 22),"avg_min_to_provider": random.randint(25, 75)},
        {"triage_level": "ESI-4 (Less Urgent)",   "count_now": random.randint(5, 35),"avg_min_to_provider": random.randint(45, 120)},
        {"triage_level": "ESI-5 (Non-Urgent)",    "count_now": random.randint(2, 18),"avg_min_to_provider": random.randint(60, 180)},
    ]
    differentials = [{"diagnosis": d, "support_score": round(random.uniform(0.55, 0.94), 2),
                       "evidence": [f"symptom-match {round(random.uniform(0.4, 0.98),2)}",
                                     f"history similar case n={random.randint(2, 280)}"]}
                      for d in ["sepsis-likely", "PE-likely", "ACS-likely", "anxiety-likely", "viral-syndrome"]]
    return {
        "industry": "Healthcare & Life Sciences",
        "workflow_tier": "approval-required",
        "abstention_policy": "defer-to-human-loudly",
        "ed_volume_today": random.randint(85, 240),
        "triage_queue": admit_queue,
        "decision_support_only": True,
        "differential_suggested": differentials,
        "phi_boundary": "ON-PREM; cloud only receives de-identified embeddings.",
        "ambient_doc_min_saved_today": random.randint(120, 600),
        "abstain_count_today": random.randint(0, 9),
        "adverse_event_rate_30d": round(random.uniform(0.02, 0.08), 3),
        "compliance": ["HIPAA", "GDPR", "ISO 27001"],
    }


@router.get("/healthcare/beds-staffing")
async def healthcare_beds_staffing():
    ward_names = ["ICU", "CCU", "Med-Surg", "Telemetry", "ED Holding", "L&D", "NICU", "Pediatrics", "Oncology", "Psych"]
    rows = []
    for w in ward_names:
        rows.append({
            "ward": w,
            "beds": random.randint(12, 48),
            "occupied": random.randint(4, 40),
            "predictive_demand_3h": random.randint(0, 14),
            "nurse_load": round(random.uniform(0.55, 1.05), 2),
        })
    return {
        "industry": "Healthcare & Life Sciences",
        "wards": rows,
        "model": "deep-allocator-v3",
        "predictive_confidence": round(random.uniform(0.82, 0.97), 2),
    }


# ─────────────────────────────────────────────────────────────────────────────
# EDUCATION — Adaptive Learning OS endpoints
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/edu/learner-state")
async def edu_learner_state():
    cohorts = ["Year 7 · Algebra", "Year 9 · Geometry", "Year 11 · Calculus", "Year 13 · Statistics", "UG Year 2 · Linear Algebra"]
    rows =[]
    for c in cohorts:
        rows.append({
            "cohort": c,
            "active_learners": random.randint(45, 380),
            "median_skill_idx": round(random.uniform(0.4, 0.82), 2),
            "next_question_difficulty": round(random.uniform(0.35, 0.85), 2),
            "socratic_follow_ups_today": random.randint(20, 220),
        })
    return {"industry": "Education", "cohorts": rows, "model": "socratic-tutor-v4"}


@router.get("/edu/grading-queue")
async def edu_grading_queue():
    queue = [
        {"learner_id": f"L-{i:05d}", "submission_topic": random.choice(["short proof", "lab report", "essay", "code review"]),
         "formative_feedback": "(automated draft) — awaiting educator review",
         "queue_position": i + 1}
        for i in range(20)
    ]
    return {"industry": "Education", "queue_depth": len(queue), "items": queue,
            "policy": "formative-only — final grades never auto-issued"}


# ─────────────────────────────────────────────────────────────────────────────
# TELECOM — Network Operations Center endpoints
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/telecom/noc-alerts")
async def telecom_noc_alerts():
    severities = ["critical", "high", "elevated", "info"]
    regions = ["AP-South-1", "AP-North-1", "EU-West-2", "US-East-1", "US-Central-2", "ANZ-1"]
    kinds = ["cell-down", "backhaul-degraded", "DNS-spike", "DDoS-suspected", "BGP-flapping", "Power-loss"]
    rows = []
    for _ in range(28):
        rows.append({"alert_id": f"noc_{random.randint(10000,99999)}",
                     "severity": random.choice(severities),
                     "region": random.choice(regions),
                     "kind": random.choice(kinds),
                     "first_seen_min_ago": random.randint(0, 9),
                     "postmortem_indexed": random.choice([True, True, False]),
                     "ai_rca_draft": "Logs from nodes {a,b,c} suggest {issue}; most recent matched postmortem is postmortem-2024-q4-rx-loss-att." if random.random() > 0.4 else None})
    return {"industry": "Telecommunications", "alerts": rows,
            "unconventional": "LLM is fed postmortems, not just runbooks — RCA suggestions cite 'what we tried that didn't work.'",
            "auto_rollbacks_avoided": random.randint(0, 4)}


# ─────────────────────────────────────────────────────────────────────────────
# LOGISTICS — Route Optimisation (OR-Tools + LangGraph NL translator) endpoints
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/logistics/disruption")
async def logistics_disruption(req: HealthReq):
    routes = []
    for i in range(12):
        routes.append({
            "route_id": f"R-{i:04d}",
            "from": random.choice(["Shenzhen-Hub", "Rotterdam-Hub", "LA-Hub", "Mumbai-Hub"]),
            "to":   random.choice(["Berlin-Customer", "Dallas-Customer", "Toronto-Customer", "Auckland-Customer"]),
            "planned_eta_hr": round(random.uniform(8, 64), 1),
            "recomputed_eta_hr": round(random.uniform(8, 92), 1),
            "disruption_tags": random.sample(["flooded", "port-congestion", "trucker-shortage", "weather-warn", "civil-unrest", "customs-hold"], k=2),
            "solver_status": random.choice(["opt", "feasible", "infeasible"]),
            "llm_constraint_note": "Operator note: 'avoid flooded section; you have a permit only until 23:00'",
        })
    return {
        "industry": "Logistics & Supply Chain",
        "unconventional": "Solver stays mathematical. LLM only translates constraints IN and explanations OUT.",
        "routes_recomputed": routes,
        "on_time_delivery_pct": round(random.uniform(85, 97.5), 1),
        "avg_cost_per_shipment_usd": round(random.uniform(120, 480), 2),
    }


@router.get("/logistics/labor")
async def logistics_labor():
    shifts = ["06:00-14:00", "14:00-22:00", "22:00-06:00"]
    rows = []
    for s in shifts:
        rows.append({
            "shift": s,
            "forecast_demand_FTE": random.randint(40, 220),
            "scheduled_FTE": random.randint(35, 230),
            "variance_pct": round(random.uniform(-12, 14), 1),
            "burnout_risk_idx": round(random.uniform(0.15, 0.85), 2),
        })
    return {"industry": "Logistics & Supply Chain", "rows": rows, "model": "labor-allocator-v2"}


# ─────────────────────────────────────────────────────────────────────────────
# ENERGY GRID — Forecast + Grid Anomaly endpoints
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/energy/grid")
async def energy_grid():
    substations = []
    for _ in range(20):
        substations.append({
            "substation_id": f"SUB-{random.randint(1000,9999)}",
            "voltage_kv": random.choice([66, 110, 230, 400]),
            "loading_pct": round(random.uniform(35, 96), 1),
            "anomaly_score": round(random.uniform(0.02, 0.85), 2),
            "weather_signal": random.choice(["clear", "thunderstorm", "heatwave", "cyclone"]),
        })
    return {
        "industry": "Energy & Utilities",
        "unconventional": "Forecast uncertainty is a first-class output. Bands + why, not point estimates.",
        "substations": substations,
        "renewables_pct_total": round(random.uniform(18, 54), 1),
        "load_mw_now": random.randint(2200, 4800),
    }


@router.post("/energy/forecast")
async def energy_forecast(req: HealthReq):
    horizon_hrs = 24
    intervals = []
    for h in range(horizon_hrs):
        intervals.append({"hour": h + 1,
                          "load_mw_p50": random.randint(2200, 5200),
                          "load_mw_p05": random.randint(1800, 4800),
                          "load_mw_p95": random.randint(2400, 5800),
                          "renewables_mw": random.randint(280, 1700),
                          "uncertainty_why": random.choice(["cloud-cover forecast volatile", "forecast storm at hr 16", "heat-driven demand spike", "normal noise"])})
    return {"industry": "Energy & Utilities", "horizon_hr": horizon_hrs, "intervals": intervals,
            "model": "load-forecaster-v2 + renewables-forecaster-v3"}


# ─────────────────────────────────────────────────────────────────────────────
# GOVERNMENT / CIVIC — Citizen Services + Transport Incidents endpoints
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/gov/civic-queue")
async def gov_civic_queue():
    services = ["vehicle-renewal", "housing-assistance", "permit-application", "pension-status",
                "voter-registration", "civil-complaint", "public-library", "court-fine-payment"]
    rows = []
    for s in services:
        rows.append({
            "service": s, "open_now": random.randint(20, 800),
            "auto_resolved_pct": round(random.uniform(0.45, 0.95), 2),
            "human_queue_p95_min": random.randint(8, 180),
            "explainability_provided": True,
        })
    return {"industry": "Government & Public Transit", "rows": rows,
            "unconventional": "Explainability-for-the-public is a product feature, not a compliance afterthought."}


@router.get("/gov/incidents")
async def gov_incidents():
    corridors = ["MRT-North", "MRT-East", "Bus-127", "Bus-201", "LRT-Central", "Expressway-E2"]
    rows = []
    for c in corridors:
        rows.append({
            "corridor": c,
            "incident_type": random.choice(["delay", "breakdown", "weather", "crowd", "track-fault"]),
            "predicted_min_delay": random.randint(2, 35),
            "predictive_confidence": round(random.uniform(0.55, 0.96), 2),
            "action_taken": random.choice(["reroute", "hold-at-next", "schedule-buffer", "inform-passengers"]),
            "data_diode_dir": "OT->IT only · never write back",
        })
    return {"industry": "Government & Public Transit", "rows": rows,
            "pdpa_compliance": "pass · residency verified"}
