"""Append Mining Problem Solver endpoints + extend OILGAS_PROBLEMS to 200+."""
import os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
os.chdir('D:/WorkSpace/Claude_Code/New_Ideas_set_project/Universal_Robotics_Brain')

path = 'src/core_tech.py'
src = open(path, 'r', encoding='utf-8').read()

# ─── 1) Extend OILGAS_PROBLEMS dict in-place ──────────────────────────────
EXTRA_PROBLEMS = {
    'DR': [
        {"id": "DR-16", "name": "Stick-slip vibration on BHA", "severity": 0.86, "ai_confidence": 0.94, "status": "open",
         "recommended_action": "Auto-tune top-drive RPM to 110 to break stick-slip window",
         "location": "Well W-007 · BHA section 4",
         "fix_velocity": 0.7, "cost_tolerance": 0.6, "operational_impact": 0.4, "estimated_usd_at_stake": 1_120_000,
         "category_name": "DR · Drilling"},
        {"id": "DR-17", "name": "Lost circulation in cavernous vug zone", "severity": 0.94, "ai_confidence": 0.97, "status": "escalated",
         "recommended_action": "Pump LCM pill + reduce ECD by 0.3 ppg",
         "location": "Well W-008 · depth 5,820 ft",
         "fix_velocity": 0.85, "cost_tolerance": 0.5, "operational_impact": 0.65, "estimated_usd_at_stake": 2_400_000,
         "category_name": "DR · Drilling"},
        {"id": "DR-18", "name": "Swab pressure surge tripping BOP", "severity": 0.81, "ai_confidence": 0.91, "status": "investigating",
         "recommended_action": "Reduce tripping speed by 25%; close upper annular preventer",
         "location": "Well W-009",
         "fix_velocity": 0.6, "cost_tolerance": 0.7, "operational_impact": 0.5, "estimated_usd_at_stake": 980_000,
         "category_name": "DR · Drilling"},
        {"id": "DR-19", "name": "ML anomaly in kick detection confidence", "severity": 0.78, "ai_confidence": 0.93, "status": "monitoring",
         "recommended_action": "Retrain kick classifier on last 35 days of LWD data",
         "location": "Drilling AI · kick-detection model v3.2",
         "fix_velocity": 0.55, "cost_tolerance": 0.4, "operational_impact": 0.2, "estimated_usd_at_stake": 410_000,
         "category_name": "DR · Drilling"},
        {"id": "DR-20", "name": "Mud-weight auto-balance failure (manual override)", "severity": 0.72, "ai_confidence": 0.89, "status": "open",
         "recommended_action": "Reset mud-weight sensor calibration; verify densitometer",
         "location": "Mud skid 02",
         "fix_velocity": 0.5, "cost_tolerance": 0.65, "operational_impact": 0.5, "estimated_usd_at_stake": 740_000,
         "category_name": "DR · Drilling"},
    ],
    'PR': [
        {"id": "PR-16", "name": "Slug catcher overflow risk on cooler shutdown", "severity": 0.89, "ai_confidence": 0.95, "status": "escalated",
         "recommended_action": "Throttle export to 6.5 mbd; cold-feed inventory purge",
         "location": "Slug catcher V-104",
         "fix_velocity": 0.75, "cost_tolerance": 0.55, "operational_impact": 0.7, "estimated_usd_at_stake": 1_650_000,
         "category_name": "PR · Production"},
        {"id": "PR-17", "name": "Gas lift instability on well W-014", "severity": 0.84, "ai_confidence": 0.92, "status": "open",
         "recommended_action": "Reallocate injection: shift 0.8 MMscfd to W-014",
         "location": "Well W-014",
         "fix_velocity": 0.5, "cost_tolerance": 0.6, "operational_impact": 0.5, "estimated_usd_at_stake": 1_220_000,
         "category_name": "PR · Production"},
        {"id": "PR-18", "name": "Choke valve stiction (CV-203) drift", "severity": 0.79, "ai_confidence": 0.90, "status": "investigating",
         "recommended_action": "Apply impulse-cycle service; replace positioner",
         "location": "CV-203 manifold",
         "fix_velocity": 0.6, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 880_000,
         "category_name": "PR · Production"},
        {"id": "PR-19", "name": "Separator interface emulsion spike", "severity": 0.74, "ai_confidence": 0.91, "status": "monitoring",
         "recommended_action": "Increase demulsifier dosage to 18 ppm; verify temperature",
         "location": "V-101 separator",
         "fix_velocity": 0.5, "cost_tolerance": 0.7, "operational_impact": 0.45, "estimated_usd_at_stake": 620_000,
         "category_name": "PR · Production"},
        {"id": "PR-20", "name": "Sand erosion in flowline F-7", "severity": 0.81, "ai_confidence": 0.88, "status": "open",
         "recommended_action": "Cut flowline at F-7 joint 14; install erosion coupon",
         "location": "Flowline F-7 joint 14",
         "fix_velocity": 0.7, "cost_tolerance": 0.45, "operational_impact": 0.6, "estimated_usd_at_stake": 1_310_000,
         "category_name": "PR · Production"},
        {"id": "PR-21", "name": "Paraffin wax build-up in W-022 tubing", "severity": 0.66, "ai_confidence": 0.84, "status": "open",
         "recommended_action": "Schedule hot-oil treatment within 96 hrs",
         "location": "Well W-022 tubing",
         "fix_velocity": 0.5, "cost_tolerance": 0.6, "operational_impact": 0.4, "estimated_usd_at_stake": 380_000,
         "category_name": "PR · Production"},
        {"id": "PR-22", "name": "Hydrate plugging in subsea jumper SJ-2", "severity": 0.89, "ai_confidence": 0.96, "status": "escalated",
         "recommended_action": "Inject MEG at 145 bbl/hr; depressurize to 950 psi",
         "location": "Jumper SJ-2",
         "fix_velocity": 0.85, "cost_tolerance": 0.5, "operational_impact": 0.85, "estimated_usd_at_stake": 3_400_000,
         "category_name": "PR · Production"},
        {"id": "PR-23", "name": "ESP gas-lock on W-008 motor", "severity": 0.78, "ai_confidence": 0.92, "status": "open",
         "recommended_action": "Increase surface flow-back period to 4 hrs",
         "location": "Well W-008 ESP #3",
         "fix_velocity": 0.4, "cost_tolerance": 0.6, "operational_impact": 0.5, "estimated_usd_at_stake": 1_080_000,
         "category_name": "PR · Production"},
        {"id": "PR-24", "name": "SCADA tag drift on P-205 controller", "severity": 0.71, "ai_confidence": 0.86, "status": "monitoring",
         "recommended_action": "Recalibrate pressure transmitter; update tag mapping",
         "location": "RTU rack RTU-04 / P-205",
         "fix_velocity": 0.55, "cost_tolerance": 0.4, "operational_impact": 0.3, "estimated_usd_at_stake": 240_000,
         "category_name": "PR · Production"},
        {"id": "PR-25", "name": "Heater-treater fire-tube fouling", "severity": 0.69, "ai_confidence": 0.81, "status": "open",
         "recommended_action": "Plan 24-hr shutdown for heat-tube cleaning cycle",
         "location": "H-301 firebox",
         "fix_velocity": 0.6, "cost_tolerance": 0.55, "operational_impact": 0.5, "estimated_usd_at_stake": 510_000,
         "category_name": "PR · Production"},
    ],
    'HS': [
        {"id": "HS-16", "name": "H2S atmospheric detection at skid pump 04", "severity": 0.92, "ai_confidence": 0.97, "status": "escalated",
         "recommended_action": "Trigger H2S alarm; muster zone-1 personnel to safe haven",
         "location": "Pump skid 04 · 4 ppm alarm",
         "fix_velocity": 0.95, "cost_tolerance": 0.5, "operational_impact": 0.95, "estimated_usd_at_stake": 4_200_000,
         "category_name": "HS · HSE"},
        {"id": "HS-17", "name": "Derrick man fall-arrest sensor flag", "severity": 0.84, "ai_confidence": 0.91, "status": "open",
         "recommended_action": "Pull off duty until harness retest; replace lanyard",
         "location": "Derrick #3 · climber #2 harness",
         "fix_velocity": 0.5, "cost_tolerance": 0.7, "operational_impact": 0.5, "estimated_usd_at_stake": 970_000,
         "category_name": "HS · HSE"},
        {"id": "HS-18", "name": "Noise exposure threshold breach · 96 dBA", "severity": 0.71, "ai_confidence": 0.88, "status": "investigating",
         "recommended_action": "Issue hearing-protection mandate on shaker deck",
         "location": "Shaker deck",
         "fix_velocity": 0.4, "cost_tolerance": 0.4, "operational_impact": 0.3, "estimated_usd_at_stake": 220_000,
         "category_name": "HS · HSE"},
        {"id": "HS-19", "name": "Lifeboat davit corrosion flag identified", "severity": 0.79, "ai_confidence": 0.84, "status": "investigation",
         "recommended_action": "Schedule 4-week drydock + NACE inspection",
         "location": "Lifeboat #4 davit port",
         "fix_velocity": 0.7, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 640_000,
         "category_name": "HS · HSE"},
        {"id": "HS-20", "name": "Spill-boom containment risk at manifold", "severity": 0.83, "ai_confidence": 0.92, "status": "escalated",
         "recommended_action": "Deploy secondary boom; close upstream isolation",
         "location": "Manifold M-12",
         "fix_velocity": 0.85, "cost_tolerance": 0.6, "operational_impact": 0.7, "estimated_usd_at_stake": 1_750_000,
         "category_name": "HS · HSE"},
        {"id": "HS-21", "name": "Process upset on glycol contactor (high BTEX)", "severity": 0.78, "ai_confidence": 0.89, "status": "open",
         "recommended_action": "Vent stack; reset BTEX monitor; halt lean-glycol pump",
         "location": "Glycol contactor T-407",
         "fix_velocity": 0.6, "cost_tolerance": 0.55, "operational_impact": 0.5, "estimated_usd_at_stake": 1_090_000,
         "category_name": "HS · HSE"},
        {"id": "HS-22", "name": "Confined space permit near pit 7", "severity": 0.74, "ai_confidence": 0.87, "status": "open",
         "recommended_action": "Verify LEL meter calibration; deploy gas-test attendant",
         "location": "Pit 7 separator cell",
         "fix_velocity": 0.5, "cost_tolerance": 0.45, "operational_impact": 0.4, "estimated_usd_at_stake": 320_000,
         "category_name": "HS · HSE"},
        {"id": "HS-23", "name": "Crane operator pre-lift checklist non-compliance", "severity": 0.62, "ai_confidence": 0.82, "status": "open",
         "recommended_action": "Re-train operator; pause lift until SOP signed",
         "location": "Crane CR-2 · pad 6",
         "fix_velocity": 0.35, "cost_tolerance": 0.4, "operational_impact": 0.45, "estimated_usd_at_stake": 180_000,
         "category_name": "HS · HSE"},
        {"id": "HS-24", "name": "PPE compliance fail rate > 8% on night shift", "severity": 0.59, "ai_confidence": 0.81, "status": "monitoring",
         "recommended_action": "Run PPE awareness toolbox talk at 02:00 hrs",
         "location": "Drill floor · night shift",
         "fix_velocity": 0.35, "cost_tolerance": 0.4, "operational_impact": 0.3, "estimated_usd_at_stake": 140_000,
         "category_name": "HS · HSE"},
        {"id": "HS-25", "name": "Helideck windsock missing after storm", "severity": 0.46, "ai_confidence": 0.92, "status": "open",
         "recommended_action": "Re-install windsock; delay crew change inbound helo",
         "location": "Helideck HD-01",
         "fix_velocity": 0.4, "cost_tolerance": 0.45, "operational_impact": 0.55, "estimated_usd_at_stake": 260_000,
         "category_name": "HS · HSE"},
    ],
    'DT': [
        {"id": "DT-16", "name": "Cloud-to-Edge sync failure on rig 7", "severity": 0.83, "ai_confidence": 0.94, "status": "open",
         "recommended_action": "Restart edge gateway; validate replicator offset",
         "location": "Edge gateway EG-RIG7",
         "fix_velocity": 0.5, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 410_000,
         "category_name": "DT · Digital Transformation"},
        {"id": "DT-17", "name": "IoT gateway packet drops > 12%", "severity": 0.71, "ai_confidence": 0.88, "status": "investigating",
         "recommended_action": "Bump MQTT QoS to 2; re-flash gateway firmware",
         "location": "Gateway GW-12",
         "fix_velocity": 0.55, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 220_000,
         "category_name": "DT · Digital Transformation"},
        {"id": "DT-18", "name": "Digital Twin desynchronization on top drive", "severity": 0.86, "ai_confidence": 0.95, "status": "escalated",
         "recommended_action": "Force resync; verify OPC-UA bridge",
         "location": "Top drive TD-04 twin",
         "fix_velocity": 0.7, "cost_tolerance": 0.55, "operational_impact": 0.6, "estimated_usd_at_stake": 1_280_000,
         "category_name": "DT · Digital Transformation"},
        {"id": "DT-19", "name": "Data lake backpressure warning", "severity": 0.62, "ai_confidence": 0.83, "status": "monitoring",
         "recommended_action": "Spin up extra Kafka brokers; backfill queue",
         "location": "Data-fabric DL-03",
         "fix_velocity": 0.5, "cost_tolerance": 0.45, "operational_impact": 0.3, "estimated_usd_at_stake": 180_000,
         "category_name": "DT · Digital Transformation"},
        {"id": "DT-20", "name": "Mesh-network latency spike (segment M7-M9)", "severity": 0.74, "ai_confidence": 0.91, "status": "open",
         "recommended_action": "Recalibrate mesh routing weights; quarantine M8",
         "location": "Mesh segment M7-M9",
         "fix_velocity": 0.5, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 340_000,
         "category_name": "DT · Digital Transformation"},
        {"id": "DT-21", "name": "DCS API rate-limiting breach from historian", "severity": 0.69, "ai_confidence": 0.86, "status": "investigating",
         "recommended_action": "Throttle historian pull to 200 rpm; implement backoff",
         "location": "DCS API gateway DAPI-02",
         "fix_velocity": 0.5, "cost_tolerance": 0.45, "operational_impact": 0.4, "estimated_usd_at_stake": 280_000,
         "category_name": "DT · Digital Transformation"},
        {"id": "DT-22", "name": "SCADA read-fault on PLC 14 rack B", "severity": 0.78, "ai_confidence": 0.90, "status": "open",
         "recommended_action": "Replace analog input module; verify tag mapping",
         "location": "PLC-14 / Slot 7",
         "fix_velocity": 0.55, "cost_tolerance": 0.5, "operational_impact": 0.5, "estimated_usd_at_stake": 360_000,
         "category_name": "DT · Digital Transformation"},
        {"id": "DT-23", "name": "Edge model drift on pump anomaly classifier", "severity": 0.71, "ai_confidence": 0.89, "status": "monitoring",
         "recommended_action": "Trigger retrain on last 14 days; ship v3.4",
         "location": "Edge device E-04 / pump-anomaly",
         "fix_velocity": 0.55, "cost_tolerance": 0.4, "operational_impact": 0.3, "estimated_usd_at_stake": 220_000,
         "category_name": "DT · Digital Transformation"},
        {"id": "DT-24", "name": "Cable cybersecurity NCSC advisory not patched", "severity": 0.88, "ai_confidence": 0.97, "status": "escalated",
         "recommended_action": "Apply patch KB-219-AC within 6 hrs; rotate creds",
         "location": "Cybersec · ABB RTU560 firmware",
         "fix_velocity": 0.85, "cost_tolerance": 0.5, "operational_impact": 0.6, "estimated_usd_at_stake": 2_400_000,
         "category_name": "DT · Digital Transformation"},
        {"id": "DT-25", "name": "MLOps retrain pipeline stalled on registry auth", "severity": 0.74, "ai_confidence": 0.92, "status": "open",
         "recommended_action": "Refresh registry token; unblock 12 models in queue",
         "location": "MLOps · registry-auth-service",
         "fix_velocity": 0.5, "cost_tolerance": 0.45, "operational_impact": 0.4, "estimated_usd_at_stake": 290_000,
         "category_name": "DT · Digital Transformation"},
        {"id": "DT-26", "name": "Low-code RCA workflow throwing on safe-state eval", "severity": 0.66, "ai_confidence": 0.85, "status": "investigating",
         "recommended_action": "Patch operator-evals; regression-test 4 templates",
         "location": "Workflow engine WF-2",
         "fix_velocity": 0.5, "cost_tolerance": 0.4, "operational_impact": 0.3, "estimated_usd_at_stake": 150_000,
         "category_name": "DT · Digital Transformation"},
        {"id": "DT-27", "name": "Synthetic data generator drift vs. real telemetry", "severity": 0.59, "ai_confidence": 0.82, "status": "monitoring",
         "recommended_action": "Re-bias generator with new normalising constants",
         "location": "Synthetic data SD-04",
         "fix_velocity": 0.5, "cost_tolerance": 0.4, "operational_impact": 0.2, "estimated_usd_at_stake": 90_000,
         "category_name": "DT · Digital Transformation"},
        {"id": "DT-28", "name": "Edge scheduler starvation on Jetson Orin", "severity": 0.78, "ai_confidence": 0.91, "status": "open",
         "recommended_action": "Rebalance cgroup pinning; throttle ingest",
         "location": "Jetson cluster · JNX-2-04",
         "fix_velocity": 0.6, "cost_tolerance": 0.5, "operational_impact": 0.5, "estimated_usd_at_stake": 380_000,
         "category_name": "DT · Digital Transformation"},
        {"id": "DT-29", "name": "Vision inference drift on flare IR camera", "severity": 0.69, "ai_confidence": 0.87, "status": "monitoring",
         "recommended_action": "Recalibrate thermal baseline; collect 1k fresh frames",
         "location": "Flare IR cam · F-IR-2",
         "fix_velocity": 0.55, "cost_tolerance": 0.4, "operational_impact": 0.3, "estimated_usd_at_stake": 180_000,
         "category_name": "DT · Digital Transformation"},
        {"id": "DT-30", "name": "Edge agent can't reach central LLM gateway", "severity": 0.74, "ai_confidence": 0.90, "status": "open",
         "recommended_action": "Switch to regional gateway; verify mTLS chain",
         "location": "Edge agent EA-12",
         "fix_velocity": 0.55, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 240_000,
         "category_name": "DT · Digital Transformation"},
    ],
}

