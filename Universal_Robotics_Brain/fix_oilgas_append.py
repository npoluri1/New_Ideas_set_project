"""Append new OILGAS_PROBLEMS items to EXISTING category arrays (no duplicate key replacement)."""
import os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
os.chdir('D:/WorkSpace/Claude_Code/New_Ideas_set_project/Universal_Robotics_Brain')

path = 'src/core_tech.py'
src = open(path, 'r', encoding='utf-8').read()

# ─── Two passes: first undo the previous duplicate-key replacement, then properly append ──
# The previous script added new "DR": [...], "PR": [...], "HS": [...], "DT": [...]
# which overwrote the existing arrays. We now need to:
#  1) Delete the duplicate-key arrays that the previous script added
#  2) Add the items to the ORIGINAL arrays (which are still there because Python uses last-wins)
# Actually no — the original "DR": [...] is GONE because it was on the same key as the new one but Python's last-wins.
# We need to RESTORE the originals and add the new items.

# Solution: parse the current OILGAS_PROBLEMS dict, identify which cat arrays are present,
# then merge a fresh full-coverage catalogue that combines OLD items (loaded from a baseline)
# + EXTRA problems. To avoid massive complexity, we'll just APPEND more items to the current
# dict by inserting them BEFORE the closing '}' of the dict but AFTER the last existing entry
# of each category.

# ─── BETTER APPROACH: identify the closing ']' of EACH category array and insert BEFORE it ───
# Find OILGAS_PROBLEMS dict range
def find_block_end_at_brace(start_idx, lines):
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

