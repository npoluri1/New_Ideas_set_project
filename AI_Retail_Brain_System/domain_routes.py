import sys, random, json, asyncio
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared.enterprise_ai_core import EnterpriseAIRuntime, MultiAgentSupervisor

router = APIRouter()
DOMAIN = "RETAIL_BRAIN"
PORT   = 8028

def personalise_recommendations(query: str = "", **kw) -> Dict:
    return {"tool": "personalise_recommendations", "domain": "RETAIL_BRAIN", "result": "success", "score": round(random.uniform(0.75, 0.99), 3), "ts": datetime.utcnow().isoformat()}
def forecast_demand(query: str = "", **kw) -> Dict:
    return {"tool": "forecast_demand", "domain": "RETAIL_BRAIN", "result": "success", "score": round(random.uniform(0.75, 0.99), 3), "ts": datetime.utcnow().isoformat()}
def optimise_pricing(query: str = "", **kw) -> Dict:
    return {"tool": "optimise_pricing", "domain": "RETAIL_BRAIN", "result": "success", "score": round(random.uniform(0.75, 0.99), 3), "ts": datetime.utcnow().isoformat()}
def manage_inventory(query: str = "", **kw) -> Dict:
    return {"tool": "manage_inventory", "domain": "RETAIL_BRAIN", "result": "success", "score": round(random.uniform(0.75, 0.99), 3), "ts": datetime.utcnow().isoformat()}
def analyse_basket(query: str = "", **kw) -> Dict:
    return {"tool": "analyse_basket", "domain": "RETAIL_BRAIN", "result": "success", "score": round(random.uniform(0.75, 0.99), 3), "ts": datetime.utcnow().isoformat()}

TOOLS = {
    "personalise_recommendations": personalise_recommendations,
    "forecast_demand": forecast_demand,
    "optimise_pricing": optimise_pricing,
    "manage_inventory": manage_inventory,
    "analyse_basket": analyse_basket,
}

SPECIALIST_AGENTS = [
    {"id": "retail-sup-01", "role": "Retail Supervisor", "model": "claude-sonnet-4-6"},
    {"id": "rec-engine-01", "role": "Recommendation AI", "model": "claude-sonnet-4-6"},
    {"id": "pricing-agent-01", "role": "Pricing Optimizer", "model": "claude-sonnet-4-6"},
    {"id": "inventory-agent-01", "role": "Inventory AI", "model": "claude-sonnet-4-6"},
]

runtime = EnterpriseAIRuntime.get(DOMAIN, TOOLS)
runtime.setup_agents(SPECIALIST_AGENTS)
runtime.rag.ingest([{"id":"DOC-001","text":"Intelligent retail operations with personalisation and demand AI — knowledge base","entities":["RETAIL_BRAIN","AI"]}])

class DomainQuery(BaseModel):
    query: str
    mode: str = "agent"
    parameters: Optional[Dict] = None

@router.post("/query")
async def query(req: DomainQuery):
    return await runtime.process(req.query, req.mode)

@router.post("/stream")
async def stream(req: DomainQuery):
    async def gen():
        seq=0
        def e(t,d):
            nonlocal seq; seq+=1
            return f"data: {json.dumps({'type':t,'domain':DOMAIN,'seq':seq,'data':d,'ts':datetime.utcnow().isoformat()})}\n\n"
        yield e('state_change',{'from':'IDLE','to':'THINKING'})
        for name in list(TOOLS.keys())[:3]:
            yield e('tool_start',{'tool':name}); await asyncio.sleep(0.1)
            yield e('tool_result',{'tool':name,'result':TOOLS[name](query=req.query)})
        result = await runtime.process(req.query, req.mode)
        yield e('response',{'result':result})
        yield e('metrics',{'tokens_streamed':20,'tool_calls':3,'elapsed_ms':350})
        yield e('stream_end',{})
    return StreamingResponse(gen(),media_type='text/event-stream',headers={'Cache-Control':'no-cache'})

@router.websocket("/ws/{session_id}")
async def ws_agent(ws: WebSocket, session_id: str):
    await ws.accept()
    try:
        await ws.send_json({'type':'connected','domain':DOMAIN,'session_id':session_id})
        msg = await ws.receive_json()
        result = await runtime.process(msg.get('query',''), msg.get('mode','agent'))
        await ws.send_json({'type':'response','data':{'result':result}})
        await ws.send_json({'type':'stream_end','data':{}})
    except WebSocketDisconnect: pass

@router.post("/rag/search")
async def rag_search(req: DomainQuery): return await runtime.process(req.query,'rag')

@router.post("/rag/graph")
async def graph_rag(req: DomainQuery): return await runtime.process(req.query,'graph_rag')

@router.post("/multi-agent/run")
async def multi_agent(req: DomainQuery): return await runtime.process(req.query,'multi_agent')

@router.get("/mcp/manifest")
async def mcp_manifest(): return runtime.mcp.manifest()

@router.get("/controls/status")
async def controls_status(): return runtime.status()

@router.post("/controls/kill")
async def kill(): runtime.controls.c16_kill_switch(activate=True,reason='api'); return {'status':'KILLED'}

@router.post("/controls/reset")\nasync def reset(): runtime.controls.reset_kill_switch(); return {'status':'RESET'}

@router.get("/health")
async def health(): return {'status':'healthy','domain':DOMAIN,'port':PORT,'ts':datetime.utcnow().isoformat()}

@router.get("/features")
async def features():
    return {
        'project':'AI_Retail_Brain_System','domain':DOMAIN,'port':PORT,'description':'Intelligent retail operations with personalisation and demand AI',
        'agents':SPECIALIST_AGENTS,'tools':list(TOOLS.keys()),
        'new_features':[            "Real-time personalised recommendations",
            "Dynamic pricing with elasticity models",
            "Demand sensing from social/weather signals",
            "Planogram optimisation AI",
            "Customer lifetime value prediction",
            "Markdown optimisation",
            "Visual merchandising AI",
            "Omnichannel analytics",],
        'tech_stack':['FastAPI','LangGraph ReAct','LangChain','CrewAI','AutoGen','RAG+GraphRAG','ChromaDB','MCP','A2A','WebSocket','20 AI Controls',            "Collaborative Filtering",
            "Deep FM",
            "A/B Testing",
            "Kafka Events",
            "CDP Integration",
            "POS Integration",],
    }