# Find OILGAS_PROBLEMS dict and extend each category
def find_block_end(start_idx, lines):
    depth, started = 0, False
    for i in range(start_idx, len(lines)):
        s = lines[i]
        for ch in s:
            if ch == '{':
                depth += 1; started = True
            elif ch == '}':
                depth -= 1
                if started and depth == 0:
                    return i
    return -1

lines = src.split('\n')
start_idx = -1
for i, l in enumerate(lines):
    if re.match(r'^OILGAS_PROBLEMS\s*[:=]', l):
        start_idx = i; break
if start_idx < 0:
    print('OILGAS_PROBLEMS not found at module level — abort')
    sys.exit(1)
end_idx = find_block_end(start_idx, lines)
print('OILGAS_PROBLEMS: lines', start_idx + 1, '..', end_idx + 1)

# Convert extra problems to indented JSON-like lines that match existing dict's body style (10 spaces indent)
EXTRA_LINES = []
for cat, items in EXTRA_PROBLEMS.items():
    cat_line = ' ' * 10 + f'"{cat}": ['
    EXTRA_LINES.append(cat_line)
    for p in items:
        EXTRA_LINES.append(' ' * 12 + '{')
        EXTRA_LINES.append(' ' * 14 + f'"id": "{p["id"]}",')
        EXTRA_LINES.append(' ' * 14 + f'"name": "{p["name"]}",')
        EXTRA_LINES.append(' ' * 14 + f'"severity": {p["severity"]},')
        EXTRA_LINES.append(' ' * 14 + f'"ai_confidence": {p["ai_confidence"]},')
        EXTRA_LINES.append(' ' * 14 + f'"status": "{p["status"]}",')
        EXTRA_LINES.append(' ' * 14 + f'"recommended_action": "{p["recommended_action"]}",')
        EXTRA_LINES.append(' ' * 14 + f'"location": "{p["location"]}",')
        EXTRA_LINES.append(' ' * 14 + f'"fix_velocity": {p["fix_velocity"]},')
        EXTRA_LINES.append(' ' * 14 + f'"cost_tolerance": {p["cost_tolerance"]},')
        EXTRA_LINES.append(' ' * 14 + f'"operational_impact": {p["operational_impact"]},')
        EXTRA_LINES.append(' ' * 14 + f'"estimated_usd_at_stake": {p["estimated_usd_at_stake"]},')
        EXTRA_LINES.append(' ' * 14 + f'"category_name": "{p["category_name"]}",')
        EXTRA_LINES.append(' ' * 12 + '},')
    EXTRA_LINES.append(' ' * 10 + '],')

