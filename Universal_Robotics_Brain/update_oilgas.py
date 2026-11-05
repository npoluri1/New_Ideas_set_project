"""Extend oilgas_rig_command endpoint with comprehensive data for 100 realtime features.
Reads src/core_tech.py, finds oilgas_rig_command, and replaces its result dict generation with
an enhanced version that covers all 8 divisions.
"""
import re

path = 'src/core_tech.py'
src = open(path, 'r', encoding='utf-8').read()

# Locate the oilgas_rig_command function
# Pattern: from "@router.post(\"/api/v1/tech/oilgas/rig-command\")" to the next "@router."
marker_start = '@router.post("/api/v1/tech/oilgas/rig-command")'
idx = src.find(marker_start)
if idx < 0:
    print('FAIL: Could not find oilgas_rig_command marker')
    raise SystemExit(1)

# Find the next @router decorator after this one (or endpoint boundary)
# We'll search backward from idx to find "async def oilgas_rig_command"
fn_idx = src.find('async def oilgas_rig_command', idx)
if fn_idx < 0:
    print('FAIL: Could not find async def oilgas_rig_command')
    raise SystemExit(1)

# Find the end of function - next 'async def' or '@router.' or class boundary
rest = src[fn_idx:]
# Look for next "@router." OR "async def" OR "def " (next function)
end_markers = ['\n@router.', '\nasync def ', '\ndef class_']
end_pos = len(rest)
for em in end_markers:
    p = rest.find(em, 50)  # skip immediate
    if p > 0 and p < end_pos:
        end_pos = p

# Extract function body
fn_end = fn_idx + end_pos
old_fn = src[fn_idx:fn_end]
print(f'OLD function length: {len(old_fn)}')

