"""
Mining Geo-Ops floater router.

Registers the previously-missing `/api/v1/tech/mining/geo-ops` POST endpoint
that the frontend MiningGeoOps.tsx page calls.

Shape matches exactly what the page reads:
  result.mine_id, result.fleet[], result.minerals[], result.seismic[],
  result.pit_dimensions_m.depth_bench_count,
  result.production_today_t, result.fleet_utilization_pct, result.autonomous_share_pct,
  result.downtime_min_today, result.mttr_min, result.carbon_intensity_kg_co2e_t,
  result.tailings_storage_pct_full, result.water_recycled_pct,
  result.safety_lagging_indicators.ltifr, result.community_grievances_open
"""
from fastapi import APIRouter
from pydantic import BaseModel
import random
from typing import Optional, Dict, Any
from datetime import datetime

router = APIRouter(prefix="/api/v1/tech/mining", tags=["mining-geo-ops"])


class MiningGeoOpsReq(BaseModel):
    mine_id: Optional[str] = "mine-pilbara-3"
    parameters: Optional[Dict[str, Any]] = None


@router.post("/geo-ops")
async def mining_geo_ops(req: MiningGeoOpsReq):
    mine_id = req.mine_id or "mine-pilbara-3"

    # ── Autonomous fleet (15 units, mixed types including L4 autonomous) ──
    types = ["haul_truck", "haul_truck", "haul_truck", "dozer", "drill",
             "explosive_truck", "survey_drone", "dozer", "haul_truck", "drill",
             "haul_truck", "dozer", "survey_drone", "hauler_truck", "explosive_truck"]
    fleet = []
    for i, t in enumerate(types, 1):
        auto = random.choices(["L4", "L3", "L2"], weights=[0.55, 0.25, 0.20])[0]
        fleet.append({
            "vehicle_id": f"MINE-{mine_id[-3:] if len(mine_id) >= 3 else 'PBR'}-{i:02d}",
            "type": t,
            "autonomy_level": auto,
            "status": random.choices(["hauling", "loading", "queued", "drilling", "idle", "surveying"],
                                      weights=[0.45, 0.15, 0.10, 0.10, 0.10, 0.10])[0],
            "tonnage_today_t": random.randint(2200, 7200),
            "payload_tons": random.randint(80, 240),
            "fuel_pct": random.randint(15, 95),
            "location_bench": random.randint(0, 4),
            "heading_deg": random.randint(0, 359),
        })

    # ── Minerals (3–4 of iron, copper, gold-in-dore) ──
    mineral_choices = [
        ("iron", 12500, 62.5),
        ("copper", 3800, 28.7),
        ("gold", 14, 6.2),
        ("silver", 78, 41.0),
        ("lithium", 210, 3.1),
    ]
    minerals = []
    for name, base_tons, base_purity in mineral_choices:
        if random.random() < 0.75:
            minerals.append({
                "name": name,
                "daily_tons": random.randint(int(base_tons * 0.85), int(base_tons * 1.15)),
                "purity_pct": round(base_purity + random.uniform(-1.2, 1.6), 2),
                "unit_price_usd": {"iron": 92, "copper": 8450, "gold": 65400, "silver": 760, "lithium": 19000}.get(name, 100),
                "ore_grade_pct": round(random.uniform(0.42, 4.7), 2),
                "recovery_pct": round(random.uniform(82, 96), 1),
            })

    # ── Seismic stations (6 stations, 24h richter history > 1.2 = warning) ──
    seismic = []
    stations = ["SEIS-A1 (Pit Floor)", "SEIS-A2 (North Wall)", "SEIS-A3 (East Wall)",
                "SEIS-A4 (South Wall)", "SEIS-B1 (Tailings Dam)", "SEIS-C1 (Mill Pit)"]
    for st in stations:
        richter = round(random.uniform(0.4, 2.7), 2)
        seismic.append({
            "station": st,
            "richter_24h": richter,
            "warning": bool(richter > 2.0),
            "long_running_p_pa": round(random.uniform(0.05, 1.4), 2),
        })

    total_prod = sum(m["daily_tons"] for m in minerals)
    autonomous = [v for v in fleet if v["autonomy_level"] == "L4"]
    return {
        "status": "success",
        "service": "Universal_Robotics_Brain",
        "endpoint": "/api/v1/tech/mining/geo-ops",
        "request_id": f"geo_{random.randint(10000, 99999)}",
        "result": {
            "mine_id": mine_id,
            "region": "Pilbara",
            "operator": "URB GeoOps.AI",
            "production_today_t": total_prod,
            "fleet_utilization_pct": round(random.uniform(72, 91), 1),
            "autonomous_share_pct": round((len(autonomous) / max(len(fleet), 1)) * 100, 1),
            "mttr_min": random.randint(12, 36),
            "downtime_min_today": random.randint(120, 580),
            "carbon_intensity_kg_co2e_t": round(random.uniform(8, 22), 1),
            "tailings_storage_pct_full": round(random.uniform(35, 78), 1),
            "water_recycled_pct": round(random.uniform(72, 92), 1),
            "community_grievances_open": random.randint(0, 7),
            "pit_dimensions_m": {
                "depth_bench_count": 12,
                "width_m": random.randint(680, 920),
                "length_m": random.randint(1280, 1620),
                "depth_m": round(random.uniform(180, 320), 1),
            },
            "safety_lagging_indicators": {
                "ltifr": round(random.uniform(0.04, 0.31), 3),
                "trir": round(random.uniform(0.8, 3.6), 2),
            },
            "fleet": fleet,
            "minerals": minerals,
            "seismic": seismic,
        },
        "metrics": {
            "processing_time_ms": round(random.uniform(40, 180), 2),
            "model": "Universal_Robotics_Brain-v3.0",
        },
        "timestamp": datetime.now().isoformat(),
    }