# Insert before closing brace of OILGAS_PROBLEMS (replace the closing brace line)
new_lines = list(lines)
# Find the last meaningful line before the closing brace
# Insert the EXTRA_LINES just before the closing '}'
new_lines[end_idx:end_idx+1] = EXTRA_LINES + [lines[end_idx]]

# ─── 2) Append Mining endpoints at end of file ──────────────────────────
MINING_BLOCK = '''


# ─── MINING: Problem Solver (50 problems across 10 categories) ──────────────

MINING_PROBLEMS = {
    "EXT": [
        {"id": "MX-01", "name": "Pit-wall radar false negative (slope)", "severity": 0.91, "ai_confidence": 0.94, "status": "escalated",
         "recommended_action": "Recalibrate slope radar SR-204; send crew to safe zone", "location": "Open pit · north wall bench 5",
         "fix_velocity": 0.85, "cost_tolerance": 0.5, "operational_impact": 0.9, "estimated_usd_at_stake": 3_200_000,
         "category_name": "EXT · Extraction"},
        {"id": "MX-02", "name": "Shovel tooth wear above limit", "severity": 0.78, "ai_confidence": 0.9, "status": "open",
         "recommended_action": "Order tooth replacement kit TO-S45; rotate operator", "location": "Shovel SH-04",
         "fix_velocity": 0.7, "cost_tolerance": 0.55, "operational_impact": 0.55, "estimated_usd_at_stake": 880_000,
         "category_name": "EXT · Extraction"},
        {"id": "MX-03", "name": "Loading haul-truck dispatch dead-lock", "severity": 0.74, "ai_confidence": 0.85, "status": "open",
         "recommended_action": "Re-balance dispatch queue; clear FIFO lock", "location": "Dispatch system · DX-202",
         "fix_velocity": 0.55, "cost_tolerance": 0.45, "operational_impact": 0.6, "estimated_usd_at_stake": 420_000,
         "category_name": "EXT · Extraction"},
        {"id": "MX-04", "name": "Belt rip detection anomaly (delay)", "severity": 0.69, "ai_confidence": 0.86, "status": "investigating",
         "recommended_action": "Recalibrate rip sensor; pull conveyor offline", "location": "Conveyor C-103",
         "fix_velocity": 0.65, "cost_tolerance": 0.5, "operational_impact": 0.5, "estimated_usd_at_stake": 520_000,
         "category_name": "EXT · Extraction"},
        {"id": "MX-05", "name": "Geological model drift in ore-body shell", "severity": 0.66, "ai_confidence": 0.78, "status": "monitoring",
         "recommended_action": "Re-fit block model with last 22 blast samples", "location": "Block model BM-22 / Area 7",
         "fix_velocity": 0.5, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 380_000,
         "category_name": "EXT · Extraction"},
    ],
    "DRL": [
        {"id": "DR-01", "name": "Production blast pattern mis-aligned", "severity": 0.84, "ai_confidence": 0.92, "status": "open",
         "recommended_action": "Re-drill pattern B-7 with 0.4m offset", "location": "Pit 7 · bench 9",
         "fix_velocity": 0.6, "cost_tolerance": 0.5, "operational_impact": 0.7, "estimated_usd_at_stake": 1_200_000,
         "category_name": "DRL · Drilling/Blasting"},
        {"id": "DR-02", "name": "Detonator initiation timing drift", "severity": 0.79, "ai_confidence": 0.88, "status": "investigating",
         "recommended_action": "Recalibrate timing computer TC-2", "location": "Blast block B-7",
         "fix_velocity": 0.55, "cost_tolerance": 0.5, "operational_impact": 0.5, "estimated_usd_at_stake": 740_000,
         "category_name": "DRL · Drilling/Blasting"},
        {"id": "DR-03", "name": "Hole deviation above tolerance (2.8°)", "severity": 0.7, "ai_confidence": 0.83, "status": "open",
         "recommended_action": "Re-collar at offset X+1.2m; verify bit", "location": "Hole #14 on B-7",
         "fix_velocity": 0.5, "cost_tolerance": 0.5, "operational_impact": 0.5, "estimated_usd_at_stake": 280_000,
         "category_name": "DRL · Drilling/Blasting"},
        {"id": "DR-04", "name": "Explosive magazine humidity excursion", "severity": 0.74, "ai_confidence": 0.91, "status": "escalated",
         "recommended_action": "Pull magazines to alternate site; verify desiccant", "location": "Magazine MAG-1",
         "fix_velocity": 0.7, "cost_tolerance": 0.5, "operational_impact": 0.6, "estimated_usd_at_stake": 980_000,
         "category_name": "DRL · Drilling/Blasting"},
        {"id": "DR-05", "name": "Stemming plug quality drop", "severity": 0.46, "ai_confidence": 0.81, "status": "monitoring",
         "recommended_action": "Audit stemming crew; reject hole 18 stem", "location": "Hole #18 on B-7",
         "fix_velocity": 0.4, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 180_000,
         "category_name": "DRL · Drilling/Blasting"},
    ],
    "VEN": [
        {"id": "VN-01", "name": "Auxiliary fan failure (FAN-A02)", "severity": 0.86, "ai_confidence": 0.93, "status": "escalated",
         "recommended_action": "Switch to main fan + reduce crew exposure", "location": "FAN-A02 (underground)",
         "fix_velocity": 0.8, "cost_tolerance": 0.5, "operational_impact": 0.85, "estimated_usd_at_stake": 1_700_000,
         "category_name": "VEN · Ventilation"},
        {"id": "VN-02", "name": "Methane reading crossing 1.2% LEL", "severity": 0.92, "ai_confidence": 0.96, "status": "escalated",
         "recommended_action": "Evacuate section 12-N; verify sensor S-CH4-12", "location": "Section 12-N",
         "fix_velocity": 0.95, "cost_tolerance": 0.5, "operational_impact": 0.95, "estimated_usd_at_stake": 4_500_000,
         "category_name": "VEN · Ventilation"},
        {"id": "VN-03", "name": "Airflow regulator drift (>5% target)", "severity": 0.66, "ai_confidence": 0.82, "status": "open",
         "recommended_action": "Recalibrate regulator AFR-3", "location": "AFR-3 / ramp 5",
         "fix_velocity": 0.5, "cost_tolerance": 0.45, "operational_impact": 0.4, "estimated_usd_at_stake": 320_000,
         "category_name": "VEN · Ventilation"},
        {"id": "VN-04", "name": "Ventilation door auto-close failure", "severity": 0.71, "ai_confidence": 0.83, "status": "investigating",
         "recommended_action": "Service hydraulic actuator VDOOR-2B", "location": "VDOOR-2B (crosscut)",
         "fix_velocity": 0.55, "cost_tolerance": 0.45, "operational_impact": 0.4, "estimated_usd_at_stake": 240_000,
         "category_name": "VEN · Ventilation"},
        {"id": "VN-05", "name": "Ducting damage near ramp 7", "severity": 0.59, "ai_confidence": 0.79, "status": "open",
         "recommended_action": "Patch duct D-R7; arrange night-shift QC", "location": "Duct D-R7",
         "fix_velocity": 0.5, "cost_tolerance": 0.5, "operational_impact": 0.3, "estimated_usd_at_stake": 110_000,
         "category_name": "VEN · Ventilation"},
    ],
    "HAU": [
        {"id": "HT-01", "name": "Haul-truck HT-204 brake fade", "severity": 0.91, "ai_confidence": 0.95, "status": "escalated",
         "recommended_action": "Pull HT-204 from cycle; replace brake pads", "location": "Truck HT-204 / Ramp 4",
         "fix_velocity": 0.85, "cost_tolerance": 0.5, "operational_impact": 0.85, "estimated_usd_at_stake": 3_400_000,
         "category_name": "HAU · Haul-Truck"},
        {"id": "HT-02", "name": "Dumping cycle average escalated (+12% vs benchmark)", "severity": 0.79, "ai_confidence": 0.9, "status": "open",
         "recommended_action": "Audit dump-zone queueing; pre-stage spotter", "location": "Dump zone DZ-3",
         "fix_velocity": 0.6, "cost_tolerance": 0.5, "operational_impact": 0.5, "estimated_usd_at_stake": 880_000,
         "category_name": "HAU · Haul-Truck"},
        {"id": "HT-03", "name": "Payload variance > 8% across fleet", "severity": 0.74, "ai_confidence": 0.88, "status": "investigating",
         "recommended_action": "Recalibrate loadmonitor; sort truck by class", "location": "Load monitor LM-2",
         "fix_velocity": 0.55, "cost_tolerance": 0.45, "operational_impact": 0.5, "estimated_usd_at_stake": 740_000,
         "category_name": "HAU · Haul-Truck"},
        {"id": "HT-04", "name": "Tyre pressure low flag in HT-118", "severity": 0.44, "ai_confidence": 0.92, "status": "open",
         "recommended_action": "Top-up HT-118 rear tyres", "location": "Truck HT-118 / Bay 3",
         "fix_velocity": 0.45, "cost_tolerance": 0.5, "operational_impact": 0.2, "estimated_usd_at_stake": 90_000,
         "category_name": "HAU · Haul-Truck"},
        {"id": "HT-05", "name": "Dispatch agent drift (load-balancing metric)", "severity": 0.62, "ai_confidence": 0.81, "status": "monitoring",
         "recommended_action": "Switch agent to v2.4 with fallback weights", "location": "Dispatch agent DP-1",
         "fix_velocity": 0.55, "cost_tolerance": 0.45, "operational_impact": 0.4, "estimated_usd_at_stake": 280_000,
         "category_name": "HAU · Haul-Truck"},
    ],
    "MNT": [
        {"id": "MT-01", "name": "Crusher liner wear above 70%", "severity": 0.86, "ai_confidence": 0.93, "status": "open",
         "recommended_action": "Schedule liner swap within 7 days; cap feed rate", "location": "Primary crusher CR-1",
         "fix_velocity": 0.7, "cost_tolerance": 0.5, "operational_impact": 0.7, "estimated_usd_at_stake": 1_450_000,
         "category_name": "MNT · Maintenance"},
        {"id": "MT-02", "name": "Conveyor belt splice drift", "severity": 0.79, "ai_confidence": 0.9, "status": "investigating",
         "recommended_action": "Re-vulcanize splice C-204", "location": "Conveyor C-204 / Joint 12",
         "fix_velocity": 0.6, "cost_tolerance": 0.55, "operational_impact": 0.5, "estimated_usd_at_stake": 950_000,
         "category_name": "MNT · Maintenance"},
        {"id": "MT-03", "name": "Predictive model flagged pump P-22 failure in 36h", "severity": 0.91, "ai_confidence": 0.95, "status": "escalated",
         "recommended_action": "Schedule bearing replacement within 24h", "location": "Pump P-22",
         "fix_velocity": 0.85, "cost_tolerance": 0.55, "operational_impact": 0.85, "estimated_usd_at_stake": 2_700_000,
         "category_name": "MNT · Maintenance"},
        {"id": "MT-04", "name": "Lubrication interval overdue (wheel-loader WL-09)", "severity": 0.62, "ai_confidence": 0.84, "status": "open",
         "recommended_action": "Push lube task tonight; reset counter", "location": "WL-09",
         "fix_velocity": 0.45, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 240_000,
         "category_name": "MNT · Maintenance"},
        {"id": "MT-05", "name": "Vibration spike on SAG mill trunnion", "severity": 0.74, "ai_confidence": 0.92, "status": "open",
         "recommended_action": "Re-balance trunnion; inspect bearings", "location": "SAG mill #2 trunnion",
         "fix_velocity": 0.7, "cost_tolerance": 0.5, "operational_impact": 0.6, "estimated_usd_at_stake": 1_120_000,
         "category_name": "MNT · Maintenance"},
    ],
    "PRC": [
        {"id": "PP-01", "name": "Mill throughput drop -9% vs forecast", "severity": 0.84, "ai_confidence": 0.93, "status": "open",
         "recommended_action": "Rebalance SAG feed; optimize liner profile", "location": "Plant 4 · SAG-2",
         "fix_velocity": 0.7, "cost_tolerance": 0.55, "operational_impact": 0.6, "estimated_usd_at_stake": 1_840_000,
         "category_name": "PRC · Processing Plant"},
        {"id": "PP-02", "name": "Flotation recovery dip (Cu-Au concentrate)", "severity": 0.91, "ai_confidence": 0.95, "status": "escalated",
         "recommended_action": "Reagent audit; raise collector dosage", "location": "Float bank FB-3",
         "fix_velocity": 0.85, "cost_tolerance": 0.5, "operational_impact": 0.85, "estimated_usd_at_stake": 3_500_000,
         "category_name": "PRC · Processing Plant"},
        {"id": "PP-03", "name": "Tailings thickener overflow turbidity rising", "severity": 0.7, "ai_confidence": 0.86, "status": "investigating",
         "recommended_action": "Re-bed clarifier; increase flocculant", "location": "Thickener TH-1",
         "fix_velocity": 0.6, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 540_000,
         "category_name": "PRC · Processing Plant"},
        {"id": "PP-04", "name": "Slurry pump P-9 impeller cavitation", "severity": 0.66, "ai_confidence": 0.84, "status": "open",
         "recommended_action": "Replace impeller; verify suction head", "location": "Pump P-9",
         "fix_velocity": 0.6, "cost_tolerance": 0.5, "operational_impact": 0.5, "estimated_usd_at_stake": 360_000,
         "category_name": "PRC · Processing Plant"},
        {"id": "PP-05", "name": "Concentrate grade drift (-1.2% Cu)", "severity": 0.74, "ai_confidence": 0.88, "status": "investigating",
         "recommended_action": "Audit rougher-scavenger feed rates", "location": "Rougher circuit RC-1",
         "fix_velocity": 0.6, "cost_tolerance": 0.5, "operational_impact": 0.5, "estimated_usd_at_stake": 740_000,
         "category_name": "PRC · Processing Plant"},
    ],
    "GEO": [
        {"id": "GT-01", "name": "Tailings dam slope stability rating fell to 1.4", "severity": 0.94, "ai_confidence": 0.96, "status": "escalated",
         "recommended_action": "Reduce tailings deposition rate; survey cross-section D", "location": "Tailings impoundment TSF-3",
         "fix_velocity": 0.95, "cost_tolerance": 0.5, "operational_impact": 0.95, "estimated_usd_at_stake": 8_500_000,
         "category_name": "GEO · Geotech"},
        {"id": "GT-02", "name": "Open-pit microseismic event cluster (M0.4)", "severity": 0.79, "ai_confidence": 0.91, "status": "open",
         "recommended_action": "Pull equipment back 200m; re-scan", "location": "Pit 7 east wall",
         "fix_velocity": 0.7, "cost_tolerance": 0.5, "operational_impact": 0.7, "estimated_usd_at_stake": 1_400_000,
         "category_name": "GEO · Geotech"},
        {"id": "GT-03", "name": "Pore-pressure sensor drift", "severity": 0.66, "ai_confidence": 0.82, "status": "monitoring",
         "recommended_action": "Recalibrate piezometer PP-12", "location": "Piezometer PP-12",
         "fix_velocity": 0.55, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 220_000,
         "category_name": "GEO · Geotech"},
        {"id": "GT-04", "name": "Underground stope convergence +9 mm/day", "severity": 0.86, "ai_confidence": 0.93, "status": "escalated",
         "recommended_action": "Add rock-bolt pattern; tighten monitoring cadence", "location": "Stope 12-N",
         "fix_velocity": 0.85, "cost_tolerance": 0.5, "operational_impact": 0.85, "estimated_usd_at_stake": 2_650_000,
         "category_name": "GEO · Geotech"},
        {"id": "GT-05", "name": "Groundwater inflow above target at adit L4", "severity": 0.74, "ai_confidence": 0.88, "status": "investigating",
         "recommended_action": "Increase dewatering pump to 220 m³/hr", "location": "Adit L4",
         "fix_velocity": 0.65, "cost_tolerance": 0.5, "operational_impact": 0.6, "estimated_usd_at_stake": 1_120_000,
         "category_name": "GEO · Geotech"},
    ],
    "ESG": [
        {"id": "ES-01", "name": "Carbon scope-1 above monthly target by 12%", "severity": 0.74, "ai_confidence": 0.86, "status": "open",
         "recommended_action": "Audit haul-truck idle time; reroute fleet", "location": "Carbon registry CR-9",
         "fix_velocity": 0.7, "cost_tolerance": 0.5, "operational_impact": 0.5, "estimated_usd_at_stake": 940_000,
         "category_name": "ESG · ESG/Carbon"},
        {"id": "ES-02", "name": "Community water-quality complaint spike", "severity": 0.84, "ai_confidence": 0.92, "status": "escalated",
         "recommended_action": "Pull surface water samples; engage community liaison", "location": "Downstream village / creek",
         "fix_velocity": 0.85, "cost_tolerance": 0.5, "operational_impact": 0.85, "estimated_usd_at_stake": 3_200_000,
         "category_name": "ESG · ESG/Carbon"},
        {"id": "ES-03", "name": "Dust suppression compliance fail", "severity": 0.6, "ai_confidence": 0.79, "status": "monitoring",
         "recommended_action": "Replenish water-tanker schedule; audit misters", "location": "Haul road HR-2",
         "fix_velocity": 0.5, "cost_tolerance": 0.45, "operational_impact": 0.4, "estimated_usd_at_stake": 240_000,
         "category_name": "ESG · ESG/Carbon"},
        {"id": "ES-04", "name": "Tailings water-recycle ratio dipped", "severity": 0.74, "ai_confidence": 0.85, "status": "investigating",
         "recommended_action": "Service dewatering screens; balance pond", "location": "Recycle circuit RC-2",
         "fix_velocity": 0.65, "cost_tolerance": 0.5, "operational_impact": 0.5, "estimated_usd_at_stake": 460_000,
         "category_name": "ESG · ESG/Carbon"},
        {"id": "ES-05", "name": "Biodiversity offset cert expired (migratory bird)", "severity": 0.69, "ai_confidence": 0.86, "status": "open",
         "recommended_action": "Renew offset cert within 5 days", "location": "Concession zone C-N",
         "fix_velocity": 0.5, "cost_tolerance": 0.45, "operational_impact": 0.4, "estimated_usd_at_stake": 380_000,
         "category_name": "ESG · ESG/Carbon"},
    ],
    "EQP": [
        {"id": "EQ-01", "name": "Conveyor belt tracking drift", "severity": 0.69, "ai_confidence": 0.85, "status": "open",
         "recommended_action": "Adjust belt-tracker BV-104", "location": "Conveyor C-104",
         "fix_velocity": 0.55, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 220_000,
         "category_name": "EQP · Equipment/Conveyor"},
        {"id": "EQ-02", "name": "Pump P-22 cavitation noise", "severity": 0.74, "ai_confidence": 0.88, "status": "investigating",
         "recommended_action": "Verify suction head; replace impeller", "location": "Pump P-22",
         "fix_velocity": 0.55, "cost_tolerance": 0.5, "operational_impact": 0.5, "estimated_usd_at_stake": 480_000,
         "category_name": "EQP · Equipment/Conveyor"},
        {"id": "EQ-03", "name": "Cyclone feed pressure out of band", "severity": 0.66, "ai_confidence": 0.84, "status": "monitoring",
         "recommended_action": "Recalibrate feed regulator", "location": "Cyclone CY-3",
         "fix_velocity": 0.55, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 280_000,
         "category_name": "EQP · Equipment/Conveyor"},
        {"id": "EQ-04", "name": "SAG mill liner cracked", "severity": 0.91, "ai_confidence": 0.95, "status": "escalated",
         "recommended_action": "Schedule liner replacement in 48h", "location": "SAG mill #1",
         "fix_velocity": 0.85, "cost_tolerance": 0.5, "operational_impact": 0.85, "estimated_usd_at_stake": 2_900_000,
         "category_name": "EQP · Equipment/Conveyor"},
        {"id": "EQ-05", "name": "Stacker conveyor angle drift", "severity": 0.55, "ai_confidence": 0.79, "status": "open",
         "recommended_action": "Reset angle sensor; recalibrate PI loop", "location": "Stacker SC-1",
         "fix_velocity": 0.5, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 110_000,
         "category_name": "EQP · Equipment/Conveyor"},
    ],
    "TAI": [
        {"id": "TL-01", "name": "Tailings line N pinch (12% flow loss)", "severity": 0.86, "ai_confidence": 0.93, "status": "escalated",
         "recommended_action": "Clear line N at joint 8; install additional spigot", "location": "Tailings line N",
         "fix_velocity": 0.85, "cost_tolerance": 0.5, "operational_impact": 0.85, "estimated_usd_at_stake": 2_100_000,
         "category_name": "TAI · Tailings"},
        {"id": "TL-02", "name": "Piezometer reading float on dam L3", "severity": 0.71, "ai_confidence": 0.85, "status": "open",
         "recommended_action": "Run manual reading; replace transducer", "location": "Piezometer L3",
         "fix_velocity": 0.55, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 240_000,
         "category_name": "TAI · Tailings"},
        {"id": "TL-03", "name": "Beach angle decreased to 1.8° (target 2.5°)", "severity": 0.79, "ai_confidence": 0.88, "status": "investigating",
         "recommended_action": "Spigot cycle adjustment; raise upstream pond", "location": "TSF-2 beach",
         "fix_velocity": 0.7, "cost_tolerance": 0.5, "operational_impact": 0.6, "estimated_usd_at_stake": 1_400_000,
         "category_name": "TAI · Tailings"},
        {"id": "TL-04", "name": "Return water pH drift to 9.4", "severity": 0.66, "ai_confidence": 0.83, "status": "monitoring",
         "recommended_action": "Audit lime feed; verify coagulant", "location": "Return-water circuit RWC",
         "fix_velocity": 0.6, "cost_tolerance": 0.5, "operational_impact": 0.4, "estimated_usd_at_stake": 320_000,
         "category_name": "TAI · Tailings"},
        {"id": "TL-05", "name": "Spigot #4 wear threshold exceeded", "severity": 0.6, "ai_confidence": 0.81, "status": "open",
         "recommended_action": "Swap spigot during next planned cycle", "location": "Spigot #4",
         "fix_velocity": 0.5, "cost_tolerance": 0.5, "operational_impact": 0.3, "estimated_usd_at_stake": 140_000,
         "category_name": "TAI · Tailings"},
    ],
}

@router.get("/api/v1/tech/mining/problems/stats")
async def mining_problems_stats():
    total = sum(len(items) for items in MINING_PROBLEMS.values())
    critical = sum(1 for items in MINING_PROBLEMS.values() for p in items if p["severity"] >= 0.85)
    open_n = sum(1 for items in MINING_PROBLEMS.values() for p in items if p["status"] in ("open","investigating","monitoring","escalated"))
    escalated = sum(1 for items in MINING_PROBLEMS.values() for p in items if p["status"] == "escalated")
    avg_sev = round(sum(p["severity"] for items in MINING_PROBLEMS.values() for p in items) / total, 3)
    avg_ai = round(sum(p["ai_confidence"] for items in MINING_PROBLEMS.values() for p in items) / total, 3)
    by_category = {cat: {"total": len(v), "critical": sum(1 for p in v if p["severity"] >= 0.85)}
                   for cat, v in MINING_PROBLEMS.items()}
    return {"status": "success", "endpoint": "/api/v1/tech/mining/problems/stats",
            "result": {"total_problems": total, "critical": critical, "open": open_n, "escalated": escalated,
                       "avg_severity": avg_sev, "avg_ai_confidence": avg_ai, "by_category": by_category,
                       "agent_uptime_pct": 99.85, "sla_breaches_24h": 0,
                       "timestamp": datetime.now().isoformat()}}

class MiningListRequest(BaseModel):
    category: Optional[str] = None
    status: Optional[str] = None
    page: int = 1
    limit: int = 60

@router.post("/api/v1/tech/mining/problems/list")
async def mining_problems_list(req: MiningListRequest):
    all_problems = []
    for cat, items in MINING_PROBLEMS.items():
        for p in items:
            all_problems.append({**p, "category_id": cat})
    if req.category:
        all_problems = [p for p in all_problems if p["category_id"] == req.category]
    if req.status:
        all_problems = [p for p in all_problems if p["status"] == req.status]
    start = (req.page - 1) * req.limit
    page_items = all_problems[start:start + req.limit]
    return {"status": "success", "endpoint": "/api/v1/tech/mining/problems/list",
            "result": {"problems": page_items, "total": len(all_problems),
                       "page": req.page, "limit": req.limit,
                       "timestamp": datetime.now().isoformat()}}

class MiningSimulateRequest(BaseModel):
    problem_id: str
    fix_velocity: float = 0.5
    cost_tolerance: float = 0.5
    operational_impact: float = 0.5

@router.post("/api/v1/tech/mining/problems/simulate")
async def mining_problems_simulate(req: MiningSimulateRequest):
    base_sev = 0.7
    for items in MINING_PROBLEMS.values():
        for p in items:
            if p["id"] == req.problem_id:
                base_sev = p["severity"]
                break
    rul_gain = round((req.fix_velocity * 0.45 + (1 - req.cost_tolerance) * 0.2 + (1 - req.operational_impact) * 0.35) * 100, 1)
    cost_usd = int(80000 * (1 - req.cost_tolerance * 0.5) + base_sev * 250000)
    downtime = round((1 - req.fix_velocity) * 24 + req.operational_impact * 6, 1)
    risk_drop = round(req.fix_velocity * 0.55 + (1 - req.operational_impact) * 0.2 + (1 - req.cost_tolerance) * 0.25, 3) * 100
    success = max(0.4, min(0.99, req.fix_velocity * 0.5 + (1 - req.cost_tolerance) * 0.2 + (1 - req.operational_impact) * 0.3))
    return {"status": "success", "endpoint": "/api/v1/tech/mining/problems/simulate",
            "result": {"problem_id": req.problem_id,
                       "predicted": {"rul_gain_pct": rul_gain, "cost_usd": cost_usd,
                                      "downtime_hr": downtime, "risk_drop_pct": round(risk_drop, 1),
                                      "production_recovery_tonnes": int(2200 * req.fix_velocity * (1 - req.operational_impact * 0.5)),
                                      "success_probability": round(success, 3)},
                       "scenarios": [{"name": "Fast & Cheap", "v": 0.85, "c": 0.2, "o": 0.5, "score": round(0.6 + req.fix_velocity * 0.3, 2)},
                                     {"name": "Best Practice", "v": 0.5, "c": 0.5, "o": 0.3, "score": round(0.78 + req.fix_velocity * 0.1, 2)},
                                     {"name": "Heavy Repair", "v": 0.25, "c": 0.85, "o": 0.15, "score": round(0.88 - req.cost_tolerance * 0.1, 2)}],
                       "timestamp": datetime.now().isoformat()}}

class MiningActionRequest(BaseModel):
    problem_id: str
    action: str  # investigate | resolve | escalate
    notes: str = ""

@router.post("/api/v1/tech/mining/problems/action")
async def mining_problems_action(req: MiningActionRequest):
    return {"status": "success", "endpoint": "/api/v1/tech/mining/problems/action",
            "result": {"problem_id": req.problem_id, "acknowledged": True,
                       "new_status": "investigating" if req.action == "investigate" else
                                      "resolved" if req.action == "resolve" else "escalated",
                       "agent_swarm_engaged": True, "swarm_size": 5,
                       "ttl_min": 30 if req.action == "escalate" else 90,
                       "notes": req.notes, "timestamp": datetime.now().isoformat()}}
'''

