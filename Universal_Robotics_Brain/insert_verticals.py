"""
Insert 7 new vertical endpoints into src/core_tech.py, validate, restart backend, smoke-test.
"""
import subprocess
import time
import urllib.request
import urllib.error
import json
import ast
import os

os.chdir(r'D:\WorkSpace\Claude_Code\New_Ideas_set_project\Universal_Robotics_Brain')

NEW_CODE = r'''
# ----------- BLOCKCHAIN / WEB3: Network Node Dashboard -----------

class BlockchainRequest(BaseModel):
    chain: str = "ethereum"
    account: str = "0xURB...wallet"

@router.post("/api/v1/tech/blockchain/network-node")
async def blockchain_network_node(req: BlockchainRequest):
    blocks = []
    for i in range(12):
        blocks.append({"block_number": 19850000 + i * 100, "timestamp": (datetime.now() - timedelta(seconds=i * 12)).isoformat(), "tx_count": random.randint(180, 480), "gas_used": random.randint(8_000_000, 30_000_000), "gas_limit": 30_000_000, "base_fee_gwei": round(random.uniform(8, 95), 2), "miner": random.choice(["URB-Pool-A", "URB-Pool-B", "URB-Solo-Miner", "Foundation-Validator"]), "size_kb": round(random.uniform(80, 220), 1), "hash_rate_ph": round(random.uniform(950, 1180), 1)})
    mempool = [{"tx_hash": f"0x{random.randint(10**15, 10**16):016x}", "from": f"0xURB..{random.randint(100, 999)}", "to": f"0xURB..{random.randint(1000, 9999)}", "value_eth": round(random.uniform(0.01, 18), 4), "gas_price_gwei": round(random.uniform(8, 280), 1), "nonce": random.randint(0, 65000)} for _ in range(10)]
    bridges = [{"bridge": "Polygon PoS", "tvl_m": random.randint(1800, 4200)}, {"bridge": "Arbitrum One", "tvl_m": random.randint(2400, 5800)}, {"bridge": "Optimism", "tvl_m": random.randint(1100, 3200)}, {"bridge": "zkSync Era", "tvl_m": random.randint(620, 1900)}]
    return {"status": "success", "service": "URB ChainNode.AI", "model": "Universal_Robotics_Brain/blockchain-v3", "result": {"chain": req.chain, "account": req.account, "latest_blocks": blocks, "mempool_pending": mempool, "bridge_liquidity": bridges, "network_metrics": {"tps": round(random.uniform(15, 65), 1), "finality_s": round(random.uniform(12, 24), 1), "validator_count": random.choice([980000, 1120000]), "total_staked_m_eth": round(random.uniform(28, 42), 2), "issuance_eth_per_day": round(random.uniform(1300, 1680), 1)}, "dex_volume_24h_usd_m": random.randint(2400, 9100), "nft_volume_24h_usd_m": random.randint(120, 480), "stablecoin_supply_b": round(random.uniform(165, 188), 2), "consensus": "PoS 1 epoch finality", "timestamp": datetime.now().isoformat()}}

# ----------- OIL & GAS UPSTREAM: Rig Command 3D -----------

class OilGasRequest(BaseModel):
    rig_id: str = "rig-north-sea-7"
    op: str = "drilling"

@router.post("/api/v1/tech/oilgas/rig-command")
async def oilgas_rig_command(req: OilGasRequest):
    wells = [{"well_id": f"W-{w+1:03d}", "depth_m": random.randint(1800, 6800), "rop_mph": round(random.uniform(4, 22), 1), "wob_klb": random.randint(8, 35), "mud_weight_ppg": round(random.uniform(8.6, 13.4), 2), "flow_rate_bopd": random.randint(120, 2100), "gor_scf_stb": round(random.uniform(180, 1840), 1), "status": random.choice(["drilling", "circulating", "tripping", "casing", "production"])} for w in range(6)]
    pressure_curve = [{"depth_m": 200 * i, "pressure_psi": 14.7 + i * 32 + random.uniform(-2, 2), "frac_gradient": round(0.85 + i * 0.0003, 4)} for i in range(35)]
    hazards = [{"type": "H2S", "level_ppm": random.randint(0, 12), "site": f"zone-{random.randint(1, 4)}"}, {"type": "methane", "level_pct_lel": round(random.uniform(1, 22), 1), "site": f"zone-{random.randint(1, 4)}"}, {"type": "vibration_mm_s", "level": round(random.uniform(2, 9), 2), "site": "BOP"}]
    return {"status": "success", "service": "URB RigOps.AI", "model": "Universal_Robotics_Brain/oilgas-v3", "result": {"rig_id": req.rig_id, "operation": req.op, "wells": wells, "pressure_curve": pressure_curve, "hazards": hazards, "mud_system": {"flow_gpm": random.randint(380, 920), "temp_in_f": round(random.uniform(95, 180), 1), "temp_out_f": round(random.uniform(140, 240), 1), "ph": round(random.uniform(7.5, 11.2), 2)}, "drawwork": {"hookload_klb": random.randint(120, 480), "rpm": random.randint(80, 220), "torque_kftlb": random.randint(2, 24)}, "bop_pressure_psi": random.randint(2200, 5400), "production_bopd_today": random.randint(4200, 18800), "uptime_pct": round(random.uniform(94, 99.4), 2), "opa_score": round(random.uniform(82, 96), 1), "carbon_intensity_kg_co2_boe": round(random.uniform(12, 28), 1), "timestamp": datetime.now().isoformat()}}

# ----------- DATA ENGINEERING: Pipeline Control -----------

class DataEngRequest(BaseModel):
    cluster: str = "data-lakehouse-prod"

@router.post("/api/v1/tech/dataeng/pipelines")
async def dataeng_pipelines(req: DataEngRequest):
    pipelines = [{"pipeline_id": f"pl-{random.randint(1000, 9999)}", "owner": f"team-{random.choice(['growth', 'risk', 'supply', 'marketing', 'fraud'])}", "source": random.choice(["postgres RDS", "s3://raw-landing", "kafka-events", "mongodb", "salesforce", "hubspot"]), "sink": random.choice(["warehouse.fact_orders", "lake.silver.products", "dwh.dim_users", "feature_store.session_features"]), "rows_today": random.randint(12000, 7400000), "latency_min": round(random.uniform(1, 22), 1), "freshness_sla_min": random.choice([5, 15, 60, 240]), "status": random.choice(["running", "running", "running", "failed", "queued", "backfilling"]), "cost_usd_today": round(random.uniform(2, 280), 2)} for p in range(8)]
    dags = [{"step": f"step_{n}", "type": random.choice(["extract", "transform", "load", "dq_check", "notify"]), "duration_s": random.randint(8, 320), "rows": random.randint(200, 1200000), "status": random.choice(["ok", "ok", "ok", "warn", "error"])} for n in range(6)]
    return {"status": "success", "service": "URB DataMesh.AI", "model": "Universal_Robotics_Brain/dataeng-v3", "result": {"cluster": req.cluster, "pipelines": pipelines, "dag": dags, "warehouse_storage_tb": round(random.uniform(120, 980), 1), "queries_today": random.randint(2800, 22000), "etl_failure_rate_pct": round(random.uniform(0.2, 4.2), 2), "freshness_p99_min": round(random.uniform(1, 12), 1), "eligible_users": random.randint(120, 380), "semantic_layer_models": random.randint(48, 220), "feature_store_features": random.randint(180, 1100), "dbt_test_pass_rate": round(random.uniform(96.4, 99.92), 2), "data_quality_score": round(random.uniform(88, 99), 1), "cost_per_query_usd": round(random.uniform(0.0004, 0.012), 4), "timestamp": datetime.now().isoformat()}}

# ----------- SAAS MULTI-TENANT: Subscription Orbit -----------

class SaaSRequest(BaseModel):
    tenant: str = "all"

@router.post("/api/v1/tech/saas/multi-tenant")
async def saas_multi_tenant(req: SaaSRequest):
    tenants = []
    plans = ["starter", "pro", "pro", "enterprise", "enterprise", "enterprise"]
    regions = ["us-east", "eu-west", "ap-southeast", "us-west", "sa-east"]
    for t in range(20):
        tenants.append({"tenant_id": f"tn-{random.randint(1000, 9999)}", "name": random.choice(["Helios", "Orbit", "Pulse", "Beacon", "Atlas", "Vertex", "Quark", "Mirror", "Nimbus", "Lumen", "Zenith", "Halo", "Kairos"]), "plan": random.choice(plans), "region": random.choice(regions), "users_active": random.randint(8, 4200), "mrr_usd": random.randint(49, 28500), "arr_usd": random.randint(588, 342000), "health_score": round(random.uniform(0.45, 0.99), 3), "churn_risk": round(random.uniform(0.01, 0.6), 2), "api_calls_24h": random.randint(120, 180000), "support_tickets_open": random.randint(0, 14), "feature_adoption_pct": round(random.uniform(15, 96), 1)})
    cohorts = [{"month": i, "logo_retention_pct": round(100 - i * 2.4 - random.uniform(0, 3), 1), "nrr_pct": round(100 + (i - 6) * 1.6 + random.uniform(-2, 4), 1)} for i in range(1, 13)]
    return {"status": "success", "service": "URB SaaS.Orbit", "model": "Universal_Robotics_Brain/saas-v3", "result": {"tenant_count": len(tenants), "tenants": tenants, "cohorts": cohorts, "global_mrr_usd": sum(t["mrr_usd"] for t in tenants), "global_arr_usd": sum(t["arr_usd"] for t in tenants), "nrr_pct": round(random.uniform(108, 138), 1), "grr_pct": round(random.uniform(86, 96), 1), "logo_churn_pct_mom": round(random.uniform(0.4, 3.2), 2), "expansion_revenue_pct": round(random.uniform(8, 28), 1), "trial_to_paid_pct": round(random.uniform(6.5, 22), 1), "p95_api_latency_ms": round(random.uniform(40, 220), 1), "uptime_sla_pct": round(random.uniform(99.5, 99.99), 3), "regions_active": len(set(t["region"] for t in tenants)), "feature_flag_overrides": random.randint(8, 60), "compliance_posture": {"soc2": True, "iso27001": True, "gdpr": True, "hipaa_eligible": True}, "timestamp": datetime.now().isoformat()}}

# ----------- ENTERPRISE CRM: Sales Force + Customer 360 -----------

class CRMRequest(BaseModel):
    region: str = "global"

@router.post("/api/v1/tech/crm/sales-cloud")
async def crm_sales_cloud(req: CRMRequest):
    pipeline = []
    stages = ["lead", "qualified", "demo", "proposal", "negotiation", "closed_won"]
    for n in range(12):
        pipeline.append({"deal_id": f"D-{random.randint(10000, 99999)}", "account": random.choice(["Helios Co.", "Lumen Inc.", "Orbit Group", "Vertex Labs", "Atlas Holdings", "Zenith Capital", "Kairos Bank", "Nimbus Studios"]), "stage": random.choice(stages), "value_usd": random.randint(8500, 2400000), "owner": random.choice(["Alex Vega", "Jamie Lin", "Mia Park", "Sam Chen", "Priya Rao"]), "close_probability": round(random.uniform(0.08, 0.92), 2), "days_in_stage": random.randint(1, 90), "next_action": random.choice(["send_proposal", "schedule_demo", "legal_review", "procurement", "contract_sign"]), "health_score": round(random.uniform(0.3, 1.0), 2)})
    accounts = [{"account_id": f"A-{random.randint(1000, 9999)}", "name": random.choice(["Helios Co.", "Orbit Group", "Lumen Inc.", "Vertex", "Atlas", "Zenith Bank"]), "industry": random.choice(["FinServ", "Healthcare", "Manufacturing", "Retail", "SaaS", "Public"]), "employees": random.randint(40, 280000), "arr_usd": random.randint(22000, 4800000), "nps": random.randint(-20, 78), "renewal_date": (datetime.now() + timedelta(days=random.randint(20, 360))).isoformat(), "expansion_potential_usd": random.randint(8000, 980000)} for a in range(8)]
    territories = [{"region": region, "quota_usd_m": round(random.uniform(2, 14), 2), "attained_pct": round(random.uniform(40, 118), 1), "rep_count": random.randint(4, 38), "active_pipeline_usd_m": round(random.uniform(1.5, 12), 2)} for region in ["NA-East", "NA-West", "EMEA", "APAC", "LATAM"]]
    return {"status": "success", "service": "URB CRM.Sales", "model": "Universal_Robotics_Brain/crm-v3", "result": {"region": req.region, "pipeline": pipeline, "accounts": accounts, "territories": territories, "kpis": {"win_rate_pct": round(random.uniform(18, 42), 1), "avg_deal_size_usd": random.randint(18000, 188000), "sales_cycle_days": round(random.uniform(28, 92), 1), "quota_attainment_pct": round(random.uniform(72, 124), 1), "forecast_accuracy_pct": round(random.uniform(78, 94), 1), "csat": round(random.uniform(3.6, 4.8), 2)}, "ai_assist_actions_today": random.randint(95, 480), "next_best_actions_generated": random.randint(220, 1100), "timestamp": datetime.now().isoformat()}}

# ----------- HR / PEOPLE OPS: Organization + Talent 360 -----------

class HRRequest(BaseModel):
    company: str = "URB Corp"

@router.post("/api/v1/tech/hr/people-ops")
async def hr_people_ops(req: HRRequest):
    departments = ["Engineering", "Product", "Sales", "Marketing", "Operations", "Customer Success", "Finance", "People"]
    headcount = [{"dept": d, "headcount": random.randint(40, 680), "attrition_ytd_pct": round(random.uniform(2, 16), 1), "open_roles": random.randint(2, 48), "avg_salary_usd": random.randint(64000, 220000), "engagement_score": round(random.uniform(3.2, 4.9), 2)} for d in departments]
    employees = []
    for e in range(10):
        employees.append({"employee_id": f"E-{random.randint(10000, 99999)}", "name": random.choice(["Alex Vega", "Jamal Hassan", "Mia Park", "Lin Wu", "Sam Chen", "Priya Rao", "Kai Chen", "Sara Patel", "Hugo Diaz", "Vera Ivanova"]), "dept": random.choice(departments), "title": random.choice(["Senior Engineer", "Manager", "Director", "VP", "Analyst", "Designer"]), "tenure_yrs": round(random.uniform(0.3, 14), 1), "performance": random.choice(["exceeds", "meets", "meets", "needs_improvement", "top_tier"]), "okr_progress_pct": round(random.uniform(20, 96), 1), "flight_risk": round(random.uniform(0.01, 0.78), 2), "skills_gap_count": random.randint(0, 8), "remote_status": random.choice(["remote", "hybrid", "onsite", "hybrid", "remote"])})
    skills_heatmap = [{"skill": s, "current": random.randint(40, 95), "future_target": random.randint(80, 100), "gap_pct": round(random.uniform(0, 60), 1)} for s in ["Python", "Rust", "MLOps", "Quantum", "GoLang", "TanStack", "CoPilot", "LangGraph", "Cybersec", "RHEL", "SQL", "Hadoop", "Kubernetes", "Customer Empathy"]]
    return {"status": "success", "service": "URB PeopleHub.AI", "model": "Universal_Robotics_Brain/hr-v3", "result": {"company": req.company, "headcount_by_dept": headcount, "employees": employees, "skills_heatmap": skills_heatmap, "global_headcount": sum(d["headcount"] for d in headcount), "attrition_pct_ytd": round(random.uniform(4, 14), 1), "engagement_pct": round(random.uniform(64, 88), 1), "diversity_pct_underrep": round(random.uniform(28, 52), 1), "open_roles_total": sum(d["open_roles"] for d in headcount), "avg_tenure_yrs": round(random.uniform(3.2, 5.8), 1), "wellbeing_score": round(random.uniform(3.4, 4.7), 2), "okr_alignment_pct": round(random.uniform(70, 92), 1), "learning_completions_30d": random.randint(280, 1800), "compliance_training_pct": round(random.uniform(94, 100), 1), "pulse_enps": random.randint(0, 65), "timestamp": datetime.now().isoformat()}}

# ----------- SMART MINING: Geo-Operations + Autonomous Fleet -----------

class MiningRequest(BaseModel):
    mine_id: str = "mine-pilbara-3"

@router.post("/api/v1/tech/mining/geo-ops")
async def mining_geo_ops(req: MiningRequest):
    fleet = [{"vehicle_id": f"EH-{random.randint(100, 999)}", "type": random.choice(["haul_truck", "dozer", "drill", "loader", "explosive_truck", "survey_drone"]), "payload_tons": random.randint(0, 290), "tonnage_today_t": random.randint(120, 5400), "fuel_pct": random.randint(28, 100), "position": {"x_m": round(random.uniform(-500, 500), 1), "y_m": round(random.uniform(-300, 300), 1)}, "autonomy_level": random.choice(["L4", "L4", "L3", "L2"]), "status": random.choice(["active", "active", "idle", "loading", "dumping"])} for v in range(10)]
    minerals = [{"name": "iron_ore", "purity_pct": round(random.uniform(58, 67), 2), "daily_tons": random.randint(12000, 38000)}, {"name": "copper", "purity_pct": round(random.uniform(0.6, 1.8), 2), "daily_tons": random.randint(800, 5800)}, {"name": "lithium", "purity_pct": round(random.uniform(1.2, 2.1), 2), "daily_tons": random.randint(120, 1800)}, {"name": "gold", "purity_pct": round(random.uniform(4, 12), 2), "daily_tons": random.randint(2, 28)}]
    seismic = [{"station": f"SEIS-{i}", "richter_24h": round(random.uniform(0.4, 3.2), 2), "warning": random.random() > 0.85} for i in range(1, 7)]
    return {"status": "success", "service": "URB GeoOps.AI", "model": "Universal_Robotics_Brain/mining-v3", "result": {"mine_id": req.mine_id, "fleet": fleet, "minerals": minerals, "seismic": seismic, "pit_dimensions_m": {"length": 1840, "width": 920, "depth_bench_count": 12}, "production_today_t": sum(m["daily_tons"] for m in minerals), "fleet_utilization_pct": round(random.uniform(58, 92), 1), "autonomous_share_pct": round(random.uniform(42, 86), 1), "downtime_min_today": random.randint(8, 320), "mttr_min": round(random.uniform(20, 96), 1), "safety_lagging_indicators": {"ltifr": round(random.uniform(0.04, 0.6), 2), "trifr": round(random.uniform(0.6, 4.2), 2)}, "carbon_intensity_kg_co2e_t": round(random.uniform(8, 32), 1), "tailings_storage_pct_full": round(random.uniform(40, 78), 1), "water_recycled_pct": round(random.uniform(62, 92), 1), "community_grievances_open": random.randint(0, 12), "timestamp": datetime.now().isoformat()}}

'''

