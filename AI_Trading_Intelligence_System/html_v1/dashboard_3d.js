// AUTO-DOCUMENTATION: logical comments: html_v1/dashboard_3d.js
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
/* ═══ 3D/4D Dashboard runtime (Three.js + WebSocket + Canvas) ═══════════════ */

/* ── Module catalogue (mirrors html_v1/) ────────────────────────────────── */
const MODULES = [
  {n:'01',title:'Backend Python',cat:'foundation',col:'#4fc3f7',
   tags:['FastAPI','Python 3.11','SQLAlchemy','Pydantic'],file:'01_Backend_Python.html'},
  {n:'02',title:'Frontend TS',cat:'foundation',col:'#4fc3f7',
   tags:['React 18','Next.js 14','Zustand','TanStack Query'],file:'02_Frontend_TypeScript.html'},
  {n:'03',title:'AI / LLM / Agent',cat:'ai',col:'#ff80ab',
   tags:['LangChain','Agents','Claude Opus 4.8'],file:'03_AI_LLM_Agent_Layer.html'},
  {n:'04',title:'Memory Store',cat:'ai',col:'#b388ff',
   tags:['Redis','PostgreSQL','4-type Memory'],file:'04_Memory_Stateful_Store.html'},
  {n:'05',title:'VectorDB / RAG',cat:'ai',col:'#69f0ae',
   tags:['Pinecone','RAGAS','LlamaIndex','Hybrid'],file:'05_VectorDB_RAG_Embeddings.html'},
  {n:'06',title:'MCP Tools',cat:'ai',col:'#ffab40',
   tags:['MCP Protocol','Tool Registry'],file:'06_MCP_Tool_Layer.html'},
  {n:'07',title:'LangGraph',cat:'ai',col:'#ff80ab',
   tags:['StateGraph','AI Graphs','Workflows'],file:'07_LangGraph_Workflow_Graphs.html'},
  {n:'08',title:'Guardrails',cat:'safety',col:'#ff5252',
   tags:['PII Detection','Injection','7-Layer'],file:'08_Guardrails_Safety.html'},
  {n:'09',title:'AI Gateway',cat:'infra',col:'#ffab40',
   tags:['Routing','Rate Limit','Cache'],file:'09_AI_Gateway.html'},
  {n:'10',title:'Evaluation',cat:'mlops',col:'#69f0ae',
   tags:['RAGAS','DeepEval','LLM Judge'],file:'10_Evaluation_Benchmarking.html'},
  {n:'11',title:'Fine-Tuning',cat:'mlops',col:'#b388ff',
   tags:['PEFT','TRL','bitsandbytes'],file:'11_FineTuning_LoRA_QLoRA.html'},
  {n:'12',title:'Infrastructure',cat:'infra',col:'#546e7a',
   tags:['Docker','K8s','Terraform','GPU'],file:'12_Infrastructure_IaC_Docker.html'},
  {n:'13',title:'Spring AI',cat:'enterprise',col:'#69f0ae',
   tags:['Spring Boot 3','Java'],file:'13_Spring_AI_Compatibility.html'},
  {n:'14',title:'Multi-Agent REAct',cat:'ai',col:'#b388ff',
   tags:['CrewAI','AutoGen','REAct'],file:'14_Agents_MultiAgents_React_Loops_Awareness.html'},
  {n:'15',title:'Prompting',cat:'ai',col:'#ff6d00',
   tags:['CoT','ToT','Few-Shot'],file:'15_Prompting_All_Types.html'},
  {n:'16',title:'Design Patterns',cat:'enterprise',col:'#5c6bc0',
   tags:['Architecture','Optimization','Safety'],file:'16_AI_Design_Patterns.html'},
  {n:'17',title:'MLOps',cat:'mlops',col:'#69f0ae',
   tags:['MLflow','W&B','Kubeflow'],file:'17_MLOps.html'},
  {n:'18',title:'Governance',cat:'safety',col:'#ff5252',
   tags:['PDPA','IM8','Audit'],file:'18_Governance.html'},
  {n:'19',title:'Sovereign AI',cat:'specialized',col:'#b388ff',
   tags:['National AI','GPU Clusters'],file:'19_Sovereign_AI.html'},
  {n:'20',title:'Graphics Engineering',cat:'specialized',col:'#4dd0e1',
   tags:['WebGPU','Three.js','CUDA'],file:'20_Graphics_Engineering.html'},
  {n:'21',title:'LangChain',cat:'ai',col:'#42a5f5',
   tags:['LCEL','Chains','Memory'],file:'21_LangChain.html'},
  {n:'22',title:'LlamaIndex',cat:'ai',col:'#26a69a',
   tags:['RAG','LlamaParse','Query Engine'],file:'22_LlamaIndex.html'},
  {n:'OBS',title:'Observability',cat:'infra',col:'#ffd740',
   tags:['OTel','Grafana','Prometheus'],file:'AI_Observability_Monitoring_Platform.html'},
];

