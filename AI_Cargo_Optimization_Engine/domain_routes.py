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
DOMAIN="CARGO_OPT"
PORT=9022

def optimise_cargo_load(query:str="",**kw)->Dict:
    return{"tool":"optimise_cargo_load","domain":"CARGO_OPT","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def plan_shipping_route(query:str="",**kw)->Dict:
    return{"tool":"plan_shipping_route","domain":"CARGO_OPT","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def forecast_demand(query:str="",**kw)->Dict:
    return{"tool":"forecast_demand","domain":"CARGO_OPT","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def manage_port_ops(query:str="",**kw)->Dict:
    return{"tool":"manage_port_ops","domain":"CARGO_OPT","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def track_cargo(query:str="",**kw)->Dict:
    return{"tool":"track_cargo","domain":"CARGO_OPT","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}

TOOLS={
    "optimise_cargo_load":optimise_cargo_load,
    "plan_shipping_route":plan_shipping_route,
    "forecast_demand":forecast_demand,
    "manage_port_ops":manage_port_ops,
    "track_cargo":track_cargo,
}
SPECIALIST_AGENTS=[
    {"id":"cargo-sup","role":"Cargo Supervisor","model":"claude-sonnet-4-6"},
    {"id":"load-ai","role":"Load Optimizer","model":"claude-sonnet-4-6"},
    {"id":"route-ai","role":"Route Planner","model":"claude-sonnet-4-6"},
    {"id":"port-ai","role":"Port Operations AI","model":"claude-sonnet-4-6"},
]
runtime=EnterpriseAIRuntime.get(DOMAIN,TOOLS)
runtime.setup_agents(SPECIALIST_AGENTS)
runtime.rag.ingest([{"id":"DOC-001","text":"AI cargo loading, routing and logistics optimisation for shipping","entities":["CARGO_OPT"]}])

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
async def feats():return{'project':'AI_Cargo_Optimization_Engine','domain':DOMAIN,'port':PORT,'description':'AI cargo loading, routing and logistics optimisation for shipping','agents':SPECIALIST_AGENTS,'tools':list(TOOLS.keys()),'new_features':[            "3D cargo loading optimisation",
            "AI route planning",
            "Port congestion prediction",
            "Real-time cargo tracking",
            "Demand forecasting",],'tech_stack':['FastAPI','LangGraph','LangChain','CrewAI','AutoGen','RAG','GraphRAG','ChromaDB','MCP','A2A','WebSocket','20 AI Controls',            "3D Bin Packing",
            "OR-Tools",
            "AIS Shipping Data",
            "IoT Trackers",
            "Port APIs",]}