print("=== STEP 1: Read core_tech.py ===")
with open('src/core_tech.py', 'r', encoding='utf-8') as f:
    src = f.read()

ANCHOR = '@router.websocket("/api/v1/tech/ws")'
print(f"anchor present: {ANCHOR in src}")
print(f"already inserted (blockchain_network_node present): {'blockchain_network_node' in src}")

if ANCHOR not in src:
    print("ERROR: anchor not found, abort")
    raise SystemExit(1)

if 'blockchain_network_node' in src:
    print("already inserted - skipping")
else:
    new_src = src.replace(ANCHOR, NEW_CODE + '\n' + ANCHOR, 1)
    with open('src/core_tech.py', 'w', encoding='utf-8') as f:
        f.write(new_src)
    print("STEP 2: Inserted 7 new endpoints into core_tech.py")

print("=== STEP 3: Validate Python syntax ===")
ast.parse(open('src/core_tech.py', 'r', encoding='utf-8').read())
print("SYNTAX OK")

print("=== STEP 4: Kill existing backend on port 9221 ===")
out = subprocess.run('netstat -ano | findstr :9221', shell=True, capture_output=True, text=True).stdout
pids = set()
for line in out.splitlines():
    parts = line.split()
    if len(parts) >= 5 and parts[1].endswith(':9221'):
        pids.add(parts[-1])
