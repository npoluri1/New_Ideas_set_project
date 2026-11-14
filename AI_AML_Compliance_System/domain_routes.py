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
DOMAIN="AML_COMPLIANCE2"
PORT=9008

def monitor_transactions(query:str="",**kw)->Dict:
    return{"tool":"monitor_transactions","domain":"AML_COMPLIANCE2","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def detect_aml_pattern(query:str="",**kw)->Dict:
    return{"tool":"detect_aml_pattern","domain":"AML_COMPLIANCE2","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def screen_counterparty(query:str="",**kw)->Dict:
    return{"tool":"screen_counterparty","domain":"AML_COMPLIANCE2","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def score_risk(query:str="",**kw)->Dict:
    return{"tool":"score_risk","domain":"AML_COMPLIANCE2","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def file_sar(query:str="",**kw)->Dict:
    return{"tool":"file_sar","domain":"AML_COMPLIANCE2","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}

TOOLS={
    "monitor_transactions":monitor_transactions,
    "detect_aml_pattern":detect_aml_pattern,
    "screen_counterparty":screen_counterparty,
    "score_risk":score_risk,
    "file_sar":file_sar,
}
SPECIALIST_AGENTS=[
    {"id":"aml-sup","role":"AML Supervisor","model":"claude-sonnet-4-6"},
    {"id":"txn-ai","role":"Transaction Monitor","model":"claude-sonnet-4-6"},
    {"id":"risk-ai","role":"Risk Scorer","model":"claude-sonnet-4-6"},
    {"id":"sar-ai","role":"SAR Filer","model":"claude-sonnet-4-6"},
]
runtime=EnterpriseAIRuntime.get(DOMAIN,TOOLS)
runtime.setup_agents(SPECIALIST_AGENTS)
runtime.rag.ingest([{"id":"DOC-001","text":"Anti-money laundering AI with transaction monitoring and SAR filing","entities":["AML_COMPLIANCE2"]}])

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
async def feats():return{'project':'AI_AML_Compliance_System','domain':DOMAIN,'port':PORT,'description':'Anti-money laundering AI with transaction monitoring and SAR filing','agents':SPECIALIST_AGENTS,'tools':list(TOOLS.keys()),'new_features':[            "Real-time transaction monitoring",
            "Graph-based AML detection",
            "Counterparty risk screening",
            "Automated SAR generation",
            "Regulatory reporting MAS",],'tech_stack':['FastAPI','LangGraph','LangChain','CrewAI','AutoGen','RAG','GraphRAG','ChromaDB','MCP','A2A','WebSocket','20 AI Controls',            "Graph Neural Networks",
            "Neo4j",
            "Kafka",
            "MAS Reporting",
            "FATF Guidelines",]}
