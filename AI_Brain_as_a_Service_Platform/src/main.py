from fastapi import FastAPI, HTTPException, Path
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Brain as a Service Platform (ABP)", version="1.0.0")
app.include_router(tech_router)

class BrainCreateRequest(BaseModel):
    name: str
    domain: str
    knowledge_sources: Optional[List[str]] = None
    config: Optional[Dict[str, Any]] = None

class BrainQueryRequest(BaseModel):
    query: str
    context: Optional[Dict[str, Any]] = None
    temperature: Optional[float] = None

class SubscribeRequest(BaseModel):
    tier: str = "professional"
    duration_months: int = 1
    auto_renew: bool = True

class KnowledgeInjectRequest(BaseModel):
    documents: List[Dict[str, Any]]
    source_type: str = "document"
    priority: int = 1

class BrainMeshRequest(BaseModel):
    brain_ids: List[str]
    query: str
    synthesis_method: str = "weighted"

@app.get("/api/v1/abp/health")
async def health():
    return {"status": "operational", "service": "ABP", "brains_available": 12}

@app.get("/api/v1/abp/brains")
async def list_brains(domain: Optional[str] = None):
    return {
        "status": "success",
        "brains": [
            {"id": "brain-fin-001", "name": "Financial Brain", "domain": "finance", "version": "3.2", "accuracy": 0.94, "subscriptions": 1240},
            {"id": "brain-med-001", "name": "Medical Brain", "domain": "healthcare", "version": "2.8", "accuracy": 0.92, "subscriptions": 890},
            {"id": "brain-leg-001", "name": "Legal Brain", "domain": "legal", "version": "1.5", "accuracy": 0.89, "subscriptions": 567},
            {"id": "brain-eng-001", "name": "Engineering Brain", "domain": "engineering", "version": "2.1", "accuracy": 0.91, "subscriptions": 723}
        ],
        "total": 12
    }

@app.post("/api/v1/abp/brains/create")
async def create_brain(req: BrainCreateRequest):
    brain_id = f"brain-{req.domain[:3]}-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success", "brain_id": brain_id, "name": req.name,
        "domain": req.domain, "version": "1.0.0",
        "knowledge_sources": req.knowledge_sources or ["default_domain_knowledge"],
        "training_progress": {"status": "training", "estimated_completion_min": 30},
        "created_at": datetime.utcnow().isoformat()
    }

@app.post("/api/v1/abp/brains/{brain_id}/query")
async def query_brain(brain_id: str = Path(...), req: Optional[BrainQueryRequest] = None):
    return {
        "status": "success", "brain_id": brain_id,
        "response": {
            "answer": "Domain-specific analysis from brain knowledge base",
            "confidence": 0.91,
            "sources": ["domain_knowledge_base", "training_data"],
            "reasoning_path": ["knowledge_retrieval", "domain_reasoning", "validation"]
        },
        "processing_time_ms": 1230
    }

@app.post("/api/v1/abp/brains/{brain_id}/subscribe")
async def subscribe_brain(brain_id: str = Path(...), req: Optional[SubscribeRequest] = None):
    subscription_id = f"sub-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success", "subscription_id": subscription_id, "brain_id": brain_id,
        "tier": req.tier if req else "professional",
        "features": {"queries_per_month": 50000, "priority_support": True, "custom_knowledge": True},
        "monthly_cost": 199.99, "status": "active",
        "next_billing": datetime.utcnow().isoformat()
    }

@app.post("/api/v1/abp/brains/{brain_id}/knowledge/inject")
async def inject_knowledge(brain_id: str = Path(...), req: Optional[KnowledgeInjectRequest] = None):
    injection_id = f"inj-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success", "injection_id": injection_id, "brain_id": brain_id,
        "documents_processed": len(req.documents) if req else 0,
        "knowledge_units_added": 245,
        "accuracy_improvement": "+2.3%",
        "completed_at": datetime.utcnow().isoformat()
    }

@app.get("/api/v1/abp/brains/{brain_id}/performance")
async def get_brain_performance(brain_id: str = Path(...)):
    return {
        "status": "success", "brain_id": brain_id,
        "metrics": {
            "accuracy": 0.93, "avg_latency_ms": 1240,
            "queries_processed": 45600, "uptime_pct": 99.95,
            "knowledge_base_size": 125000,
            "improvement_trend": "+0.5% weekly",
            "subscription_count": 890
        }
    }

@app.post("/api/v1/abp/brains/mesh")
async def create_brain_mesh(req: BrainMeshRequest):
    mesh_id = f"mesh-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success", "mesh_id": mesh_id,
        "brains_connected": req.brain_ids,
        "synthesis_result": {
            "answer": "Cross-domain synthesized response from " + ", ".join(req.brain_ids),
            "contributions": {bid: {"confidence": round(0.85 + i*0.03, 2)} for i, bid in enumerate(req.brain_ids)},
            "overall_confidence": 0.90
        },
        "processing_time_ms": 3450
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8351)