/* ════ 1. Nebula background (raw canvas, ~80 twinkling stars) ════════════ */
(function nebulaInit(){
  const c = document.getElementById('nebula-bg');
  const ctx = c.getContext('2d');
  let w, h, stars=[];
  function resize(){ w=c.width=window.innerWidth; h=c.height=window.innerHeight; }
  resize(); window.addEventListener('resize', resize);
  for(let i=0;i<160;i++){
    stars.push({x:Math.random()*w, y:Math.random()*h,
                 r:Math.random()*1.6+.2,
                 a:Math.random(),
                 s:Math.random()*.02+.005,
                 h:Math.random()<.5?200:Math.random()<.5?260:320});
  }
  function draw(){
    ctx.clearRect(0,0,w,h);
    for(const s of stars){
      s.a += s.s;
      ctx.beginPath();
      ctx.fillStyle = `hsla(${s.h},80%,80%,${.4+Math.sin(s.a)*.3})`;
      ctx.arc(s.x,s.y,s.r,0,Math.PI*2);
      ctx.fill();
    }
    requestAnimationFrame(draw);
  }
  draw();
})();

/* ════ 2. Animated counters ═════════════════════════════════════════════ */
function animateCount(el, target, duration=1600){
  const start=performance.now();
  function step(now){
    const t=Math.min((now-start)/duration,1);
    const v=Math.floor(target*t);
    el.textContent = v.toLocaleString();
    if(t<1) requestAnimationFrame(step);
    else el.textContent = (target+'').toLocaleString();
  }
  requestAnimationFrame(step);
}
document.querySelectorAll('.kpi-num[data-target]').forEach(el=>{
  animateCount(el, parseInt(el.dataset.target||'0'));
});

/* ════ 3. Live clock ══════════════════════════════════════════════════════ */
function tickClock(){
  const d=new Date();
  document.getElementById('live-clock').textContent =
    '⏱ ' + d.toLocaleTimeString();
}
setInterval(tickClock, 1000); tickClock();

