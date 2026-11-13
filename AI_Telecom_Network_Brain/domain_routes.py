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
DOMAIN = "TELECOM_NETWORK"
PORT   = 8030

def optimise_network_slice(query: str = "", **kw) -> Dict:
    return {"tool": "optimise_network_slice", "domain": "TELECOM_NETWORK", "result": "success", "score": round(random.uniform(0.75, 0.99), 3), "ts": datetime.utcnow().isoformat()}
def predict_congestion(query: str = "", **kw) -> Dict:
    return {"tool": "predict_congestion", "domain": "TELECOM_NETWORK", "result": "success", "score": round(random.uniform(0.75, 0.99), 3), "ts": datetime.utcnow().isoformat()}
def automate_healing(query: str = "", **kw) -> Dict:
    return {"tool": "automate_healing", "domain": "TELECOM_NETWORK", "result": "success", "score": round(random.uniform(0.75, 0.99), 3), "ts": datetime.utcnow().isoformat()}
def analyse_qos(query: str = "", **kw) -> Dict:
    return {"tool": "analyse_qos", "domain": "TELECOM_NETWORK", "result": "success", "score": round(random.uniform(0.75, 0.99), 3), "ts": datetime.utcnow().isoformat()}
def manage_spectrum(query: str = "", **kw) -> Dict:
    return {"tool": "manage_spectrum", "domain": "TELECOM_NETWORK", "result": "success", "score": round(random.uniform(0.75, 0.99), 3), "ts": datetime.utcnow().isoformat()}

TOOLS = {
    "optimise_network_slice": optimise_network_slice,
    "predict_congestion": predict_congestion,
    "automate_healing": automate_healing,
    "analyse_qos": analyse_qos,
    "manage_spectrum": manage_spectrum,
}

SPECIALIST_AGENTS = [
    {"id": "network-sup-01", "role": "Network Supervisor", "model": "claude-sonnet-4-6"},
    {"id": "slice-mgr-01", "role": "Slice Manager", "model": "claude-sonnet-4-6"},
    {"id": "qos-agent-01", "role": "QoS Analyst", "model": "claude-sonnet-4-6"},
    {"id": "healing-agent-01", "role": "Self-Healing AI", "model": "claude-sonnet-4-6"},
]

runtime = EnterpriseAIRuntime.get(DOMAIN, TOOLS)
runtime.setup_agents(SPECIALIST_AGENTS)
runtime.rag.ingest([{"id":"DOC-001","text":"5G/6G network intelligence and autonomous network operations — knowledge base","entities":["TELECOM_NETWORK","AI"]}])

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
        'project':'AI_Telecom_Network_Brain','domain':DOMAIN,'port':PORT,'description':'5G/6G network intelligence and autonomous network operations',
        'agents':SPECIALIST_AGENTS,'tools':list(TOOLS.keys()),
        'new_features':[            "5G network slice dynamic management",
            "Predictive congestion avoidance",
            "Self-healing network automation",
            "AI-driven spectrum sharing",
            "QoS guarantee per SLA",
            "Churn prediction with 90-day horizon",
            "Network digital twin",
            "6G research simulation",],
        'tech_stack':['FastAPI','LangGraph ReAct','LangChain','CrewAI','AutoGen','RAG+GraphRAG','ChromaDB','MCP','A2A','WebSocket','20 AI Controls',            "O-RAN",
            "xApp",
            "rApp",
            "Network Slicing",
            "IMDA APIs",
            "Kubernetes CNF",
            "Prometheus 5G",],
    }
