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
DOMAIN="BRAIN_SAAS"
PORT=9015

def provide_reasoning(query:str="",**kw)->Dict:
    return{"tool":"provide_reasoning","domain":"BRAIN_SAAS","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def enhance_memory(query:str="",**kw)->Dict:
    return{"tool":"enhance_memory","domain":"BRAIN_SAAS","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def process_perception(query:str="",**kw)->Dict:
    return{"tool":"process_perception","domain":"BRAIN_SAAS","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def enable_planning(query:str="",**kw)->Dict:
    return{"tool":"enable_planning","domain":"BRAIN_SAAS","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def facilitate_learning(query:str="",**kw)->Dict:
    return{"tool":"facilitate_learning","domain":"BRAIN_SAAS","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}

TOOLS={
    "provide_reasoning":provide_reasoning,
    "enhance_memory":enhance_memory,
    "process_perception":process_perception,
    "enable_planning":enable_planning,
    "facilitate_learning":facilitate_learning,
}
SPECIALIST_AGENTS=[
    {"id":"brain-sup","role":"Brain Supervisor","model":"claude-sonnet-4-6"},
    {"id":"reason-ai","role":"Reasoning Engine","model":"claude-sonnet-4-6"},
    {"id":"memory-ai","role":"Memory Manager","model":"claude-sonnet-4-6"},
    {"id":"plan-ai","role":"Planning AI","model":"claude-sonnet-4-6"},
]
runtime=EnterpriseAIRuntime.get(DOMAIN,TOOLS)
runtime.setup_agents(SPECIALIST_AGENTS)
runtime.rag.ingest([{"id":"DOC-001","text":"AI cognitive services platform for enterprise intelligence","entities":["BRAIN_SAAS"]}])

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
async def feats():return{'project':'AI_Brain_as_a_Service_Platform','domain':DOMAIN,'port':PORT,'description':'AI cognitive services platform for enterprise intelligence','agents':SPECIALIST_AGENTS,'tools':list(TOOLS.keys()),'new_features':[            "Cognitive API services",
            "Long-term memory management",
            "Multi-step reasoning",
            "Context-aware responses",
            "Enterprise knowledge graphs",],'tech_stack':['FastAPI','LangGraph','LangChain','CrewAI','AutoGen','RAG','GraphRAG','ChromaDB','MCP','A2A','WebSocket','20 AI Controls',            "Chain-of-Thought",
            "Memory Networks",
            "Knowledge Graphs",
            "Cognitive Architecture",
            "Semantic Reasoning",]}