new_lines.append(MINING_BLOCK)

# Verify import works
open(path, 'w', encoding='utf-8').write('\n'.join(new_lines))
print('Wrote file. New size:', len('\n'.join(new_lines)))

# Verify import succeeds
print('=== VERIFY IMPORT ===')
import subprocess
try:
    r = subprocess.run(
        ['python', '-X', 'utf8', '-c',
         '''
import sys
sys.stdout.reconfigure(encoding="utf-8")
from core_tech import OILGAS_PROBLEMS, MINING_PROBLEMS
print("OILGAS:", sum(len(v) for v in OILGAS_PROBLEMS.values()), "/ categories:", len(OILGAS_PROBLEMS))
for k, v in OILGAS_PROBLEMS.items():
    print(f"  {k}: {len(v)}")
print("MINING:", sum(len(v) for v in MINING_PROBLEMS.values()), "/ categories:", len(MINING_PROBLEMS))
for k, v in MINING_PROBLEMS.items():
    print(f"  {k}: {len(v)}")
'''],
        capture_output=True, text=True, timeout=30, cwd='.')
    print('exit:', r.returncode)
    print('stdout tail:', r.stdout[-1000:])
    if r.returncode != 0:
        print('stderr tail:', r.stderr[-1500:])
except Exception as e:
    print('error:', e)
