from fastapi import FastAPI, HTTPException, Path
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Operating System for Enterprises (AI-OS 2.0)", version="1.0.0")
app.include_router(tech_router)

class CompanySetupRequest(BaseModel):
    company_name: str
    industry: str
    size: str = "medium"
    departments: Optional[List[str]] = None
    config: Optional[Dict[str, Any]] = None

class DepartmentInitRequest(BaseModel):
    department: str
    config: Optional[Dict[str, Any]] = None
    agents: Optional[List[str]] = None

class WorkflowCreateRequest(BaseModel):
    name: str
    description: str
    departments: List[str]
    steps: List[Dict[str, Any]]
    triggers: Optional[Dict[str, Any]] = None

class ComplianceCheckRequest(BaseModel):
    department: Optional[str] = None
    regulations: Optional[List[str]] = None

class IntelligenceQueryRequest(BaseModel):
    query: str
    department: Optional[str] = None
    context: Optional[Dict[str, Any]] = None

@app.get("/api/v1/aios/health")
async def health():
    return {"status": "operational", "service": "AI-OS Enterprise", "companies_active": 12}

@app.post("/api/v1/aios/company/setup")
async def setup_company(req: CompanySetupRequest):
    company_id = f"aios-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success",
        "company_id": company_id,
        "company_name": req.company_name,
        "industry": req.industry,
        "departments": req.departments or ["HR", "Finance", "IT", "Sales", "Legal", "Operations"],
        "unified_brain": {"knowledge_graph": "initialized", "connections": 0, "status": "active"},
        "setup_completed_at": datetime.utcnow().isoformat()
    }

@app.post("/api/v1/aios/department/{department}/init")
async def init_department(department: str = Path(...), req: Optional[DepartmentInitRequest] = None):
    init_id = f"dept-{uuid.uuid4().hex[:8]}"
    dept_agents = {
        "hr": ("AI_HR", ["recruitment", "onboarding", "performance", "payroll"]),
        "finance": ("AI_Finance", ["accounting", "budgeting", "forecasting"]),
        "it": ("AI_IT", ["infrastructure", "security", "support"]),
        "sales": ("AI_Sales", ["crm", "pipeline", "forecasting"]),
        "legal": ("AI_Legal", ["contracts", "compliance", "ip"]),
        "operations": ("AI_Operations", ["workflow", "analytics", "process"])
    }
    agents_deployed = {}
    dept_key = department.lower()
    if dept_key in dept_agents:
        key, val = dept_agents[dept_key]
        agents_deployed[key] = val
    return {
        "status": "success",
        "init_id": init_id,
        "department": department,
        "agents_deployed": agents_deployed,
        "status": "active",
        "initialized_at": datetime.utcnow().isoformat()
    }

@app.post("/api/v1/aios/workflow/create")
async def create_workflow(req: WorkflowCreateRequest):
    workflow_id = f"wf-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success",
        "workflow_id": workflow_id,
        "name": req.name,
        "departments": req.departments,
        "steps": len(req.steps),
        "cross_department": len(req.departments) > 1,
        "triggers": req.triggers or {},
        "created_at": datetime.utcnow().isoformat()
    }

@app.post("/api/v1/aios/intelligence/query")
async def query_brain(req: IntelligenceQueryRequest):
    return {
        "status": "success",
        "query": req.query,
        "response": {
            "answer": "Synthesized response from enterprise knowledge graph",
            "sources": [{"department": "Finance", "relevance": 0.95}, {"department": "Operations", "relevance": 0.82}],
            "confidence": 0.91,
            "cross_references": ["Q4_Financial_Report", "Annual_Budget_2024"]
        },
        "processing_time_ms": 450
    }

@app.get("/api/v1/aios/dashboard")
async def dashboard():
    return {
        "status": "success",
        "enterprise_metrics": {
            "departments_active": 6,
            "ai_agents_total": 24,
            "workflows_active": 15,
            "decisions_today": 345,
            "cost_savings": {"this_month": "$45,200", "ytd": "$342,000"},
            "productivity_gain": "+35%",
            "compliance_score": 0.96
        },
        "timestamp": datetime.utcnow().isoformat()
    }

@app.post("/api/v1/aios/compliance/check")
async def compliance_check(req: Optional[ComplianceCheckRequest] = None):
    return {
        "status": "success",
        "compliance_report": {
            "overall_score": 0.96,
            "regulations": [
                {"name": "GDPR", "status": "compliant", "score": 0.98, "issues": 0},
                {"name": "SOX", "status": "compliant", "score": 0.95, "issues": 0},
                {"name": "ISO_27001", "status": "compliant", "score": 0.97, "issues": 0},
                {"name": "HIPAA", "status": "compliant", "score": 0.94, "issues": 0}
            ],
            "cross_dept_audit": {"departments_audited": ["HR", "Finance", "IT", "Legal"], "findings": []},
            "last_audit": datetime.utcnow().isoformat()
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8096)
