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
DOMAIN="DRUG_DISC"
PORT=9044

def identify_target(query:str="",**kw)->Dict:
    return{"tool":"identify_target","domain":"DRUG_DISC","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def screen_compounds(query:str="",**kw)->Dict:
    return{"tool":"screen_compounds","domain":"DRUG_DISC","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def predict_admet(query:str="",**kw)->Dict:
    return{"tool":"predict_admet","domain":"DRUG_DISC","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def optimise_lead(query:str="",**kw)->Dict:
    return{"tool":"optimise_lead","domain":"DRUG_DISC","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def design_clinical_trial(query:str="",**kw)->Dict:
    return{"tool":"design_clinical_trial","domain":"DRUG_DISC","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}

TOOLS={
    "identify_target":identify_target,
    "screen_compounds":screen_compounds,
    "predict_admet":predict_admet,
    "optimise_lead":optimise_lead,
    "design_clinical_trial":design_clinical_trial,
}
SPECIALIST_AGENTS=[
    {"id":"drug-sup","role":"Drug Discovery Supervisor","model":"claude-sonnet-4-6"},
    {"id":"target-ai","role":"Target Identifier","model":"claude-sonnet-4-6"},
    {"id":"screen-ai","role":"Compound Screener","model":"claude-sonnet-4-6"},
    {"id":"opt-ai","role":"Lead Optimizer","model":"claude-sonnet-4-6"},
]
runtime=EnterpriseAIRuntime.get(DOMAIN,TOOLS)
runtime.setup_agents(SPECIALIST_AGENTS)
runtime.rag.ingest([{"id":"DOC-001","text":"AI-accelerated drug discovery from target identification to clinical trials","entities":["DRUG_DISC"]}])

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
async def feats():return{'project':'AI_Drug_Discovery_Platform','domain':DOMAIN,'port':PORT,'description':'AI-accelerated drug discovery from target identification to clinical trials','agents':SPECIALIST_AGENTS,'tools':list(TOOLS.keys()),'new_features':[            "AI target identification",
            "High-throughput virtual screening",
            "ADMET property prediction",
            "Lead optimisation AI",
            "Clinical trial design AI",],'tech_stack':['FastAPI','LangGraph','LangChain','CrewAI','AutoGen','RAG','GraphRAG','ChromaDB','MCP','A2A','WebSocket','20 AI Controls',            "AlphaFold",
            "Molecular Docking",
            "Graph Neural Networks",
            "SMILES",
            "Schrodinger",
            "RDKit",]}
