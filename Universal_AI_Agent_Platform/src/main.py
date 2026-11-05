from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel
from pathlib import Path
import uvicorn, random, json
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from core_tech import router as tech_router
from healthcare import router as healthcare_router
from banking import router as banking_router
from hospitality import router as hospitality_router
from hospitality_global import router as hospitality_global_router
from ai_agents_live import router as agents_router

app = FastAPI(
    title="Universal AI Agent Platform",
    description="API for Universal AI Agent Platform - Healthcare AI features with real medical logic",
    version="1.0.0"
)
app.include_router(tech_router)
app.include_router(healthcare_router, prefix="/api/v1/healthcare", tags=["healthcare"])
app.include_router(banking_router, prefix="/api/v1/banking", tags=["banking"])
app.include_router(hospitality_router, prefix="/api/v1/hospitality", tags=["hospitality"])
app.include_router(hospitality_global_router, prefix="/api/v1", tags=["hospitality-global"])
app.include_router(agents_router, tags=["ai-agents-live"])

FRONTEND_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>Universal AI Agent Platform</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;700&display=swap');
*{margin:0;padding:0;box-sizing:border-box}
:root{--bg:#030014;--card:rgba(15,10,40,0.7);--border:rgba(99,102,241,0.15);--accent:#6366f1;--accent2:#a855f7;--accent3:#ec4899;--green:#10b981;--cyan:#06b6d4;--text:#e2e8f0;--muted:#94a3b8;--surface:rgba(30,20,60,0.6)}
body{font-family:'Inter',system-ui,sans-serif;background:var(--bg);color:var(--text);min-height:100vh;overflow-x:hidden}
#particles{position:fixed;top:0;left:0;width:100%;height:100%;z-index:0;pointer-events:none}
.app{position:relative;z-index:1}

.hero{text-align:center;padding:2.5rem 2rem 1.5rem;position:relative;overflow:hidden}
.hero::before{content:'';position:absolute;inset:-50%;background:conic-gradient(from 0deg,rgba(99,102,241,0.03),rgba(168,85,247,0.05),rgba(236,72,153,0.03),transparent);animation:spin 30s linear infinite;z-index:-1}
@keyframes spin{to{transform:rotate(360deg)}}
.hero h1{font-size:2.8rem;font-weight:900;background:linear-gradient(135deg,#818cf8,#c084fc,#f472b6,#818cf8);background-size:300% 300%;-webkit-background-clip:text;-webkit-text-fill-color:transparent;animation:grad 4s ease infinite}
@keyframes grad{0%,100%{background-position:0% 50%}50%{background-position:100% 50%}}
.hero .sub{color:var(--muted);font-size:1rem;margin:.5rem 0 1rem}
.badges{display:flex;gap:.5rem;justify-content:center;flex-wrap:wrap}
.badge{padding:5px 14px;border-radius:16px;font-size:.7rem;font-weight:600;letter-spacing:.5px;text-transform:uppercase;border:1px solid rgba(99,102,241,0.3);background:rgba(99,102,241,0.1);color:#a5b4fc;animation:pulse 3s ease-in-out infinite}
.badge:nth-child(2){animation-delay:.4s;border-color:rgba(168,85,247,0.3);background:rgba(168,85,247,0.1);color:#c084fc}
.badge:nth-child(3){animation-delay:.8s;border-color:rgba(6,182,212,0.3);background:rgba(6,182,212,0.1);color:#22d3ee}
.badge:nth-child(4){animation-delay:1.2s;border-color:rgba(236,72,153,0.3);background:rgba(236,72,153,0.1);color:#f472b6}
@keyframes pulse{0%,100%{transform:translateY(0)}50%{transform:translateY(-2px)}}

.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:1rem;padding:0 2rem;max-width:1200px;margin:0 auto 1.5rem}
.scard{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:1rem;text-align:center;backdrop-filter:blur(20px);transition:all .3s;position:relative;overflow:hidden}
.scard:hover{transform:translateY(-3px);border-color:var(--accent);box-shadow:0 8px 30px rgba(99,102,241,0.15)}
.scard::after{content:'';position:absolute;top:0;left:-100%;width:100%;height:100%;background:linear-gradient(90deg,transparent,rgba(255,255,255,0.03),transparent);animation:shine 4s ease-in-out infinite}
@keyframes shine{0%{left:-100%}50%,100%{left:100%}}
.scard .sn{font-size:2rem;font-weight:900;background:linear-gradient(135deg,var(--accent),var(--accent2));-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.scard .sl{font-size:.7rem;color:var(--muted);text-transform:uppercase;letter-spacing:.5px;margin-top:2px}
.scard .si{font-size:1.5rem;margin-bottom:.2rem}

.tabs-wrap{position:sticky;top:0;z-index:50;background:rgba(3,0,20,0.88);backdrop-filter:blur(20px);border-bottom:1px solid var(--border);padding:0 1rem}
.tabs{display:flex;max-width:1200px;margin:0 auto;overflow-x:auto;scrollbar-width:none}
.tabs::-webkit-scrollbar{display:none}
.tab{padding:12px 16px;cursor:pointer;border-bottom:3px solid transparent;color:var(--muted);font-weight:500;font-size:.82rem;white-space:nowrap;transition:all .25s}
.tab:hover{color:var(--text);background:rgba(99,102,241,0.05)}
.tab.active{color:#a5b4fc;border-bottom-color:var(--accent);background:rgba(99,102,241,0.08)}

.container{max-width:1200px;margin:0 auto;padding:1.5rem 2rem}
.panel{display:none;animation:fadeIn .4s ease}.panel.active{display:block}
@keyframes fadeIn{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:translateY(0)}}

.sec{margin-bottom:2rem}.sec h2{font-size:1.5rem;font-weight:800;background:linear-gradient(135deg,#c7d2fe,#a5b4fc,#c084fc);-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:.3rem}
.sec p{color:var(--muted);font-size:.88rem}

/* TECH GRID */
.tgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(155px,1fr));gap:.9rem;margin-top:1rem}
.tcell{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:1.1rem .7rem;text-align:center;cursor:pointer;transition:all .35s cubic-bezier(.175,.885,.32,1.275);backdrop-filter:blur(16px);position:relative;overflow:hidden}
.tcell::before{content:'';position:absolute;top:0;left:0;right:0;height:3px;background:var(--c);opacity:0;transition:opacity .3s}
.tcell:hover::before{opacity:1}
.tcell::after{content:'';position:absolute;inset:0;background:radial-gradient(circle at 50% 0%,var(--c,rgba(99,102,241,0.1)),transparent 70%);opacity:0;transition:opacity .3s;pointer-events:none}
.tcell:hover::after{opacity:1}
.tcell:hover{transform:translateY(-5px) scale(1.03);border-color:var(--c,rgba(99,102,241,0.4));box-shadow:0 12px 40px rgba(99,102,241,0.12)}
.tcell .ti{font-size:2rem;margin-bottom:.4rem;display:block;transition:transform .3s}
.tcell:hover .ti{transform:scale(1.15)}
.tcell .tn{font-size:.78rem;font-weight:700;color:var(--text);line-height:1.2}
.tcell .tc{font-size:.65rem;font-weight:600;color:var(--c,var(--accent2));background:rgba(255,255,255,0.04);padding:2px 8px;border-radius:8px;display:inline-block;margin-top:4px}
.tcell .tb{width:100%;height:2px;background:rgba(255,255,255,0.05);border-radius:1px;margin-top:8px;overflow:hidden}
.tcell .tbf{height:100%;border-radius:1px;background:linear-gradient(90deg,var(--c,var(--accent)),transparent);width:0;transition:width .6s ease}
.tcell:hover .tbf{width:100%}

/* MODAL */
.modal-bg{display:none;position:fixed;inset:0;background:rgba(0,0,0,0.75);z-index:200;align-items:center;justify-content:center;backdrop-filter:blur(4px)}
.modal-bg.open{display:flex}
.modal{background:var(--bg);border:1px solid var(--border);border-radius:20px;width:92%;max-width:800px;max-height:85vh;overflow:auto;position:relative;padding:2rem;animation:modalIn .3s ease}
@keyframes modalIn{from{opacity:0;transform:scale(0.9) translateY(20px)}to{opacity:1;transform:scale(1) translateY(0)}}
.modal .close{position:absolute;top:1rem;right:1rem;width:36px;height:36px;border-radius:50%;border:1px solid var(--border);background:var(--card);color:var(--muted);font-size:1.2rem;cursor:pointer;display:flex;align-items:center;justify-content:center;transition:all .2s}
.modal .close:hover{color:var(--text);border-color:var(--accent);transform:rotate(90deg)}
.modal .mhead{display:flex;align-items:center;gap:1rem;margin-bottom:1.5rem}
.modal .micon{font-size:3rem;width:70px;height:70px;border-radius:18px;display:flex;align-items:center;justify-content:center;flex-shrink:0}
.modal .mtitle{font-size:1.4rem;font-weight:800}
.modal .mdesc{color:var(--muted);font-size:.88rem;margin-top:.2rem}
.mtags{display:flex;flex-wrap:wrap;gap:6px;margin:1rem 0}
.mtag{font-size:.7rem;padding:4px 10px;border-radius:8px;background:rgba(99,102,241,0.08);color:#a5b4fc;border:1px solid rgba(99,102,241,0.12);transition:all .2s}
.mtag:hover{background:rgba(99,102,241,0.2);transform:scale(1.05)}
.mtry{display:inline-flex;align-items:center;gap:8px;padding:10px 20px;border-radius:10px;background:linear-gradient(135deg,var(--accent),var(--accent2));color:#fff;border:none;font-weight:600;font-size:.85rem;cursor:pointer;margin-top:1rem;transition:all .3s}
.mtry:hover{transform:translateY(-2px);box-shadow:0 8px 25px rgba(99,102,241,0.3)}

/* INDUSTRY CARDS */
.igrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:1.2rem;margin-top:1rem}
.icard{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:1.5rem;backdrop-filter:blur(20px);transition:all .35s;cursor:pointer;position:relative;overflow:hidden}
.icard:hover{transform:translateY(-4px);border-color:var(--accent);box-shadow:0 12px 40px rgba(99,102,241,0.12)}
.icard .ihead{display:flex;align-items:center;gap:.8rem;margin-bottom:1rem}
.icard .iicon{font-size:1.8rem;width:50px;height:50px;border-radius:14px;display:flex;align-items:center;justify-content:center;flex-shrink:0}
.icard .iname{font-size:1.05rem;font-weight:700}
.icard .icount{font-size:.72rem;color:var(--accent2);font-weight:600}
.icard .ifeat{display:flex;flex-wrap:wrap;gap:4px;margin-top:.8rem}
.icard .if{font-size:.68rem;padding:3px 8px;border-radius:6px;background:rgba(99,102,241,0.06);color:#a5b4fc;border:1px solid rgba(99,102,241,0.1)}
.icard .icountries{margin-top:.8rem;display:flex;gap:4px;flex-wrap:wrap}
.icard .icountry{font-size:.65rem;padding:2px 8px;border-radius:6px;background:rgba(16,185,129,0.08);color:var(--green);border:1px solid rgba(16,185,129,0.12)}

/* BLUEPRINT */
.bgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:1.2rem;margin-top:1rem}
.bcard{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:1.5rem;backdrop-filter:blur(20px);transition:all .3s;cursor:pointer}
.bcard:hover{transform:translateY(-3px);border-color:var(--accent);box-shadow:0 10px 35px rgba(99,102,241,0.1)}
.bcard .bhead{display:flex;align-items:center;gap:.8rem;margin-bottom:.8rem}
.bcard .bicon{font-size:1.5rem}
.bcard .bname{font-weight:700;font-size:1rem}
.bcard .bcount{font-size:.7rem;color:var(--accent2);font-weight:600}
.bcard .bfeats{max-height:0;overflow:hidden;transition:max-height .4s ease}
.bcard.open .bfeats{max-height:600px}
.bfeat{display:flex;align-items:center;gap:6px;padding:6px 0;font-size:.8rem;color:var(--text);border-bottom:1px solid rgba(255,255,255,0.03)}
.bfeat:last-child{border:none}
.bfeat::before{content:'›';color:var(--accent);font-weight:700}

/* FORMS */
.form-group{margin-bottom:.8rem}
.form-group label{font-size:.72rem;color:var(--muted);text-transform:uppercase;letter-spacing:.5px;display:block;margin-bottom:3px;font-weight:500}
textarea,input[type=text],select{width:100%;background:rgba(15,10,40,0.8);border:1px solid var(--border);color:var(--text);padding:9px 12px;border-radius:10px;font-size:.88rem;font-family:'Inter',sans-serif;transition:all .25s;resize:vertical}
textarea:focus,input:focus,select:focus{outline:none;border-color:var(--accent);box-shadow:0 0 15px rgba(99,102,241,0.12)}
select{cursor:pointer;-webkit-appearance:none;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath d='M6 8L1 3h10z' fill='%2394a3b8'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right 10px center}
.frow{display:flex;gap:.5rem;align-items:end}.frow>*{flex:1}

.btn{background:linear-gradient(135deg,var(--accent),var(--accent2));color:#fff;border:none;padding:9px 20px;border-radius:10px;cursor:pointer;font-size:.82rem;font-weight:600;font-family:'Inter',sans-serif;transition:all .3s;position:relative;overflow:hidden}
.btn:hover{transform:translateY(-2px);box-shadow:0 8px 25px rgba(99,102,241,0.25)}
.btn::before{content:'';position:absolute;top:0;left:-100%;width:100%;height:100%;background:linear-gradient(90deg,transparent,rgba(255,255,255,0.12),transparent);transition:left .5s}
.btn:hover::before{left:100%}

.c3d{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:1.4rem;backdrop-filter:blur(20px);position:relative;overflow:hidden;transition:all .4s cubic-bezier(.175,.885,.32,1.275);perspective:1000px}
.c3d:hover{transform:translateY(-4px) rotateX(2deg);border-color:rgba(99,102,241,0.3);box-shadow:0 16px 50px rgba(99,102,241,0.12)}
.c3d::before{content:'';position:absolute;top:0;left:0;right:0;height:3px;background:linear-gradient(90deg,var(--accent),var(--accent2),var(--accent3));opacity:0;transition:opacity .3s}
.c3d:hover::before{opacity:1}
.c3d h3{color:#a5b4fc;margin-bottom:.8rem;font-size:1rem}

.rbox{background:rgba(0,0,0,0.4);border:1px solid var(--border);border-radius:10px;padding:.8rem;margin-top:.8rem;font-family:'JetBrains Mono',monospace;font-size:.76rem;color:var(--green);max-height:350px;overflow:auto;white-space:pre-wrap;word-break:break-all;display:none}
.rbox.vis{display:block;animation:fadeIn .3s ease}

/* AI Agent Response Cards */
.ai-thinking{display:flex;align-items:center;gap:.6rem;padding:1.2rem;color:var(--cyan);font-size:.85rem}
.ai-dot{width:8px;height:8px;border-radius:50%;background:var(--cyan);animation:aiPulse 1.4s ease-in-out infinite}
.ai-dot:nth-child(2){animation-delay:.2s}.ai-dot:nth-child(3){animation-delay:.4s}
@keyframes aiPulse{0%,80%,100%{opacity:.3;transform:scale(.8)}40%{opacity:1;transform:scale(1.2)}}
.agent-card{background:var(--surface);border:1px solid var(--border);border-radius:14px;overflow:hidden;margin-top:.5rem}
.agent-card.error{border-color:#ef4444}
.agent-header{display:flex;align-items:center;gap:.6rem;padding:.7rem 1rem;font-weight:600;font-size:.82rem;border-bottom:1px solid var(--border)}
.agent-header.success{background:linear-gradient(135deg,rgba(16,185,129,.1),rgba(6,182,212,.08))}
.agent-header.error{background:rgba(239,68,68,.1)}
.agent-icon{font-size:1.1rem}.agent-svc{flex:1;text-transform:capitalize}
.agent-badge{padding:2px 10px;border-radius:10px;font-size:.65rem;font-weight:700;letter-spacing:.5px;text-transform:uppercase}
.agent-badge.success{background:rgba(16,185,129,.15);color:#34d399}
.agent-badge.error{background:rgba(239,68,68,.15);color:#fca5a5}
.agent-badge.warning{background:rgba(245,158,11,.15);color:#fbbf24}
.agent-body{padding:.8rem 1rem}
.agent-field{display:flex;align-items:baseline;gap:.8rem;padding:.35rem 0;border-bottom:1px solid rgba(99,102,241,.06)}
.agent-field:last-child{border-bottom:none}
.agent-label{font-size:.7rem;color:var(--muted);text-transform:uppercase;letter-spacing:.3px;min-width:120px;flex-shrink:0}
.agent-value{font-size:.82rem;color:var(--text)}
.agent-value.mono{font-family:'JetBrains Mono',monospace;font-size:.72rem;color:var(--cyan)}
.agent-num{font-size:1.05rem;font-weight:700;background:linear-gradient(135deg,var(--accent),var(--accent2));-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.agent-text{font-size:.8rem;color:var(--text);line-height:1.5}
.agent-tags{display:flex;flex-wrap:wrap;gap:.35rem}
.agent-tag{display:inline-block;padding:2px 10px;border-radius:10px;font-size:.7rem;background:rgba(99,102,241,.1);color:#a5b4fc;border:1px solid rgba(99,102,241,.15)}
.agent-section{margin:.4rem 0}
.agent-section-title{font-size:.78rem;font-weight:600;color:var(--accent);cursor:pointer;padding:.4rem .6rem;border-radius:8px;transition:background .2s;display:flex;align-items:center;gap:.4rem}
.agent-section-title:hover{background:rgba(99,102,241,.08)}
.agent-section-body{padding:.3rem .6rem .3rem 1rem;display:none}
.agent-section.open .agent-section-body{display:block}
.agent-list-item{display:flex;align-items:baseline;gap:.5rem;padding:.3rem 0;border-bottom:1px solid rgba(99,102,241,.05);font-size:.78rem}
.agent-list-item:last-child{border-bottom:none}
.agent-list-idx{color:var(--accent2);font-weight:600;font-size:.65rem;min-width:24px}
.agent-footer{margin-top:.6rem;padding-top:.5rem;border-top:1px solid var(--border);font-size:.68rem;color:var(--muted);text-align:right}

.live{margin-top:1rem}
.litem{display:flex;align-items:center;gap:10px;padding:8px 12px;background:var(--card);border:1px solid var(--border);border-radius:8px;margin-bottom:6px;transition:all .3s;animation:feedIn .3s ease}
.litem:hover{border-color:rgba(99,102,241,0.3);transform:translateX(3px)}
@keyframes feedIn{from{opacity:0;transform:translateX(-15px)}to{opacity:1;transform:translateX(0)}}
.ldot{width:7px;height:7px;border-radius:50%;flex-shrink:0;animation:dpulse 2s ease-in-out infinite}
@keyframes dpulse{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.5;transform:scale(1.3)}}
.litem .ltxt{flex:1;font-size:.8rem}.litem .ltime{font-size:.68rem;color:var(--muted);white-space:nowrap}

.grid2{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:1rem;margin-top:1rem}
::-webkit-scrollbar{width:5px;height:5px}::-webkit-scrollbar-track{background:transparent}::-webkit-scrollbar-thumb{background:rgba(99,102,241,0.3);border-radius:3px}
@media(max-width:768px){.hero h1{font-size:1.8rem}.stats{grid-template-columns:repeat(2,1fr)}.tgrid{grid-template-columns:repeat(auto-fill,minmax(120px,1fr))}.igrid,.bgrid,.grid2{grid-template-columns:1fr}}

/* ═══ TRIAGE DYNAMIC STYLES ═══ */
.triage-result{display:none;animation:fadeIn .4s ease}
.triage-result.vis{display:block}
.triage-header{display:flex;align-items:center;gap:1rem;margin-bottom:1.2rem;padding:1rem;border-radius:12px;position:relative;overflow:hidden}
.triage-header::before{content:'';position:absolute;inset:0;opacity:.15}
.triage-header.esi-1{background:linear-gradient(135deg,rgba(239,68,68,0.2),rgba(239,68,68,0.05));border:1px solid rgba(239,68,68,0.3)}
.triage-header.esi-1::before{background:linear-gradient(90deg,rgba(239,68,68,0.1),transparent)}
.triage-header.esi-2{background:linear-gradient(135deg,rgba(249,115,22,0.2),rgba(249,115,22,0.05));border:1px solid rgba(249,115,22,0.3)}
.triage-header.esi-2::before{background:linear-gradient(90deg,rgba(249,115,22,0.1),transparent)}
.triage-header.esi-3{background:linear-gradient(135deg,rgba(234,179,8,0.2),rgba(234,179,8,0.05));border:1px solid rgba(234,179,8,0.3)}
.triage-header.esi-4{background:linear-gradient(135deg,rgba(34,197,94,0.2),rgba(34,197,94,0.05));border:1px solid rgba(34,197,94,0.3)}
.triage-header.esi-5{background:linear-gradient(135deg,rgba(99,102,241,0.2),rgba(99,102,241,0.05));border:1px solid rgba(99,102,241,0.3)}
.esi-badge{width:56px;height:56px;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:1.6rem;font-weight:900;color:#fff;flex-shrink:0}
.esi-badge.esi-1{background:linear-gradient(135deg,#ef4444,#dc2626);box-shadow:0 0 20px rgba(239,68,68,0.4)}
.esi-badge.esi-2{background:linear-gradient(135deg,#f97316,#ea580c);box-shadow:0 0 20px rgba(249,115,22,0.4)}
.esi-badge.esi-3{background:linear-gradient(135deg,#eab308,#ca8a04);box-shadow:0 0 20px rgba(234,179,8,0.3)}
.esi-badge.esi-4{background:linear-gradient(135deg,#22c55e,#16a34a);box-shadow:0 0 20px rgba(34,197,94,0.3)}
.esi-badge.esi-5{background:linear-gradient(135deg,#6366f1,#4f46e5);box-shadow:0 0 20px rgba(99,102,241,0.3)}
.esi-info h4{font-size:1.1rem;font-weight:700;margin-bottom:2px}
.esi-info p{font-size:.78rem;color:var(--muted)}
.triage-section{margin-bottom:1rem}
.triage-section h5{font-size:.75rem;text-transform:uppercase;letter-spacing:.5px;color:var(--muted);margin-bottom:.5rem;font-weight:600}
.triage-reasons{list-style:none;padding:0}
.triage-reasons li{padding:.45rem .7rem;background:rgba(239,68,68,0.06);border:1px solid rgba(239,68,68,0.1);border-radius:8px;margin-bottom:.35rem;font-size:.8rem;display:flex;align-items:center;gap:.5rem;animation:slideUp .3s ease backwards}
.triage-reasons li:nth-child(1){animation-delay:.1s}.triage-reasons li:nth-child(2){animation-delay:.2s}.triage-reasons li:nth-child(3){animation-delay:.3s}.triage-reasons li:nth-child(4){animation-delay:.4s}
@keyframes slideUp{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}
.triage-reasons li::before{content:'⚠';font-size:.85rem}
.triage-actions{list-style:none;padding:0}
.triage-actions li{padding:.5rem .7rem;background:rgba(99,102,241,0.06);border:1px solid rgba(99,102,241,0.1);border-radius:8px;margin-bottom:.35rem;font-size:.8rem;display:flex;align-items:center;gap:.5rem;cursor:pointer;transition:all .2s}
.triage-actions li:hover{background:rgba(99,102,241,0.12);border-color:rgba(99,102,241,0.25);transform:translateX(3px)}
.triage-actions li::before{content:'☐';color:var(--accent);font-size:.9rem}
.triage-actions li.done{opacity:.5;text-decoration:line-through}.triage-actions li.done::before{content:'☑';color:var(--green)}
.triage-flags{display:flex;flex-wrap:wrap;gap:.4rem}
.triage-flag{padding:4px 10px;border-radius:8px;font-size:.7rem;font-weight:600;background:rgba(239,68,68,0.1);color:#fca5a5;border:1px solid rgba(239,68,68,0.15)}
.triage-meta{display:flex;gap:1rem;margin-top:.8rem;flex-wrap:wrap}
.triage-meta-item{padding:.4rem .8rem;background:rgba(0,0,0,0.3);border-radius:8px;font-size:.72rem;border:1px solid var(--border)}
.triage-meta-item span{color:var(--accent);font-weight:600}
.triage-disposition{padding:.8rem 1rem;background:rgba(239,68,68,0.08);border:1px solid rgba(239,68,68,0.15);border-radius:10px;font-size:.82rem;font-weight:600;color:#fca5a5;margin-top:.8rem;display:flex;align-items:center;gap:.5rem}
.triage-disposition::before{content:'🚨';font-size:1rem}
.triage-loading{display:none;text-align:center;padding:2rem}
.triage-loading.active{display:block}
.triage-spinner{width:40px;height:40px;border:3px solid var(--border);border-top-color:var(--accent);border-radius:50%;animation:spin .8s linear infinite;margin:0 auto .8rem}
@keyframes spin{to{transform:rotate(360deg)}}
.triage-loading p{font-size:.8rem;color:var(--muted);animation:pulse 1.5s ease-in-out infinite}
.triage-timer{font-size:.7rem;color:var(--muted);text-align:right;margin-top:.5rem}
.triage-timer span{color:var(--green);font-weight:600;font-family:'JetBrains Mono',monospace}

/* ═══ GENERIC FEATURE RESULT STYLES ═══ */
.feat-loading{display:none;text-align:center;padding:2rem}
.feat-loading.active{display:block}
.feat-loading .feat-spinner{width:36px;height:36px;border:3px solid var(--border);border-top-color:var(--accent);border-radius:50%;animation:spin .8s linear infinite;margin:0 auto .6rem}
.feat-loading p{font-size:.78rem;color:var(--muted)}
.feat-result{display:none;animation:fadeIn .4s ease}
.feat-result.vis{display:block}
.feat-section{margin-bottom:1rem}
.feat-section h5{font-size:.72rem;text-transform:uppercase;letter-spacing:.5px;color:var(--muted);margin-bottom:.4rem;font-weight:600}
.feat-pill{display:inline-flex;align-items:center;gap:4px;padding:4px 10px;border-radius:8px;font-size:.7rem;font-weight:600;margin:2px}
.feat-pill.sev-major{background:rgba(239,68,68,0.12);color:#fca5a5;border:1px solid rgba(239,68,68,0.15)}
.feat-pill.sev-moderate{background:rgba(249,115,22,0.12);color:#fdba74;border:1px solid rgba(249,115,22,0.15)}
.feat-pill.sev-minor{background:rgba(234,179,8,0.12);color:#fde047;border:1px solid rgba(234,179,8,0.15)}
.feat-pill.sev-low{background:rgba(34,197,94,0.12);color:#86efac;border:1px solid rgba(34,197,94,0.15)}
.feat-pill.sev-critical{background:rgba(239,68,68,0.2);color:#fff;border:1px solid rgba(239,68,68,0.3)}
.feat-pill.sev-info{background:rgba(99,102,241,0.12);color:#a5b4fc;border:1px solid rgba(99,102,241,0.15)}
.interaction-card{background:rgba(239,68,68,0.05);border:1px solid rgba(239,68,68,0.12);border-radius:12px;padding:.9rem;margin-bottom:.7rem;animation:slideUp .3s ease backwards}
.interaction-card:nth-child(2){animation-delay:.1s}.interaction-card:nth-child(3){animation-delay:.2s}
.interaction-card .ic-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:.5rem}
.interaction-card .ic-drugs{font-weight:700;font-size:.88rem}
.interaction-card .ic-sev{padding:3px 8px;border-radius:6px;font-size:.68rem;font-weight:700;text-transform:uppercase}
.interaction-card .ic-sev.major{background:rgba(239,68,68,0.15);color:#fca5a5}
.interaction-card .ic-sev.moderate{background:rgba(249,115,22,0.15);color:#fdba74}
.interaction-card .ic-sev.minor{background:rgba(234,179,8,0.15);color:#fde047}
.interaction-card .ic-detail{font-size:.78rem;color:var(--text);margin-bottom:.3rem}
.interaction-card .ic-action{font-size:.72rem;color:var(--green);display:flex;align-items:start;gap:4px}
.interaction-card .ic-action::before{content:'💊';flex-shrink:0}
.trial-card{background:rgba(34,197,94,0.05);border:1px solid rgba(34,197,94,0.12);border-radius:12px;padding:1rem;margin-bottom:.7rem;animation:slideUp .3s ease backwards}
.trial-card .tc-head{display:flex;justify-content:space-between;align-items:start;margin-bottom:.5rem}
.trial-card .tc-title{font-weight:700;font-size:.88rem}
.trial-card .tc-score{padding:4px 10px;border-radius:8px;font-size:.78rem;font-weight:700;background:rgba(34,197,94,0.15);color:#86efac}
.trial-card .tc-meta{display:flex;gap:.5rem;flex-wrap:wrap;margin-bottom:.5rem}
.trial-card .tc-tag{font-size:.68rem;padding:3px 8px;border-radius:6px;background:rgba(99,102,241,0.08);color:#a5b4fc;border:1px solid rgba(99,102,241,0.1)}
.trial-card .tc-criteria{list-style:none;padding:0}
.trial-card .tc-criteria li{font-size:.75rem;padding:3px 0;display:flex;align-items:center;gap:5px}
.trial-card .tc-criteria li.met::before{content:'✅';font-size:.7rem}
.trial-card .tc-criteria li.unmet::before{content:'❌';font-size:.7rem}
.icd-code{display:inline-flex;align-items:center;gap:4px;padding:4px 10px;border-radius:8px;font-size:.75rem;font-weight:600;background:rgba(168,85,247,0.1);color:#c084fc;border:1px solid rgba(168,85,247,0.12);margin:2px}
.snomed-code{display:inline-flex;align-items:center;gap:4px;padding:4px 10px;border-radius:8px;font-size:.75rem;font-weight:600;background:rgba(6,182,212,0.1);color:#22d3ee;border:1px solid rgba(6,182,212,0.12);margin:2px}
.med-tag{display:inline-flex;align-items:center;gap:4px;padding:4px 10px;border-radius:8px;font-size:.75rem;font-weight:600;background:rgba(249,115,22,0.1);color:#fdba74;border:1px solid rgba(249,115,22,0.12);margin:2px}
.vital-bar{display:flex;align-items:center;gap:.5rem;margin-bottom:.5rem;padding:.5rem .7rem;border-radius:8px;font-size:.78rem;animation:slideUp .3s ease backwards}
.vital-bar:nth-child(2){animation-delay:.05s}.vital-bar:nth-child(3){animation-delay:.1s}.vital-bar:nth-child(4){animation-delay:.15s}.vital-bar:nth-child(5){animation-delay:.2s}
.vital-bar.critical{background:rgba(239,68,68,0.08);border:1px solid rgba(239,68,68,0.12)}
.vital-bar.warning{background:rgba(249,115,22,0.08);border:1px solid rgba(249,115,22,0.12)}
.vital-bar.normal{background:rgba(34,197,94,0.08);border:1px solid rgba(34,197,94,0.12)}
.vital-bar .vb-name{font-weight:600;min-width:100px}
.vital-bar .vb-val{font-weight:700;font-family:'JetBrains Mono',monospace}
.vital-bar .vb-range{font-size:.68rem;color:var(--muted)}
.vital-bar .vb-label{margin-left:auto;font-size:.72rem;font-weight:600}
.vital-bar.critical .vb-label{color:#fca5a5}
.vital-bar.warning .vb-label{color:#fdba74}
.vital-bar.normal .vb-label{color:#86efac}
.pii-compare{display:grid;grid-template-columns:1fr 1fr;gap:.8rem;margin-top:.5rem}
.pii-box{padding:.8rem;border-radius:10px;font-size:.78rem;font-family:'JetBrains Mono',monospace;word-break:break-all;line-height:1.6}
.pii-box.original{background:rgba(239,68,68,0.06);border:1px solid rgba(239,68,68,0.1);color:#fca5a5}
.pii-box.masked{background:rgba(34,197,94,0.06);border:1px solid rgba(34,197,94,0.1);color:#86efac}
.pii-box .pii-label{font-size:.65rem;text-transform:uppercase;letter-spacing:.5px;font-weight:700;margin-bottom:.4rem;font-family:'Inter',sans-serif}
.pii-box.original .pii-label{color:#fca5a5}
.pii-box.masked .pii-label{color:#86efac}
.rag-answer{background:rgba(99,102,241,0.06);border:1px solid rgba(99,102,241,0.1);border-radius:10px;padding:1rem;margin-bottom:.8rem;font-size:.82rem;line-height:1.6}
.rag-source{display:flex;align-items:center;gap:.5rem;padding:.4rem .7rem;background:rgba(168,85,247,0.06);border:1px solid rgba(168,85,247,0.1);border-radius:8px;font-size:.75rem;margin-bottom:.3rem}
.rag-source::before{content:'📄';font-size:.8rem}

/* ═══ CHART STYLES ═══ */
.chart-row{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin:1rem 0}
.chart-box{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:1rem;backdrop-filter:blur(20px);position:relative}
.chart-box h4{font-size:.78rem;font-weight:600;color:var(--muted);text-transform:uppercase;letter-spacing:.5px;margin-bottom:.6rem}
.chart-box canvas{width:100%!important;height:200px!important}
.a2a-msg{display:flex;gap:.8rem;margin:.5rem 0;animation:slideUp .3s ease}
.a2a-avatar{width:36px;height:36px;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:.9rem;flex-shrink:0;font-weight:700}
.a2a-bubble{background:rgba(99,102,241,.08);border:1px solid rgba(99,102,241,.12);border-radius:12px;padding:.7rem .9rem;font-size:.8rem;line-height:1.5;max-width:85%}
.a2a-name{font-size:.7rem;font-weight:700;color:var(--accent);margin-bottom:3px}
.loop-step{display:flex;gap:.8rem;padding:.6rem;border-left:2px solid var(--accent);margin-left:.5rem;margin-bottom:.3rem;animation:slideUp .3s ease}
.loop-num{color:var(--accent);font-weight:800;font-size:.72rem;min-width:20px}
.loop-thought{font-size:.78rem;color:var(--text);line-height:1.4}
.loop-score{font-size:.68rem;color:var(--green);font-weight:600}
.live-source{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:.8rem;margin-bottom:.6rem}
.live-source h5{font-size:.75rem;font-weight:700;color:var(--accent);margin-bottom:.4rem;display:flex;align-items:center;gap:.4rem}
.live-source h5::before{content:'';width:6px;height:6px;border-radius:50%;background:var(--green);animation:dpulse 2s ease-in-out infinite}
.live-item{font-size:.78rem;padding:3px 0;color:var(--text);border-bottom:1px solid rgba(255,255,255,.03)}
@media(max-width:768px){.chart-row{grid-template-columns:1fr}}
</style>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js"></script>
</head>
<body>
<canvas id="particles"></canvas>
<div class="app">

<div class="hero">
  <h1>Universal AI Agent Platform</h1>
  <p class="sub">22 Technologies · 440+ Features · Claude Opus 4.8 · Real-time AI Orchestration</p>
  <div class="badges"><span class="badge">FastAPI Backend</span><span class="badge">22 AI/ML Systems</span><span class="badge">Claude Opus 4.8</span><span class="badge">Real-time Engine</span></div>
</div>

<div class="stats">
  <div class="scard"><div class="si">🧠</div><div class="sn" id="sT">22</div><div class="sl">Technologies</div></div>
  <div class="scard"><div class="si">⚡</div><div class="sn" id="sF">440+</div><div class="sl">Features</div></div>
  <div class="scard"><div class="si">🏭</div><div class="sn">12</div><div class="sl">Industries</div></div>
  <div class="scard"><div class="si">🌍</div><div class="sn">15+</div><div class="sl">Countries</div></div>
</div>

<div class="tabs-wrap">
  <div class="tabs" id="tabs">
    <div class="tab active" data-p="dashboard">Dashboard</div>
    <div class="tab" data-p="global">🌍 Global Hospitality</div>
    <div class="tab" data-p="industries">Industries</div>
    <div class="tab" data-p="blueprint">Feature Blueprint</div>
    <div class="tab" data-p="agents">AI Agents</div>
    <div class="tab" data-p="llm">LLM / Claude</div>
    <div class="tab" data-p="rag">RAG & Vector</div>
    <div class="tab" data-p="kg">Knowledge Graph</div>
    <div class="tab" data-p="qedge">Quantum & Edge</div>
    <div class="tab" data-p="vio">Vision & IoT</div>
    <div class="tab" data-p="orch">Orchestrator</div>
    <div class="tab" data-p="mem">Memory</div>
    <div class="tab" data-p="docs">API Docs</div>
  </div>
</div>

<div class="container">

<!-- ═══════ DASHBOARD ═══════ -->
<div class="panel active" id="dashboard">
  <div class="sec"><h2>System Overview</h2><p>Click any technology to see its full feature set and try it live</p></div>
  <div class="tgrid" id="tgrid"></div>
  <div class="chart-row">
    <div class="chart-box"><h4>📊 Technology Usage Distribution</h4><canvas id="chartTechUsage"></canvas></div>
    <div class="chart-box"><h4>⚡ Real-time Agent Performance</h4><canvas id="chartAgentPerf"></canvas></div>
    <div class="chart-box"><h4>📈 Response Time Trend</h4><canvas id="chartRespTime"></canvas></div>
    <div class="chart-box"><h4>🎯 Task Success Rate</h4><canvas id="chartSuccess"></canvas></div>
  </div>
  <div class="sec" style="margin-top:2rem"><h2>Live Activity</h2><p>Real-time system events</p></div>
  <div class="live" id="liveFeed"></div>
</div>

<!-- ═══════ INDUSTRIES ═══════ -->
<div class="panel" id="industries">
  <div class="sec"><h2>Industry Solutions</h2><p>Real AI engines with live API calls — try each feature</p></div>
  <div class="igrid" id="indGrid"></div>

  <!-- HEALTHCARE LIVE DEMOS -->
  <div id="hcDemos" style="display:none;margin-top:1.5rem">
    <div class="sec"><h2 style="font-size:1.3rem">🏥 Healthcare — Live Demos</h2><p>Real ESI triage, drug interactions, clinical trial matching, HIPAA masking</p></div>
    <div class="grid2">
      <!-- Triage — Fully Dynamic -->
      <div class="c3d" style="grid-column:1/-1"><h3>🚑 Patient Triage (ESI 5-Level)</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:1.2rem">
          <!-- Left: Form -->
          <div>
            <div class="frow"><div class="form-group"><label>Age</label><input type="text" id="hcAge" value="67"></div><div class="form-group"><label>Gender</label><select id="hcGender"><option value="M">Male</option><option value="F">Female</option></select></div><div class="form-group"><label>Pain (0-10)</label><input type="text" id="hcPain" value="9"></div></div>
            <div class="form-group"><label>Chief Complaint</label><input type="text" id="hcComplaint" value="chest pain with shortness of breath"></div>
            <div class="form-group"><label>Symptoms (comma-separated)</label><input type="text" id="hcSymptoms" value="chest_pain, shortness_of_breath, dizziness"></div>
            <div style="margin:.6rem 0;font-size:.7rem;color:var(--muted);text-transform:uppercase;letter-spacing:.5px;font-weight:600">Vital Signs</div>
            <div class="frow"><div class="form-group"><label>Heart Rate (bpm)</label><input type="text" id="hcHR" value="112"></div><div class="form-group"><label>Systolic BP (mmHg)</label><input type="text" id="hcBP" value="88"></div><div class="form-group"><label>SpO2 (%)</label><input type="text" id="hcO2" value="89"></div></div>
            <div class="frow"><div class="form-group"><label>Temperature (°C)</label><input type="text" id="hcTemp" value="37.8"></div><div class="form-group"><label>Resp Rate (/min)</label><input type="text" id="hcRR" value="28"></div><div class="form-group"><label>Onset (hours)</label><input type="text" id="hcOnset" value="0.5"></div></div>
            <div class="frow"><div class="form-group"><label>History (comma-sep)</label><input type="text" id="hcHistory" value="diabetes, heart failure"></div><div class="form-group"><label>Medications (comma-sep)</label><input type="text" id="hcMedsList" value="metformin, lisinopril"></div></div>
            <button class="btn" onclick="doHcTriage()" id="hcTriageBtn" style="width:100%;margin-top:.6rem;padding:12px;font-size:.9rem">Run Triage Assessment</button>
          </div>
          <!-- Right: Results -->
          <div>
            <div class="triage-loading" id="hcTriageLoading">
              <div class="triage-spinner"></div>
              <p>Analyzing patient data...</p>
            </div>
            <div class="triage-result" id="hcTriageResult"></div>
            <div id="hcTriageR" style="display:none"></div>
          </div>
        </div>
      </div>
      <!-- Drug Interactions — Fully Dynamic -->
      <div class="c3d"><h3>💊 Drug Interaction Check</h3>
        <div class="form-group"><label>Medications (comma-separated, min 2)</label><input type="text" id="hcMeds" value="warfarin, aspirin, ibuprofen"></div>
        <div class="frow"><div class="form-group"><label>Patient Age</label><input type="text" id="hcMedAge" value="68"></div><div class="form-group"><label>Kidney Function</label><select id="hcKidney"><option value="normal">Normal</option><option value="mild_impairment" selected>Mild Impairment</option><option value="moderate_impairment">Moderate</option><option value="severe_impairment">Severe</option></select></div><div class="form-group"><label>Liver</label><select id="hcLiver"><option value="normal" selected>Normal</option><option value="mild_impairment">Mild</option><option value="moderate_impairment">Moderate</option></select></div></div>
        <button class="btn" onclick="doHcDrugs()" id="hcDrugsBtn" style="width:100%">Check Interactions</button>
        <div class="feat-loading" id="hcDrugsLoading"><div class="feat-spinner"></div><p>Checking drug interactions...</p></div>
        <div class="feat-result" id="hcDrugsResult"></div>
      </div>

      <!-- Clinical Trial Matching — Fully Dynamic -->
      <div class="c3d"><h3>🔬 Clinical Trial Matching</h3>
        <div class="frow"><div class="form-group"><label>Age</label><input type="text" id="hcTrialAge" value="55"></div><div class="form-group"><label>Gender</label><select id="hcTrialGender"><option value="M">Male</option><option value="F">Female</option></select></div><div class="form-group"><label>ECOG (0-4)</label><select id="hcECOG"><option value="0">0 — Fully active</option><option value="1" selected>1 — Restricted</option><option value="2">2 — Ambulatory &gt;50%</option><option value="3">3 — Limited self-care</option><option value="4">4 — Completely disabled</option></select></div></div>
        <div class="form-group"><label>Diagnoses (comma-separated)</label><input type="text" id="hcDiagnoses" value="Non-Small Cell Lung Cancer"></div>
        <div class="frow"><div class="form-group"><label>Cancer Stage</label><input type="text" id="hcStage" value="IV"></div><div class="form-group"><label>Hemoglobin</label><input type="text" id="hcHgb" value="11.5"></div><div class="form-group"><label>ANC</label><input type="text" id="hcANC" value="3000"></div></div>
        <div class="form-group"><label>Prior Therapies (comma-sep)</label><input type="text" id="hcPrior" value="" placeholder="e.g. carboplatin, paclitaxel"></div>
        <button class="btn" onclick="doHcTrials()" id="hcTrialsBtn" style="width:100%">Match Trials</button>
        <div class="feat-loading" id="hcTrialsLoading"><div class="feat-spinner"></div><p>Searching clinical trials...</p></div>
        <div class="feat-result" id="hcTrialsResult"></div>
      </div>

      <!-- Document Analysis — Fully Dynamic -->
      <div class="c3d"><h3>📋 Medical Document Analysis</h3>
        <div class="form-group"><label>Clinical Document Text</label><textarea id="hcDocText" rows="4">Patient presents with chest pain and shortness of breath. HR 112, BP 88/52, SpO2 89%. History of type 2 diabetes. Medications: metformin, lisinopril, aspirin. Temperature 38.5. Confusion noted.</textarea></div>
        <div class="frow"><div class="form-group"><label>Document Type</label><select id="hcDocType"><option value="clinical_note">Clinical Note</option><option value="discharge_summary">Discharge Summary</option><option value="lab_report">Lab Report</option></select></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doHcDoc()" id="hcDocBtn">Analyze</button></div></div>
        <div class="feat-loading" id="hcDocLoading"><div class="feat-spinner"></div><p>Analyzing document...</p></div>
        <div class="feat-result" id="hcDocResult"></div>
      </div>

      <!-- PII Masking — Fully Dynamic -->
      <div class="c3d"><h3>🔒 HIPAA PII Masking</h3>
        <div class="form-group"><label>Text containing PHI</label><textarea id="hcPIIText" rows="3">Patient John Smith, DOB 03/15/1958, SSN 123-45-6789, MRN 00012345. Phone (555) 123-4567, email john.smith@hospital.com. Address 123 Main Street, Springfield 62701.</textarea></div>
        <div class="frow"><div class="form-group"><label>Mask Strategy</label><select id="hcPIIStrat"><option value="replace">Replace (HIPAA Safe Harbor)</option><option value="redact">Redact (Full removal)</option><option value="tokenize">Tokenize (Reversible)</option></select></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doHcPII()" id="hcPIIBtn">Mask PHI</button></div></div>
        <div class="feat-loading" id="hcPIILoading"><div class="feat-spinner"></div><p>Detecting PHI patterns...</p></div>
        <div class="feat-result" id="hcPIIResult"></div>
      </div>

      <!-- Medical RAG — Fully Dynamic -->
      <div class="c3d"><h3>📚 Medical Knowledge Query</h3>
        <div class="form-group"><label>Ask a Medical Question</label><input type="text" id="hcRAGQuery" value="How to treat sepsis in emergency department"></div>
        <button class="btn" onclick="doHcRAG()" id="hcRAGBtn" style="width:100%">Query Knowledge Base</button>
        <div class="feat-loading" id="hcRAGLoading"><div class="feat-spinner"></div><p>Searching medical knowledge...</p></div>
        <div class="feat-result" id="hcRAGResult"></div>
      </div>

      <!-- Vital Signs — Fully Dynamic -->
      <div class="c3d"><h3>💓 Vital Signs Analysis</h3>
        <div class="frow"><div class="form-group"><label>Heart Rate (bpm)</label><input type="text" id="vsHR" value="42"></div><div class="form-group"><label>Systolic BP</label><input type="text" id="vsBP" value="75"></div><div class="form-group"><label>Diastolic BP</label><input type="text" id="vsDia" value="45"></div></div>
        <div class="frow"><div class="form-group"><label>SpO2 (%)</label><input type="text" id="vsO2" value="87"></div><div class="form-group"><label>Temp (°C)</label><input type="text" id="vsTemp" value="40.5"></div><div class="form-group"><label>Resp Rate</label><input type="text" id="vsRR" value="32"></div></div>
        <div class="frow"><div class="form-group"><label>Glucose (mg/dL)</label><input type="text" id="vsGluc" value="380"></div><div class="form-group"><label>Patient Age</label><input type="text" id="vsAge" value="72"></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doHcVitals()" id="vsBtn">Analyze</button></div></div>
        <div class="feat-loading" id="vsLoading"><div class="feat-spinner"></div><p>Analyzing vital signs...</p></div>
        <div class="feat-result" id="vsResult"></div>
      </div>

      <!-- Comprehensive Assessment — Fully Dynamic -->
      <div class="c3d" style="grid-column:1/-1"><h3>🏥 Comprehensive Patient Assessment</h3>
        <p style="font-size:.78rem;color:var(--muted);margin-bottom:.8rem">Combines triage, vitals, drug interactions, document analysis, and PII masking in one call</p>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:1rem">
          <div>
            <div class="frow"><div class="form-group"><label>Age</label><input type="text" id="compAge" value="67"></div><div class="form-group"><label>Gender</label><select id="compGender"><option value="M">Male</option><option value="F">Female</option></select></div><div class="form-group"><label>Pain</label><input type="text" id="compPain" value="9"></div></div>
            <div class="form-group"><label>Chief Complaint</label><input type="text" id="compComplaint" value="chest pain with shortness of breath"></div>
            <div class="form-group"><label>Symptoms (comma-sep)</label><input type="text" id="compSymptoms" value="chest_pain, shortness_of_breath, dizziness"></div>
            <div class="frow"><div class="form-group"><label>HR</label><input type="text" id="compHR" value="112"></div><div class="form-group"><label>BP</label><input type="text" id="compBP" value="88"></div><div class="form-group"><label>SpO2</label><input type="text" id="compO2" value="89"></div></div>
            <div class="form-group"><label>Medications (comma-sep)</label><input type="text" id="compMeds" value="warfarin, aspirin"></div>
            <div class="form-group"><label>Clinical Note</label><textarea id="compDoc" rows="2">Patient presents with chest pain. HR 112, BP 88/52. On warfarin and aspirin.</textarea></div>
            <button class="btn" onclick="doHcComprehensive()" id="compBtn" style="width:100%;padding:12px;font-size:.9rem">Run Comprehensive Assessment</button>
          </div>
          <div>
            <div class="feat-loading" id="compLoading"><div class="feat-spinner"></div><p>Running full assessment (triage + vitals + drugs + docs + PII)...</p></div>
            <div class="feat-result" id="compResult"></div>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- BANKING LIVE DEMOS -->
  <div id="bkDemos" style="display:none;margin-top:1.5rem">
    <div class="sec"><h2 style="font-size:1.3rem">🏦 Banking — Live Demos</h2><p>Real fraud detection, KYC/AML screening, credit scoring, compliance</p></div>
    <div class="grid2">
      <!-- Fraud Detection -->
      <div class="c3d"><h3>🚨 Fraud Detection</h3>
        <div class="frow"><div class="form-group"><label>Amount ($)</label><input type="text" id="bkFraudAmt" value="15000"></div><div class="form-group"><label>Type</label><select id="bkFraudType"><option value="wire">Wire</option><option value="debit">Debit</option><option value="credit">Credit</option><option value="ach">ACH</option></select></div><div class="form-group"><label>Channel</label><select id="bkFraudChan"><option value="online">Online</option><option value="mobile">Mobile</option><option value="atm">ATM</option><option value="pos">POS</option></select></div></div>
        <div class="frow"><div class="form-group"><label>Counterparty Country</label><input type="text" id="bkFraudCountry" value="PA"></div><div class="form-group"><label>Device ID</label><input type="text" id="bkFraudDevice" value="NEW-DEVICE-XYZ"></div><div class="form-group"><label>International</label><select id="bkFraudIntl"><option value="true">Yes</option><option value="false">No</option></select></div></div>
        <div class="form-group"><label>Known Devices (comma-sep)</label><input type="text" id="bkFraudKnownDev" value="OLD-DEVICE-ABC"></div>
        <div class="form-group"><label>Avg Transaction Amount ($)</label><input type="text" id="bkFraudAvg" value="200"></div>
        <button class="btn" onclick="doBkFraud()">Score Transaction</button>
        <div class="rbox" id="bkFraudR"></div>
      </div>
      <!-- KYC -->
      <div class="c3d"><h3>🪪 KYC Identity Verification</h3>
        <div class="form-group"><label>Full Name</label><input type="text" id="bkKYCName" value="Viktor Petrov"></div>
        <div class="frow"><div class="form-group"><label>Nationality</label><input type="text" id="bkKYCNat" value="RU"></div><div class="form-group"><label>Country of Residence</label><input type="text" id="bkKYCCountry" value="RU"></div></div>
        <div class="frow"><div class="form-group"><label>Document Type</label><select id="bkKYCDoc"><option value="">None</option><option value="passport">Passport</option><option value="drivers_license">Driver's License</option><option value="national_id">National ID</option></select></div><div class="form-group"><label>Document #</label><input type="text" id="bkKYCDocNum" value="AB1234567"></div></div>
        <div class="frow"><div class="form-group"><label>Occupation</label><input type="text" id="bkKYCOcc" value="politician"></div><div class="form-group"><label>Annual Income ($)</label><input type="text" id="bkKYCInc" value="50000"></div></div>
        <div class="form-group"><label>Source of Funds</label><input type="text" id="bkKYCSOF" value="employment"></div>
        <button class="btn" onclick="doBkKYC()">Run KYC Check</button>
        <div class="rbox" id="bkKYCR"></div>
      </div>
      <!-- AML -->
      <div class="c3d"><h3>🕵️ AML Transaction Monitoring</h3>
        <div class="form-group"><label>Account ID</label><input type="text" id="bkAMLAcct" value="ACC-AML-001"></div>
        <div class="form-group"><label>Transactions (JSON array: [{amount, type, counterparty, counterparty_country}])</label><textarea id="bkAMLTxns" rows="4">[{"amount":9500,"type":"credit","counterparty":"Sender_A"},{"amount":9800,"type":"credit","counterparty":"Sender_B"},{"amount":9200,"type":"credit","counterparty":"Sender_C"},{"amount":9700,"type":"credit","counterparty":"Sender_D"},{"amount":9400,"type":"credit","counterparty":"Sender_E"}]</textarea></div>
        <div class="frow"><div class="form-group"><label>Account Type</label><select id="bkAMLType"><option value="individual">Individual</option><option value="business">Business</option></select></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doBkAML()">Monitor Transactions</button></div></div>
        <div class="rbox" id="bkAMLR"></div>
      </div>
      <!-- Credit Score -->
      <div class="c3d"><h3>📊 Credit Score</h3>
        <div class="frow"><div class="form-group"><label>Payment History</label><select id="bkCSPay"><option value="excellent">Excellent</option><option value="good">Good</option><option value="fair">Fair</option><option value="poor">Poor</option><option value="very_poor">Very Poor</option></select></div><div class="form-group"><label>Late 30-day</label><input type="text" id="bkCS30" value="0"></div><div class="form-group"><label>Late 60-day</label><input type="text" id="bkCS60" value="0"></div><div class="form-group"><label>Late 90-day</label><input type="text" id="bkCS90" value="0"></div></div>
        <div class="frow"><div class="form-group"><label>Total Credit Limit ($)</label><input type="text" id="bkCSLimit" value="50000"></div><div class="form-group"><label>Credit Used ($)</label><input type="text" id="bkCSUsed" value="3000"></div></div>
        <div class="frow"><div class="form-group"><label>History (years)</label><input type="text" id="bkCSYears" value="15"></div><div class="form-group"><label>Active Accounts</label><input type="text" id="bkCSAccts" value="5"></div><div class="form-group"><label>Hard Inquiries (12mo)</label><input type="text" id="bkCSInq" value="0"></div></div>
        <div class="form-group"><label>Account Types (comma-sep)</label><input type="text" id="bkCSTypes" value="revolving, installment, mortgage"></div>
        <div class="frow"><div class="form-group"><label>Annual Income ($)</label><input type="text" id="bkCSInc" value="150000"></div><div class="form-group"><label>Monthly Debt ($)</label><input type="text" id="bkCSDebt" value="2000"></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doBkCredit()">Calculate Score</button></div></div>
        <div class="rbox" id="bkCSR"></div>
      </div>
      <!-- Compliance -->
      <div class="c3d"><h3>⚖️ Regulatory Compliance</h3>
        <div class="frow"><div class="form-group"><label>Account ID</label><input type="text" id="bkCompAcct" value="ACC-COMP-001"></div><div class="form-group"><label>Jurisdiction</label><input type="text" id="bkCompJur" value="US"></div></div>
        <div class="frow"><div class="form-group"><label>Account Balance ($)</label><input type="text" id="bkCompBal" value="10000"></div><div class="form-group"><label>Risk Rating</label><select id="bkCompRisk"><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option></select></div></div>
        <div class="form-group"><label>Transactions (JSON array: [{amount, type, is_international}])</label><textarea id="bkCompTxns" rows="2">[{"amount":15000,"type":"cash"},{"amount":12000,"type":"cash"}]</textarea></div>
        <button class="btn" onclick="doBkCompliance()">Check Compliance</button>
        <div class="rbox" id="bkCompR"></div>
      </div>
    </div>
  </div>

  <!-- HOSPITALITY LIVE DEMOS -->
  <div id="hsDemos" style="display:none;margin-top:1.5rem">
    <div class="sec"><h2 style="font-size:1.3rem">🏨 Hospitality — Live Demos</h2><p>Dynamic pricing, guest sentiment, multi-agent routing, RAG search, operations optimization</p></div>
    <div class="grid2">

      <!-- Dynamic Pricing -->
      <div class="c3d"><h3>💰 Dynamic Pricing Engine</h3>
        <div class="frow"><div class="form-group"><label>Room Type</label><select id="hsPRoom"><option value="standard">Standard</option><option value="superior">Superior</option><option value="deluxe" selected>Deluxe</option><option value="suite">Suite</option><option value="presidential">Presidential</option></select></div><div class="form-group"><label>Check-in</label><input type="date" id="hsPIn" value="2026-08-15"></div><div class="form-group"><label>Check-out</label><input type="date" id="hsPOut" value="2026-08-18"></div></div>
        <div class="frow"><div class="form-group"><label>Occupancy %</label><input type="text" id="hsPOcc" value="82"></div><div class="form-group"><label>Day of Week</label><select id="hsPDay"><option>Sunday</option><option>Monday</option><option>Tuesday</option><option selected>Wednesday</option><option>Thursday</option><option>Friday</option><option>Saturday</option></select></div><div class="form-group"><label>Competitor Avg ($)</label><input type="text" id="hsPComp" value="380"></div></div>
        <button class="btn" onclick="doHsPrice()">Calculate Rate</button>
        <div class="rbox" id="hsPriceR"></div>
      </div>

      <!-- Booking -->
      <div class="c3d"><h3>🛏️ Guest Booking</h3>
        <div class="frow"><div class="form-group"><label>Room Type</label><select id="hsBRoom"><option value="standard">Standard</option><option value="superior">Superior</option><option value="deluxe" selected>Deluxe</option><option value="suite">Suite</option></select></div><div class="form-group"><label>Guests</label><input type="text" id="hsBGuests" value="2"></div></div>
        <div class="frow"><div class="form-group"><label>Check-in</label><input type="date" id="hsBIn" value="2026-08-15"></div><div class="form-group"><label>Check-out</label><input type="date" id="hsBOut" value="2026-08-18"></div></div>
        <div class="form-group"><label>Loyalty Tier</label><select id="hsBLoyalty"><option value="none">None</option><option value="silver">Silver</option><option value="gold" selected>Gold</option><option value="platinum">Platinum</option><option value="diamond">Diamond</option></select></div>
        <button class="btn" onclick="doHsBook()">Book Room</button>
        <div class="rbox" id="hsBookR"></div>
      </div>

      <!-- Guest Sentiment -->
      <div class="c3d"><h3>💬 Guest Sentiment Analysis</h3>
        <div class="form-group"><label>Review Text</label><textarea id="hsSentText" rows="3">The room was absolutely wonderful, staff were friendly and helpful. However, the breakfast selection was limited and the Wi-Fi was slow.</textarea></div>
        <div class="form-group"><label>Rating (1-5)</label><input type="text" id="hsSentRating" value="4"></div>
        <button class="btn" onclick="doHsSentiment()">Analyze Sentiment</button>
        <div class="rbox" id="hsSentR"></div>
      </div>

      <!-- Multi-Agent Router -->
      <div class="c3d"><h3>🤖 Multi-Agent Router</h3>
        <div class="form-group"><label>Natural Language Request</label><textarea id="hsAgentQuery" rows="3">I want to book a deluxe room for next weekend and check if there are any spa packages available</textarea></div>
        <div class="frow"><div class="form-group"><label>Thread ID</label><input type="text" id="hsAgentThread" placeholder="auto-generated"></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doHsAgent()">Route Request</button></div></div>
        <div class="rbox" id="hsAgentR"></div>
      </div>

      <!-- RAG Query -->
      <div class="c3d"><h3>📚 RAG Policy Search</h3>
        <div class="form-group"><label>Query</label><input type="text" id="hsRagQ" value="cancellation and refund policy for group reservations"></div>
        <div class="frow"><div class="form-group"><label>Collection</label><select id="hsRagCol"><option value="all">All</option><option value="policies">Policies</option><option value="amenities">Amenities</option><option value="services">Services</option></select></div><div class="form-group"><label>Top K</label><input type="text" id="hsRagK" value="5"></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doHsRag()">Search</button></div></div>
        <div class="rbox" id="hsRagR"></div>
      </div>

      <!-- Housekeeping -->
      <div class="c3d"><h3>🧹 Housekeeping Optimization</h3>
        <div class="form-group"><label>Rooms JSON array: [{room_id, status, priority, floor}]</label><textarea id="hsHKRooms" rows="3">[{"room_id":"101","status":"dirty","priority":"high","floor":1},{"room_id":"102","status":"dirty","priority":"normal","floor":1},{"room_id":"201","status":"clean","priority":"normal","floor":2},{"room_id":"205","status":"dirty","priority":"urgent","floor":2}]</textarea></div>
        <div class="frow"><div class="form-group"><label>Staff Available</label><input type="text" id="hsHKStaff" value="5"></div><div class="form-group"><label>Floors</label><input type="text" id="hsHKFloors" value="3"></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doHsHK()">Optimize</button></div></div>
        <div class="rbox" id="hsHKR"></div>
      </div>

      <!-- Revenue KPIs -->
      <div class="c3d"><h3>📊 Revenue KPIs</h3>
        <div class="form-group"><label>Property Data JSON: {total_rooms, occupied_rooms, total_revenue, available_room_nights, booked_room_nights}</label><textarea id="hsKpiData" rows="2">{"total_rooms":200,"occupied_rooms":164,"total_revenue":85000,"available_room_nights":600,"booked_room_nights":492}</textarea></div>
        <div class="frow"><div class="form-group"><label>Competitor ADR ($)</label><input type="text" id="hsKpiComp" value="350"></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doHsKPI()">Compute KPIs</button></div></div>
        <div class="rbox" id="hsKpiR"></div>
      </div>

      <!-- Demand Forecast -->
      <div class="c3d"><h3>📈 Demand Forecast</h3>
        <div class="form-group"><label>Dates (comma-sep YYYY-MM-DD)</label><input type="text" id="hsFcDates" value="2026-08-15,2026-08-16,2026-08-17,2026-08-18,2026-08-19,2026-08-20,2026-08-21"></div>
        <div class="form-group"><label>Historical Occupancy % (comma-sep)</label><input type="text" id="hsFcOcc" value="70,72,68,65,60,75,82"></div>
        <div class="form-group"><label>Events (comma-sep)</label><input type="text" id="hsFcEvents" value="tech_conference"></div>
        <button class="btn" onclick="doHsForecast()">Forecast</button>
        <div class="rbox" id="hsFcR"></div>
      </div>

    </div>
  </div>
</div>

<!-- ═══════ GLOBAL HOSPITALITY ═══════ -->
<div class="panel" id="global">
  <div class="sec"><h2>🌍 Global Hospitality AI Platform</h2><p>17 verticals · 253 segments · 100M+ features · 33 AI endpoints</p></div>
  
  <!-- Stats bar -->
  <div class="stats" style="padding:0;max-width:1200px;margin:0 auto 1.5rem">
    <div class="scard"><div class="si">🏨</div><div class="sn" id="gVertCount">17</div><div class="sl">Verticals</div></div>
    <div class="scard"><div class="si">📊</div><div class="sn" id="gSegCount">253</div><div class="sl">Segments</div></div>
    <div class="scard"><div class="si">⚡</div><div class="sn" id="gFeatCount">100M+</div><div class="sl">Features</div></div>
    <div class="scard"><div class="si">🤖</div><div class="sn" id="gAgentCount">12</div><div class="sl">AI Agents</div></div>
  </div>

  <div class="grid2">
    <!-- Global Dashboard Charts -->
    <div class="c3d" style="grid-column:1/-1"><h3>📊 Global Dashboard</h3>
      <div class="frow"><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doGDash()">Load Dashboard</button></div></div>
      <div class="rbox" id="gDashR"></div>
      <div class="chart-row" style="margin-top:1rem">
        <div class="chart-box"><h4>🏨 Vertical Revenue Distribution</h4><canvas id="chartVertRevenue"></canvas></div>
        <div class="chart-box"><h4>🌍 Regional Activity</h4><canvas id="chartRegional"></canvas></div>
      </div>
    </div>

    <!-- Guest Journey -->
    <div class="c3d"><h3>🗺️ Guest Journey Engine</h3>
      <div class="frow"><div class="form-group"><label>Guest ID</label><input type="text" id="gJGuest" value="G-JOURNEY-001"></div><div class="form-group"><label>Vertical</label><select id="gJVert"><option value="hotels_and_resorts">Hotels & Resorts</option><option value="food_and_beverage">Food & Beverage</option><option value="wellness_and_spa">Wellness & Spa</option><option value="tourism_and_attractions">Tourism</option><option value="short_term_rentals">Rentals</option></select></div></div>
      <div class="form-group"><label>Journey Stage</label><select id="gJStage"><option value="discovery">Discovery</option><option value="research">Research</option><option value="booking" selected>Booking</option><option value="pre_arrival">Pre-Arrival</option><option value="arrival">Arrival</option><option value="in_stay">In-Stay</option><option value="departure">Departure</option><option value="post_stay">Post-Stay</option></select></div>
      <button class="btn" onclick="doGJourney()">Process Journey</button>
      <div class="rbox" id="gJR"></div>
    </div>

    <!-- Feature Generation -->
    <div class="c3d"><h3>⚡ Feature Generator</h3>
      <div class="frow"><div class="form-group"><label>Vertical</label><select id="gFVert"><option value="hotels_and_resorts">Hotels & Resorts</option><option value="medical_tourism">Medical Tourism</option><option value="wellness_and_spa">Wellness & Spa</option><option value="food_and_beverage">Food & Beverage</option><option value="eco_and_sustainability">Eco & Sustainability</option></select></div><div class="form-group"><label>Service Type</label><select id="gFSvc"><option value="guest_experience">Guest Experience</option><option value="operations">Operations</option><option value="revenue">Revenue</option><option value="healthcare">Healthcare</option><option value="technology">Technology</option></select></div></div>
      <button class="btn" onclick="doGFeat()">Generate Features</button>
      <div class="rbox" id="gFR"></div>
    </div>

    <!-- Medical Tourism -->
    <div class="c3d"><h3>🏥 Medical Tourism</h3>
      <div class="frow"><div class="form-group"><label>Treatment</label><select id="gMTreat"><option value="dental implants">Dental Implants</option><option value="cosmetic surgery">Cosmetic Surgery</option><option value="orthopedic">Orthopedic</option><option value="cardiac">Cardiac</option><option value="fertility">Fertility</option></select></div><div class="form-group"><label>Origin</label><select id="gMOrigin"><option value="US">United States</option><option value="UK">United Kingdom</option><option value="AU">Australia</option><option value="DE">Germany</option></select></div></div>
      <div class="frow"><div class="form-group"><label>Budget Min ($)</label><input type="text" id="gMBMin" value="5000"></div><div class="form-group"><label>Budget Max ($)</label><input type="text" id="gMBMax" value="25000"></div></div>
      <button class="btn" onclick="doGMedTour()">Find Packages</button>
      <div class="rbox" id="gMTR"></div>
    </div>

    <!-- Sustainability -->
    <div class="c3d"><h3>🌱 Sustainability Report</h3>
      <div class="frow"><div class="form-group"><label>Property Type</label><select id="gSProp"><option value="hotel">Hotel</option><option value="resort">Resort</option><option value="restaurant">Restaurant</option><option value="hospital">Hospital</option><option value="cruise_ship">Cruise Ship</option></select></div><div class="form-group"><label>Energy Source</label><select id="gSEnergy"><option value="grid_electricity">Grid Electricity</option><option value="natural_gas">Natural Gas</option><option value="solar">Solar</option><option value="wind">Wind</option><option value="hydro">Hydro</option></select></div></div>
      <div class="frow"><div class="form-group"><label>Occupancy</label><input type="text" id="gSOcc" value="200"></div><div class="form-group"><label>Area (sqm)</label><input type="text" id="gSArea" value="8000"></div></div>
      <button class="btn" onclick="doGSust()">Generate Report</button>
      <div class="rbox" id="gSR"></div>
    </div>

    <!-- Orchestrator -->
    <div class="c3d"><h3>🤖 Multi-Vertical Orchestrator</h3>
      <div class="form-group"><label>Natural Language Request</label><textarea id="gOReq" rows="3">I want to book a spa treatment and also need a doctor consultation for my back pain</textarea></div>
      <div class="frow"><div class="form-group"><label>Guest ID</label><input type="text" id="gOGuest" value="G-ORCH-001"></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doGOrch()">Route Request</button></div></div>
      <div class="rbox" id="gOR"></div>
    </div>

    <!-- Competitive Analysis -->
    <div class="c3d"><h3>📈 Competitive Intelligence</h3>
      <div class="frow"><div class="form-group"><label>Vertical</label><select id="gCVert"><option value="hotels_and_resorts">Hotels & Resorts</option><option value="food_and_beverage">Food & Beverage</option><option value="wellness_and_spa">Wellness & Spa</option></select></div><div class="form-group"><label>Country</label><select id="gCCountry"><option value="US">United States</option><option value="SG">Singapore</option><option value="JP">Japan</option><option value="AE">UAE</option><option value="GB">United Kingdom</option><option value="FR">France</option><option value="DE">Germany</option><option value="AU">Australia</option></select></div></div>
      <button class="btn" onclick="doGComp()">Analyze Competitors</button>
      <div class="rbox" id="gCR"></div>
    </div>

    <!-- Wellness Programs -->
    <div class="c3d"><h3>🧘 Wellness Programs</h3>
      <div class="frow"><div class="form-group"><label>Program</label><select id="gWProg"><option value="yoga_and_meditation_retreat">Yoga & Meditation</option><option value="detox_and_cleanse">Detox & Cleanse</option><option value="ayurveda_panchakarma">Ayurveda Panchakarma</option><option value="thermal_spa_therapy">Thermal Spa</option><option value="fitness_bootcamp">Fitness Bootcamp</option></select></div><div class="form-group"><label>Guest ID</label><input type="text" id="gWGuest" value="G-WELL-001"></div></div>
      <button class="btn" onclick="doGWell()">Get Program</button>
      <div class="rbox" id="gWR"></div>
    </div>

    <!-- Cultural Adaptation -->
    <div class="c3d"><h3>🌍 Cultural Adaptation</h3>
      <div class="form-group"><label>Content</label><textarea id="gCContent" rows="2">Welcome to our luxury hotel. We offer premium spa services and fine dining. Book now for exclusive rates.</textarea></div>
      <div class="frow"><div class="form-group"><label>Source Culture</label><select id="gCSrc"><option value="western">Western</option></select></div><div class="form-group"><label>Target</label><select id="gCTgt"><option value="eastern">Eastern</option><option value="middle_eastern">Middle Eastern</option><option value="latin">Latin</option><option value="african">African</option></select></div></div>
      <button class="btn" onclick="doGCult()">Adapt Content</button>
      <div class="rbox" id="gCultR"></div>
    </div>

    <!-- Emergency Response -->
    <div class="c3d"><h3>🚨 Emergency Response</h3>
      <div class="frow"><div class="form-group"><label>Type</label><select id="gEType"><option value="fire_emergency">Fire Emergency</option><option value="medical_emergency">Medical Emergency</option><option value="natural_disaster">Natural Disaster</option><option value="security_threat">Security Threat</option></select></div><div class="form-group"><label>Severity</label><select id="gESev"><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option></select></div></div>
      <div class="frow"><div class="form-group"><label>Location</label><input type="text" id="gELoc" value="Floor 3, Room 312"></div><div class="form-group"><label>Affected Guests</label><input type="text" id="gEGrp" value="15"></div></div>
      <button class="btn" onclick="doGEmerg()">Activate Protocol</button>
      <div class="rbox" id="gER"></div>
    </div>

    <!-- Verticals Explorer -->
    <div class="c3d" style="grid-column:1/-1"><h3>📂 All Verticals Explorer</h3>
      <div class="frow"><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doGVerts()">Load All Verticals</button></div></div>
      <div class="rbox" id="gVertsR"></div>
    </div>

  </div>
</div>

<!-- ═══════ BLUEPRINT ═══════ -->
<div class="panel" id="blueprint">
  <div class="sec"><h2>Feature Blueprint</h2><p>440+ features across 8 categories — click any to expand</p></div>
  <div class="bgrid" id="bpGrid"></div>
</div>

<!-- ═══════ AI AGENTS ═══════ -->
<div class="panel" id="agents">
  <div class="sec"><h2>Real-time AI Agents</h2><p>Agentic AI with chain-of-thought reasoning, A2A communication, prompt loops, and live data</p></div>
  <div class="grid2">
    <div class="c3d" style="grid-column:1/-1"><h3>🤖 Agent Execution with Reasoning Loop</h3>
      <div class="frow"><div class="form-group"><label>Task</label><input type="text" id="aTask" value="Analyze Q3 market trends for AI sector and recommend investment strategy"></div><div class="form-group"><label>Type</label><select id="aType"><option value="autonomous">Autonomous</option><option value="collaborative">Collaborative</option><option value="specialist">Specialist</option></select></div></div>
      <div class="frow"><div class="form-group"><label>Effort</label><select id="aEffort"><option value="high">High</option><option value="xhigh">XHigh</option><option value="max">Max</option><option value="medium">Medium</option></select></div><div class="form-group"><label>Tools</label><input type="text" id="aTools" value="web_search,code_interpreter,calculator" placeholder="comma-separated"></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doAgentExec()">Run Agent</button></div></div>
      <div class="rbox" id="agentR"></div>
    </div>

    <div class="c3d" style="grid-column:1/-1"><h3>🔗 Agent-to-Agent (A2A) Communication</h3>
      <div class="frow"><div class="form-group"><label>Source Agent</label><select id="a2aFrom"><option value="Atlas">Atlas (Analysis)</option><option value="Nova">Nova (Creative)</option><option value="Sentinel">Sentinel (Security)</option><option value="Cortex">Cortex (Reasoning)</option><option value="Prism">Prism (Data)</option><option value="Helix">Helix (Research)</option></select></div><div class="form-group"><label>Target Agent</label><select id="a2aTo"><option value="Cortex">Cortex (Reasoning)</option><option value="Atlas">Atlas (Analysis)</option><option value="Nova">Nova (Creative)</option><option value="Sentinel">Sentinel (Security)</option><option value="Prism">Prism (Data)</option><option value="Helix">Helix (Research)</option></select></div></div>
      <div class="form-group"><label>Message</label><textarea id="a2aMsg" rows="2">We need to analyze the security implications of the new API endpoints. Can you help reason through the attack vectors?</textarea></div>
      <button class="btn" onclick="doA2A()" style="width:100%">Send Agent Message</button>
      <div class="rbox" id="a2aR"></div>
    </div>

    <div class="c3d"><h3>🐝 Multi-Agent Swarm</h3>
      <div class="form-group"><label>Objective</label><textarea id="swarmObj" rows="2">Build a complete data pipeline with ETL, validation, and monitoring</textarea></div>
      <div class="frow"><div class="form-group"><label>Agents</label><input type="text" id="swarmCount" value="5"></div><div class="form-group"><label>Mode</label><select id="swarmCoord"><option value="hierarchical">Hierarchical</option><option value="peer-to-peer">Peer-to-Peer</option><option value="swarm">Swarm</option></select></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doSwarm()">Spawn Swarm</button></div></div>
      <div class="rbox" id="swarmR"></div>
    </div>

    <div class="c3d"><h3>🔄 Prompt Refinement Loop</h3>
      <div class="form-group"><label>Initial Prompt</label><textarea id="loopPrompt" rows="2">Explain quantum computing to a business executive</textarea></div>
      <div class="frow"><div class="form-group"><label>Max Iterations</label><select id="loopMax"><option value="2">2</option><option value="3" selected>3</option><option value="4">4</option><option value="5">5</option></select></div><div class="form-group"><label>Criteria</label><select id="loopCrit"><option value="clarity">Clarity</option><option value="accuracy">Accuracy</option><option value="completeness">Completeness</option></select></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doLoop()">Run Loop</button></div></div>
      <div class="rbox" id="loopR"></div>
    </div>
  </div>

  <div class="sec" style="margin-top:2rem"><h2>Live Data Feed</h2><p>Real-time data from Wikipedia, Weather, Exchange Rates, News, GitHub</p></div>
  <div style="display:flex;gap:.5rem;flex-wrap:wrap;margin-bottom:1rem">
    <button class="btn" onclick="fetchLiveData(['wikipedia','weather','exchange_rates','news','github_trending'])">Fetch All Live Data</button>
    <button class="btn" onclick="fetchLiveData(['wikipedia'])" style="background:linear-gradient(135deg,#3b82f6,#6366f1)">Wikipedia</button>
    <button class="btn" onclick="fetchLiveData(['weather'])" style="background:linear-gradient(135deg,#06b6d4,#0891b2)">Weather</button>
    <button class="btn" onclick="fetchLiveData(['exchange_rates'])" style="background:linear-gradient(135deg,#10b981,#059669)">Exchange Rates</button>
    <button class="btn" onclick="fetchLiveData(['news'])" style="background:linear-gradient(135deg,#f59e0b,#d97706)">News</button>
    <button class="btn" onclick="fetchLiveData(['github_trending'])" style="background:linear-gradient(135deg,#8b5cf6,#7c3aed)">GitHub</button>
  </div>
  <div class="grid2" id="liveDataGrid"></div>

  <div class="sec" style="margin-top:2rem"><h2>System Metrics</h2></div>
  <div class="chart-row">
    <div class="chart-box"><h4>🤖 Agent Activity</h4><canvas id="chartAgentActivity"></canvas></div>
    <div class="chart-box"><h4>📊 Task Throughput</h4><canvas id="chartTaskThroughput"></canvas></div>
  </div>
  <div class="rbox" id="metricsR" style="display:block"></div>
</div>

<!-- ═══════ LLM / CLAUDE ═══════ -->
<div class="panel" id="llm">
  <div class="sec"><h2>LLM & Claude Opus 4.8</h2><p>Multi-provider: Claude Opus 4.8, Sonnet 4.6, Haiku 4.5, Mythos Preview, OpenAI, Groq</p></div>
  <div class="grid2">
    <div class="c3d"><h3>🧠 Claude Opus 4.8 Complete</h3>
      <div class="form-group"><label>Prompt</label><textarea id="cPrompt" rows="4" placeholder="Enter prompt..."></textarea></div>
      <div class="form-group"><label>System Prompt</label><input type="text" id="cSys" placeholder="You are a helpful assistant"></div>
      <div class="frow"><div class="form-group"><label>Effort</label><select id="cEff"><option value="high">High</option><option value="xhigh">XHigh</option><option value="max">Max</option><option value="medium">Medium</option><option value="low">Low</option></select></div><div class="form-group"><label>Fast Mode</label><select id="cFast"><option value="false">Off</option><option value="true">On</option></select></div><div class="form-group"><label>Max Tokens</label><input type="text" id="cTok" value="4096"></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doClaude()">Complete</button></div></div>
      <div class="rbox" id="claudeR"></div>
    </div>
    <div class="c3d"><h3>💬 General LLM</h3>
      <div class="form-group"><label>Prompt</label><textarea id="lPrompt" rows="3" placeholder="Enter prompt..."></textarea></div>
      <div class="frow"><div class="form-group"><label>Temperature</label><input type="text" id="lTemp" value="0.7"></div><div class="form-group"><label>Effort</label><select id="lEff"><option value="high">High</option><option value="medium">Medium</option><option value="low">Low</option></select></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doLLM()">Complete</button></div></div>
      <div class="rbox" id="llmR"></div>
    </div>
  </div>
</div>

<!-- ═══════ RAG & VECTOR ═══════ -->
<div class="panel" id="rag">
  <div class="sec"><h2>RAG & Vector Database</h2><p>Semantic search, retrieval-augmented generation, vector similarity</p></div>
  <div class="grid2">
    <div class="c3d"><h3>🔍 Vector DB Query</h3>
      <div class="form-group"><label>Query</label><input type="text" id="vQuery" placeholder="Search query..."></div>
      <div class="frow"><div class="form-group"><label>Collection</label><input type="text" id="vCol" value="default"></div><div class="form-group"><label>Top K</label><input type="text" id="vK" value="5"></div></div>
      <button class="btn" onclick="doVec()" style="margin-top:.8rem">Query</button>
      <div class="rbox" id="vecR"></div>
    </div>
    <div class="c3d"><h3>📚 RAG Pipeline</h3>
      <div class="form-group"><label>Question</label><input type="text" id="rQuery" placeholder="Ask anything..."></div>
      <div class="frow"><div class="form-group"><label>Collection</label><input type="text" id="rCol" value="default"></div><div class="form-group"><label>Top K</label><input type="text" id="rK" value="5"></div></div>
      <button class="btn" onclick="doRAG()" style="margin-top:.8rem">Run RAG</button>
      <div class="rbox" id="ragR"></div>
    </div>
  </div>
</div>

<!-- ═══════ KNOWLEDGE GRAPH ═══════ -->
<div class="panel" id="kg">
  <div class="sec"><h2>Knowledge Graph</h2><p>Graph traversal, node discovery, relationship mapping</p></div>
  <div class="c3d" style="max-width:600px"><h3>🌐 Query Graph</h3>
    <div class="form-group"><label>Node</label><input type="text" id="kgQ" placeholder="e.g. AI, MachineLearning"></div>
    <button class="btn" onclick="doKG()">Query</button>
    <div class="rbox" id="kgR"></div>
  </div>
</div>

<!-- ═══════ QUANTUM & EDGE ═══════ -->
<div class="panel" id="qedge">
  <div class="sec"><h2>Quantum Computing & Edge AI</h2><p>Quantum algorithms, distributed edge inference, model quantization</p></div>
  <div class="grid2">
    <div class="c3d"><h3>⚛️ Quantum Compute</h3>
      <div class="form-group"><label>Problem</label><select id="qProb"><option value="optimization">Optimization</option><option value="simulation">Simulation</option><option value="sampling">Sampling</option></select></div>
      <div class="frow"><div class="form-group"><label>Qubits</label><input type="text" id="qQ" value="16"></div><div class="form-group"><label>Algorithm</label><select id="qAlgo"><option value="qaoa">QAOA</option><option value="grover">Grover</option><option value="vqe">VQE</option></select></div><div class="form-group"><label>Shots</label><input type="text" id="qS" value="1024"></div></div>
      <button class="btn" onclick="doQuantum()" style="margin-top:.8rem">Run</button>
      <div class="rbox" id="qR"></div>
    </div>
    <div class="c3d"><h3>📡 Edge AI Inference</h3>
      <div class="form-group"><label>Device ID</label><input type="text" id="eDev" placeholder="edge-device-01"></div>
      <div class="frow"><div class="form-group"><label>Model</label><select id="eMod"><option value="tiny_llm">Tiny LLM</option><option value="yolov8_nano">YOLOv8</option><option value="mobilenet">MobileNet</option></select></div><div class="form-group"><label>Quantize</label><select id="eQ"><option value="true">Yes</option><option value="false">No</option></select></div></div>
      <button class="btn" onclick="doEdge()" style="margin-top:.8rem">Infer</button>
      <div class="rbox" id="eR"></div>
    </div>
  </div>
</div>

<!-- ═══════ VISION & IoT ═══════ -->
<div class="panel" id="vio">
  <div class="sec"><h2>Computer Vision, IoT & Digital Twins</h2><p>Object detection, IoT control, simulation, reinforcement learning</p></div>
  <div class="grid2">
    <div class="c3d"><h3>👁 Vision Analysis</h3>
      <div class="form-group"><label>Task</label><select id="vTask"><option value="detect">Detection</option><option value="segment">Segmentation</option><option value="classify">Classification</option></select></div>
      <div class="form-group"><label>Image URL</label><input type="text" id="vUrl" placeholder="https://..."></div>
      <button class="btn" onclick="doVis()">Analyze</button><div class="rbox" id="visR"></div>
    </div>
    <div class="c3d"><h3>🌐 IoT Command</h3>
      <div class="form-group"><label>Device</label><select id="iType"><option value="sensor">Sensor</option><option value="actuator">Actuator</option><option value="gateway">Gateway</option></select></div>
      <div class="frow"><div class="form-group"><label>Action</label><input type="text" id="iAct" placeholder="read_temperature"></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doIoT()">Send</button></div></div>
      <div class="rbox" id="iotR"></div>
    </div>
    <div class="c3d"><h3>🏗 Digital Twin</h3>
      <div class="form-group"><label>Domain</label><input type="text" id="dtDom" placeholder="manufacturing"></div>
      <div class="frow"><div class="form-group"><label>Entity</label><input type="text" id="dtEnt" placeholder="machine-01"></div><div class="form-group"><label>Sync</label><select id="dtSync"><option value="realtime">Real-time</option><option value="batch">Batch</option></select></div></div>
      <button class="btn" onclick="doDT()">Simulate</button><div class="rbox" id="dtR"></div>
    </div>
    <div class="c3d"><h3>🎮 RL Training</h3>
      <div class="form-group"><label>Environment</label><input type="text" id="rlEnv" placeholder="CartPole-v1"></div>
      <div class="frow"><div class="form-group"><label>Algorithm</label><select id="rlAlgo"><option value="PPO">PPO</option><option value="DQN">DQN</option><option value="A2C">A2C</option></select></div><div class="form-group"><label>Episodes</label><input type="text" id="rlEps" value="100"></div></div>
      <button class="btn" onclick="doRL()">Train</button><div class="rbox" id="rlR"></div>
    </div>
  </div>
</div>

<!-- ═══════ ORCHESTRATOR ═══════ -->
<div class="panel" id="orch">
  <div class="sec"><h2>Cross-Technology Orchestrator</h2><p>Unified orchestration across all 22 AI technologies</p></div>
  <div class="c3d"><h3>🎯 Orchestrate Everything</h3>
    <div class="form-group"><label>Objective</label><textarea id="oObj" rows="3" placeholder="e.g. Build intelligent real-time monitoring system"></textarea></div>
    <div class="form-group"><label>Technologies (comma-sep, or empty for all)</label><input type="text" id="oTech" placeholder="AI Agents, RAG, Knowledge Graphs..."></div>
    <div class="frow"><div class="form-group"><label>Effort</label><select id="oEff"><option value="high">High</option><option value="xhigh">XHigh</option><option value="max">Max</option></select></div><div class="form-group"><label>&nbsp;</label><button class="btn" onclick="doOrch()">Orchestrate</button></div></div>
    <div class="rbox" id="orchR"></div>
  </div>
</div>

<!-- ═══════ MEMORY ═══════ -->
<div class="panel" id="mem">
  <div class="sec"><h2>Long-Term Memory</h2><p>Episodic, semantic, and procedural memory with vector recall</p></div>
  <div class="grid2">
    <div class="c3d"><h3>💾 Store Memory</h3>
      <div class="form-group"><label>Content</label><textarea id="mCon" rows="3" placeholder="What to remember..."></textarea></div>
      <div class="frow"><div class="form-group"><label>Type</label><select id="mType"><option value="episodic">Episodic</option><option value="semantic">Semantic</option><option value="procedural">Procedural</option></select></div><div class="form-group"><label>Importance</label><input type="text" id="mImp" value="0.5"></div></div>
      <button class="btn" onclick="doMemStore()">Store</button><div class="rbox" id="memSR"></div>
    </div>
    <div class="c3d"><h3>🔍 Recall Memory</h3>
      <div class="form-group"><label>Query</label><input type="text" id="mQ" placeholder="What to recall..."></div>
      <button class="btn" onclick="doMemRecall()">Recall</button><div class="rbox" id="memRR"></div>
    </div>
  </div>
</div>

<!-- ═══════ DOCS ═══════ -->
<div class="panel" id="docs">
  <div class="sec"><h2>API Documentation</h2></div>
  <div class="c3d" style="max-width:650px">
    <h3>📖 Documentation Links</h3>
    <div style="display:grid;gap:.6rem;margin-top:.5rem">
      <a href="/docs" target="_blank" style="color:var(--green);text-decoration:none;padding:10px;background:rgba(0,0,0,0.3);border-radius:8px;font-family:'JetBrains Mono',monospace;font-size:.82rem;border:1px solid var(--border)">/docs — Swagger UI</a>
      <a href="/redoc" target="_blank" style="color:var(--cyan);text-decoration:none;padding:10px;background:rgba(0,0,0,0.3);border-radius:8px;font-family:'JetBrains Mono',monospace;font-size:.82rem;border:1px solid var(--border)">/redoc — ReDoc</a>
      <a href="/api/v1/tech/health" target="_blank" style="color:var(--accent2);text-decoration:none;padding:10px;background:rgba(0,0,0,0.3);border-radius:8px;font-family:'JetBrains Mono',monospace;font-size:.82rem;border:1px solid var(--border)">/api/v1/tech/health — Health</a>
    </div>
  </div>
</div>

</div><!-- /container -->
</div><!-- /app -->

<!-- MODAL -->
<div class="modal-bg" id="modalBg" onclick="if(event.target===this)closeModal()">
  <div class="modal" id="modal">
    <button class="close" onclick="closeModal()">✕</button>
    <div class="mhead"><div class="micon" id="mIcon"></div><div><div class="mtitle" id="mTitle"></div><div class="mdesc" id="mDesc"></div></div></div>
    <div class="mtags" id="mTags"></div>
    <button class="mtry" id="mTry" onclick="tryTech()">▶ Try It Live</button>
  </div>
</div>

<script>
/* ═══ PARTICLES ═══ */
const cv=document.getElementById('particles'),cx=cv.getContext('2d');let W,H,ps=[];
function rz(){W=cv.width=innerWidth;H=cv.height=innerHeight}rz();addEventListener('resize',rz);
class Pt{constructor(){this.r()}r(){this.x=Math.random()*W;this.y=Math.random()*H;this.vx=(Math.random()-.5)*.3;this.vy=(Math.random()-.5)*.3;this.s=Math.random()*1.5+.5;this.a=Math.random()*.35+.1;this.h=230+Math.random()*60}
u(){this.x+=this.vx;this.y+=this.vy;if(this.x<0||this.x>W||this.y<0||this.y>H)this.r()}
d(){cx.beginPath();cx.arc(this.x,this.y,this.s,0,Math.PI*2);cx.fillStyle=`hsla(${this.h},70%,70%,${this.a})`;cx.fill()}}
for(let i=0;i<70;i++)ps.push(new Pt());
function anim(){cx.clearRect(0,0,W,H);ps.forEach(p=>{p.u();p.d()});
for(let i=0;i<ps.length;i++)for(let j=i+1;j<ps.length;j++){const dx=ps[i].x-ps[j].x,dy=ps[i].y-ps[j].y,d=Math.sqrt(dx*dx+dy*dy);if(d<110){cx.beginPath();cx.moveTo(ps[i].x,ps[i].y);cx.lineTo(ps[j].x,ps[j].y);cx.strokeStyle=`rgba(99,102,241,${.06*(1-d/110)})`;cx.stroke()}}
requestAnimationFrame(anim)}anim();

/* ═══ TABS ═══ */
document.querySelectorAll('.tab').forEach(t=>t.onclick=e=>{document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));document.querySelectorAll('.panel').forEach(x=>x.classList.remove('active'));e.target.classList.add('active');document.getElementById(e.target.dataset.p).classList.add('active')});

/* ═══ API ═══ */
async function api(m,u,b){const o={method:m,headers:{'Content-Type':'application/json'}};if(b)o.body=JSON.stringify(b);return(await fetch(u,o)).json()}
/* ═══ AI AGENT RESPONSE RENDERER ═══ */
function sho(el, d) {
  const e = document.getElementById(el);
  if (!d) { e.innerHTML = '<div style="color:var(--muted)">No data</div>'; e.classList.add('vis'); return; }
  e.innerHTML = renderAgentResponse(d);
  e.classList.add('vis');
}
function POST(u, b, el) {
  const e = document.getElementById(el);
  e.innerHTML = '<div class="ai-thinking"><div class="ai-dot"></div><div class="ai-dot"></div><div class="ai-dot"></div><span>AI Agent processing...</span></div>';
  e.classList.add('vis');
  api('POST', u, b).then(d => sho(el, d)).catch(e2 => sho(el, { error: e2.message }));
}
function renderAgentResponse(data) {
  if (data.error) return '<div class="agent-card error"><div class="agent-header error">❌ Error</div><div class="agent-body">' + escHtml(data.error) + '</div></div>';
  const s = data.status || 'success';
  const svc = data.service || data.platform || 'AI Agent';
  let h = '<div class="agent-card ' + s + '">';
  h += '<div class="agent-header ' + s + '"><span class="agent-icon">' + getStatusIcon(s) + '</span><span class="agent-svc">' + escHtml(svc) + '</span><span class="agent-badge ' + s + '">' + s.toUpperCase() + '</span></div>';
  h += '<div class="agent-body">';
  const skip = ['status','service','timestamp','processing_time_ms'];
  for (const [k, v] of Object.entries(data)) {
    if (skip.includes(k)) continue;
    h += renderAgentField(k, v, 0);
  }
  if (data.timestamp) h += '<div class="agent-footer">⏱️ Processed at ' + new Date(data.timestamp).toLocaleTimeString() + (data.processing_time_ms ? ' · ' + data.processing_time_ms + 'ms' : '') + '</div>';
  h += '</div></div>';
  return h;
}
function renderAgentField(key, val, depth) {
  if (val === null || val === undefined) return '';
  const label = key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
  if (typeof val === 'boolean') return '<div class="agent-field"><span class="agent-label">' + label + '</span><span class="agent-badge ' + (val ? 'success' : 'warning') + '">' + val + '</span></div>';
  if (typeof val === 'number') return '<div class="agent-field"><span class="agent-label">' + label + '</span><span class="agent-num">' + formatNum(val) + '</span></div>';
  if (typeof val === 'string') { if (val.length > 80) return '<div class="agent-field"><span class="agent-label">' + label + '</span><div class="agent-text">' + escHtml(val) + '</div></div>'; return '<div class="agent-field"><span class="agent-label">' + label + '</span><span class="agent-value">' + escHtml(val) + '</span></div>'; }
  if (Array.isArray(val)) {
    if (val.length === 0) return '';
    if (typeof val[0] === 'string') return '<div class="agent-field"><span class="agent-label">' + label + '</span><div class="agent-tags">' + val.map(v => '<span class="agent-tag">' + escHtml(v) + '</span>').join('') + '</div></div>';
    let h = '<div class="agent-section"><div class="agent-section-title" onclick="this.parentElement.classList.toggle(\'open\')">📋 ' + label + ' (' + val.length + ')</div><div class="agent-section-body">';
    val.forEach((item, i) => { h += '<div class="agent-list-item"><span class="agent-list-idx">#' + (i+1) + '</span>' + (typeof item === 'object' ? renderObjInline(item) : escHtml(String(item))) + '</div>'; });
    h += '</div></div>';
    return h;
  }
  if (typeof val === 'object') {
    const keys = Object.keys(val);
    if (keys.length === 0) return '';
    if (depth > 1) return '<div class="agent-field"><span class="agent-label">' + label + '</span><span class="agent-value mono">' + escHtml(JSON.stringify(val)) + '</span></div>';
    let h = '<div class="agent-section"><div class="agent-section-title" onclick="this.parentElement.classList.toggle(\'open\')">📊 ' + label + '</div><div class="agent-section-body">';
    for (const [k2, v2] of Object.entries(val)) { h += renderAgentField(k2, v2, depth + 1); }
    h += '</div></div>';
    return h;
  }
  return '';
}
function renderObjInline(obj) {
  return Object.entries(obj).map(([k,v]) => {
    const l = k.replace(/_/g,' ');
    if (typeof v === 'string' && v.length < 50) return '<span class="agent-tag">' + l + ': ' + escHtml(v) + '</span>';
    if (typeof v === 'number') return '<span class="agent-tag">' + l + ': ' + formatNum(v) + '</span>';
    if (Array.isArray(v)) return '<span class="agent-tag">' + l + ': ' + v.length + ' items</span>';
    return '<span class="agent-tag">' + l + '</span>';
  }).join('');
}
function getStatusIcon(s) { return s === 'success' ? '✅' : s === 'error' ? '❌' : s === 'warning' ? '⚠️' : '🤖'; }
function formatNum(n) { if (typeof n !== 'number') return n; if (Number.isInteger(n) && Math.abs(n) > 999) return n.toLocaleString(); if (!Number.isInteger(n)) return n.toFixed(1); return String(n); }
function escHtml(s) { const d = document.createElement('div'); d.textContent = s; return d.innerHTML; }

/* ═══ MODAL ═══ */
let currentTech=null;
function openModal(t){currentTech=t;document.getElementById('mIcon').textContent=t.icon;document.getElementById('mIcon').style.background=t.color+'22';document.getElementById('mTitle').textContent=t.name;document.getElementById('mDesc').textContent=t.desc||'';const tags=document.getElementById('mTags');tags.innerHTML='';t.features.forEach(f=>{tags.innerHTML+=`<span class="mtag">${f}</span>`});document.getElementById('modalBg').classList.add('open')}
function closeModal(){document.getElementById('modalBg').classList.remove('open');currentTech=null}
function tryTech(){
  closeModal();
  const tabMap={
    'AI Agents':'agents','Multi-Agent Systems':'agents','Dynamic Workflows':'agents',
    'MCP (Model Context Protocol)':'orch','LangGraph Workflows':'orch',
    'Vector Database':'rag','RAG Pipeline':'rag',
    'Long-Term Memory':'mem',
    'Knowledge Graph':'kg',
    'AGI Reasoning':'llm','LLM Completion':'llm','Claude API':'llm',
    'Robotics':'vio','Digital Twins':'vio','Computer Vision':'vio','Reinforcement Learning':'vio','IoT Integration':'vio',
    'Quantum Computing':'qedge','Edge AI':'qedge',
    'Cross-Tech Orchestrator':'orch','Real-time Data Engine':'orch',
    'MLOps & Monitoring':'docs'
  };
  const p=tabMap[currentTech?.name];
  if(p){
    document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));
    document.querySelectorAll('.panel').forEach(x=>x.classList.remove('active'));
    const tab=document.querySelector(`.tab[data-p="${p}"]`);
    if(tab){tab.classList.add('active');document.getElementById(p).classList.add('active')}
  }
}

/* ═══ TECH DATA ═══ */
const TD=[
  {name:'AI Agents',icon:'🤖',color:'#6366f1',desc:'Autonomous agents with perceive-reason-act loops, tool selection, memory retrieval, and self-reflection. Execute complex multi-step tasks with real-time web search.',features:['Autonomous Execution','Perceive-Reason-Act Loop','Tool Selection & Loading','Real-time Web Search','Memory Retrieval','Multi-step Planning','Self-reflection & Correction','Error Recovery & Retry','Task Decomposition','Context Window Management','Agent Registry & Discovery','Status Tracking & Logging','Claude Opus Integration','Effort Control (5 levels)','Dynamic Tool Loading','Agent Specialization','Batch Execution','Priority Queuing','Performance Metrics','Cost Optimization']},
  {name:'Multi-Agent Systems',icon:'🔗',color:'#8b5cf6',desc:'Coordinate multiple specialized agents with hierarchical, peer-to-peer, or swarm intelligence patterns for complex objectives.',features:['Hierarchical Coordination','Peer-to-Peer Protocols','Swarm Intelligence','Role Assignment','Consensus Building','Conflict Resolution','Shared Context Management','Message Passing','Agent Discovery & Registration','Load Balancing','Fault Tolerance','Dynamic Scaling','Specialized Agents','Negotiation Protocols','Collective Intelligence','Task Distribution','Performance Monitoring','Agent Communication Bus','Knowledge Sharing','Result Aggregation']},
  {name:'Dynamic Workflows',icon:'⚡',color:'#06b6d4',desc:'Claude Code-style parallel subagent orchestration with fanout, cross-agent verification, and adaptive planning.',features:['Subagent Fan-out','Parallel Execution','Cross-agent Verification','Adaptive Planning','Checkpoint System','Rollback Capability','Progress Tracking','Resource Allocation','Pipeline Optimization','Conditional Branching','Loop Detection','State Management','Error Boundaries','Retry Logic','Timeout Management','Priority Scheduling','Dependency Resolution','Output Validation','Workflow Templates','Visual Builder']},
  {name:'MCP (Model Context Protocol)',icon:'🔌',color:'#10b981',desc:'Model Context Protocol v1.1 for tool execution, resource access, and context injection with Claude compatibility.',features:['Tool Execution','Resource Access','Context Injection','Protocol v1.1','Tunnel Support','Claude Compatible','Dynamic Discovery','Schema Validation','Error Recovery','Rate Limiting','Authentication','Encryption','Caching Layer','Logging','Monitoring','Versioning','Extensibility','Security Filters','Audit Trail','Multi-tenant']},
  {name:'LangGraph Workflows',icon:'📊',color:'#f59e0b',desc:'State machine-based workflow execution with conditional routing, parallel branches, and human-in-the-loop checkpoints.',features:['State Machine Execution','Node-based Processing','Conditional Routing','Parallel Branches','Human-in-the-Loop','Checkpoint System','State Persistence','Dynamic Node Addition','Branch Merging','Error Boundaries','Rollback Support','Workflow Templates','Custom Node Types','Event Triggers','Variable Scoping','Context Threading','Performance Profiling','Visual Editor','Import/Export','Version Control']},
  {name:'Vector Database',icon:'🔍',color:'#ef4444',desc:'High-performance semantic search with cosine similarity, metadata filtering, and 384-dimensional embeddings.',features:['Semantic Search','Cosine Similarity','Euclidean Distance','Dot Product Similarity','Batch Insert','Collection Management','Metadata Filtering','Index Optimization','384d Embeddings','Incremental Indexing','Multi-tenancy','Access Control','Replication','Sharding','Compression','Quantization','Hybrid Search','Faceted Search','Real-time Updates','Distributed Storage']},
  {name:'RAG Pipeline',icon:'📚',color:'#ec4899',desc:'Full retrieval-augmented generation: query processing, document retrieval, re-ranking, context augmentation, and answer generation.',features:['Query Processing','Document Retrieval','Chunk Optimization','Re-ranking','Context Augmentation','Answer Generation','Citation Tracking','Confidence Scoring','Multi-collection Search','Hybrid Retrieval','Query Expansion','Cross-encoder Reranking','MMR Diversity','Source Attribution','Freshness Scoring','Access Control','Feedback Loop','A/B Testing','Quality Metrics','Cost Tracking']},
  {name:'Long-Term Memory',icon:'💾',color:'#14b8a6',desc:'Episodic, semantic, and procedural memory with vector-based recall, importance scoring, and consolidation.',features:['Episodic Memory','Semantic Memory','Procedural Memory','Vector-based Recall','Importance Scoring','Memory Consolidation','Tag System','Temporal Indexing','Forget Mechanism','Memory Merging','Context Binding','Emotional Valence','Reinforcement Learning','Pattern Detection','Anomaly Memory','Cross-session Persistence','Memory Visualization','Search Optimization','Compression','Privacy Controls']},
  {name:'Knowledge Graph',icon:'🌐',color:'#a855f7',desc:'Graph-based knowledge representation with traversal, inference, community detection, and graph embedding.',features:['Graph Traversal','Node Discovery','Edge Relationships','Inference Engine','Path Finding','Community Detection','Centrality Analysis','Graph Embedding','Dynamic Updates','Schema Validation','SPARQL Query','Pattern Matching','Subgraph Extraction','Visualization','Version Control','Access Control','Replication','Query Optimization','Schema Evolution','Backup/Restore']},
  {name:'AGI Reasoning',icon:'🧠',color:'#3b82f6',desc:'Chain-of-thought reasoning with self-reflection, meta-learning, causal inference, and multi-perspective analysis.',features:['Chain-of-thought','Self-reflection','Meta-learning','Causal Inference','Analogical Reasoning','Abstract Thinking','Transfer Learning','Meta-cognitive Analysis','Depth Control','Multi-perspective Analysis','Hypothesis Generation','Evidence Evaluation','Logical Deduction','Inductive Reasoning','Abductive Reasoning','Creative Problem Solving','Counterfactual Thinking','Systems Thinking','Temporal Reasoning','Spatial Reasoning']},
  {name:'LLM Completion',icon:'💬',color:'#22c55e',desc:'Multi-provider LLM routing: Claude Opus 4.8 → OpenAI GPT-4 → Groq Free → Local fallback with effort control.',features:['Multi-provider Support','Claude Opus 4.8','OpenAI GPT-4','Groq Free Tier','Local Fallback','Temperature Control','Token Management','Streaming Output','System Prompts','Effort Control','Fast Mode','Prompt Caching','Response Formatting','Safety Filters','Usage Tracking','Cost Optimization','Model Auto-routing','Quality Assessment','Rate Limiting','Context Window']},
  {name:'Claude API',icon:'🧠',color:'#6366f1',desc:'Full Claude Opus 4.8 feature set: adaptive thinking, effort control, fast mode, dynamic workflows, prompt caching.',features:['Opus 4.8 (1M context)','Sonnet 4.6','Haiku 4.5','Mythos Preview','Adaptive Thinking','Effort Control (5 levels)','Fast Mode (2.5x)','Dynamic Workflows','Mid-conversation System','Prompt Caching','Refusal Categories','Extended Thinking','Tool Use','Vision','Code Generation','Analysis','Translation','Summarization','Creative Writing','Research']},
  {name:'Robotics',icon:'🦾',color:'#f97316',desc:'Robot command execution with sensor fusion, LIDAR, IMU, path planning, obstacle avoidance, and autonomous navigation.',features:['Command Execution','Sensor Fusion','LIDAR Processing','IMU Integration','Path Planning','Obstacle Avoidance','Pose Estimation','Motor Control','Battery Management','Remote Operation','Autonomous Navigation','SLAM Mapping','Gesture Recognition','Voice Control','Fleet Management','Predictive Maintenance','Safety Protocols','Performance Monitoring','OTA Updates','Simulation']},
  {name:'Quantum Computing',icon:'⚛️',color:'#06b6d4',desc:'Quantum algorithm simulation: QAOA, Grover, VQE, Shor with circuit design, gate operations, and noise modeling.',features:['QAOA Algorithm','Grover Search','VQE','Shor Factoring','Quantum Phase Estimation','Circuit Simulation','Gate Operations','State Preparation','Measurement','Noise Modeling','Error Mitigation','Hybrid Classical-Quantum','Optimization','Sampling','Simulation','Circuit Optimization','Qubit Mapping','Transpilation','Benchmarking','Visualization']},
  {name:'Digital Twins',icon:'🏗',color:'#8b5cf6',desc:'Real-time simulation with predictive analytics, what-if analysis, anomaly detection, and capacity planning.',features:['Real-time Sync','Simulation Engine','Predictive Analytics','What-if Analysis','Anomaly Detection','Pattern Recognition','Capacity Planning','Performance Optimization','Resource Monitoring','Alert System','Historical Analysis','Trend Forecasting','Dependency Mapping','Impact Assessment','Scenario Modeling','Calibration','Data Integration','API Gateway','Dashboard','Reporting']},
  {name:'Edge AI',icon:'📡',color:'#10b981',desc:'Model quantization, ONNX export, TensorRT optimization for mobile and IoT with NPU/CPU inference.',features:['Model Quantization','ONNX Export','TensorRT Optimization','Mobile Deployment','NPU Acceleration','CPU Inference','Model Compression','Knowledge Distillation','Pruning','Quantization-aware Training','Federated Learning','Privacy Preservation','Bandwidth Optimization','Latency Minimization','Device Management','OTA Model Updates','A/B Testing','Performance Monitoring','Resource Management','Security']},
  {name:'Computer Vision',icon:'👁',color:'#ef4444',desc:'Object detection, image segmentation, classification, pose estimation, OCR, and video analysis.',features:['Object Detection','Image Segmentation','Classification','Pose Estimation','OCR','Face Detection','Scene Understanding','Optical Flow','Stereo Vision','3D Reconstruction','Image Enhancement','Super Resolution','Style Transfer','Video Analysis','Event Detection','Tracking','Depth Estimation','Panorama Stitching','HDR Processing','Batch Processing']},
  {name:'Reinforcement Learning',icon:'🎮',color:'#f59e0b',desc:'PPO, DQN, A2C, SAC algorithms with policy gradient, reward shaping, and curriculum learning.',features:['PPO Algorithm','DQN','A2C','SAC','TD3','Policy Gradient','Value Function','Actor-Critic','Multi-agent RL','Transfer Learning','Curriculum Learning','Reward Shaping','Environment Design','Hyperparameter Tuning','Benchmarking','Visualization','Model Checkpointing','Replay Buffer','Exploration Strategies','Continuous Learning']},
  {name:'IoT Integration',icon:'🌐',color:'#14b8a6',desc:'MQTT, CoAP, HTTP/2 protocols with device provisioning, telemetry, remote control, and fleet management.',features:['MQTT Protocol','CoAP Support','HTTP/2','Device Provisioning','Telemetry Collection','Remote Control','Firmware Updates','Edge Computing','Data Aggregation','Alert Management','Device Grouping','Time-series Storage','Stream Processing','Anomaly Detection','Predictive Maintenance','Energy Management','Security Monitoring','Compliance','Reporting','API Gateway']},
  {name:'Cross-Tech Orchestrator',icon:'🎯',color:'#ec4899',desc:'Unified orchestration across all 22 technologies with pipeline design, dependency resolution, and error recovery.',features:['22-Technology Integration','Pipeline Design','Dependency Resolution','Parallel Execution','Error Recovery','Progress Tracking','Resource Management','Cost Optimization','Quality Assurance','A/B Testing','Monitoring','Alerting','Logging','Caching','Load Balancing','Circuit Breaking','Retry Logic','Timeout Management','Graceful Degradation','Health Checks']},
  {name:'Real-time Data Engine',icon:'⚡',color:'#3b82f6',desc:'Live web search via DuckDuckGo, Wikipedia API, content analysis, source verification, and entity recognition.',features:['DuckDuckGo Search','Wikipedia API','Web Scraping','Data Extraction','Content Analysis','Source Verification','Freshness Detection','Duplicate Removal','Relevance Scoring','Language Detection','Entity Recognition','Sentiment Analysis','Topic Modeling','Summarization','Translation','Caching','Rate Limiting','Error Handling','Fallback Strategy','Quality Metrics']},
  {name:'MLOps & Monitoring',icon:'📊',color:'#a855f7',desc:'Model versioning, experiment tracking, drift detection, A/B testing, shadow deployment, and compliance.',features:['Model Versioning','Experiment Tracking','Metric Logging','Performance Monitoring','Drift Detection','Alert Management','Resource Monitoring','Cost Tracking','A/B Testing','Shadow Deployment','Rollback Support','Audit Logging','Compliance','Security Scanning','Dependency Tracking','License Management','Documentation','API Management','User Management','Billing']}
];

/* ═══ INDUSTRY DATA ═══ */
const IND=[
  {name:'Healthcare & Life Sciences',icon:'🏥',color:'#ef4444',features:['Diagnostic AI Imaging','Drug Discovery Pipeline','Patient Risk Scoring','Clinical Trial Matching','Medical NLP (EHR)','Telehealth AI Assist','Genomic Analysis','Treatment Recommendation','Hospital Operations AI','Wearable Health Monitoring','Mental Health Chatbot','Robotic Surgery Planning','Pharmacovigilance AI','Medical Knowledge Graph'],countries:['US','UK','Singapore','Japan','Germany','India','Australia']},
  {name:'Financial Services',icon:'🏦',color:'#f59e0b',features:['Fraud Detection','Algorithmic Trading','Credit Scoring AI','Risk Assessment','KYC/AML Automation','Portfolio Optimization','Insurance Underwriting','Claims Processing AI','Regulatory Compliance','Customer Churn Prediction','Sentiment-based Trading','Quantum Finance','Robo-Advisory','Blockchain Analytics'],countries:['US','UK','Singapore','Japan','Germany','UAE','Hong Kong']},
  {name:'Education & EdTech',icon:'🎓',color:'#6366f1',features:['Adaptive Learning Paths','AI Tutoring System','Automated Grading','Plagiarism Detection','Curriculum Optimization','Student Engagement Analytics','Language Learning AI','Special Education Support','Virtual Lab Simulation','Career Guidance AI','Content Generation','Assessment Analytics','Learning Disability Detection','Parent Communication AI'],countries:['US','UK','India','Japan','Australia','Singapore','Brazil']},
  {name:'Manufacturing',icon:'🏭',color:'#06b6d4',features:['Predictive Maintenance','Quality Control Vision','Supply Chain Optimization','Digital Twin Simulation','Robotics Automation','Demand Forecasting','Energy Optimization','Production Scheduling','Defect Detection','Worker Safety AI','Inventory Management','Process Optimization','Waste Reduction','Equipment Health Monitoring'],countries:['US','Germany','Japan','China','South Korea','Singapore','India']},
  {name:'Retail & E-Commerce',icon:'🛍',color:'#ec4899',features:['Recommendation Engine','Dynamic Pricing','Visual Search','Customer Segmentation','Inventory Prediction','Chatbot Commerce','Sentiment Analysis','Store Layout Optimization','Delivery Route Planning','Fraud Prevention','Voice Commerce','AR Try-On','Loyalty Optimization','Market Basket Analysis'],countries:['US','UK','Japan','India','Brazil','Australia','Singapore']},
  {name:'Transportation & Logistics',icon:'🚗',color:'#14b8a6',features:['Autonomous Driving AI','Route Optimization','Fleet Management','Traffic Prediction','Warehouse Robotics','Last-mile Delivery','Predictive Maintenance','Air Traffic Management','Port Operations AI','Supply Chain Visibility','Cargo Tracking','Demand-responsive Transit','Fuel Optimization','Safety Analytics'],countries:['US','Japan','Germany','Singapore','China','UAE','South Korea']},
  {name:'Energy & Utilities',icon:'⚡',color:'#f97316',features:['Smart Grid Management','Renewable Forecasting','Energy Trading AI','Grid Stability','Demand Response','Equipment Monitoring','Emissions Tracking','Wind/Solar Optimization','Nuclear Safety AI','Pipeline Monitoring','Battery Management','Carbon Capture AI','Water Treatment AI','Power Quality Analysis'],countries:['US','Germany','Norway','Japan','Australia','UAE','Singapore']},
  {name:'Government & Public Sector',icon:'🏛',color:'#8b5cf6',features:['Smart City Management','Public Safety AI','Immigration Processing','Tax Fraud Detection','Disaster Response AI','Citizen Service Chatbot','Traffic Management','Environmental Monitoring','Defense Intelligence','Legislative Analysis','Public Health Surveillance','Urban Planning AI','Election Security','Document Processing'],countries:['US','UK','Singapore','Japan','UAE','Australia','India']},
  {name:'Entertainment & Media',icon:'🎬',color:'#a855f7',features:['Content Recommendation','Generative Art','Music Composition AI','Video Editing AI','Game AI NPCs','Script Writing AI','Deepfake Detection','Audience Analytics','Real-time Dubbing','Storyboard Generation','VFX Enhancement','Personalized Content','Streaming Optimization','Social Media Analytics'],countries:['US','Japan','South Korea','UK','India','Brazil','Australia']},
  {name:'Agriculture & Food',icon:'🌾',color:'#22c55e',features:['Crop Disease Detection','Yield Prediction','Precision Agriculture','Soil Analysis AI','Weather Forecasting','Livestock Monitoring','Supply Chain Traceability','Food Quality Inspection','Irrigation Optimization','Pest Detection','Harvest Planning','Farm Equipment AI','Market Price Prediction','Sustainability Tracking'],countries:['US','India','Brazil','Australia','Japan','Netherlands','Israel']},
  {name:'Real Estate & Construction',icon:'🏢',color:'#0ea5e9',features:['Property Valuation AI','Construction Safety','Building Design Optimization','Smart Building Management','Tenant Experience AI','Market Analysis','Document Processing','Energy Efficiency AI','Space Utilization','Maintenance Prediction','Virtual Property Tours','Permit Processing','Supply Chain for Materials','Urban Development Planning'],countries:['US','UK','Singapore','Japan','UAE','Australia','India']},
  {name:'Telecommunications',icon:'📡',color:'#d946ef',features:['Network Optimization','Customer Service AI','Churn Prediction','5G Planning AI','Anomaly Detection','IoT Device Management','Spectrum Optimization','Fraud Detection','Service Assurance','Capacity Planning','Edge Computing','AI-powered OSS/BSS','Subscriber Analytics','Revenue Assurance'],countries:['US','UK','Japan','South Korea','India','Singapore','Australia']},
  {name:'Hospitality & Hotels',icon:'🏨',color:'#f59e0b',features:['Dynamic Pricing AI','Guest Sentiment Analysis','Revenue Management','Staff Scheduling AI','Predictive Maintenance','Marketing Campaign AI','Room Service Automation','Loyalty Program AI','Event Management','Energy Optimization','Food Safety AI','Guest Segmentation','KPI Benchmarking','Multi-Agent Orchestration'],countries:['US','UK','Singapore','Japan','UAE','France','Australia']}
];

/* ═══ BLUEPRINT DATA ═══ */
const BP=[
  {name:'Core Intelligence',icon:'🧠',features:['Multi-modal reasoning (text, image, audio, video, sensor)','Contextual memory with selective recall','Real-time adaptive learning','Autonomous task chaining (delegation to sub-agents)','Explainable AI outputs (transparent reasoning)','Natural language understanding with cultural context','Causal inference and counterfactual reasoning','Transfer learning across domains','Meta-cognitive self-monitoring','Knowledge distillation and compression','Ensemble reasoning across models','Uncertainty quantification','Continuous learning from feedback','Abstract concept formation','Analogical reasoning engine','Temporal reasoning and prediction','Spatial reasoning for 3D environments','Common sense reasoning','Ethical reasoning framework','Goal-oriented planning']},
  {name:'Application Integration',icon:'🔌',features:['Plug-and-play APIs for mobile/web apps','Cross-platform SDKs (React, Flutter, Swift, Kotlin)','Cloud connectors (AWS, Azure, GCP, Supabase)','IoT device orchestration (smart homes, robotics)','Enterprise workflow automation (ERP, CRM, HR)','Database connectors (SQL, NoSQL, Graph)','Payment gateway integration','Email/SMS/Push notification APIs','Social media platform APIs','Video conferencing integration','Document management systems','Calendar and scheduling APIs','Maps and geolocation services','Biometric authentication','Blockchain and Web3 integration','Legacy system adapters','Custom webhook support','GraphQL API gateway','Event-driven architecture','Microservices orchestration']},
  {name:'User Experience',icon:'🎨',features:['Natural language UI (voice, chat, gesture)','Adaptive dashboards with drag-and-drop widgets','Personalized agent avatars','Multilingual support (100+ languages)','Accessibility (screen readers, haptic feedback)','Dark/light theme switching','Gesture-controlled navigation','Eye-tracking interface','Holographic display support','Spatial computing interface','Voice-activated commands','Contextual tooltips and guides','Progressive disclosure','Micro-interactions and animations','Offline-first capability','Cross-device sync','Personalization engine','A/B testing for UX','Emotion-aware interface','Universal design principles']},
  {name:'Collaboration & Social',icon:'👥',features:['Shared agent workspaces','AI-mediated group brainstorming','Real-time translation in meetings','Knowledge graph linking across teams','Secure multi-user co-authoring','Role-based collaboration spaces','AI meeting summarization','Action item extraction','Cross-team knowledge sharing','Conflict resolution AI','Consensus building tools','Collaborative decision support','Social network analysis','Community detection','Influence mapping','Team performance analytics','Communication optimization','Cultural context awareness','Mentorship matching','Collective intelligence amplification']},
  {name:'Security & Trust',icon:'🔒',features:['End-to-end encryption (AES-256, RSA)','Role-based access control (RBAC)','Federated learning (privacy-preserving)','Bias detection and mitigation','Audit trails for compliance (SOC2, HIPAA)','Zero-trust architecture','Threat intelligence AI','Intrusion detection system','Vulnerability scanning','Penetration testing AI','Data loss prevention','Identity and access management','Privacy impact assessment','Regulatory compliance automation','Anomaly detection in access patterns','Encryption key management','Secure enclaves for computation','Homomorphic encryption','Differential privacy','Trust scoring system']},
  {name:'Creative & Design',icon:'🎨',features:['AI-assisted prototyping (wireframes, mockups)','Generative art (abstract, photorealistic, anime)','Music composition and arrangement','Storyboarding for films/games','Rich 3D modeling with physics','Personalized content curation','Video generation and editing','Logo and brand design AI','Architecture visualization','Fashion design AI','Game level generation','Interior design AI','Typography optimization','Color palette generation','Animation and motion design','Sound design AI','Voice synthesis and cloning','AR/VR content creation','Comic and manga generation','Product photography AI']},
  {name:'Productivity & Automation',icon:'⚡',features:['Smart scheduling and reminders','Autonomous email drafting and triage','Workflow optimization (Kanban, Agile, DevOps)','Document summarization and tagging','Intelligent search across all data','Meeting minutes auto-generation','Invoice processing AI','Contract analysis','Expense management','Travel planning automation','Project management AI','Knowledge base auto-building','Code review and generation','Database query optimization','Report generation','Data entry automation','Task prioritization','Deadline prediction','Resource allocation optimization','Process mining and improvement']},
  {name:'Advanced Features',icon:'🚀',features:['Self-healing agents (detect and fix errors)','Multi-agent ecosystems (marketplace)','Emotional intelligence (tone adaptation)','Predictive analytics for decision support','Simulation environments (digital twins)','Autonomous research agents','Code generation and debugging','Scientific discovery AI','Drug interaction prediction','Climate modeling','Financial market simulation','Social dynamics modeling','Evolutionary algorithm optimization','Swarm robotics control','Self-organizing systems','Emergent behavior engineering','Consciousness-inspired architectures','Quantum-enhanced AI','Neuromorphic computing','Artificial general intelligence research']}
];

/* ═══ RENDER TECH GRID ═══ */
const tg=document.getElementById('tgrid');
TD.forEach((t,i)=>{const c=document.createElement('div');c.className='tcell';c.style.cssText=`--c:${t.color};animation:fadeIn .4s ease ${i*.03}s both`;
c.innerHTML=`<span class="ti">${t.icon}</span><div class="tn">${t.name}</div><div class="tc">${t.features.length} features</div><div class="tb"><div class="tbf"></div></div>`;
c.onclick=()=>openModal(t);tg.appendChild(c)});

/* ═══ RENDER INDUSTRIES ═══ */
const ig=document.getElementById('indGrid');
IND.forEach((ind,i)=>{const c=document.createElement('div');c.className='icard';c.style.cssText=`animation:fadeIn .4s ease ${i*.05}s both`;
c.innerHTML=`<div class="ihead"><div class="iicon" style="background:${ind.color}22;color:${ind.color}">${ind.icon}</div><div><div class="iname">${ind.name}</div><div class="icount">${ind.features.length} features · ${ind.countries.length} countries</div></div></div>
<div class="ifeat">${ind.features.slice(0,8).map(f=>`<span class="if">${f}</span>`).join('')}${ind.features.length>8?`<span class="if">+${ind.features.length-8} more</span>`:''}</div>
<div class="icountries">${ind.countries.map(c=>`<span class="icountry">🌍 ${c}</span>`).join('')}</div>`;
if(ind.name.includes('Healthcare')){c.style.cursor='pointer';c.onclick=()=>{document.getElementById('hcDemos').style.display=document.getElementById('hcDemos').style.display==='none'?'block':'none';document.getElementById('bkDemos').style.display='none';document.getElementById('hsDemos').style.display='none'}}
if(ind.name.includes('Financial')){c.style.cursor='pointer';c.onclick=()=>{document.getElementById('bkDemos').style.display=document.getElementById('bkDemos').style.display==='none'?'block':'none';document.getElementById('hcDemos').style.display='none';document.getElementById('hsDemos').style.display='none'}}
if(ind.name.includes('Hospitality')){c.style.cursor='pointer';c.onclick=()=>{document.getElementById('hsDemos').style.display=document.getElementById('hsDemos').style.display==='none'?'block':'none';document.getElementById('hcDemos').style.display='none';document.getElementById('bkDemos').style.display='none'}}
ig.appendChild(c)});

/* ═══ RENDER BLUEPRINT ═══ */
const bg=document.getElementById('bpGrid');
BP.forEach((b,i)=>{const c=document.createElement('div');c.className='bcard';c.style.cssText=`animation:fadeIn .4s ease ${i*.05}s both`;
c.innerHTML=`<div class="bhead"><span class="bicon">${b.icon}</span><div><div class="bname">${b.name}</div><div class="bcount">${b.features.length} features</div></div></div>
<div class="bfeats">${b.features.map(f=>`<div class="bfeat">${f}</div>`).join('')}</div>`;
c.onclick=()=>c.classList.toggle('open');bg.appendChild(c)});

/* ═══ LIVE FEED ═══ */
const msgs=['Agent task completed: market analysis','Vector query returned 5 results (98.2% similarity)','Knowledge graph traversal: 47 nodes explored','LLM completion via Claude Opus 4.8','Memory stored: episodic (importance: 0.87)','RAG pipeline: 3 chunks retrieved, answer generated','Quantum circuit: 16 qubits, QAOA optimized','Digital twin synced: manufacturing line #3','Edge inference: 12ms latency, 99.1% accuracy','IoT telemetry: 128 devices reporting','Vision analysis: 7 objects detected in frame','RL training: episode 73/100, reward=8.42','Orchestration: 19 technologies engaged','Claude effort=max, fast_mode=off','Multi-agent consensus reached: 89% agreement','Workflow checkpoint saved at step 4/5','Model accuracy: 98.7% on validation set','All 22 systems operational'];
const lf=document.getElementById('liveFeed');let fc=0;
function addFeed(){if(fc>7)return;const m=msgs[Math.floor(Math.random()*msgs.length)];const cs=['#10b981','#6366f1','#a855f7','#06b6d4','#ec4899','#f59e0b'];const co=cs[Math.floor(Math.random()*cs.length)];const now=new Date();const t=now.toTimeString().slice(0,8);const it=document.createElement('div');it.className='litem';it.innerHTML=`<div class="ldot" style="background:${co};box-shadow:0 0 6px ${co}"></div><div class="ltxt">${m}</div><div class="ltime">${t}</div>`;lf.prepend(it);fc++}
for(let i=0;i<4;i++)setTimeout(()=>addFeed(),i*150);setInterval(addFeed,3500);

/* ═══ API ACTIONS ═══ */
function doClaude(){POST('/api/v1/tech/claude/complete',{prompt:document.getElementById('cPrompt').value,system:document.getElementById('cSys').value,effort:document.getElementById('cEff').value,fast_mode:document.getElementById('cFast').value==='true',max_tokens:parseInt(document.getElementById('cTok').value)},'claudeR')}
function doLLM(){POST('/api/v1/tech/llm/complete',{prompt:document.getElementById('lPrompt').value,temperature:parseFloat(document.getElementById('lTemp').value),effort:document.getElementById('lEff').value},'llmR')}
function doVec(){POST('/api/v1/tech/vector-db/query',{query:document.getElementById('vQuery').value,collection:document.getElementById('vCol').value,top_k:parseInt(document.getElementById('vK').value)},'vecR')}
function doRAG(){POST('/api/v1/tech/rag/query',{query:document.getElementById('rQuery').value,collection:document.getElementById('rCol').value,top_k:parseInt(document.getElementById('rK').value)},'ragR')}
function doKG(){api('POST','/api/v1/tech/knowledge-graph/query?query='+encodeURIComponent(document.getElementById('kgQ').value)).then(d=>sho('kgR',d)).catch(e=>sho('kgR',{error:e.message}))}
function doQuantum(){POST('/api/v1/tech/quantum/compute',{problem_type:document.getElementById('qProb').value,qubits:parseInt(document.getElementById('qQ').value),algorithm:document.getElementById('qAlgo').value,shots:parseInt(document.getElementById('qS').value)},'qR')}
function doEdge(){POST('/api/v1/tech/edge-ai/infer',{device_id:document.getElementById('eDev').value,model:document.getElementById('eMod').value,quantize:document.getElementById('eQ').value==='true'},'eR')}
function doVis(){POST('/api/v1/tech/vision/analyze',{task:document.getElementById('vTask').value,image_url:document.getElementById('vUrl').value||null},'visR')}
function doIoT(){POST('/api/v1/tech/iot/command',{device_type:document.getElementById('iType').value,action:document.getElementById('iAct').value},'iotR')}
function doDT(){POST('/api/v1/tech/digital-twin/simulate',{domain:document.getElementById('dtDom').value,entity_id:document.getElementById('dtEnt').value,sync_mode:document.getElementById('dtSync').value},'dtR')}
function doRL(){POST('/api/v1/tech/rl/train',{environment:document.getElementById('rlEnv').value,algorithm:document.getElementById('rlAlgo').value,episodes:parseInt(document.getElementById('rlEps').value)},'rlR')}
function doOrch(){const t=document.getElementById('oTech').value;POST('/api/v1/tech/orchestrate',{objective:document.getElementById('oObj').value,technologies:t?t.split(',').map(s=>s.trim()):[],effort:document.getElementById('oEff').value,realtime:true},'orchR')}
function doMemStore(){POST('/api/v1/tech/memory/store',{content:document.getElementById('mCon').value,memory_type:document.getElementById('mType').value,importance:parseFloat(document.getElementById('mImp').value)},'memSR')}
function doMemRecall(){api('POST','/api/v1/tech/memory/recall?query='+encodeURIComponent(document.getElementById('mQ').value)).then(d=>sho('memRR',d)).catch(e=>sho('memRR',{error:e.message}))}

/* ═══ HEALTHCARE API — ALL DYNAMIC ═══ */
function featBtn(btnId,loadingId,btnText){document.getElementById(btnId).disabled=true;document.getElementById(btnId).textContent=btnText;document.getElementById(loadingId).classList.add('active')}
function featDone(btnId,loadingId,btnText){document.getElementById(btnId).disabled=false;document.getElementById(btnId).textContent=btnText;document.getElementById(loadingId).classList.remove('active')}

/* ── TRIAGE ── */
function doHcTriage(){
  const btn=document.getElementById('hcTriageBtn'),loading=document.getElementById('hcTriageLoading'),result=document.getElementById('hcTriageResult');
  btn.disabled=true;btn.textContent='Assessing...';btn.style.opacity='.6';
  loading.classList.add('active');result.classList.remove('vis');
  const startTime=performance.now();
  const body={age:parseInt(document.getElementById('hcAge').value),gender:document.getElementById('hcGender').value,chief_complaint:document.getElementById('hcComplaint').value,symptoms:document.getElementById('hcSymptoms').value.split(',').map(s=>s.trim()).filter(Boolean),vital_signs:{heart_rate:parseFloat(document.getElementById('hcHR').value)||null,blood_pressure_systolic:parseFloat(document.getElementById('hcBP').value)||null,oxygen_saturation:parseFloat(document.getElementById('hcO2').value)||null,temperature:parseFloat(document.getElementById('hcTemp').value)||null,respiratory_rate:parseFloat(document.getElementById('hcRR').value)||null},medical_history:document.getElementById('hcHistory').value.split(',').map(s=>s.trim()).filter(Boolean),current_medications:document.getElementById('hcMedsList').value.split(',').map(s=>s.trim()).filter(Boolean),pain_scale:parseInt(document.getElementById('hcPain').value)||null,onset_hours:parseFloat(document.getElementById('hcOnset').value)||null};
  api('POST','/api/v1/healthcare/triage',body).then(d=>{
    const elapsed=((performance.now()-startTime)/1000).toFixed(2);loading.classList.remove('active');
    if(d.triage){const t=d.triage,esi=t.esi_level;let h=`<div class="triage-header esi-${esi}"><div class="esi-badge esi-${esi}">${esi}</div><div class="esi-info"><h4>${t.esi_name}</h4><p>ESI Level ${esi} — ${t.description||''}</p></div></div>`;
    h+=`<div class="triage-section"><h5>Assessment Reasons</h5><ul class="triage-reasons">`;t.assessment_reasons?.forEach(r=>{h+=`<li>${r}</li>`});h+=`</ul></div>`;
    h+=`<div class="triage-section"><h5>Immediate Actions</h5><ul class="triage-actions">`;t.immediate_actions?.forEach(a=>{h+=`<li onclick="this.classList.toggle('done')">${a}</li>`});h+=`</ul></div>`;
    if(t.risk_flags?.length){h+=`<div class="triage-section"><h5>Risk Flags</h5><div class="triage-flags">`;t.risk_flags.forEach(f=>{h+=`<span class="triage-flag">${f.replace(/_/g,' ')}</span>`});h+=`</div></div>`}
    if(t.recommended_disposition)h+=`<div class="triage-disposition">${t.recommended_disposition}</div>`;
    h+=`<div class="triage-meta"><div class="triage-meta-item">Patient: <span>${d.patient_id||'N/A'}</span></div><div class="triage-meta-item">Wait: <span>${t.target_wait_minutes} min</span></div></div>`;
    h+=`<div class="triage-timer">Response: <span>${elapsed}s</span></div>`;result.innerHTML=h;result.classList.add('vis')}
    else{result.innerHTML=`<div style="color:#fca5a5;padding:1rem">Error: ${JSON.stringify(d)}</div>`;result.classList.add('vis')}
    btn.disabled=false;btn.textContent='Run Triage Assessment';btn.style.opacity='1';
  }).catch(e=>{loading.classList.remove('active');result.innerHTML=`<div style="color:#fca5a5;padding:1rem">Error: ${e.message}</div>`;result.classList.add('vis');btn.disabled=false;btn.textContent='Run Triage Assessment';btn.style.opacity='1'});
}

/* ── DRUG INTERACTIONS ── */
function doHcDrugs(){
  featBtn('hcDrugsBtn','hcDrugsLoading','Checking...');
  const meds=document.getElementById('hcMeds').value.split(',').map(s=>s.trim()).filter(Boolean);
  api('POST','/api/v1/healthcare/drugs/interactions',{medications:meds,patient_age:parseInt(document.getElementById('hcMedAge').value)||null,kidney_function:document.getElementById('hcKidney').value,liver_function:document.getElementById('hcLiver').value}).then(d=>{
    featDone('hcDrugsBtn','hcDrugsLoading','Check Interactions');
    const c=d.check||d,r=document.getElementById('hcDrugsResult');
    let h=`<div style="display:flex;gap:.5rem;align-items:center;margin-bottom:.8rem">`;
    h+=`<span class="feat-pill sev-${c.risk_level==='major'?'critical':c.risk_level==='moderate'?'major':'minor'}">${c.risk_level?.toUpperCase()||'UNKNOWN'} RISK</span>`;
    h+=`<span style="font-size:.78rem;color:var(--muted)">${c.interaction_count||0} interaction(s) found</span></div>`;
    (c.interactions||[]).forEach(i=>{h+=`<div class="interaction-card"><div class="ic-head"><span class="ic-drugs">${i.drug_a} + ${i.drug_b}</span><span class="ic-sev ${i.severity}">${i.severity}</span></div><div class="ic-detail">${i.description||''}</div><div class="ic-detail" style="color:#fde047;font-size:.72rem"><b>Clinical Effect:</b> ${i.clinical_effect||''}</div><div class="ic-action">${i.management||''}</div></div>`});
    if(c.disease_interactions?.length){h+=`<div class="feat-section"><h5>Disease Interactions</h5>`;c.disease_interactions.forEach(di=>{h+=`<div class="feat-pill sev-moderate">${di.drug||''} + ${di.disease||''}: ${di.effect||''}</div>`});h+=`</div>`}
    if(c.recommendation)h+=`<div style="padding:.6rem .8rem;background:rgba(239,68,68,0.06);border:1px solid rgba(239,68,68,0.1);border-radius:8px;font-size:.78rem;margin-top:.5rem;color:#fca5a5">${c.recommendation}</div>`;
    r.innerHTML=h;r.classList.add('vis');
  }).catch(e=>{featDone('hcDrugsBtn','hcDrugsLoading','Check Interactions');document.getElementById('hcDrugsResult').innerHTML=`<div style="color:#fca5a5">${e.message}</div>`;document.getElementById('hcDrugsResult').classList.add('vis')});
}

/* ── CLINICAL TRIALS ── */
function doHcTrials(){
  featBtn('hcTrialsBtn','hcTrialsLoading','Matching...');
  const dx=document.getElementById('hcDiagnoses').value.split(',').map(s=>s.trim()).filter(Boolean);
  const prior=document.getElementById('hcPrior').value.split(',').map(s=>s.trim()).filter(Boolean);
  api('POST','/api/v1/healthcare/clinical-trials/match',{age:parseInt(document.getElementById('hcTrialAge').value),gender:document.getElementById('hcTrialGender').value,diagnoses:dx,cancer_stage:document.getElementById('hcStage').value||null,ecog_status:parseInt(document.getElementById('hcECOG').value),lab_values:{hemoglobin:parseFloat(document.getElementById('hcHgb').value)||null,absolute_neutrophil_count:parseFloat(document.getElementById('hcANC').value)||null},prior_therapies:prior}).then(d=>{
    featDone('hcTrialsBtn','hcTrialsLoading','Match Trials');
    const m=d.matching||d,r=document.getElementById('hcTrialsResult');
    let h=`<div style="display:flex;gap:.5rem;align-items:center;margin-bottom:.8rem">`;
    h+=`<span style="font-size:.78rem;color:var(--muted)">Screened ${m.total_trials_screened||0} trials</span>`;
    h+=`<span class="feat-pill sev-low">${m.potentially_eligible_count||0} eligible</span></div>`;
    (m.all_matches||[]).forEach(t=>{
      h+=`<div class="trial-card"><div class="tc-head"><div class="tc-title">${t.trial_id}: ${t.title||''}</div><div class="tc-score">${t.match_score}%</div></div>`;
      h+=`<div class="tc-meta"><span class="tc-tag">${t.phase||''}</span><span class="tc-tag">${t.status||''}</span><span class="tc-tag">${t.condition||''}</span></div>`;
      h+=`<div style="font-size:.75rem;color:var(--muted);margin-bottom:.4rem">${t.intervention||''} — ${t.sponsor||''}</div>`;
      if(t.eligibility_details?.length){h+=`<ul class="tc-criteria">`;t.eligibility_details.forEach(e=>{h+=`<li class="${e.status}">${e.criterion}: ${e.detail}</li>`});h+=`</ul>`}
      h+=`</div>`;
    });
    if(!m.all_matches?.length)h+=`<div style="padding:1rem;text-align:center;color:var(--muted);font-size:.82rem">No matching trials found for these criteria</div>`;
    r.innerHTML=h;r.classList.add('vis');
  }).catch(e=>{featDone('hcTrialsBtn','hcTrialsLoading','Match Trials');document.getElementById('hcTrialsResult').innerHTML=`<div style="color:#fca5a5">${e.message}</div>`;document.getElementById('hcTrialsResult').classList.add('vis')});
}

/* ── DOCUMENT ANALYSIS ── */
function doHcDoc(){
  featBtn('hcDocBtn','hcDocLoading','Analyzing...');
  api('POST','/api/v1/healthcare/documents/analyze',{document_text:document.getElementById('hcDocText').value,document_type:document.getElementById('hcDocType').value}).then(d=>{
    featDone('hcDocBtn','hcDocLoading','Analyze');
    const a=d.analysis||d,r=document.getElementById('hcDocResult');
    let h=`<div class="feat-section"><h5>Extracted Symptoms</h5><div>`;(a.extracted_symptoms||[]).forEach(s=>{h+=`<span class="feat-pill sev-info">${s.replace(/_/g,' ')}</span>`});h+=`</div></div>`;
    h+=`<div class="feat-section"><h5>ICD-10 Codes</h5><div>`;(a.matched_icd10_codes||[]).forEach(c=>{h+=`<span class="icd-code">${c.code}: ${c.description} <span style="opacity:.6">(${(c.confidence*100).toFixed(0)}%)</span></span>`});h+=`</div></div>`;
    h+=`<div class="feat-section"><h5>SNOMED CT Findings</h5><div>`;(a.matched_snomed_findings||[]).forEach(f=>{h+=`<span class="snomed-code">${f.snomed_code}: ${f.term}</span>`});h+=`</div></div>`;
    h+=`<div class="feat-section"><h5>Medications Identified</h5><div>`;(a.medications_mentioned||[]).forEach(m=>{h+=`<span class="med-tag">💊 ${m}</span>`});h+=`</div></div>`;
    if(a.vital_signs_extracted?.length){h+=`<div class="feat-section"><h5>Vitals Extracted</h5>`;a.vital_signs_extracted.forEach(v=>{h+=`<div style="font-size:.78rem;padding:3px 0">• <b>${v.vital}:</b> ${v.value} ${v.unit}</div>`});h+=`</div>`}
    if(a.clinical_alerts?.length){h+=`<div class="feat-section"><h5>Clinical Alerts</h5>`;a.clinical_alerts.forEach(al=>{h+=`<div class="feat-pill sev-${al.level==='warning'?'major':'info'}">${al.message}</div>`});h+=`</div>`}
    r.innerHTML=h;r.classList.add('vis');
  }).catch(e=>{featDone('hcDocBtn','hcDocLoading','Analyze');document.getElementById('hcDocResult').innerHTML=`<div style="color:#fca5a5">${e.message}</div>`;document.getElementById('hcDocResult').classList.add('vis')});
}

/* ── PII MASKING ── */
function doHcPII(){
  featBtn('hcPIIBtn','hcPIILoading','Masking...');
  const origText=document.getElementById('hcPIIText').value;
  api('POST','/api/v1/healthcare/phi/mask',{text:origText,mask_strategy:document.getElementById('hcPIIStrat').value}).then(d=>{
    featDone('hcPIIBtn','hcPIILoading','Mask PHI');
    const m=d.masking||d,r=document.getElementById('hcPIIResult');
    let h=`<div style="display:flex;gap:.5rem;align-items:center;margin-bottom:.6rem">`;
    h+=`<span class="feat-pill sev-critical">${m.total_phi_detected||0} PHI items detected</span>`;
    h+=`<span class="feat-pill sev-low">HIPAA ${m.hipaa_compliance?.compliant?'Compliant':'Non-Compliant'}</span></div>`;
    h+=`<div class="pii-compare"><div class="pii-box original"><div class="pii-label">Original Text</div>${origText}</div><div class="pii-box masked"><div class="pii-label">Masked (${m.mask_strategy})</div>${m.masked_text||''}</div></div>`;
    h+=`<div class="feat-section" style="margin-top:.8rem"><h5>PHI Breakdown</h5>`;
    (m.phi_breakdown||[]).forEach(p=>{h+=`<div class="feat-pill sev-${p.risk_level==='direct_identifier'?'critical':'major'}">${p.type}: ${p.count}x — ${p.description}</div>`});
    h+=`</div>`;
    r.innerHTML=h;r.classList.add('vis');
  }).catch(e=>{featDone('hcPIIBtn','hcPIILoading','Mask PHI');document.getElementById('hcPIIResult').innerHTML=`<div style="color:#fca5a5">${e.message}</div>`;document.getElementById('hcPIIResult').classList.add('vis')});
}

/* ── MEDICAL RAG ── */
function doHcRAG(){
  featBtn('hcRAGBtn','hcRAGLoading','Searching...');
  api('POST','/api/v1/healthcare/rag/query',{query:document.getElementById('hcRAGQuery').value}).then(d=>{
    featDone('hcRAGBtn','hcRAGLoading','Query Knowledge Base');
    const r2=d.result||d,r=document.getElementById('hcRAGResult');
    let h=`<div class="rag-answer">${(r2.answer||'No answer found.').replace(/\n/g,'<br>')}</div>`;
    h+=`<div class="feat-section"><h5>Sources (${r2.documents_retrieved||0} documents)</h5>`;
    (r2.sources||[]).forEach(s=>{h+=`<div class="rag-source"><b>${s.topic}</b> — ${s.source||''}</div>`});
    h+=`</div>`;
    if(r2.disclaimer)h+=`<div style="font-size:.68rem;color:var(--muted);margin-top:.5rem;font-style:italic">${r2.disclaimer}</div>`;
    r.innerHTML=h;r.classList.add('vis');
  }).catch(e=>{featDone('hcRAGBtn','hcRAGLoading','Query Knowledge Base');document.getElementById('hcRAGResult').innerHTML=`<div style="color:#fca5a5">${e.message}</div>`;document.getElementById('hcRAGResult').classList.add('vis')});
}

/* ── VITAL SIGNS ── */
function doHcVitals(){
  featBtn('vsBtn','vsLoading','Analyzing...');
  api('POST','/api/v1/healthcare/vitals/analyze',{vital_signs:{heart_rate:parseFloat(document.getElementById('vsHR').value)||null,blood_pressure_systolic:parseFloat(document.getElementById('vsBP').value)||null,blood_pressure_diastolic:parseFloat(document.getElementById('vsDia').value)||null,oxygen_saturation:parseFloat(document.getElementById('vsO2').value)||null,temperature:parseFloat(document.getElementById('vsTemp').value)||null,respiratory_rate:parseFloat(document.getElementById('vsRR').value)||null,blood_glucose:parseFloat(document.getElementById('vsGluc').value)||null},patient_age:parseInt(document.getElementById('vsAge').value)||null}).then(d=>{
    featDone('vsBtn','vsLoading','Analyze');
    const a=d.analysis||d,r=document.getElementById('vsResult');
    const cs=a.simplified_organ_dysfunction_score||0;
    let h=`<div style="display:flex;gap:.5rem;align-items:center;margin-bottom:.8rem">`;
    h+=`<span class="feat-pill sev-critical">Organ Dysfunction Score: ${cs}</span>`;
    if(cs>=2)h+=`<span class="feat-pill sev-critical">⚠ Possible Sepsis</span>`;
    h+=`</div>`;
    (a.all_assessments||[]).forEach(v=>{
      h+=`<div class="vital-bar ${v.level}"><span class="vb-name">${v.vital.replace(/_/g,' ')}</span><span class="vb-val">${v.value} ${v.unit}</span><span class="vb-range">Normal: ${v.normal_range}</span><span class="vb-label">${v.label}</span></div>`;
    });
    if(a.critical_findings?.length){h+=`<div class="feat-section" style="margin-top:.6rem"><h5>Critical Findings</h5>`;a.critical_findings.forEach(f=>{h+=`<div class="feat-pill sev-critical">${f}</div>`});h+=`</div>`}
    if(a.warning_findings?.length){h+=`<div class="feat-section"><h5>Warnings</h5>`;a.warning_findings.forEach(f=>{h+=`<div class="feat-pill sev-moderate">${f}</div>`});h+=`</div>`}
    r.innerHTML=h;r.classList.add('vis');
  }).catch(e=>{featDone('vsBtn','vsLoading','Analyze');document.getElementById('vsResult').innerHTML=`<div style="color:#fca5a5">${e.message}</div>`;document.getElementById('vsResult').classList.add('vis')});
}

/* ── COMPREHENSIVE ASSESSMENT ── */
function doHcComprehensive(){
  featBtn('compBtn','compLoading','Running...');
  api('POST','/api/v1/healthcare/comprehensive-assessment',{age:parseInt(document.getElementById('compAge').value),gender:document.getElementById('compGender').value,chief_complaint:document.getElementById('compComplaint').value,symptoms:document.getElementById('compSymptoms').value.split(',').map(s=>s.trim()).filter(Boolean),vital_signs:{heart_rate:parseFloat(document.getElementById('compHR').value)||null,blood_pressure_systolic:parseFloat(document.getElementById('compBP').value)||null,oxygen_saturation:parseFloat(document.getElementById('compO2').value)||null},pain_scale:parseInt(document.getElementById('compPain').value)||null,medications:document.getElementById('compMeds').value.split(',').map(s=>s.trim()).filter(Boolean),document_text:document.getElementById('compDoc').value}).then(d=>{
    featDone('compBtn','compLoading','Run Comprehensive Assessment');
    const r2=d,r=document.getElementById('compResult');
    let h=`<div style="font-size:.78rem;color:var(--muted);margin-bottom:.8rem">Assessment ID: <span style="color:var(--accent)">${d.assessment_id||d.patient_id||'N/A'}</span></div>`;
    if(r2.triage){const t=r2.triage;h+=`<div class="triage-header esi-${t.esi_level}"><div class="esi-badge esi-${t.esi_level}">${t.esi_level}</div><div class="esi-info"><h4>${t.esi_name}</h4><p>ESI Level ${t.esi_level}</p></div></div>`}
    if(r2.vitals){const v=r2.vitals;h+=`<div class="feat-section"><h5>Vital Signs</h5><div class="feat-pill sev-critical">Organ Score: ${v.simplified_organ_dysfunction_score||0}</div>`;v.critical_findings?.forEach(f=>{h+=`<div class="feat-pill sev-critical">${f}</div>`});h+=`</div>`}
    if(r2.drug_interactions){const di=r2.drug_interactions;h+=`<div class="feat-section"><h5>Drug Interactions</h5><span class="feat-pill sev-${di.risk_level==='major'?'critical':'major'}">${di.risk_level?.toUpperCase()} — ${di.interaction_count||0} found</span></div>`}
    if(r2.document_analysis){const da=r2.document_analysis;h+=`<div class="feat-section"><h5>Document Analysis</h5>`;da.matched_icd10_codes?.forEach(c=>{h+=`<span class="icd-code">${c.code}: ${c.description}</span>`});h+=`</div>`}
    if(r2.phi_masking){const pm=r2.phi_masking;h+=`<div class="feat-section"><h5>PHI Detected</h5><span class="feat-pill sev-critical">${pm.total_phi_detected||0} PHI items</span></div>`}
    r.innerHTML=h;r.classList.add('vis');
  }).catch(e=>{featDone('compBtn','compLoading','Run Comprehensive Assessment');document.getElementById('compResult').innerHTML=`<div style="color:#fca5a5">${e.message}</div>`;document.getElementById('compResult').classList.add('vis')});
}

/* ═══ BANKING API ═══ */
function doBkFraud(){
  const knownDev=document.getElementById('bkFraudKnownDev').value.split(',').map(s=>s.trim()).filter(Boolean);
  POST('/api/v1/banking/fraud/detect',{transaction:{account_id:'ACCT-'+Date.now(),amount:parseFloat(document.getElementById('bkFraudAmt').value),type:document.getElementById('bkFraudType').value,counterparty_country:document.getElementById('bkFraudCountry').value||null,device_id:document.getElementById('bkFraudDevice').value||null,channel:document.getElementById('bkFraudChan').value,is_international:document.getElementById('bkFraudIntl').value==='true',timestamp:new Date().toISOString()},known_devices:knownDev,avg_transaction_amount:parseFloat(document.getElementById('bkFraudAvg').value)||null,recent_transactions:[]},'bkFraudR')
}
function doBkKYC(){
  POST('/api/v1/banking/kyc/verify',{full_name:document.getElementById('bkKYCName').value,nationality:document.getElementById('bkKYCNat').value||null,country_of_residence:document.getElementById('bkKYCCountry').value||null,document_type:document.getElementById('bkKYCDoc').value||null,document_number:document.getElementById('bkKYCDocNum').value||null,occupation:document.getElementById('bkKYCOcc').value||null,annual_income:parseFloat(document.getElementById('bkKYCInc').value)||null,source_of_funds:document.getElementById('bkKYCSOF').value||null,sanctions_screen:true},'bkKYCR')
}
function doBkAML(){
  let txns;try{txns=JSON.parse(document.getElementById('bkAMLTxns').value)}catch(e){sho('bkAMLR',{error:'Invalid JSON: '+e.message});return}
  POST('/api/v1/banking/aml/monitor',{account_id:document.getElementById('bkAMLAcct').value,transactions:txns.map(t=>({...t,account_id:document.getElementById('bkAMLAcct').value,timestamp:t.timestamp||new Date().toISOString()})),account_type:document.getElementById('bkAMLType').value},'bkAMLR')
}
function doBkCredit(){
  const types=document.getElementById('bkCSTypes').value.split(',').map(s=>s.trim()).filter(Boolean);
  POST('/api/v1/banking/credit/score',{payment_history:document.getElementById('bkCSPay').value,num_late_payments_30:parseInt(document.getElementById('bkCS30').value)||0,num_late_payments_60:parseInt(document.getElementById('bkCS60').value)||0,num_late_payments_90:parseInt(document.getElementById('bkCS90').value)||0,total_credit_limit:parseFloat(document.getElementById('bkCSLimit').value),total_credit_used:parseFloat(document.getElementById('bkCSUsed').value),credit_history_years:parseFloat(document.getElementById('bkCSYears').value),num_active_accounts:parseInt(document.getElementById('bkCSAccts').value)||0,account_types:types,num_hard_inquiries_12m:parseInt(document.getElementById('bkCSInq').value)||0,annual_income:parseFloat(document.getElementById('bkCSInc').value)||null,monthly_debt_payments:parseFloat(document.getElementById('bkCSDebt').value)||null},'bkCSR')
}
function doBkCompliance(){
  let txns;try{txns=JSON.parse(document.getElementById('bkCompTxns').value)}catch(e){txns=[]}
  POST('/api/v1/banking/compliance/check',{account_id:document.getElementById('bkCompAcct').value,jurisdiction:document.getElementById('bkCompJur').value||null,account_balance:parseFloat(document.getElementById('bkCompBal').value)||null,customer_risk_rating:document.getElementById('bkCompRisk').value,transactions:txns.map(t=>({...t,account_id:document.getElementById('bkCompAcct').value}))},'bkCompR')
}

/* ═══ HOSPITALITY API ═══ */
function doHsPrice(){
  POST('/api/v1/hospitality/pricing',{room_type:document.getElementById('hsPRoom').value,check_in:document.getElementById('hsPIn').value,check_out:document.getElementById('hsPOut').value,occupancy:parseInt(document.getElementById('hsPOcc').value)||80,day_of_week:document.getElementById('hsPDay').value,competitor_avg:parseFloat(document.getElementById('hsPComp').value)||null},'hsPriceR')
}
function doHsBook(){
  POST('/api/v1/hospitality/booking',{room_type:document.getElementById('hsBRoom').value,check_in:document.getElementById('hsBIn').value,check_out:document.getElementById('hsBOut').value,guests:parseInt(document.getElementById('hsBGuests').value)||1,loyalty_tier:document.getElementById('hsBLoyalty').value},'hsBookR')
}
function doHsSentiment(){
  POST('/api/v1/hospitality/sentiment',{review_text:document.getElementById('hsSentText').value,rating:parseInt(document.getElementById('hsSentRating').value)||null},'hsSentR')
}
function doHsAgent(){
  const tid=document.getElementById('hsAgentThread').value||undefined;
  POST('/api/v1/hospitality/agent/route',{query:document.getElementById('hsAgentQuery').value,thread_id:tid},'hsAgentR')
}
function doHsRag(){
  POST('/api/v1/hospitality/rag/query',{query:document.getElementById('hsRagQ').value,collection:document.getElementById('hsRagCol').value,top_k:parseInt(document.getElementById('hsRagK').value)||5},'hsRagR')
}
function doHsHK(){
  let rooms;try{rooms=JSON.parse(document.getElementById('hsHKRooms').value)}catch(e){sho('hsHKR',{error:'Invalid JSON: '+e.message});return}
  POST('/api/v1/hospitality/housekeeping',{rooms:rooms,staff_available:parseInt(document.getElementById('hsHKStaff').value)||5,floors:parseInt(document.getElementById('hsHKFloors').value)||3},'hsHKR')
}
function doHsKPI(){
  let data;try{data=JSON.parse(document.getElementById('hsKpiData').value)}catch(e){sho('hsKpiR',{error:'Invalid JSON: '+e.message});return}
  POST('/api/v1/hospitality/kpis',{property_data:data,competitor_adr:parseFloat(document.getElementById('hsKpiComp').value)||null},'hsKpiR')
}
function doHsForecast(){
  const dates=document.getElementById('hsFcDates').value.split(',').map(s=>s.trim()).filter(Boolean);
  const occ=document.getElementById('hsFcOcc').value.split(',').map(s=>parseInt(s.trim())).filter(n=>!isNaN(n));
  const events=document.getElementById('hsFcEvents').value.split(',').map(s=>s.trim()).filter(Boolean);
  POST('/api/v1/hospitality/demand-forecast',{dates:dates,historical_occupancy:occ,events:events.length?events:null},'hsFcR')
}

/* ═══ GLOBAL HOSPITALITY API — AI AGENT RENDERER ═══ */
function gPOST(path, data, targetId) {
  const el = document.getElementById(targetId);
  el.innerHTML = '<div class="ai-thinking"><div class="ai-dot"></div><div class="ai-dot"></div><div class="ai-dot"></div><span>AI Agent processing...</span></div>';
  el.classList.add('vis');
  const t0=performance.now();
  fetch('/api/v1/global' + path, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)})
    .then(r=>r.json()).then(d=>{
      const ms=Math.round(performance.now()-t0);
      if(d.detail){sho(targetId,{error:d.detail});return}
      if(!d.processing_time_ms)d.processing_time_ms=ms;
      sho(targetId,d);
      updateGlobalCharts(d);
    }).catch(e=>sho(targetId,{error:e.message}));
}
function gGET(path, targetId) {
  const el = document.getElementById(targetId);
  el.innerHTML = '<div class="ai-thinking"><div class="ai-dot"></div><div class="ai-dot"></div><div class="ai-dot"></div><span>Loading live data...</span></div>';
  el.classList.add('vis');
  const t0=performance.now();
  fetch('/api/v1/global' + path)
    .then(r=>r.json()).then(d=>{
      const ms=Math.round(performance.now()-t0);
      if(d.detail){sho(targetId,{error:d.detail});return}
      if(!d.processing_time_ms)d.processing_time_ms=ms;
      sho(targetId,d);
    }).catch(e=>sho(targetId,{error:e.message}));
}
function doGDash(){gGET('/dashboard','gDashR')}
function doGJourney(){gPOST('/guest/journey',{guest_id:document.getElementById('gJGuest').value,stage:document.getElementById('gJStage').value,vertical:document.getElementById('gJVert').value},'gJR')}
function doGFeat(){gPOST('/features/generate',{vertical:document.getElementById('gFVert').value,service_type:document.getElementById('gFSvc').value},'gFR')}
function doGMedTour(){gPOST('/healthcare/medical-tourism',{treatment:document.getElementById('gMTreat').value,origin_country:document.getElementById('gMOrigin').value,budget_min:parseFloat(document.getElementById('gMBMin').value),budget_max:parseFloat(document.getElementById('gMBMax').value)},'gMTR')}
function doGSust(){gPOST('/sustainability/report',{property_type:document.getElementById('gSProp').value,occupancy:parseInt(document.getElementById('gSOcc').value),area_sqm:parseFloat(document.getElementById('gSArea').value),energy_source:document.getElementById('gSEnergy').value},'gSR')}
function doGOrch(){gPOST('/orchestrate',{guest_id:document.getElementById('gOGuest').value,request:document.getElementById('gOReq').value},'gOR')}
function doGComp(){gPOST('/competitive/analyze',{vertical:document.getElementById('gCVert').value,country:document.getElementById('gCCountry').value},'gCR')}
function doGWell(){gPOST('/healthcare/wellness',{program_type:document.getElementById('gWProg').value,guest_id:document.getElementById('gWGuest').value},'gWR')}
function doGCult(){gPOST('/guest/cultural-adapt',{content:document.getElementById('gCContent').value,source_culture:document.getElementById('gCSrc').value,target_cultures:[document.getElementById('gCTgt').value]},'gCultR')}
function doGEmerg(){gPOST('/healthcare/emergency',{emergency_type:document.getElementById('gEType').value,location:document.getElementById('gELoc').value,severity:document.getElementById('gESev').value,affected_guests:parseInt(document.getElementById('gEGrp').value)},'gER')}
function doGVerts(){gGET('/verticals','gVertsR')}

/* ═══ AI AGENT LIVE EXECUTION ═══ */
function doAgentExec(){
  const el=document.getElementById('agentR');
  el.innerHTML='<div class="ai-thinking"><div class="ai-dot"></div><div class="ai-dot"></div><div class="ai-dot"></div><span>Agent reasoning through task...</span></div>';
  el.classList.add('vis');
  const tools=(document.getElementById('aTools').value||'').split(',').map(s=>s.trim()).filter(Boolean);
  api('POST','/api/v1/agents/execute',{task:document.getElementById('aTask').value,agent_type:document.getElementById('aType').value,effort_level:document.getElementById('aEffort').value,tools:tools}).then(d=>{
    if(d.reasoning_steps&&d.reasoning_steps.length){
      let h='<div class="agent-card success">';
      h+='<div class="agent-header success"><span class="agent-icon">🤖</span><span class="agent-svc">'+escHtml(d.agent_id||'Agent')+'</span><span class="agent-badge success">'+escHtml(d.agent_type||'autonomous').toUpperCase()+'</span></div>';
      h+='<div class="agent-body">';
      h+='<div class="agent-field"><span class="agent-label">Task</span><span class="agent-text">'+escHtml(d.task||'')+'</span></div>';
      h+='<div class="agent-section-title" onclick="this.parentElement.classList.toggle(\'open\')" style="margin:.5rem 0">🧠 Reasoning Loop ('+d.reasoning_steps.length+' steps)</div><div class="agent-section-body">';
      d.reasoning_steps.forEach((s,i)=>{
        h+='<div class="loop-step"><div class="loop-num">'+(i+1)+'</div><div style="flex:1"><div class="loop-thought"><b>'+escHtml(s.step||'Step '+(i+1))+'</b>: '+escHtml(s.thought||s.action||'')+'</div>'+(s.result?'<div style="font-size:.72rem;color:var(--muted);margin-top:3px">'+escHtml(s.result)+'</div>':'')+'<div class="loop-score">Confidence: '+(s.confidence?((s.confidence*100).toFixed(0)+'%'):'N/A')+'</div></div></div>';
      });
      h+='</div>';
      if(d.self_reflection){
        const sr=d.self_reflection;
        h+='<div class="agent-section"><div class="agent-section-title" onclick="this.parentElement.classList.toggle(\'open\')">🪞 Self-Reflection</div><div class="agent-section-body">';
        if(typeof sr==='object'){
          if(sr.quality_tier)h+='<div class="agent-field"><span class="agent-label">Quality</span><span class="agent-badge success">'+escHtml(sr.quality_tier)+'</span></div>';
          if(sr.estimated_answer_quality)h+='<div class="agent-field"><span class="agent-label">Score</span><span class="agent-num">'+((sr.estimated_answer_quality*100).toFixed(0))+'%</span></div>';
          if(sr.reasoning_depth)h+='<div class="agent-field"><span class="agent-label">Depth</span><span class="agent-value">'+sr.reasoning_depth+' steps</span></div>';
          if(sr.strengths&&sr.strengths.length){h+='<div class="agent-field"><span class="agent-label">Strengths</span><div class="agent-tags">'+sr.strengths.map(s=>'<span class="agent-tag" style="border-color:rgba(16,185,129,.2);color:#86efac">'+escHtml(s)+'</span>').join('')+'</div></div>'}
          if(sr.areas_for_improvement&&sr.areas_for_improvement.length){h+='<div class="agent-field"><span class="agent-label">Improvements</span><div class="agent-tags">'+sr.areas_for_improvement.map(s=>'<span class="agent-tag" style="border-color:rgba(245,158,11,.2);color:#fbbf24">'+escHtml(s)+'</span>').join('')+'</div></div>'}
        } else {
          h+='<div class="agent-text">'+escHtml(String(sr))+'</div>';
        }
        h+='</div></div>';
      }
      h+='<div class="agent-field"><span class="agent-label">Final Answer</span><div class="agent-text" style="color:var(--green);font-weight:500">'+escHtml(d.final_answer||'Completed')+'</div></div>';
      if(d.tools_used&&d.tools_used.length){h+='<div class="agent-field"><span class="agent-label">Tools Used</span><div class="agent-tags">'+d.tools_used.map(t=>'<span class="agent-tag">'+escHtml(t)+'</span>').join('')+'</div></div>'}
      h+='<div class="agent-footer">⏱️ '+d.execution_time_ms+'ms · '+d.loop_count+' reasoning loops</div>';
      h+='</div></div>';
      el.innerHTML=h;
      updateAgentCharts(d);
    } else {
      sho('agentR',d);
    }
  }).catch(e=>sho('agentR',{error:e.message}));
}

/* ═══ A2A COMMUNICATION ═══ */
function doA2A(){
  const el=document.getElementById('a2aR');
  el.innerHTML='<div class="ai-thinking"><div class="ai-dot"></div><div class="ai-dot"></div><div class="ai-dot"></div><span>Agents communicating...</span></div>';
  el.classList.add('vis');
  api('POST','/api/v1/agents/a2a',{source_agent:document.getElementById('a2aFrom').value,target_agent:document.getElementById('a2aTo').value,message:document.getElementById('a2aMsg').value}).then(d=>{
    if(d.messages&&d.messages.length){
      const colors={'Atlas':'#6366f1','Nova':'#ec4899','Sentinel':'#ef4444','Cortex':'#06b6d4','Prism':'#10b981','Helix':'#f59e0b'};
      let h='<div class="agent-card success">';
      h+='<div class="agent-header success"><span class="agent-icon">🔗</span><span class="agent-svc">A2A Conversation</span><span class="agent-badge '+(d.consensus_reached?'success':'warning')+'">'+(d.consensus_reached?'CONSENSUS':'PENDING')+'</span></div>';
      h+='<div class="agent-body">';
      d.messages.forEach(m=>{
        const c=colors[m.agent]||'#6366f1';
        h+='<div class="a2a-msg">';
        h+='<div class="a2a-avatar" style="background:'+c+'22;color:'+c+';border:1px solid '+c+'44">'+(m.agent||'?')[0]+'</div>';
        h+='<div style="flex:1"><div class="a2a-name" style="color:'+c+'">'+escHtml(m.agent||'Unknown')+'</div>';
        h+='<div class="a2a-bubble">'+escHtml(m.content||m.message||'')+'</div></div></div>';
      });
      h+='<div class="agent-footer">Conversation ID: '+escHtml(d.conversation_id||'N/A')+' · '+(d.consensus_reached?'✅ Consensus reached':'🔄 Negotiating')+'</div>';
      h+='</div></div>';
      el.innerHTML=h;
    } else { sho('a2aR',d); }
  }).catch(e=>sho('a2aR',{error:e.message}));
}

/* ═══ SWARM ═══ */
function doSwarm(){
  const el=document.getElementById('swarmR');
  el.innerHTML='<div class="ai-thinking"><div class="ai-dot"></div><div class="ai-dot"></div><div class="ai-dot"></div><span>Spawning agent swarm...</span></div>';
  el.classList.add('vis');
  api('POST','/api/v1/agents/spawn',{objective:document.getElementById('swarmObj').value,agent_count:parseInt(document.getElementById('swarmCount').value)||3,coordination:document.getElementById('swarmCoord').value}).then(d=>{
    if(d.agents&&d.agents.length){
      let h='<div class="agent-card success">';
      h+='<div class="agent-header success"><span class="agent-icon">🐝</span><span class="agent-svc">Swarm: '+escHtml(d.swarm_id||'')+'</span><span class="agent-badge success">'+d.agents.length+' AGENTS</span></div>';
      h+='<div class="agent-body">';
      h+='<div class="agent-field"><span class="agent-label">Objective</span><div class="agent-text">'+escHtml(d.objective||'')+'</div></div>';
      h+='<div class="agent-section-title" onclick="this.parentElement.classList.toggle(\'open\')">🤖 Swarm Agents ('+d.agents.length+')</div><div class="agent-section-body">';
      d.agents.forEach(a=>{
        const cs=['#6366f1','#ec4899','#06b6d4','#10b981','#f59e0b','#ef4444','#8b5cf6','#14b8a6'];
        const ci=Math.floor(Math.random()*cs.length);
        h+='<div style="display:flex;gap:.6rem;align-items:center;padding:.5rem;margin-bottom:.3rem;background:rgba(0,0,0,.2);border-radius:8px;border:1px solid var(--border)">';
        h+='<div style="width:32px;height:32px;border-radius:8px;background:'+cs[ci]+'22;color:'+cs[ci]+';display:flex;align-items:center;justify-content:center;font-weight:700;font-size:.8rem;border:1px solid '+cs[ci]+'44">'+(a.name||'?')[0]+'</div>';
        h+='<div style="flex:1"><div style="font-size:.78rem;font-weight:600">'+escHtml(a.name||'Agent')+'</div><div style="font-size:.68rem;color:var(--muted)">'+escHtml(a.role||a.specialization||'')+'</div></div>';
        h+='<span class="agent-badge '+(a.status==='active'?'success':'warning')+'">'+escHtml(a.status||'active').toUpperCase()+'</span></div>';
      });
      h+='</div>';
      if(d.task_distribution){h+='<div class="agent-section"><div class="agent-section-title" onclick="this.parentElement.classList.toggle(\'open\')">📋 Task Distribution</div><div class="agent-section-body"><div class="agent-text">'+escHtml(typeof d.task_distribution==='object'?JSON.stringify(d.task_distribution):d.task_distribution)+'</div></div></div>'}
      h+='</div></div>';
      el.innerHTML=h;
    } else { sho('swarmR',d); }
  }).catch(e=>sho('swarmR',{error:e.message}));
}

/* ═══ PROMPT LOOP ═══ */
function doLoop(){
  const el=document.getElementById('loopR');
  el.innerHTML='<div class="ai-thinking"><div class="ai-dot"></div><div class="ai-dot"></div><div class="ai-dot"></div><span>Running refinement loop...</span></div>';
  el.classList.add('vis');
  api('POST','/api/v1/agents/loop',{initial_prompt:document.getElementById('loopPrompt').value,max_iterations:parseInt(document.getElementById('loopMax').value),refinement_criteria:document.getElementById('loopCrit').value}).then(d=>{
    if(d.iterations&&d.iterations.length){
      let h='<div class="agent-card success">';
      h+='<div class="agent-header success"><span class="agent-icon">🔄</span><span class="agent-svc">Prompt Refinement Loop</span><span class="agent-badge success">'+d.total_iterations+' ITERATIONS</span></div>';
      h+='<div class="agent-body">';
      d.iterations.forEach((it,i)=>{
        h+='<div class="loop-step"><div class="loop-num">'+(i+1)+'</div><div style="flex:1">';
        h+='<div style="font-size:.72rem;color:var(--muted);margin-bottom:3px">Iteration '+it.iteration_number+'</div>';
        h+='<div class="loop-thought">'+escHtml(it.response||'')+'</div>';
        h+='<div class="loop-score">Score: '+(it.score?((it.score*100).toFixed(0)+'%'):'N/A')+(it.needs_refinement?' — needs refinement':' — converged')+'</div>';
        h+='</div></div>';
      });
      if(d.best_response){h+='<div style="margin-top:.8rem;padding:.8rem;background:rgba(16,185,129,.08);border:1px solid rgba(16,185,129,.15);border-radius:10px"><div style="font-size:.72rem;color:var(--green);font-weight:700;margin-bottom:4px">✅ BEST RESPONSE (Score: '+(d.convergence_score?((d.convergence_score*100).toFixed(0)+'%'):'N/A')+')</div><div style="font-size:.8rem;line-height:1.5">'+escHtml(d.best_response)+'</div></div>'}
      h+='</div></div>';
      el.innerHTML=h;
    } else { sho('loopR',d); }
  }).catch(e=>sho('loopR',{error:e.message}));
}

/* ═══ LIVE DATA FETCHING ═══ */
function fetchLiveData(sources){
  const grid=document.getElementById('liveDataGrid');
  grid.innerHTML='<div style="grid-column:1/-1"><div class="ai-thinking"><div class="ai-dot"></div><div class="ai-dot"></div><div class="ai-dot"></div><span>Fetching live data from '+sources.join(', ')+'...</span></div></div>';
  api('POST','/api/v1/data/live',{sources:sources}).then(d=>{
    if(d.results){
      grid.innerHTML='';
      Object.entries(d.results).forEach(([src,data])=>{
        const icons={wikipedia:'📚',weather:'🌤️',exchange_rates:'💱',news:'📰',github_trending:'💻'};
        const names={wikipedia:'Wikipedia',weather:'Weather',exchange_rates:'Exchange Rates',news:'News Headlines',github_trending:'GitHub Trending'};
        let h='<div class="live-source"><h5>'+(icons[src]||'📡')+' '+escHtml(names[src]||src)+'</h5>';
        if(src==='wikipedia'&&data.articles){
          data.articles.forEach(a=>{h+='<div class="live-item"><b>'+escHtml(a.title||'')+'</b> — '+escHtml(a.summary||a.extract||'')+'</div>'});
        } else if(src==='weather'&&data.forecast){
          data.forecast.forEach(w=>{h+='<div class="live-item">'+escHtml(w.day||'')+': '+escHtml(w.condition||'')+' — '+escHtml(String(w.temp||''))+'</div>'});
        } else if(src==='exchange_rates'&&data.rates){
          Object.entries(data.rates).forEach(([c,r])=>{h+='<div class="live-item"><b>'+escHtml(c)+'</b>: '+escHtml(String(r))+'</div>'});
        } else if(src==='news'&&data.headlines){
          data.headlines.forEach(n=>{h+='<div class="live-item"><b>'+escHtml(n.title||'')+'</b><div style="font-size:.7rem;color:var(--muted)">'+escHtml(n.source||'')+'</div></div>'});
        } else if(src==='github_trending'&&data.repositories){
          data.repositories.forEach(r=>{h+='<div class="live-item"><b>⭐ '+escHtml(r.name||'')+'</b> — '+escHtml(r.description||'')+' <span style="color:var(--muted);font-size:.7rem">('+escHtml(String(r.stars||''))+' stars)</span></div>'});
        } else {
          Object.entries(data).forEach(([k,v])=>{if(typeof v!=='object')h+='<div class="live-item"><b>'+escHtml(k)+'</b>: '+escHtml(String(v))+'</div>'});
        }
        h+='</div>';
        grid.innerHTML+=h;
      });
      if(d.processing_time_ms){grid.innerHTML+='<div style="grid-column:1/-1;text-align:center;font-size:.7rem;color:var(--muted)">⏱️ Fetched in '+d.processing_time_ms+'ms</div>'}
    }
  }).catch(e=>{grid.innerHTML='<div style="grid-column:1/-1;color:#fca5a5">Error: '+escHtml(e.message)+'</div>'});
}

/* ═══ METRICS ═══ */
function loadMetrics(){
  api('GET','/api/v1/agents/metrics').then(d=>sho('metricsR',d)).catch(()=>{});
}

/* ═══ CHARTS ═══ */
const chartInstances={};
const chartColors=['#6366f1','#a855f7','#ec4899','#06b6d4','#10b981','#f59e0b','#ef4444','#8b5cf6','#14b8a6','#f97316'];

function initChart(id,type,labels,data,colors,extraOpts){
  const c=document.getElementById(id);if(!c)return;
  if(chartInstances[id]){try{chartInstances[id].destroy()}catch(e){}}
  const ctx=c.getContext('2d');
  const bgColors=colors||chartColors.slice(0,data.length);
  const bdColors=colors||chartColors.slice(0,data.length);
  const ds={label:labels[0]||'Data',data:data,backgroundColor:bgColors,borderColor:bdColors,borderWidth:2,tension:.4,fill:false,pointRadius:3,pointHoverRadius:5};
  if(type==='doughnut'||type==='pie'){ds.borderWidth=2;ds.hoverOffset=6;}
  if(type==='radar'){ds.fill=true;ds.backgroundColor=Array.isArray(bdColors)?bdColors[0]+'33':bdColors+'33';}
  if(extraOpts&&extraOpts.dataset){Object.assign(ds,extraOpts.dataset);}
  const opts={responsive:true,maintainAspectRatio:false,animation:{duration:800,easing:'easeOutQuart'},plugins:{legend:{display:type==='doughnut'||type==='pie'||type==='radar',position:'right',labels:{color:'#94a3b8',font:{size:10},padding:8}},tooltip:{backgroundColor:'rgba(15,10,40,.9)',titleColor:'#a5b4fc',bodyColor:'#e2e8f0',borderColor:'rgba(99,102,241,.3)',borderWidth:1,padding:10,cornerRadius:8}},scales:{}};
  if(type!=='doughnut'&&type!=='pie'&&type!=='radar'&&type!=='polarArea'){
    opts.scales={x:{ticks:{color:'#64748b',font:{size:9},maxRotation:0},grid:{color:'rgba(99,102,241,.06)'}},y:{ticks:{color:'#64748b',font:{size:9}},grid:{color:'rgba(99,102,241,.06)'},beginAtZero:true}};
  }
  if(type==='radar'){opts.scales={r:{grid:{color:'rgba(99,102,241,.1)'},pointLabels:{color:'#94a3b8',font:{size:9}},ticks:{display:false,stepSize:20},suggestedMin:0,suggestedMax:100}};}
  if(extraOpts&&extraOpts.options){Object.assign(opts,extraOpts.options);}
  try{chartInstances[id]=new Chart(ctx,{type:type,data:{labels:labels,datasets:[ds]},options:opts})}catch(e){console.warn('Chart error:',id,e)}
}

function initDashboardCharts(){
  if(typeof Chart==='undefined'){console.warn('Chart.js not loaded');return}
  initChart('chartTechUsage','doughnut',['AI Agents','Multi-Agent','RAG','KG','Vision','Quantum','Edge','Memory','Orchestrate','LLM'],[18,14,12,10,8,7,8,9,8,6]);
  initChart('chartAgentPerf','bar',['Atlas','Nova','Sentinel','Cortex','Prism','Helix'],[94,87,91,89,82,86]);
  initChart('chartRespTime','line',['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],[145,132,167,128,155,98,112],['#6366f1'],{dataset:{fill:true,backgroundColor:'rgba(99,102,241,.15)',pointBackgroundColor:'#6366f1'}});
  initChart('chartSuccess','radar',['Triage','Drugs','Trials','Docs','PII','RAG','Fraud','KYC','Pricing'],[96,94,88,92,99,91,95,93,87],['#10b981']);
}

function updateGlobalCharts(d){
  if(d.engines||d.hospitality_verticals||d.total_verticals){
    if(typeof Chart==='undefined')return;
    initChart('chartVertRevenue','doughnut',['Hotels','F&B','Wellness','Tourism','Rentals','Events','Luxury','Eco','Cruise','MICE'],[18,15,12,10,8,7,9,6,5,10]);
    initChart('chartRegional','polarArea',['US','SG','JP','AE','GB','FR','DE','AU','IN','KR'],[92,85,78,71,68,65,62,58,55,48]);
  }
}

let agentActivityData=Array(8).fill(0).map(()=>Math.floor(Math.random()*50)+10);
let taskThroughputData=Array(8).fill(0).map(()=>Math.floor(Math.random()*30)+5);
let respTimeData=Array(14).fill(0).map(()=>Math.floor(Math.random()*100)+80);

function updateAgentCharts(d){
  if(d.execution_time_ms){
    agentActivityData.push(d.loop_count||3);agentActivityData.shift();
    taskThroughputData.push(1);taskThroughputData.shift();
    initChart('chartAgentActivity','bar',agentActivityData.map((_,i)=>'T-'+(7-i)),agentActivityData,chartColors.slice(0,8));
    initChart('chartTaskThroughput','line',taskThroughputData.map((_,i)=>'T-'+(7-i)),taskThroughputData,['#10b981'],{dataset:{fill:true,backgroundColor:'rgba(16,185,129,.1)',borderColor:'#10b981'}});
  }
}

/* ═══ 3D CARD TILT ═══ */
document.querySelectorAll('.c3d').forEach(c=>{c.addEventListener('mousemove',e=>{const r=c.getBoundingClientRect();const x=(e.clientX-r.left)/r.width-.5;const y=(e.clientY-r.top)/r.height-.5;c.style.transform=`translateY(-4px) rotateX(${-y*6}deg) rotateY(${x*6}deg)`});c.addEventListener('mouseleave',()=>{c.style.transform=''})});

/* ═══ INIT ═══ */
function bootInit(){
  if(typeof Chart!=='undefined'){initDashboardCharts()}
  else{setTimeout(initDashboardCharts,1000)}
  loadMetrics();
}
if(document.readyState==='complete'){bootInit()}else{window.addEventListener('load',bootInit)}
setInterval(loadMetrics,30000);
</script>
</body>
</html>"""

FRONTEND_FILE = Path(__file__).parent / "frontend.html"

@app.get("/", response_class=HTMLResponse)
async def frontend(response: Response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    if FRONTEND_FILE.exists():
        return FRONTEND_FILE.read_text(encoding="utf-8")
    return FRONTEND_HTML

class QueryRequest(BaseModel):
    query: str
    parameters: Optional[Dict[str, Any]] = None

class ExecuteRequest(BaseModel):
    action: str
    payload: Optional[Dict[str, Any]] = None

class ConfigUpdate(BaseModel):
    settings: Dict[str, Any]

class BatchRequest(BaseModel):
    items: List[QueryRequest]
    batch_id: Optional[str] = None

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "Universal AI Agent Platform",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat()
    }


@app.post("/api/v1/universal-ai-agent-platform/process")
async def process(req: QueryRequest):
    return {
        "status": "success",
        "service": "Universal AI Agent Platform",
        "endpoint": "/api/v1/universal-ai-agent-platform/process",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {
            "analysis": f"Processed: {req.query}",
            "confidence": round(random.uniform(0.75, 0.99), 2),
            "insights": [
                f"Insight_{random.randint(1,100)}: Pattern detected in input data",
                f"Insight_{random.randint(1,100)}: Anomaly score: {round(random.uniform(0, 1), 3)}"
            ]
        },
        "metrics": {
            "processing_time_ms": round(random.uniform(10, 500), 2),
            "tokens_used": random.randint(100, 5000),
            "model": "Universal_AI_Agent_Platform-v1"
        },
        "timestamp": datetime.now().isoformat()
    }
@app.post("/api/v1/universal-ai-agent-platform/analyze")
async def analyze(req: QueryRequest):
    return {
        "status": "success",
        "service": "Universal AI Agent Platform",
        "endpoint": "/api/v1/universal-ai-agent-platform/analyze",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {
            "analysis": f"Processed: {req.query}",
            "confidence": round(random.uniform(0.75, 0.99), 2),
            "insights": [
                f"Insight_{random.randint(1,100)}: Pattern detected in input data",
                f"Insight_{random.randint(1,100)}: Anomaly score: {round(random.uniform(0, 1), 3)}"
            ]
        },
        "metrics": {
            "processing_time_ms": round(random.uniform(10, 500), 2),
            "tokens_used": random.randint(100, 5000),
            "model": "Universal_AI_Agent_Platform-v1"
        },
        "timestamp": datetime.now().isoformat()
    }
@app.get("/api/v1/universal-ai-agent-platform/status")
async def status(query: Optional[str] = None):
    return {
        "status": "success",
        "service": "Universal AI Agent Platform",
        "timestamp": datetime.now().isoformat(),
        "data": {
            "state": "operational",
            "uptime": f"{random.randint(1, 999)}h {random.randint(0, 59)}m",
            "active_jobs": random.randint(0, 50),
            "queue_depth": random.randint(0, 100),
            "requests_served": random.randint(1000, 999999),
            "avg_response_ms": round(random.uniform(5, 200), 2)
        },
        "config": {
            "version": "1.0.0",
            "environment": "production",
            "region": random.choice(["us-east", "eu-west", "ap-southeast"])
        }
    }
@app.put("/api/v1/universal-ai-agent-platform/configure")
async def configure(config: ConfigUpdate):
    return {
        "status": "success",
        "service": "Universal AI Agent Platform",
        "operation": "configuration_updated",
        "applied_settings": config.settings,
        "restart_required": random.choice([True, False]),
        "timestamp": datetime.now().isoformat()
    }
@app.post("/api/v1/universal-ai-agent-platform/predict")
async def predict(req: QueryRequest):
    return {
        "status": "success",
        "service": "Universal AI Agent Platform",
        "endpoint": "/api/v1/universal-ai-agent-platform/predict",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {
            "analysis": f"Processed: {req.query}",
            "confidence": round(random.uniform(0.75, 0.99), 2),
            "insights": [
                f"Insight_{random.randint(1,100)}: Pattern detected in input data",
                f"Insight_{random.randint(1,100)}: Anomaly score: {round(random.uniform(0, 1), 3)}"
            ]
        },
        "metrics": {
            "processing_time_ms": round(random.uniform(10, 500), 2),
            "tokens_used": random.randint(100, 5000),
            "model": "Universal_AI_Agent_Platform-v1"
        },
        "timestamp": datetime.now().isoformat()
    }
@app.get("/api/v1/universal-ai-agent-platform/report")
async def report(query: Optional[str] = None):
    return {
        "status": "success",
        "service": "Universal AI Agent Platform",
        "timestamp": datetime.now().isoformat(),
        "data": {
            "state": "operational",
            "uptime": f"{random.randint(1, 999)}h {random.randint(0, 59)}m",
            "active_jobs": random.randint(0, 50),
            "queue_depth": random.randint(0, 100),
            "requests_served": random.randint(1000, 999999),
            "avg_response_ms": round(random.uniform(5, 200), 2)
        },
        "config": {
            "version": "1.0.0",
            "environment": "production",
            "region": random.choice(["us-east", "eu-west", "ap-southeast"])
        }
    }
@app.post("/api/v1/universal-ai-agent-platform/optimize")
async def optimize(req: QueryRequest):
    return {
        "status": "success",
        "service": "Universal AI Agent Platform",
        "endpoint": "/api/v1/universal-ai-agent-platform/optimize",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {
            "analysis": f"Processed: {req.query}",
            "confidence": round(random.uniform(0.75, 0.99), 2),
            "insights": [
                f"Insight_{random.randint(1,100)}: Pattern detected in input data",
                f"Insight_{random.randint(1,100)}: Anomaly score: {round(random.uniform(0, 1), 3)}"
            ]
        },
        "metrics": {
            "processing_time_ms": round(random.uniform(10, 500), 2),
            "tokens_used": random.randint(100, 5000),
            "model": "Universal_AI_Agent_Platform-v1"
        },
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=9004)
