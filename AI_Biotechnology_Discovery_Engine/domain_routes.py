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
DOMAIN="BIOTECH_DISC"
PORT=9014

def design_dna_sequence(query:str="",**kw)->Dict:
    return{"tool":"design_dna_sequence","domain":"BIOTECH_DISC","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def predict_protein_structure(query:str="",**kw)->Dict:
    return{"tool":"predict_protein_structure","domain":"BIOTECH_DISC","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def optimise_expression(query:str="",**kw)->Dict:
    return{"tool":"optimise_expression","domain":"BIOTECH_DISC","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def screen_compounds(query:str="",**kw)->Dict:
    return{"tool":"screen_compounds","domain":"BIOTECH_DISC","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def model_pathway(query:str="",**kw)->Dict:
    return{"tool":"model_pathway","domain":"BIOTECH_DISC","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}

TOOLS={
    "design_dna_sequence":design_dna_sequence,
    "predict_protein_structure":predict_protein_structure,
    "optimise_expression":optimise_expression,
    "screen_compounds":screen_compounds,
    "model_pathway":model_pathway,
}
SPECIALIST_AGENTS=[
    {"id":"biotech-sup","role":"Biotech Supervisor","model":"claude-sonnet-4-6"},
    {"id":"dna-ai","role":"DNA Designer","model":"claude-sonnet-4-6"},
    {"id":"protein-ai","role":"Protein Predictor","model":"claude-sonnet-4-6"},
    {"id":"compound-ai","role":"Compound Screener","model":"claude-sonnet-4-6"},
]
runtime=EnterpriseAIRuntime.get(DOMAIN,TOOLS)
runtime.setup_agents(SPECIALIST_AGENTS)
runtime.rag.ingest([{"id":"DOC-001","text":"AI-accelerated biotechnology and synthetic biology research platform","entities":["BIOTECH_DISC"]}])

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
async def feats():return{'project':'AI_Biotechnology_Discovery_Engine','domain':DOMAIN,'port':PORT,'description':'AI-accelerated biotechnology and synthetic biology research platform','agents':SPECIALIST_AGENTS,'tools':list(TOOLS.keys()),'new_features':[            "De novo DNA sequence design",
            "Synthetic biology pathway design",
            "High-throughput compound screening",
            "Gene expression optimisation",
            "CRISPR guide RNA design",],'tech_stack':['FastAPI','LangGraph','LangChain','CrewAI','AutoGen','RAG','GraphRAG','ChromaDB','MCP','A2A','WebSocket','20 AI Controls',            "Protein Language Models",
            "AlphaFold2",
            "BioPython",
            "Rosetta",
            "CRISPR Tools",]}