/* ════ 4. Three.js orbital sphere of 23 modules ══════════════════════════ */
function buildOrbit(){
  if (typeof THREE === 'undefined') { console.warn('THREE not loaded'); return; }
  const container = document.getElementById('orbitContainer');
  const w = container.clientWidth, h = 540;
  const scene = new THREE.Scene();
  scene.background = null;
  const camera = new THREE.PerspectiveCamera(60, w/h, 0.1, 1000);
  camera.position.set(0, 0, 22);

  const renderer = new THREE.WebGLRenderer({antialias:true, alpha:true});
  renderer.setSize(w, h);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  container.appendChild(renderer.domElement);

  // Ambient + point lights
  scene.add(new THREE.AmbientLight(0x404060, .8));
  const pl = new THREE.PointLight(0x4fc3f7, 2, 60); pl.position.set(0,0,15); scene.add(pl);

  // Central core (3D rotating icosahedron)
  const core = new THREE.Mesh(
    new THREE.IcosahedronGeometry(2.4, 1),
    new THREE.MeshPhongMaterial({color:0x4fc3f7, emissive:0x1a3a5c, wireframe:false, transparent:true, opacity:0.25})
  );
  scene.add(core);
  const wire = new THREE.Mesh(
    new THREE.IcosahedronGeometry(2.5, 0),
    new THREE.MeshBasicMaterial({color:0xb388ff, wireframe:true, transparent:true, opacity:0.7})
  );
  scene.add(wire);

  // Rings (3 elliptical orbits for the 23 module spheres)
  const meshes = [];
  MODULES.forEach((m, i)=>{
    const r = i%3===0 ? 7 : i%3===1 ? 9.5 : 12;
    const phi = Math.acos(-1 + (2*i)/MODULES.length);
    const theta = Math.sqrt(MODULES.length*Math.PI) * phi;
    const geo = new THREE.SphereGeometry(.55, 32, 32);
    const color = new THREE.Color(m.col);
    const mat = new THREE.MeshPhongMaterial({
      color, emissive: color.clone().multiplyScalar(.4),
      shininess: 80, transparent: true, opacity: .9,
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.setFromSphericalCoords(r, phi, theta);
    mesh.userData = m;
    scene.add(mesh); meshes.push({mesh, r, baseSpeed: .001 + (i%3)*.0003});

    // Orbital ring (subtle ellipse)
    const ringGeo = new THREE.RingGeometry(r-.02, r+.02, 64);
    const ringMat = new THREE.MeshBasicMaterial({color, side:THREE.DoubleSide, transparent:true, opacity:.08});
    scene.add(new THREE.Mesh(ringGeo, ringMat));
  });

  // Star field
  const starGeo = new THREE.BufferGeometry();
  const positions = [];
  for(let i=0;i<300;i++) positions.push((Math.random()-.5)*100, (Math.random()-.5)*100, (Math.random()-.5)*100);
  starGeo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  scene.add(new THREE.Points(starGeo, new THREE.PointsMaterial({color:0xffffff, size:0.06, transparent:true, opacity:.4})));

  // Raycaster for hover tooltip
  const ray = new THREE.Raycaster();
  const mouse = new THREE.Vector2();
  renderer.domElement.addEventListener('mousemove', e=>{
    const rect = renderer.domElement.getBoundingClientRect();
    mouse.x = ((e.clientX-rect.left)/rect.width)*2-1;
    mouse.y = -((e.clientY-rect.top)/rect.height)*2+1;
  });

  // Drag interaction
  let isDrag = false, prevX=0, prevY=0, yaw=0, pitch=0;
  renderer.domElement.addEventListener('mousedown', e=>{ isDrag=true; prevX=e.clientX; prevY=e.clientY; });
  window.addEventListener('mouseup',   ()=>isDrag=false);
  window.addEventListener('mousemove', e=>{
    if(isDrag){
      yaw   += (e.clientX-prevX)*.005;
      pitch += (e.clientY-prevY)*.005;
      prevX=e.clientX; prevY=e.clientY;
    }
  });
  renderer.domElement.addEventListener('wheel', e=>{
    camera.position.z = Math.max(8, Math.min(45, camera.position.z + e.deltaY*.02));
    e.preventDefault();
  }, {passive:false});

  // Frame loop
  let t0 = performance.now();
  function frame(){
    requestAnimationFrame(frame);
    const t = (performance.now()-t0)/1000;
    meshes.forEach(({mesh, baseSpeed})=>{
      mesh.position.applyAxisAngle(new THREE.Vector3(0,1,0), baseSpeed);
    });
    core.rotation.x = t*.4; core.rotation.y = t*.6;
    wire.rotation.x = -t*.3; wire.rotation.y = -t*.5;
    scene.rotation.y = yaw + t*.05;
    scene.rotation.x = pitch * .5;

    ray.setFromCamera(mouse, camera);
    const hits = ray.intersectObjects(meshes.map(x=>x.mesh));
    if (hits.length){
      const m = hits[0].object;
      m.scale.set(1.5,1.5,1.5);
      renderer.domElement.title = `${m.userData.n} · ${m.userData.title}`;
    } else {
      meshes.forEach(({mesh})=>mesh.scale.set(1,1,1));
    }

    renderer.render(scene, camera);
  }
  frame();
}
buildOrbit();
window.addEventListener('resize', ()=>{ /* Three.js auto-resizes internal canvas OK */ });

/* ════ 5. Sparkline charts (canvas) ════════════════════════════════════ */
function sparkline(canvasId, color){
  const c = document.getElementById(canvasId);
  const ctx = c.getContext('2d');
  const data = Array.from({length:60},()=>Math.random()*80+10);
  function frame(){
    ctx.clearRect(0,0,c.width,c.height);
    data.push(Math.random()*80+10); data.shift();
    ctx.beginPath();
    ctx.moveTo(0,c.height);
    for(let i=0;i<60;i++){
      const x = (i/60)*c.width;
      const y = c.height - (data[i]/100)*c.height;
      if(i===0) ctx.lineTo(x,y); else ctx.lineTo(x,y);
    }
    ctx.lineTo(c.width, c.height); ctx.closePath();
    const grad = ctx.createLinearGradient(0,0,0,c.height);
    grad.addColorStop(0, color+'88'); grad.addColorStop(1, color+'11');
    ctx.fillStyle = grad; ctx.fill();
    ctx.beginPath();
    for(let i=0;i<60;i++){
      const x = (i/60)*c.width;
      const y = c.height - (data[i]/100)*c.height;
      if(i===0) ctx.moveTo(x,y); else ctx.lineTo(x,y);
    }
    ctx.strokeStyle = color; ctx.lineWidth = 1.5; ctx.stroke();
  }
  setInterval(frame, 1500); frame();
}
sparkline('reqChart','#4fc3f7');
sparkline('guardChart','#ff5252');
sparkline('costChart','#69f0ae');
sparkline('latencyChart','#69f0ae');

/* ════ 6. Functional status dots on the layer cake ═════════════════════ */
function heartbeat(){
  const ids = ['gateway','agents','mcp','rag','memory','guardrails','storage','obs'];
  const id = ids[Math.floor(Math.random()*ids.length)];
  const el = document.getElementById('glow-'+id);
  if(!el) return;
  el.classList.add('active');
  setTimeout(()=>el.classList.remove('active'), 1200);
}
setInterval(heartbeat, 600);

/* ════ 7. Knowledge graph (SVG) ═════════════════════════════════════════ */
(function buildKG(){
  const nodes = [
    {id:'agent',x:300,y:50,c:'#4fc3f7'},
    {id:'rag',x:480,y:120,c:'#69f0ae'},
    {id:'memory',x:380,y:220,c:'#b388ff'},
    {id:'llm',x:150,y:170,c:'#ff80ab'},
    {id:'guard',x:520,y:230,c:'#ff5252'},
    {id:'mcp',x:120,y:60,c:'#ffab40'},
  ];
  const edges = [
    ['agent','llm'],['agent','mcp'],['agent','rag'],['agent','memory'],
    ['rag','llm'],['rag','memory'],['llm','guard'],['mcp','agent'],
    ['memory','agent'],['guard','llm'],
  ];
  const edgesG = document.getElementById('kgEdges');
  const nodesG = document.getElementById('kgNodes');
  for(const [a,b] of edges){
    const n1=nodes.find(n=>n.id===a), n2=nodes.find(n=>n.id===b);
    const ln = document.createElementNS('http://www.w3.org/2000/svg','line');
    ln.setAttribute('x1', n1.x); ln.setAttribute('y1', n1.y);
    ln.setAttribute('x2', n2.x); ln.setAttribute('y2', n2.y);
    edgesG.appendChild(ln);
  }
  for(const n of nodes){
    const c = document.createElementNS('http://www.w3.org/2000/svg','circle');
    c.setAttribute('cx', n.x); c.setAttribute('cy', n.y); c.setAttribute('r', 14);
    c.setAttribute('fill', n.c); c.setAttribute('opacity', .9);
    c.classList.add('node');
    nodesG.appendChild(c);
    const t = document.createElementNS('http://www.w3.org/2000/svg','text');
    t.setAttribute('x', n.x); t.setAttribute('y', n.y+4);
    t.textContent = n.id.toUpperCase();
    nodesG.appendChild(t);
  }
})();

/* ════ 8. Multi-currency ticker (live) ══════════════════════════════════ */
function tickFx(){
  const elements = document.querySelectorAll('[data-fx]');
  const rates = {
    USD: 1.00,
    EUR: 0.92 + (Math.random()-.5)*.01,
    GBP: 0.79 + (Math.random()-.5)*.01,
    JPY: 155 + (Math.random()-.5)*.5,
    BTC: 68000 + (Math.random()-.5)*2000,
    ETH: 3800 + (Math.random()-.5)*100,
  };
  elements.forEach(el=>{
    const sym = el.dataset.fx; const v = rates[sym];
    const fmt = {USD:'$',EUR:'€',GBP:'£',JPY:'¥',BTC:'₿',ETH:'Ξ'}[sym];
    const emojis = ['💱','📈','💹','🪙']; const pick = emojis[Math.floor(Math.random()*emojis.length)];
    el.textContent = `${pick} ${fmt}${v.toLocaleString(undefined,{maximumFractionDigits:2})}`;
  });
}
setInterval(tickFx, 4000); tickFx();

/* ════ 9. TOC pills + Module cards ═════════════════════════════════════= */
const tocEl = document.getElementById('toc');
const modsEl = document.getElementById('modules');
MODULES.forEach(m=>{
  const a = document.createElement('a');
  a.className='toc-pill'; a.href='#m'+m.n; a.textContent=`${m.n} ${m.title}`;
  tocEl.appendChild(a);

  const card = document.createElement('div');
  card.className='module-3d'; card.id='m'+m.n;
  const tagColors=['g','p','o','pk','r','y'];
  card.innerHTML = `
    <div class="module-head">
      <h3><span class="module-num">${m.n}</span> ${m.title}</h3>
      <div class="module-actions">
        <button class="btn" onclick="this.closest('.module-3d').classList.toggle('expanded')">▼ Expand</button>
        <a class="btn primary" href="/dashboard/html/${m.file}" target="_blank">↗ Open</a>
      </div>
    </div>
    <div class="module-body">
      <div class="module-desc">${m.title} — see the dedicated HTML module for full content</div>
      <div class="tech-tags">${m.tags.map((t,i)=>`<span class="tech-tag ${tagColors[i%tagColors.length]}">${t}</span>`).join('')}</div>
      <iframe class="module-iframe" src="/dashboard/html/${m.file}" loading="lazy"></iframe>
    </div>`;
  modsEl.appendChild(card);
});

/* ════ 10. Cost calculator (Cloud Cost Model) ═════════════════════════ */
function recalcCost(){
  const reqs = +document.getElementById('costReqs').value || 0;
  const tok  = +document.getElementById('costTokens').value || 0;
  const st   = +document.getElementById('costStorage').value || 0;
  const gpu  = +document.getElementById('costGPU').value || 0;

  const llm = reqs * tok * 0.000003;        // $3 / 1M tokens blended
  const compute = reqs * 0.0000008;         // gateway + compute
  const storage = st * 0.023;              // S3 / Blob / GCS
  const gpuCost = gpu * 3.0 * 30;           // $3/hr GPU
  const observability = reqs * 0.0000005;
  const network = reqs * 0.0000003;

  const aws = llm + compute + storage + gpuCost + observability + network;
  const azure = aws * 1.05;
  const gcp = aws * 0.97;

  document.getElementById('costResult').innerHTML =
    `<div class="cost-row"><span>LLM inference</span><span>$${llm.toFixed(2)}/mo</span></div>
     <div class="cost-row"><span>Compute + gateway</span><span>$${compute.toFixed(2)}/mo</span></div>
     <div class="cost-row"><span>Object storage</span><span>$${storage.toFixed(2)}/mo</span></div>
     <div class="cost-row"><span>GPU (sustained)</span><span>$${gpuCost.toFixed(2)}/mo</span></div>
     <div class="cost-row"><span>Observability</span><span>$${observability.toFixed(2)}/mo</span></div>
     <div class="cost-row"><span>Network egress</span><span>$${network.toFixed(2)}/mo</span></div>
     <div class="cost-row total"><span>AWS estimate</span><span>$${aws.toFixed(2)}/mo</span></div>
     <div class="cost-row total"><span>Azure estimate</span><span>$${azure.toFixed(2)}/mo</span></div>
     <div class="cost-row total"><span>GCP estimate</span><span>$${gcp.toFixed(2)}/mo</span></div>`;

  document.getElementById('costBadge') && (document.getElementById('costBadge').textContent =
    '$' + (llm/30).toFixed(2));
}
['costReqs','costTokens','costStorage','costGPU'].forEach(id=>{
  const el = document.getElementById(id);
  el && el.addEventListener('input', recalcCost);
});
recalcCost();

/* ════ 11. Top-bar marquee ticker (real backend stats) ════════════════ */
// Placeholder shown until the first pulse arrives; updateKPIs() (section 13)
// overwrites this with real backend metrics — keeping tickerContent stable
// between refreshes so the scroll animation never resets.
function buildTickerPlaceholder(){
  var tc = document.getElementById('tickerContent');
  if (tc) tc.innerHTML =
    '<span style="color:#9e9e9e;margin:0 18px;font-weight:600;">⏳ awaiting live data from /api/v1/dashboard/live-data …</span>';
}
buildTickerPlaceholder();

/* ════ 12. Search filter ═════════════════════════════════════════════════ */
document.getElementById('search').addEventListener('input', e=>{
  const q = e.target.value.toLowerCase();
  document.querySelectorAll('.module-3d').forEach(m=>{
    m.style.display = (!q || m.textContent.toLowerCase().includes(q)) ? 'block' : 'none';
  });
});

/* ════ 13. WebSocket live feed + REST poll fallback ═══════════════════════ */
const $ = (s) => document.querySelector(s);
const _setText = (id, v) => { var e = document.getElementById(id); if (e) e.textContent = v; };

// Single update function drives every KPI, badge, and the ticker banner.
// Field names match the keys produced by _live_pulse() in src/api/dashboard.py
// (modules, agents, mcp_tools, rag_docs, cloud_services, requests_per_s,
//  requests_min, blocked_today, cost_today_usd, latency_ms_p95, uptime_pct).
function updateKPIs(d){
  try {
    if (d.modules         != null) animateCount($('[data-live=modules]'),         d.modules);
    if (d.agents          != null) animateCount($('[data-live=agents]'),          d.agents);
    if (d.mcp_tools       != null) animateCount($('[data-live=mcp_tools]'),       d.mcp_tools);
    if (d.rag_docs        != null) animateCount($('[data-live=rag_docs]'),        d.rag_docs);
    if (d.cloud_services  != null) animateCount($('[data-live=cloud_services]'),  d.cloud_services);
    if (d.requests_min    != null) animateCount($('[data-live=requests_min]'),    d.requests_min);
    if (d.requests_per_s  != null) _pulseText('reqRateBadge', d.requests_per_s.toFixed(2)+' req/s');
    if (d.blocked_today   != null) _pulseText('guardBadge',  d.blocked_today + ' today');
    if (d.cost_today_usd  != null) _pulseText('costBadge',   '$' + d.cost_today_usd.toFixed(2));
    if (d.latency_ms_p95  != null) _pulseText('latencyBadge', d.latency_ms_p95 + 'ms p95');
    if (d.uptime_pct      != null) _pulseText('uptimeBadge',  d.uptime_pct.toFixed(2) + '% uptime');

    // Replace the fake AAPL/MSFT ticker banner with real backend metrics —
    // one stat per span, wide margins so the scroll animation never looks empty.
    var tp = [];
    if (d.modules        != null) tp.push({l:'⚙ ' + d.modules + ' HTML MODULES',          c:'#4fc3f7'});
    if (d.agents         != null) tp.push({l:'🤖 ' + d.agents + ' AGENTS LIVE',            c:'#69f0ae'});
    if (d.mcp_tools      != null) tp.push({l:'🔧 ' + d.mcp_tools + ' MCP TOOLS',           c:'#ffab40'});
    if (d.rag_docs       != null) tp.push({l:'📚 ' + d.rag_docs + ' RAG DOCS',             c:'#69f0ae'});
    if (d.cloud_services != null) tp.push({l:'☁ ' + d.cloud_services + ' CLOUD SERVICES',   c:'#ff80ab'});
    if (d.requests_min   != null) tp.push({l:'📈 ' + d.requests_min + ' req/min',           c:'#ffd740'});
    if (d.requests_per_s != null) tp.push({l:'⚡ ' + d.requests_per_s.toFixed(2) + ' req/s', c:'#4fc3f7'});
    if (d.blocked_today  != null) tp.push({l:'🛡 ' + d.blocked_today + ' BLOCKED TODAY',     c:'#ff5252'});
    if (d.cost_today_usd != null) tp.push({l:'💰 $' + d.cost_today_usd.toFixed(2) + ' TODAY',c:'#ffd740'});
    if (d.latency_ms_p95 != null) tp.push({l:'🌐 ' + d.latency_ms_p95 + 'ms p95',           c:'#69f0ae'});
    if (d.uptime_pct     != null) tp.push({l:'✅ ' + d.uptime_pct.toFixed(2) + '% UPTIME',   c:'#69f0ae'});
    if (tp.length) {
      var tc = document.getElementById('tickerContent');
      if (tc) tc.innerHTML = tp.map(function(p){
        return '<span style="color:'+p.c+';margin:0 18px;font-weight:600;letter-spacing:0.5px;text-transform:uppercase;font-size:11px;">'+p.l+'</span>';
      }).join(' · ');
    }
  } catch (e) { /* silent — UI tolerates partial pulses */ console.debug('updateKPIs', e); }
}

// Immediate REST fetch on script load so the first paint already has real
// values instead of zeros. Avoids the "Initialising live data feed…" forever state.
fetch('/api/v1/dashboard/live-data')
  .then(function(r){ return r.ok ? r.json() : null; })
  .then(function(d){ if (d) updateKPIs(d); })
  .catch(function(){});

// Single subscriber — WS push is preferred (low latency); REST polling is the
// durable fallback. Both paths feed updateKPIs so the binding can never drift.
var _polling = false;
function _startPolling(){
  if (_polling) return;
  _polling = true;
  setInterval(function(){
    fetch('/api/v1/dashboard/live-data')
      .then(function(r){ return r.ok ? r.json() : null; })
      .then(function(d){ if (d) updateKPIs(d); })
      .catch(function(){});
  }, 2000);
}

(function wsFeed(){
  var status = document.getElementById('ws-status');
  if (typeof WebSocket === 'undefined') { status.textContent = '○ no ws'; _startPolling(); return; }
  var ws;
  try {
    ws = new WebSocket((location.protocol === 'https:' ? 'wss' : 'ws') + '://' + location.host + '/ws/dashboard');
  } catch (e) { status.textContent = '○ offline'; _startPolling(); return; }
  ws.onopen    = function(){ status.textContent = '● live';    status.style.color = 'var(--green)'; };
  ws.onerror   = function(){ status.textContent = '○ error';   status.style.color = 'var(--orange)'; };
  ws.onclose   = function(){ status.textContent = '○ polling'; status.style.color = 'var(--orange)'; _startPolling(); };
  ws.onmessage = function(ev){ try { updateKPIs(JSON.parse(ev.data)); } catch (e) {} };
})();

/* ════ 14. Pulse loaders — bind every new section to its backend source ═══
 *
 * Each _load*() function fetches one of the consolidated pulse endpoints
 * from src/api/dashboard.py and fans the response out to the matching new
 * DOM element. They are called once at script-load (so the first paint has
 * data) and then on a setInterval cadence tuned to the volatility of the
 * underlying signal: market every 6s, portfolio every 4s, movers every 8s,
 * agents every 10s, MLOps every 15s, news every 12s, per-subsystem health
 * every 5s.
 * ═══════════════════════════════════════════════════════════════════════ */

function _fetchJSON(url){
  return fetch(url, {cache:'no-store'})
    .then(function(r){ return r.ok ? r.json() : null; })
    .catch(function(){ return null; });
}

function _pulseText(id, v){
  var e = document.getElementById(id);
  if (e != null) e.textContent = (v == null || v === '') ? '—' : v;
}

function _pulseNum(id, v){
  var e = document.getElementById(id);
  if (e == null) return;
  if (v == null || isNaN(v)) e.textContent = '—';
  else e.textContent = Number(v).toLocaleString();
}

function _pulseMoney(id, v){
  var e = document.getElementById(id);
  if (e == null) return;
  if (v == null || isNaN(v)) e.textContent = '—';
  else e.textContent = '$' + Number(v).toLocaleString(undefined, {maximumFractionDigits: 0});
}

function _pulseSignedMoney(id, v){
  var e = document.getElementById(id);
  if (e == null) return;
  if (v == null || isNaN(v)) e.textContent = '—';
  else if (v >= 0) e.textContent = '+$' + Number(v).toLocaleString(undefined, {maximumFractionDigits: 2});
  else e.textContent = '\u2212$' + Math.abs(Number(v)).toLocaleString(undefined, {maximumFractionDigits: 2});
}

function _esc(s){
  return String(s == null ? '' : s)
    .replace(/&/g,'&amp;')
    .replace(/</g,'&lt;')
    .replace(/>/g,'&gt;')
    .replace(/"/g,'&quot;')
    .replace(/'/g,'&#39;');
}

/* — Market Pulse: Fear/Greed + VIX + Status + Sectors — */
function _loadMarketPulse(){
  _fetchJSON('/api/v1/dashboard/market-pulse').then(function(d){
    if (!d) return;
    if (d.fear_greed != null) {
      var fg = +d.fear_greed;
      var fgEl = document.getElementById('fgNumber');
      if (fgEl) fgEl.textContent = fg.toFixed(0);
      var fill = document.getElementById('fgFill');
      if (fill) fill.style.width = Math.min(100, Math.max(0, fg)) + '%';
      var mk = document.getElementById('fgMarker');
      if (mk) mk.style.left = Math.min(100, Math.max(0, fg)) + '%';
    }
    _pulseText('fgLabel', d.fear_greed_label);
    if (d.vix != null) {
      var vx = document.getElementById('vixNumber');
      if (vx) vx.textContent = (+d.vix).toFixed(2);
      _pulseText('vixRegime', d.vix_regime || 'normal');
    }
    _pulseText('marketStatus', d.market_status);

    var sectorsEl = document.getElementById('sectorsBars');
    if (sectorsEl && Array.isArray(d.sectors)) {
      if (!d.sectors.length) {
        sectorsEl.innerHTML = '<span class="row-loading">No sector data yet.</span>';
      } else {
        sectorsEl.innerHTML = d.sectors.map(function(s){
          var pct = +(s.performance_pct != null ? s.performance_pct : (s.performance != null ? s.performance : 0));
          var widthPct = Math.min(50, Math.abs(pct) * 5);
          var fillPos  = pct >= 0 ? '50%' : (50 - widthPct) + '%';
          var neg      = pct < 0 ? ' neg' : '';
          return '<div class="sector-row">' +
            '<span class="sector-name">' + _esc(s.sector || s.name || '?') + '</span>' +
            '<div class="sector-bar"><div class="sector-bar-fill' + neg + '" style="width:' + widthPct + '%; left:' + fillPos + ';"></div></div>' +
            '<span class="sector-pct' + neg + '">' + (pct >= 0 ? '+' : '') + pct.toFixed(2) + '%</span>' +
            '</div>';
        }).join('');
      }
    }
  });
}
setInterval(_loadMarketPulse, 6000);

/* — Trading OMS: Portfolio + P&L + Cash + Positions + Open Orders — */
function _loadPortfolioPulse(){
  _fetchJSON('/api/v1/dashboard/portfolio-pulse').then(function(d){
    if (!d) return;
    _pulseMoney('oms-portVal', d.portfolio_value);
    _pulseSignedMoney('oms-dayPnl', d.day_pnl);
    _pulseSignedMoney('oms-totalPnl', d.total_pnl);
    _pulseNum('oms-positions', d.positions);
    _pulseNum('oms-orders', d.open_orders);
    _pulseMoney('oms-cash', d.cash);
    _pulseMoney('oms-equity', d.equity);
    _pulseText('oms-status', 'PortfolioManager');
  });
}
setInterval(_loadPortfolioPulse, 4000);

/* — AI Agents Performance (win-rate bars + P&L per agent) — */
function _loadAgentsPulse(){
  _fetchJSON('/api/v1/dashboard/agents-pulse').then(function(d){
    if (!d) return;
    _pulseText('agentBest', d.best_performer);
    _pulseText('agentWorst', d.worst_performer);
    _pulseNum('agentSignals', d.signal_history);

    var grid = document.getElementById('agentsGrid');
    if (grid && Array.isArray(d.agents)) {
      if (!d.agents.length) {
        grid.innerHTML = '<span class="row-loading">No agents registered.</span>';
      } else {
        grid.innerHTML = d.agents.map(function(a){
          var wr  = Math.min(1, Math.max(0, +a.win_rate || 0));
          var pnl = +a.total_pnl || 0;
          var neg = pnl < 0 ? ' neg' : '';
          return '<div class="agent-card">' +
            '<div class="agent-name">' + _esc(a.name || 'agent') + '</div>' +
            '<div class="agent-bar"><div class="agent-bar-fill" style="width:' + (wr * 100) + '%;"></div></div>' +
            '<div class="agent-stats' + neg + '">' + (wr * 100).toFixed(1) + '% · $' + pnl.toFixed(0) + '</div>' +
            '</div>';
        }).join('');
      }
    }
  });
}
setInterval(_loadAgentsPulse, 10000);

/* — Top Movers: gainers + losers side-by-side — */
function _renderMovers(id, items){
  var ul = document.getElementById(id);
  if (!ul) return;
  if (!items || !items.length) {
    ul.innerHTML = '<li class="row-loading">No movers.</li>';
    return;
  }
  ul.innerHTML = items.map(function(m){
    var change = +(m.change_pct != null ? m.change_pct : (m.change != null ? m.change : 0));
    var dir    = change >= 0 ? 'up' : 'down';
    var sign   = change >= 0 ? '+' : '';
    var sym    = m.symbol || m.ticker || '?';
    var price  = m.price != null ? '$' + (+m.price).toFixed(2) : '';
    return '<li class="mover-row">' +
      '<span class="mover-symbol">' + _esc(sym) + '</span>' +
      '<span class="mover-price">' + _esc(price) + '</span>' +
      '<span class="mover-pct ' + dir + '">' + sign + change.toFixed(2) + '%</span>' +
      '</li>';
  }).join('');
}
function _loadTopMovers(){
  _fetchJSON('/api/v1/dashboard/top-movers?kind=gainers&limit=8')
    .then(function(d){ _renderMovers('gainersList', d ? d.items : null); });
  _fetchJSON('/api/v1/dashboard/top-movers?kind=losers&limit=8')
    .then(function(d){ _renderMovers('losersList', d ? d.items : null); });
}
setInterval(_loadTopMovers, 8000);

/* — MLOps Pipeline counts + Best run — */
function _loadMlopsPulse(){
  _fetchJSON('/api/v1/dashboard/mlops-pulse').then(function(d){
    if (!d) return;
    _pulseNum('mlops-experiments', d.experiments);
    _pulseNum('mlops-models',       d.models);
    _pulseNum('mlops-pipelines',    d.pipelines);
    _pulseNum('mlops-deployments',  d.deployments);
    _pulseText('mlops-best',        d.best_run);
  });
}
setInterval(_loadMlopsPulse, 15000);

/* — Per-subsystem health (latency + rpm + active dot) — */
function _loadHealthPulse(){
  _fetchJSON('/api/v1/dashboard/health-pulse').then(function(d){
    if (!d || !Array.isArray(d.subsystems)) return;
    var grid = document.getElementById('healthGrid');
    if (!grid) return;
    grid.innerHTML = d.subsystems.map(function(s){
      var dotCls = s.active ? 'active' : '';
      return '<div class="health-row">' +
        '<span class="label"><span class="health-dot ' + dotCls + '"></span>' + _esc(s.label || s.id) + '</span>' +
        '<span class="health-meta">' + (s.latency_ms != null ? (+s.latency_ms).toFixed(0) + 'ms' : '—') +
        ' · ' + (s.rpm != null ? (+s.rpm).toFixed(0) : '0') + ' rpm</span>' +
        '</div>';
    }).join('');
  });
}
setInterval(_loadHealthPulse, 5000);

/* — News feed (sentiment-coloured per headline) — */
function _loadNewsPulse(){
  _fetchJSON('/api/v1/trading/news').then(function(d){
    var list = document.getElementById('newsList');
    if (!list) return;
    var items = (d && (d.news || d.items || d.headlines)) || [];
    if (!Array.isArray(items) || !items.length) {
      list.innerHTML = '<span class="row-loading">No market news yet.</span>';
      return;
    }
    list.innerHTML = items.slice(0, 12).map(function(n){
      var sym = (n.symbol || (Array.isArray(n.symbols) ? n.symbols[0] : null) || 'MARKET');
      var headline = n.headline || n.title || n.text || '—';
      var ts = n.timestamp || n.time || '';
      var tsShort = ts ? String(ts).substring(11, 16) : '';
      var sent = +n.sentiment || 0;
      var sentCls = sent > 0.1 ? 'pos' : (sent < -0.1 ? 'neg' : 'neu');
      var sentTxt = sent > 0 ? '+' + sent.toFixed(2) : sent.toFixed(2);
      return '<div class="news-row">' +
        '<span class="news-symbol">' + _esc(sym) + '</span>' +
        '<span class="news-time">' + _esc(tsShort) + '</span>' +
        '<span class="news-headline">' + _esc(headline) + '</span>' +
        '<span class="news-sentiment ' + sentCls + '">' + _esc(sentTxt) + '</span>' +
        '</div>';
    }).join('');
  });
}
setInterval(_loadNewsPulse, 12000);

/* — Boot — fire every loader once on script start so the first paint has data. */
(function _pulseBoot(){
  _loadMarketPulse();
  _loadPortfolioPulse();
  _loadAgentsPulse();
  _loadTopMovers();
  _loadMlopsPulse();
  _loadHealthPulse();
  _loadNewsPulse();
})();

/* ════ Done ═══════════════════════════════════════════════════════════════ */
console.log('🚀 3D/4D Dashboard ready — orbit, ticker, charts, KG, cost cal + 7 pulse sections (market, OMS, agents, movers, MLOps, health, news)');
