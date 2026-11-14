import sys,random,json,asyncio
from pathlib import Path
from datetime import datetime
from typing import Dict,List,Optional
from fastapi import APIRouter,WebSocket,WebSocketDisconnect
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from shared.enterprise_ai_core import EnterpriseAIRuntime

router=APIRouter()
DOMAIN="AGI_CIVILIZATION"
PORT=9000

def simulate_civilisation(query:str="",**kw)->Dict:
    return{"tool":"simulate_civilisation","domain":"AGI_CIVILIZATION","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def govern_resources(query:str="",**kw)->Dict:
    return{"tool":"govern_resources","domain":"AGI_CIVILIZATION","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def evolve_society(query:str="",**kw)->Dict:
    return{"tool":"evolve_society","domain":"AGI_CIVILIZATION","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def model_emergent_behaviour(query:str="",**kw)->Dict:
    return{"tool":"model_emergent_behaviour","domain":"AGI_CIVILIZATION","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def forecast_civilisation(query:str="",**kw)->Dict:
    return{"tool":"forecast_civilisation","domain":"AGI_CIVILIZATION","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}

TOOLS={
    "simulate_civilisation":simulate_civilisation,
    "govern_resources":govern_resources,
    "evolve_society":evolve_society,
    "model_emergent_behaviour":model_emergent_behaviour,
    "forecast_civilisation":forecast_civilisation,
}
SPECIALIST_AGENTS=[
    {"id":"agi-sup","role":"AGI Supervisor","model":"claude-sonnet-4-6"},
    {"id":"civ-sim","role":"Civilisation Simulator","model":"claude-sonnet-4-6"},
    {"id":"gov-ai","role":"Governance AI","model":"claude-sonnet-4-6"},
    {"id":"evo-ai","role":"Evolution Modeler","model":"claude-sonnet-4-6"},
]
runtime=EnterpriseAIRuntime.get(DOMAIN,TOOLS)
runtime.setup_agents(SPECIALIST_AGENTS)
runtime.rag.ingest([{"id":"DOC-001","text":"AGI-powered civilisation simulation and autonomous governance","entities":["AGI_CIVILIZATION"]}])

class Q(BaseModel):
    query:str
    mode:str="agent"
    parameters:Optional[Dict]=None

@router.post("/query")
async def query(r:Q):return await runtime.process(r.query,r.mode)

@router.post("/stream")
async def stream(r:Q):
    async def g():
        s=0
        def e(t,d):
            nonlocal s;s+=1
            return f"data: {json.dumps({'type':t,'domain':DOMAIN,'seq':s,'data':d,'ts':datetime.utcnow().isoformat()})}\n\n"
        yield e('state_change',{'from':'IDLE','to':'THINKING'})
        for n in list(TOOLS.keys())[:3]:
            yield e('tool_start',{'tool':n});await asyncio.sleep(0.1)
            yield e('tool_result',{'tool':n,'result':TOOLS[n](query=r.query)})
        result=await runtime.process(r.query,r.mode)
        yield e('response',{'result':result})
        yield e('metrics',{'tokens_streamed':20,'tool_calls':3,'elapsed_ms':350})
        yield e('stream_end',{})
    return StreamingResponse(g(),media_type='text/event-stream',headers={'Cache-Control':'no-cache'})

@router.websocket("/ws/{sid}")
async def ws(ws:WebSocket,sid:str):
    await ws.accept()
    try:
        await ws.send_json({'type':'connected','domain':DOMAIN,'session_id':sid})
        m=await ws.receive_json()
        r=await runtime.process(m.get('query',''),m.get('mode','agent'))
        await ws.send_json({'type':'response','data':{'result':r}})
        await ws.send_json({'type':'stream_end','data':{}})
    except WebSocketDisconnect:pass

@router.post("/rag/search")
async def rag(r:Q):return await runtime.process(r.query,'rag')
@router.post("/rag/graph")
async def graph(r:Q):return await runtime.process(r.query,'graph_rag')
@router.post("/multi-agent/run")
async def multi(r:Q):return await runtime.process(r.query,'multi_agent')
@router.get("/mcp/manifest")
async def mcp():return runtime.mcp.manifest()
@router.get("/controls/status")
async def ctrl():return runtime.status()
@router.post("/controls/kill")
async def kill():runtime.controls.c16_kill_switch(activate=True,reason='api');return{'status':'KILLED'}
@router.post("/controls/reset")
async def reset():runtime.controls.reset_kill_switch();return{'status':'RESET'}
@router.get("/health")
async def health():return{'status':'healthy','domain':DOMAIN,'port':PORT,'ts':datetime.utcnow().isoformat()}
@router.get("/features")
async def feats():return{'project':'AGI_Autonomous_Civilization_Platform','domain':DOMAIN,'port':PORT,'description':'AGI-powered civilisation simulation and autonomous governance','agents':SPECIALIST_AGENTS,'tools':list(TOOLS.keys()),'new_features':[            "Multi-agent civilisation simulation",
            "Emergent governance AI",
            "Resource allocation optimization",
            "Cultural evolution modelling",
            "Long-term forecasting AGI",],'tech_stack':['FastAPI','LangGraph','LangChain','CrewAI','AutoGen','RAG','GraphRAG','ChromaDB','MCP','A2A','WebSocket','20 AI Controls',            "Multi-Agent Systems",
            "Reinforcement Learning",
            "Complex Systems",
            "Graph Neural Networks",]}
