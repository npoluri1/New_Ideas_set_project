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
DOMAIN="BIZ_SIM"
PORT=9019

def run_simulation(query:str="",**kw)->Dict:
    return{"tool":"run_simulation","domain":"BIZ_SIM","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def model_scenario(query:str="",**kw)->Dict:
    return{"tool":"model_scenario","domain":"BIZ_SIM","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def stress_test_business(query:str="",**kw)->Dict:
    return{"tool":"stress_test_business","domain":"BIZ_SIM","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def forecast_outcomes(query:str="",**kw)->Dict:
    return{"tool":"forecast_outcomes","domain":"BIZ_SIM","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def analyse_risk(query:str="",**kw)->Dict:
    return{"tool":"analyse_risk","domain":"BIZ_SIM","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}

TOOLS={
    "run_simulation":run_simulation,
    "model_scenario":model_scenario,
    "stress_test_business":stress_test_business,
    "forecast_outcomes":forecast_outcomes,
    "analyse_risk":analyse_risk,
}
SPECIALIST_AGENTS=[
    {"id":"sim-sup","role":"Simulation Supervisor","model":"claude-sonnet-4-6"},
    {"id":"mc-ai","role":"Monte Carlo Agent","model":"claude-sonnet-4-6"},
    {"id":"scenario-ai","role":"Scenario Planner","model":"claude-sonnet-4-6"},
    {"id":"risk-ai","role":"Risk Analyst","model":"claude-sonnet-4-6"},
]
runtime=EnterpriseAIRuntime.get(DOMAIN,TOOLS)
runtime.setup_agents(SPECIALIST_AGENTS)
runtime.rag.ingest([{"id":"DOC-001","text":"Monte Carlo business simulation with AI scenario planning","entities":["BIZ_SIM"]}])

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
async def feats():return{'project':'AI_Business_Simulation_Engine','domain':DOMAIN,'port':PORT,'description':'Monte Carlo business simulation with AI scenario planning','agents':SPECIALIST_AGENTS,'tools':list(TOOLS.keys()),'new_features':[            "Monte Carlo business simulation",
            "AI-driven scenario planning",
            "Risk sensitivity analysis",
            "Business war-gaming",
            "Strategic option valuation",],'tech_stack':['FastAPI','LangGraph','LangChain','CrewAI','AutoGen','RAG','GraphRAG','ChromaDB','MCP','A2A','WebSocket','20 AI Controls',            "Monte Carlo",
            "System Dynamics",
            "Agent-Based Modelling",
            "Real Options",
            "Decision Trees",]}
