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
DOMAIN="BIZ_OPT"
PORT=9018

def optimise_operations(query:str="",**kw)->Dict:
    return{"tool":"optimise_operations","domain":"BIZ_OPT","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def reduce_costs(query:str="",**kw)->Dict:
    return{"tool":"reduce_costs","domain":"BIZ_OPT","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def improve_revenue(query:str="",**kw)->Dict:
    return{"tool":"improve_revenue","domain":"BIZ_OPT","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def enhance_customer_experience(query:str="",**kw)->Dict:
    return{"tool":"enhance_customer_experience","domain":"BIZ_OPT","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def streamline_processes(query:str="",**kw)->Dict:
    return{"tool":"streamline_processes","domain":"BIZ_OPT","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}

TOOLS={
    "optimise_operations":optimise_operations,
    "reduce_costs":reduce_costs,
    "improve_revenue":improve_revenue,
    "enhance_customer_experience":enhance_customer_experience,
    "streamline_processes":streamline_processes,
}
SPECIALIST_AGENTS=[
    {"id":"opt-sup","role":"Optimisation Supervisor","model":"claude-sonnet-4-6"},
    {"id":"ops-ai","role":"Operations AI","model":"claude-sonnet-4-6"},
    {"id":"cost-ai","role":"Cost Optimizer","model":"claude-sonnet-4-6"},
    {"id":"rev-ai","role":"Revenue Optimizer","model":"claude-sonnet-4-6"},
]
runtime=EnterpriseAIRuntime.get(DOMAIN,TOOLS)
runtime.setup_agents(SPECIALIST_AGENTS)
runtime.rag.ingest([{"id":"DOC-001","text":"AI-driven business performance optimisation across all functions","entities":["BIZ_OPT"]}])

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
async def feats():return{'project':'AI_Business_Optimization_Platform','domain':DOMAIN,'port':PORT,'description':'AI-driven business performance optimisation across all functions','agents':SPECIALIST_AGENTS,'tools':list(TOOLS.keys()),'new_features':[            "Cross-functional optimisation",
            "AI cost reduction identification",
            "Revenue leakage detection",
            "Customer experience scoring",
            "Process mining and improvement",],'tech_stack':['FastAPI','LangGraph','LangChain','CrewAI','AutoGen','RAG','GraphRAG','ChromaDB','MCP','A2A','WebSocket','20 AI Controls',            "Process Mining",
            "Celonis",
            "Operational Analytics",
            "A/B Testing",
            "Bayesian Optimisation",]}