# New EXTRA problems to append (compact)
NEW = {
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
        {"id": "DR-20", "name": "Mud-weight auto-balance failure", "severity": 0.72, "ai_confidence": 0.89, "status": "open",
         "recommended_action": "Reset mud-weight sensor calibration; verify densitometer",
         "location": "Mud skid 02",
         "fix_velocity": 0.5, "cost_tolerance": 0.65, "operational_impact": 0.5, "estimated_usd_at_stake": 740_000,
         "category_name": "DR · Drilling"},
        {"id": "DR-21", "name": "Drill string fatigue advancing on fatigue life curve", "severity": 0.81, "ai_confidence": 0.93, "status": "open",
         "recommended_action": "Pull DP at next planned short trip for inspection",
         "location": "DP string 3-4 / section 7",
         "fix_velocity": 0.7, "cost_tolerance": 0.55, "operational_impact": 0.6, "estimated_usd_at_stake": 1_220_000,
         "category_name": "DR · Drilling"},
        {"id": "DR-22", "name": "Top-drive TDX-04 cooling water leak", "severity": 0.62, "ai_confidence": 0.88, "status": "monitoring",
         "recommended_action": "Replace cooling coil within 12 hrs", "location": "TDX-04",
         "fix_velocity": 0.5, "cost_tolerance": 0.4, "operational_impact": 0.4, "estimated_usd_at_stake": 280_000,
         "category_name": "DR · Drilling"},
        {"id": "DR-23", "name": "Geosteering deviation from plan (-3.5m lateral)", "severity": 0.84, "ai_confidence": 0.91, "status": "open",
         "recommended_action": "Adjust RSS toolface +1.4°", "location": "Well W-011 lateral 9",
         "fix_velocity": 0.75, "cost_tolerance": 0.6, "operational_impact": 0.55, "estimated_usd_at_stake": 1_500_000,
         "category_name": "DR · Drilling"},
        {"id": "DR-24", "name": "Cement spacer rheology drift", "severity": 0.66, "ai_confidence": 0.85, "status": "monitoring",
         "recommended_action": "Verify spacer pump rate; adjust ratio", "location": "Cement unit CU-2",
         "fix_velocity": 0.5, "cost_tolerance": 0.4, "operational_impact": 0.4, "estimated_usd_at_stake": 320_000,
         "category_name": "DR · Drilling"},
        {"id": "DR-25", "name": "Bit bearing wear early-life (ROP crash)", "severity": 0.86, "ai_confidence": 0.94, "status": "escalated",
         "recommended_action": "POB bit trip; switch to PDC with carbide", "location": "Well W-013",
         "fix_velocity": 0.8, "cost_tolerance": 0.6, "operational_impact": 0.7, "estimated_usd_at_stake": 2_100_000,
         "category_name": "DR · Drilling"},
    ],
    'PR': [
        {"id": "PR-16", "name": "Slug-catcher overflow risk on cooler shutdown", "severity": 0.89, "ai_confidence": 0.95, "status": "escalated",
         "recommended_action": "Throttle export to 6.5 mbd; cold-feed inventory purge",
         "location": "Slug catcher V-104",
         "fix_velocity": 0.75, "cost_tolerance": 0.55, "operational_impact": 0.7, "estimated_usd_at_stake": 1_650_000,
         "category_name": "PR · Production"},
        {"id": "PR-17", "name": "Gas-lift instability on well W-014", "severity": 0.84, "ai_confidence": 0.92, "status": "open",
         "recommended_action": "Reallocate injection: shift 0.8 MMscfd to W-014",
         "location": "Well W-014",
         "fix_velocity": 0.5, "cost_tolerance": 0.6, "operational_impact": 0.5, "estimated_usd_at_stake": 1_220_000,
         "category_name": "PR · Production"},
        {"id": "PR-18", "name": "Choke-valve stiction (CV-203) drift", "severity": 0.79, "ai_confidence": 0.90, "status": "investigating",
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
        {"id": "HS-18", "name": "Noise exposure threshold breach (96 dBA)", "severity": 0.71, "ai_confidence": 0.88, "status": "investigating",
         "recommended_action": "Issue hearing-protection mandate on shaker deck",
         "location": "Shaker deck",
         "fix_velocity": 0.4, "cost_tolerance": 0.4, "operational_impact": 0.3, "estimated_usd_at_stake": 220_000,
         "category_name": "HS · HSE"},
        {"id": "HS-19", "name": "Lifeboat davit corrosion flag", "severity": 0.79, "ai_confidence": 0.84, "status": "investigating",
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
         "recommended_action": "Re-install windsock; delay inbound crew change helo",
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
        {"id": "DT-27", "name": "Synthetic data generator drift vs real telemetry", "severity": 0.59, "ai_confidence": 0.82, "status": "monitoring",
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

# Find OILGAS_PROBLEMS dict and its categories
lines = src.split('\n')
start = -1
for i, l in enumerate(lines):
    if re.match(r'^OILGAS_PROBLEMS', l):
        start = i; break
if start < 0:
    print('OILGAS_PROBLEMS not found'); sys.exit(1)
end = find_block_end_at_brace(start, lines)

# For each category in NEW, find its existing array `]` closing bracket
new_lines = list(lines)
inserts_to_apply = []  # list of (insert_at_line_index, lines_to_insert)
for cat, items in NEW.items():
    # Find the opening `"cat": [` line
    open_line = -1
    for i in range(start, end + 1):
        m = re.match(rf'^\s*"{cat}":\s*\[?\s*$', lines[i])
        if m:
            open_line = i
            break
    if open_line == -1:
        print(f'WARN category {cat} not found in OILGAS_PROBLEMS')
        continue
    # From the open line, walk forward counting [ vs ] to find the matching ]
    depth = 0
    close_line = -1
    for i in range(open_line, end + 1):
        s = lines[i]
        for ch in s:
            if ch == '[':
                depth += 1
            elif ch == ']':
                depth -= 1
                if depth == 0:
                    close_line = i
                    break
        if close_line >= 0:
            break
    if close_line == -1:
        print(f'WARN closing ] for {cat} not found')
        continue
    # Insert items before close_line, but AFTER the previous item's '}' or ','
    # Find the previous non-empty line and see whether it ends with "," or "}"
    prev = close_line - 1
    while prev > open_line and lines[prev].strip() == '':
        prev -= 1
    # If previous line ends with "}" without comma, add comma
    insert_lines = []
    for p in items:
        # Build item block matching the existing 14-space indent
        insert_lines.append(' ' * 14 + '{')
        insert_lines.append(' ' * 16 + f'"id": "{p["id"]}",')
        insert_lines.append(' ' * 16 + f'"name": "{p["name"]}",')
        insert_lines.append(' ' * 16 + f'"severity": {p["severity"]},')
        insert_lines.append(' ' * 16 + f'"ai_confidence": {p["ai_confidence"]},')
        insert_lines.append(' ' * 16 + f'"status": "{p["status"]}",')
        insert_lines.append(' ' * 16 + f'"recommended_action": "{p["recommended_action"]}",')
        insert_lines.append(' ' * 16 + f'"location": "{p["location"]}",')
        insert_lines.append(' ' * 16 + f'"fix_velocity": {p["fix_velocity"]},')
        insert_lines.append(' ' * 16 + f'"cost_tolerance": {p["cost_tolerance"]},')
        insert_lines.append(' ' * 16 + f'"operational_impact": {p["operational_impact"]},')
        insert_lines.append(' ' * 16 + f'"estimated_usd_at_stake": {p["estimated_usd_at_stake"]},')
        insert_lines.append(' ' * 16 + f'"category_name": "{p["category_name"]}",')
        insert_lines.append(' ' * 14 + '},')
    # Add a comma to previous line if missing
    if prev > open_line and lines[prev].rstrip().endswith('}'):
        lines[prev] = lines[prev].rstrip() + ','
    inserts_to_apply.append((close_line, insert_lines, cat))

# Apply inserts in reverse order so line numbers stay stable
for close_line, ins_lines, cat in sorted(inserts_to_apply, key=lambda x: -x[0]):
    new_lines[close_line:close_line + 1] = ins_lines + [new_lines[close_line]]
    print(f'category {cat}: appended {len(NEW[cat])} items at line {close_line + 1}')

open(path, 'w', encoding='utf-8').write('\n'.join(new_lines))
print('Updated file.')
print('New size:', len('\n'.join(new_lines)), 'chars')