for pid in pids:
    if pid != '0':
        subprocess.run(['taskkill', '/F', '/PID', pid], shell=False, capture_output=True)
        print(f"killed {pid}")
time.sleep(3)

print("=== STEP 5: Restart backend ===")
log = open('backend.log', 'w')
proc = subprocess.Popen(['python', 'src/main.py'], stdout=log, stderr=log)
print(f"backend pid={proc.pid}")
time.sleep(7)

print("=== STEP 6: Smoke-test all 7 new endpoints ===")
endpoints = [
    ('blockchain/network-node', {'chain': 'ethereum', 'account': '0xURB'}),
    ('oilgas/rig-command', {'rig_id': 'rig-ns-7', 'op': 'drilling'}),
    ('dataeng/pipelines', {'cluster': 'dw-prod'}),
    ('saas/multi-tenant', {'tenant': 'all'}),
    ('crm/sales-cloud', {'region': 'global'}),
    ('hr/people-ops', {'company': 'URB Corp'}),
    ('mining/geo-ops', {'mine_id': 'mine-pilbara-3'}),
]
ok = 0
for ep, body in endpoints:
    req = urllib.request.Request(f'http://localhost:9221/api/v1/tech/{ep}', data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'}, method='POST')
    try:
        r = urllib.request.urlopen(req, timeout=8)
        d = json.loads(r.read().decode())
        service = d.get('result', {}).get('service', 'OK')
        print(f"  [200] {ep} :: {service}")
        ok += 1
    except urllib.error.HTTPError as e:
        print(f"  [{e.code}] {ep} :: {e.read().decode()[:140]}")
    except Exception as e:
        print(f"  [ERR] {ep} :: {e}")

print(f"\n=== Summary: {ok}/7 new endpoints responding 200 ===")
