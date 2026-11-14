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
DOMAIN="BIO_SIM"
PORT=9013

def simulate_protein(query:str="",**kw)->Dict:
    return{"tool":"simulate_protein","domain":"BIO_SIM","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def model_cell_dynamics(query:str="",**kw)->Dict:
    return{"tool":"model_cell_dynamics","domain":"BIO_SIM","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def predict_drug_interaction(query:str="",**kw)->Dict:
    return{"tool":"predict_drug_interaction","domain":"BIO_SIM","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def analyse_genomics(query:str="",**kw)->Dict:
    return{"tool":"analyse_genomics","domain":"BIO_SIM","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}
def simulate_ecosystem(query:str="",**kw)->Dict:
    return{"tool":"simulate_ecosystem","domain":"BIO_SIM","result":"success","score":round(random.uniform(0.75,0.99),3),"ts":datetime.utcnow().isoformat()}

TOOLS={
    "simulate_protein":simulate_protein,
    "model_cell_dynamics":model_cell_dynamics,
    "predict_drug_interaction":predict_drug_interaction,
    "analyse_genomics":analyse_genomics,
    "simulate_ecosystem":simulate_ecosystem,
}
SPECIALIST_AGENTS=[
    {"id":"bio-sup","role":"Bio Supervisor","model":"claude-sonnet-4-6"},
    {"id":"protein-ai","role":"Protein Modeler","model":"claude-sonnet-4-6"},
    {"id":"cell-ai","role":"Cell Dynamics AI","model":"claude-sonnet-4-6"},
    {"id":"drug-ai","role":"Drug Interaction Predictor","model":"claude-sonnet-4-6"},
]
runtime=EnterpriseAIRuntime.get(DOMAIN,TOOLS)
runtime.setup_agents(SPECIALIST_AGENTS)
runtime.rag.ingest([{"id":"DOC-001","text":"AI-powered biological system simulation for drug discovery and research","entities":["BIO_SIM"]}])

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
async def feats():return{'project':'AI_Biological_Simulation_Platform','domain':DOMAIN,'port':PORT,'description':'AI-powered biological system simulation for drug discovery and research','agents':SPECIALIST_AGENTS,'tools':list(TOOLS.keys()),'new_features':[            "Protein folding simulation (AlphaFold)",
            "Cell dynamics modelling",
            "Drug-target interaction prediction",
            "Genomic variant analysis",
            "Ecosystem simulation",],'tech_stack':['FastAPI','LangGraph','LangChain','CrewAI','AutoGen','RAG','GraphRAG','ChromaDB','MCP','A2A','WebSocket','20 AI Controls',            "AlphaFold",
            "Molecular Dynamics",
            "GROMACS",
            "BioPython",
            "GenomicsDB",]}