# Build new comprehensive function
new_fn = '''async def oilgas_rig_command(req: OilGasRequest):
    # ─── Cross-cutting KPIs ───────────────────────────────────────────
    wells = []
    well_names = [f"W-{i:03d}" for i in range(1, 7)]
    statuses = ["drilling", "production", "drilling", "production", "production", "drilling"]
    for i in range(6):
        wells.append({
            "well_id": well_names[i],
            "status": statuses[i],
            "depth_m": random.choice([4157, 2412, 6622, 5732, 4394, 2509]),
            "rop_mph": round(random.uniform(4, 22), 1),
            "wob_klb": random.randint(6, 40),
            "flow_rate_bopd": random.randint(120, 1700),
        })
    hazards = [
        {"type": "h2s", "site": "zone-1", "level_ppm": round(random.uniform(2, 9), 1)},
        {"type": "methane", "site": "zone-3", "level_pct_lel": round(random.uniform(2, 7), 1)},
        {"type": "vibration", "site": "BOP", "level": round(random.uniform(3, 9), 2)},
    ]
    pressure_curve = [{"depth_m": d, "pressure_psi": round(300 + (d / 6800) * 1200 + random.uniform(-40, 40), 1)} for d in [200, 1000, 1800, 2600, 3400, 4200, 5000, 5800, 6800]]

    # ─── DIVISION 1: SURFACE ──────────────────────────────────────────
    surface = {
        "crown_load_klb": random.randint(180, 280),
        "line_speed_fpm": random.randint(80, 240),
        "top_drive_rpm": random.randint(80, 180),
        "top_drive_torque_kftlb": random.randint(8, 32),
        "brake_temp_matrix": [round(random.uniform(80, 320), 1) for _ in range(8)],
        "pit_levels": {
            "active": round(random.uniform(60, 95), 1),
            "reserve": round(random.uniform(40, 88), 1),
            "trip":    round(random.uniform(70, 99), 1),
            "slug":    round(random.uniform(20, 70), 1),
        },
        "shaker_vib": [round(random.uniform(2, 9), 1) for _ in range(4)],
        "gen_loads": [{"id": f"GEN-{i+1}", "load_pct": random.randint(40, 95)} for i in range(4)],
        "weather": {
            "wind_kt": random.randint(8, 38),
            "temp_f": random.randint(58, 96),
            "helideck_clear": random.choice([True, True, True, False]),
        },
        "flare": {"temp_f": random.randint(1200, 1850), "noise_db": random.randint(78, 112)},
        "boiler_psi": [round(random.uniform(120, 280), 1) for _ in range(2)],
        "crane_moment_pct": random.randint(35, 88),
    }

    # ─── DIVISION 2: SUBSURFACE ───────────────────────────────────────
    subsurface = {
        "casing_tension": [round(random.uniform(50, 220), 1) for _ in range(8)],
        "cement_bond_log": [round(random.uniform(0.3, 0.99), 2) for _ in range(12)],
        "perf_density": [round(random.uniform(0.4, 1.4), 2) for _ in range(12)],
        "pore_pressure": [{"depth_m": d * 500, "pp_psi": round(800 + d * 200, 1)} for d in range(1, 11)],
        "mud_window": {"min_ppg": 9.8, "max_ppg": 12.4, "current_ppg": 10.6},
        "kick_delta_gpm": round(random.uniform(-3, 8), 1),
        "lost_circ_depths": [1240, 2780, 4520],
        "bop_tests": [
            {"name": "Annular Preventer", "last_pass": "2024-W42", "status": "PASS"},
            {"name": "Pipe Ram", "last_pass": "2024-W39", "status": "PASS"},
            {"name": "Shear Ram", "last_pass": "2024-W38", "status": "MAR_G"},
        ],
        "stratigraphy": [{"name": n, "depth_top_m": d, "thickness_m": t} for n, d, t in
                         [("Top Sand", 0, 380), ("Shale", 380, 220), ("Reservoir", 600, 180),
                          ("Tight Lime", 780, 320), ("Paleozoic", 1100, 2400), ("Basement", 3500, 5000)]],
        "pvt": {"critical_p_psi": 2680, "critical_t_f": 412, "bubble_point_psi": 1850, "flowing_p_psi": 2140, "flowing_t_f": 195},
        "sand_count_ppb": [random.randint(0, 80) for _ in range(20)],
    }

    # ─── DIVISION 3: DRILLING DYNAMICS ────────────────────────────────
    drilling = {
        "torque_drag_curve": [{"depth_m": d * 500, "torque_kftlb": round(random.uniform(8, 30), 1), "drag_klb": round(random.uniform(4, 22), 1)} for d in range(1, 9)],
        "mse_psi": round(random.uniform(18000, 38000), 0),
        "mse_ideal_low": 22000,
        "mse_ideal_high": 32000,
        "stick_slip": {"axial_g": round(random.uniform(0.2, 2.8), 2), "lateral_g": round(random.uniform(0.3, 3.5), 2), "torsional_pct": round(random.uniform(2, 28), 1)},
        "trajectory": [{"md_m": d * 800, "inc_deg": round(d * 4 + random.uniform(-2, 2), 1), "azi_deg": round(85 + d * 0.6, 1)} for d in range(1, 8)],
        "bit_hrs":   round(random.uniform(20, 110), 1),
        "bit_rop":   round(random.uniform(8, 24), 1),
        "diff_pressure_psi": round(random.uniform(180, 480), 1),
        "ecd_curve": [{"depth_m": d * 800, "ecd_ppg": round(9.6 + d * 0.18 + random.uniform(-0.2, 0.2), 2)} for d in range(1, 8)],
        "annular_loss_psi": [round(random.uniform(80, 240), 1) for _ in range(4)],
        "bit_wear_idx_pct": random.randint(20, 92),
        "drill_mode": random.choice(["ROT", "SLIDE"]),
    }

    # ─── DIVISION 4: HSE & SAFETY ─────────────────────────────────────
    hse = {
        "work_permits": [
            {"id": "PTW-2410-A", "type": "Hot Work", "status": "OPEN", "requested_by": "R. Mercer"},
            {"id": "PTW-2411-B", "type": "Confined Space", "status": "PENDING", "requested_by": "S. Achebe"},
            {"id": "PTW-2412-C", "type": "Lift", "status": "APPROVED", "requested_by": "J. Park"},
        ],
        "jsa_workflow": ["Hazard ID", "Control Verify", "Sign-off", "Live Work"],
        "h2s_dispersion_grid": [[round(random.uniform(0, 8), 1) for _ in range(20)] for _ in range(10)],
        "lel_plume_intensity": round(random.uniform(0.1, 4.5), 1),
        "confined_space": {"o2_pct": round(random.uniform(19.5, 23.5), 1), "co_ppm": random.randint(0, 35), "lel_pct": round(random.uniform(0, 8), 1)},
        "ppe_compliance_pct": random.randint(72, 99),
        "near_misses": [
            {"time": "11:12", "msg": "Hand tool slipped near rotary table — no injury"},
            {"time": "09:47", "msg": "H2S monitor delayed alarm ack — 14s"},
            {"time": "08:30", "msg": "Driller foot slip on slick floor"},
        ],
        "stop_work_authority": ["STOP", "PAUSE", "REVIEW", "INTERVENE", "ESCALATE"],
        "muster_roll": {"checked_in": random.randint(38, 58), "total": 62},
        "drills": [{"name": "Man overboard", "next_iso": "2025-12-05T12:00"}, {"name": "H2S release", "next_iso": "2025-12-09T08:00"}],
        "sil_level": random.choice(["SIL 2", "SIL 3"]),
        "bowtie_threats": ["Loss of Primary Containment", "Loss of Well Control", "Fire/Explosion"],
    }

    # ─── DIVISION 5: PROCESS ──────────────────────────────────────────
    process = {
        "separator": {"oil_inch": round(random.uniform(70, 95), 1), "water_inch": round(random.uniform(40, 60), 1), "gas_inch": round(random.uniform(20, 50), 1)},
        "treater": {"thermocline_f": random.randint(180, 240), "emulsion_band_pct": random.randint(20, 80)},
        "compressor": {"flow_mmscfd": round(random.uniform(8, 24), 1), "head_psi": random.randint(900, 2200), "surge_margin_pct": round(random.uniform(8, 65), 1)},
        "hx_network": [{"id": f"HX-{i+1}", "t_in": random.randint(190, 240), "t_out": random.randint(120, 175)} for i in range(3)],
        "wip": {"discharge_psi": random.randint(1800, 2800), "flow_gpm": random.randint(280, 580)},
        "swd_logs": [{"step": i, "pressure_psi": random.randint(800, 1600)} for i in range(8)],
        "water_treat_stages": [{"stage": s, "complete_pct": random.randint(15, 99)} for s in ["Skim", "IGF", "Filter", "Polish"]],
        "gc_fractions": {"c1_pct": random.randint(48, 88), "c2_pct": random.randint(4, 22), "c3_pct": random.randint(2, 14), "c4_plus_pct": random.randint(0, 6)},
        "scavenger_stroke_pct": round(random.uniform(20, 90), 1),
        "lact_flow_bbl_today": random.randint(4200, 7800),
        "bsw_pct_trend": [round(random.uniform(0.1, 1.8), 2) for _ in range(24)],
        "api_gravity": round(random.uniform(28, 44), 1),
    }

    # ─── DIVISION 6: PRODUCTION ──────────────────────────────────────
    production = {
        "well_pad": [{"id": well_names[i], "icon": ["drilling", "prod", "inj", "prod"][i % 4], "status": statuses[i]} for i in range(9)],
        "flowline_network": [
            {"from": "W-001", "to": "MAN-A", "psi": random.randint(420, 880)},
            {"from": "W-003", "to": "MAN-A", "psi": random.randint(380, 720)},
            {"from": "MAN-A", "to": "SEP-1", "psi": random.randint(280, 540)},
            {"from": "SEP-1", "to": "LACT", "psi": random.randint(120, 320)},
        ],
        "allocation": {"W-001": random.randint(400, 900), "W-003": random.randint(380, 920), "W-004": random.randint(220, 520)},
        "lift_status": [{"id": "W-002", "type": "ESP"}, {"id": "W-005", "type": "Rod Pump"}, {"id": "W-006", "type": "Gas Lift"}],
        "group_rate": {"actual_bopd": random.randint(3800, 5400), "target_bopd": 5000, "history": [random.randint(3800, 5400) for _ in range(20)]},
        "water_cut_pct": random.randint(8, 32),
        "sand_per_well_ppb": [random.randint(0, 60) for _ in range(6)],
        "scale_risk_trend": [round(random.uniform(0.05, 0.4), 2) for _ in range(20)],
        "paraffin_risk_trend": [round(random.uniform(0.02, 0.35), 2) for _ in range(20)],
        "nodal_analysis": {
            "inflow_curve":  [{"pwf_psi": i * 200, "rate_bopd": round(5800 - i * 380, 0)} for i in range(1, 6)],
            "outflow_curve": [{"pwf_psi": i * 200, "rate_bopd": round(280 + i * 1100, 0)} for i in range(1, 6)],
            "operating_point_bopd": random.randint(2800, 4200),
        },
        "forecast_12m": [round(5000 - i * 90 + random.uniform(-50, 50), 0) for i in range(13)],
        "cctv_status": [{"id": f"CAM-{i+1:02d}", "online": random.choice([True, True, True, False])} for i in range(16)],
    }

    # ─── DIVISION 7: LOGISTICS & CREW ────────────────────────────────
    logistics = {
        "vessels": [{"name": "MV Njord", "vessel_type": "Supply", "eta_min": random.randint(45, 540), "cargo": "Tubulars 8in"}],
        "helicopters": [
            {"flight": "SK-841", "from": "Bergen", "departs": "11:50", "pax": 14},
            {"flight": "SK-842", "from": "Aberdeen", "departs": "14:30", "pax": 9},
        ],
        "crew_count": random.randint(58, 78),
        "inventory": {"tubulars_pct": random.randint(40, 95), "mud_chems_pct": random.randint(50, 98), "cement_pct": random.randint(60, 96)},
        "hot_shots": [{"id": "HS-09", "etd_min": random.randint(15, 110), "destination": "BASE-2"}],
        "weather_forecast": [{"hour": h, "wind_kt": random.randint(8, 42), "temp_f": random.randint(54, 78)} for h in range(12)],
        "catering_meals": {"prepared": random.randint(42, 110), "expected": random.randint(58, 92)},
        "waste_pct": {"skip_a": random.randint(20, 88), "skip_b": random.randint(15, 70), "skip_c": random.randint(8, 60)},
        "latency_ms_vsat": random.randint(380, 780),
        "bandwidth_mbps_spark": [round(random.uniform(8, 36), 1) for _ in range(40)],
        "mail_deliveries_today": random.randint(0, 12),
        "recordings": [{"id": "REC-001", "duration_min": random.randint(8, 100), "active": random.choice([True, False])}],
    }

    # ─── DIVISION 8: AI CONTROL ──────────────────────────────────────
    ai_control = {
        "bit_rem_hrs_predicted": round(random.uniform(8, 140), 1),
        "auto_driller": {"dWOB_klb": round(random.uniform(-2, 4), 1), "dRPM": round(random.uniform(-20, 30), 1), "confidence": round(random.uniform(0.62, 0.96), 2)},
        "efficiency_vs_offset": {"you": random.randint(78, 96), "offset_avg": random.randint(55, 80)},
        "anomaly_scores": [round(random.uniform(0, 1), 2) for _ in range(60)],
        "digital_twin_drift": [{"t": i, "delta_mm": round(random.uniform(0.1, 2.4), 2)} for i in range(20)],
        "auto_choke_pos_pct": random.randint(15, 85),
        "rl_rewards": [round(random.uniform(0.1, 0.95), 2) for _ in range(20)],
        "forecast_7d_fan": [
            {"day": d + 1, "low": random.randint(4400, 4900), "mean": random.randint(4900, 5400), "high": random.randint(5300, 5800)}
            for d in range(7)
        ],
        "failures": ["Stuck Pipe", "Pack-off", "Lost Circ", "Kick", "Washout", "Bit Balling"],
        "sandbox_rop_pred": {"wob": 12, "rpm": 140, "flow": 540, "weight": 12.2, "pred_rop_mph": 18.4},
        "inbox": [
            {"id": "AI-A1", "title": "Reduce WOB by 2klb — bit wear risk", "confidence": 0.84, "status": "PENDING"},
            {"id": "AI-A2", "title": "Increase RPM to 150 — improving MSE efficiency", "confidence": 0.78, "status": "PENDING"},
            {"id": "AI-A3", "title": "Schedule bit trip in ~28h based on wear model", "confidence": 0.92, "status": "PENDING"},
        ],
        "operator_trust_pct": random.randint(60, 95),
        "shap_values": [
            {"feature": "ROP", "impact": 0.32},
            {"feature": "WOB", "impact": -0.18},
            {"feature": "RPM", "impact": 0.21},
            {"feature": "ECD", "impact": -0.06},
            {"feature": "Flow", "impact": 0.11},
        ],
        "rl_feedback": {"accepts": random.randint(28, 74), "rejects": random.randint(2, 18)},
        "carbon_forecast_glidepath": [{"year": 2025 + i, "kg_co2_boe": round(16 - i * 0.6 + random.uniform(-0.4, 0.4), 2)} for i in range(20)],
        "vision_50y": [
            {"year": 2030, "milestone": "Closed-loop autonomous drilling (90% rig hours)"},
            {"year": 2040, "milestone": "Subsurface digital twin + AI-assisted navigation everywhere"},
            {"year": 2050, "milestone": "Net-zero routine operations (carbon intensity <2kg/boe)"},
            {"year": 2060, "milestone": "Fully remote operated rigs from shore-control centers"},
            {"year": 2075, "milestone": "AI-driven exploration, drilling, completion, production"},
        ],
    }

    # ─── Aggregate KPI roll-up ───────────────────────────────────────
    return {
        "status": "success",
        "service": "Universal_Robotics_Brain",
        "endpoint": "/api/v1/tech/oilgas/rig-command",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {
            "rig_id": req.rig_id,
            "operation": req.op,
            "production_bopd_today": random.randint(3800, 6800),
            "opa_score": round(random.uniform(78, 96), 1),
            "uptime_pct": round(random.uniform(88, 99), 2),
            "bop_pressure_psi": random.randint(3800, 5400),
            "drawwork": {"hookload_klb": random.randint(180, 280), "rpm": random.randint(80, 180)},
            "mud_system": {
                "flow_gpm": random.randint(580, 950),
                "ph": round(random.uniform(8.1, 11.4), 2),
                "temp_in_f": round(random.uniform(110, 138), 1),
                "temp_out_f": round(random.uniform(140, 188), 1),
            },
            "carbon_intensity_kg_co2_boe": round(random.uniform(10, 22), 1),
            "hazards": hazards,
            "wells": wells,
            "pressure_curve": pressure_curve,
            # 8 division sub-objects for the 100-feature dashboard:
            "surface": surface,
            "subsurface": subsurface,
            "drilling": drilling,
            "hse": hse,
            "process": process,
            "production": production,
            "logistics": logistics,
            "ai_control": ai_control,
        },
        "metrics": {"processing_time_ms": round(random.uniform(8, 65), 2), "model": "Universal_Robotics_Brain-v3.0"},
        "timestamp": datetime.now().isoformat(),
    }'''

# Replace
new_src = src[:fn_idx] + new_fn + src[fn_end:]
open(path, 'w', encoding='utf-8').write(new_src)
print(f'OK oilgas_rig_command replaced. New file size: {len(new_src)}')

# Validate
import ast
ast.parse(new_src)
print('OK syntax valid')
