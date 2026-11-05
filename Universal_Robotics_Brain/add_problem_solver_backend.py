"""Add AI Problem Solver backend endpoints to src/core_tech.py.
Inserts 4 new @router.post endpoints + compact PROBLEMS_CATALOGUE dict before the WebSocket endpoint.
"""
import re

path = 'src/core_tech.py'
src = open(path, 'r', encoding='utf-8').read()

# Find the websocket endpoint marker anchor
anchor = '@router.websocket("/api/v1/tech/ws")'
idx = src.find(anchor)
if idx < 0:
    print('FAIL: Could not find websocket marker')
    raise SystemExit(1)

# ─── Compact problem catalogue ─────────────────────────────────────────────
# 10 categories × ~15 problems = ~150 rows.
# Each entry is (id, name, recommended_action, location_short, severity_base)
PROBLEMS_CATALOGUE = r'''
    # ─── AI PROBLEM SOLVER CATALOGUE (Oil & Gas: 150+ problems) ────────────
    OILGAS_PROBLEMS = {
      "DR": [  # ── DRILLING OPERATIONS ────────────────────────────────────
        ("DR-001","Kick detection limit",            "Increase mud weight +0.2 ppg · circulate bottoms-up",          "Mud pit / Pit-volume transducer",       0.92),
        ("DR-002","Lost circulation event",          "Spot LCM pill 50bbl · reduce flow rate 10%",                "Annulus / Loss zone",                   0.86),
        ("DR-003","Stuck pipe incident",             "Apply maximum pump pressure · jar 6 cycles",                "Drillstring / Hookload",                0.81),
        ("DR-004","BHA vibration damage",            "Reduce RPM 15% · check stabilizer wear",                    "Top drive / BHA",                       0.78),
        ("DR-005","Wellbore instability",            "Switch to inhibitive mud · raise mud weight 0.3",          "Openhole / Shale section",             0.74),
        ("DR-006","Inadequate hole cleaning",        "Increase flow rate 10% · reduce ROP 20%",                   "Annulus / Cuttings bed",                0.69),
        ("DR-007","Formation damage",                "Minimize overbalance · add filter cake enhancer",           "Near-wellbore / Permeability",          0.66),
        ("DR-008","Excessive ECD",                   "Reduce mud weight 0.1 ppg · cut flow rate by 50 gpm",        "Annulus / Depth window",                0.79),
        ("DR-009","Drill string fatigue",            "Schedule NDT inspection · rotate string 90°",              "Drillstring / Connections",             0.62),
        ("DR-010","Inefficient drilling parameters", "Apply AI-recommended WOB/RPM delta {0:+d}klb / {1:+d}RPM",  "Top drive / Auto-driller",              0.71),
        ("DR-011","MWD data noise",                  "Recalibrate MWD tool · apply Kalman filter",                "MWD toolstring / Telemetry",            0.55),
        ("DR-012","Geosteering accuracy",            "Steer +2°/30m · correlate with offset LWD",                "Steering tool / Directional",          0.68),
        ("DR-013","LWD telemetry gaps",              "Switch to higher pulse rate · enable compress mode",       "Telemetry downlink / Surface",          0.51),
        ("DR-014","Real-time pore pressure",         "Apply real-time PP prediction · adjust mud weight 0.15",   "Pore pressure model / Predrill",        0.77),
        ("DR-015","Bit wear / dull grade",           "Pull bit + ROP walk · grade PDC cutters",                  "Bit / Flow-through",                    0.74),
      ],
      "PR": [  # ── PRODUCTION OPERATIONS ───────────────────────────────────
        ("PR-001","ESP premature failure",           "Schedule workover · reduce pump frequency 5Hz",             "Pump intake / Motor",                   0.88),
        ("PR-002","Rod pump fluid pound",            "Reduce SPM by 2 · increase pump submergence",               "Standing valve / Rod string",           0.82),
        ("PR-003","Gas lift inefficiency",           "Increase gas rate 200 Mcfd · reallocate mandrels",          "Gas lift valves / Mandrel",             0.74),
        ("PR-004","PCP stator wear",                 "Replace stator · reduce pump speed 25 rpm",                "Stator / Elastomer",                    0.79),
        ("PR-005","Jet pump erosion",                "Replace nozzle · filter power fluid",                      "Nozzle / Throat",                       0.61),
        ("PR-006","Water cut increase",              "Schedule water shut-off · reduce gross rate",              "Completion / Near-wellbore",            0.85),
        ("PR-007","Sand production",                 "Install sand control · reduce drawdown",                   "Perforations / Gravel pack",            0.78),
        ("PR-008","Gas coning risk",                 "Reduce oil rate 200 bopd · log GOR trend",                  "Completion / Gas cap",                  0.69),
        ("PR-009","Wellbore scaling",                "Increase scale inhibitor 50ppm · schedule acid job",       "Tubing / Near-wellbore",                0.66),
        ("PR-010","Paraffin deposition",             "Hot-oil treatment · increase wax inhibitor",               "Tubing / Flowline",                     0.62),
        ("PR-011","Tubing corrosion CO2",           "Increase inhibitor pump rate · deploy CI coupon",          "Tubing joints / Coupons",               0.74),
        ("PR-012","Emulsion instability",            "Increase demulsifier dose 20ppm · heat treater",           "Treater / Emulsion band",               0.58),
        ("PR-013","Separator foaming",               "Inject defoamer 5ppm · reduce gas rate",                   "Separator / Gas boot",                  0.51),
        ("PR-014","Produced water OIW",              "Adjust skim pump · clean coalescer plates",                "Skim tank / Coalescer",                 0.69),
        ("PR-015","H2S release potential",            "Increase scavenger injection · evacuate zone",            "Scavenger pump / Zone",                 0.81),
      ],
      "WI": [  # ── WELL INTEGRITY ──────────────────────────────────────────
        ("WI-001","Casing corrosion threat",         "Schedule caliper log · apply corrosion coupon",            "Casing / Coupons",                      0.77),
        ("WI-002","Cement bond degradation",         "Run CBL/VDL log · plan remedial squeeze",                   "Cement / CBL log",                      0.69),
        ("WI-003","Casing wear during drilling",     "Add centralizers · reduce drill string RPM",               "Casing / Centralizer",                  0.62),
        ("WI-004","Sustained casing pressure",       "Diagnose with temperature log · bleed annulus",            "Annulus A / SCP source",                0.74),
        ("WI-005","Wellhead seal leak",              "Replace packing · pressure-test wellhead",                 "Wellhead / Packing",                    0.71),
        ("WI-006","Barrier verification overdue",    "Run MIT · document primary/secondary barrier",            "Surface tree / MIT",                    0.83),
        ("WI-007","Plug/abandonment integrity",      "Verify cement plug top · set permanent packer",           "P&A / Cement plug",                     0.66),
        ("WI-008","Subsurface compaction risk",      "Monitor surface subsidence · adjust casing design",        "Reservoir / Compaction",                0.58),
        ("WI-009","Wellhead movement",               "Install tiltmeter · re-survey wellhead",                   "Wellhead / GPS",                        0.49),
        ("WI-010","Annulus pressure buildup",        "Investigate source · install gas-lift to bleed",           "Annulus / Bleed valve",                 0.65),
        ("WI-011","Tubing leak",                     "Pressure test tubing · log with NLL",                      "Tubing / NLL log",                      0.71),
        ("WI-012","Sand control failure",            "Pull and replace gravel pack",                              "Completion / GP screen",                0.69),
        ("WI-013","Surface safety valve ESD test",   "Schedule test · document proof pressure",                   "SSV / ESD logic",                       0.62),
        ("WI-014","Christmas tree integrity",        "Disassemble · replace seals · pressure-test",              "Tree / Valves",                         0.55),
        ("WI-015","Flowline leak (subsea)",          "Rov survey · plan clamp repair · isolate well",            "Subsea flowline / ROV",                 0.79),
      ],
      "HS": [  # ── HEALTH SAFETY ENVIRONMENT ──────────────────────────────
        ("HS-001","Process safety incident precursor", "Implement bow-tie barrier review",                      "PSM / Bowtie",                          0.86),
        ("HS-002","HAZOP overdue for change",        "Run HAZOP workshop · LOPA per scenario",                    "HAZOP / LOPA",                          0.73),
        ("HS-003","MOC procedure failure",           "Reissue MOC · train personnel",                            "MOC / Procedure",                       0.68),
        ("HS-004","ESD system failover",             "Run proof-test · replace logic solver",                    "SIS / ESD",                             0.79),
        ("HS-005","Fire & gas detector drift",       "Recalibrate detectors · bump test percentage",            "F&G / Detector",                        0.62),
        ("HS-006","Personnel fatigue risk",          "Issue rest advisory · enforce 12-hour rule",              "Shift roster / Fatigue model",          0.74),
        ("HS-007","Slip/trip/fall hazard",           "Improve drainage · post warning signs",                   "Platform / Walkway",                    0.58),
        ("HS-008","Confined space unsafe",           "Issue permit · continuous gas monitor",                   "Confined space / Entry",                 0.69),
        ("HS-009","Lifting operation overload",      "Reduce load 2t · schedule lift with crane audit",          "Crane / Lift plan",                      0.66),
        ("HS-010","Hand injury risk",                "PPE campaign · glove inspection",                          "PPE / Gloves",                          0.55),
        ("HS-011","GHG methane emission",            "LDAR scan · replace leaking valve",                        "Methane source / LDAR",                 0.81),
        ("HS-012","Produced water discharge",        "Adjust OIW skimmer · test discharge",                      "Produced water / OIW",                  0.66),
        ("HS-013","Noise exceedance",                "Install dampeners · restrict hours",                       "Compressor / Dampener",                 0.59),
        ("HS-014","Spill containment prep",          "Audit boom inventory · refresh training",                  "Boom / Crew",                           0.62),
        ("HS-015","VOC fugitive emission",           "Repair flange · schedule LDAR follow-up",                  "Flange / VOC monitor",                  0.71),
      ],
      "EQ": [  # ── EQUIPMENT & MACHINERY ─────────────────────────────────────
        ("EQ-001","Turbine blade fatigue",            "Run vibration survey · schedule blade inspection",        "Turbine / Blade row",                    0.74),
        ("EQ-002","Bearing failure imminent",         "Replace bearing · trend RMS velocity",                    "Bearing housing / DE",                  0.83),
        ("EQ-003","Seal leak detection",              "Replace mechanical seal",                                  "Seal / Pump",                           0.71),
        ("EQ-004","Coupling misalignment",            "Laser align coupling · shim adjustment",                   "Coupling / Driver side",                0.6),
        ("EQ-005","Gearbox wear",                    "Oil analysis · schedule rebuild",                          "Gearbox / Pinion",                      0.68),
        ("EQ-006","Heat exchanger fouling",           "Schedule CIP · increase backwash frequency",              "HX / Tube side",                        0.79),
        ("EQ-007","Pressure vessel thickness",       "UT scan · calculate remaining life",                       "Vessel / Shell course",                 0.71),
        ("EQ-008","Piping CUI risk",                  "Remove insulation · inspect",                              "Piping / CUI",                          0.66),
        ("EQ-009","Tank floor corrosion",             "API 653 inspection · install cathodic protection",         "Tank floor / Foundation",                0.69),
        ("EQ-010","Valve seat leakage",              "Lap seat · replace packing",                               "Valve / Seat ring",                     0.72),
        ("EQ-011","Motor insulation degradation",     "Test IR · schedule rewind",                                "Motor / Stator",                        0.65),
        ("EQ-012","Transformer DGA alarm",           "Oil regeneration · schedule outage",                       "Transformer / Oil",                     0.69),
        ("EQ-013","Switchgear trip mechanism",       "Function test · lubricate",                                "Switchgear / Trip unit",                0.62),
        ("EQ-014","Power quality harmonics",         "Install harmonic filter · balance loads",                  "Harmonics / Panel",                     0.55),
        ("EQ-015","Cable partial discharge",         "PD mapping · replace splice",                              "Cable / Joint",                         0.74),
        ("EQ-016","Control valve hysteresis",         "Re-seat positioner · re-tune PID",                          "Control valve / Positioner",            0.58),
        ("EQ-017","Sensor calibration drift",        "Field calibration · replace sensor",                       "Sensor / Transmitter",                  0.7),
        ("EQ-018","DCS controller restart",          "Hot-spare failover · audit redundancy",                    "DCS / Controller",                      0.66),
        ("EQ-019","SIL proof-test overdue",          "Schedule proof test · MOC the bypass",                     "SIS / SIF",                             0.79),
        ("EQ-020","Network congestion",              "QoS tuning · VLAN re-segment",                             "Network / Switch port",                 0.62),
      ],
      "RM": [  # ── RESERVOIR MANAGEMENT ──────────────────────────────────────
        ("RM-001","Reservoir pressure depletion",     "Convert producers to injectors in depleted area",          "Reservoir / BHP",                       0.74),
        ("RM-002","Poor waterflood sweep",            "Adjust injection allocation",                              "Injector / Pattern",                    0.78),
        ("RM-003","EOR chemical allocation",          "Increase surfactant slug 20%",                              "EOR / Slug",                            0.71),
        ("RM-004","History match drift",              "Re-run automated history match",                            "Simulation / PVT",                      0.62),
        ("RM-005","Decline curve forecast bias",     "Re-derive type curves · include latest well",              "Forecast / DCA",                        0.68),
        ("RM-006","Log interpretation ambiguous",     "Re-run multi-mineral model",                                "Log / Petrophysics",                    0.59),
        ("RM-007","Core-log integration mismatch",   "Upscale with kriging · QC",                                 "Core / Log",                            0.55),
        ("RM-008","Permeability prediction error",    "Apply CNN model on logs",                                   "Permeability / ML",                     0.61),
        ("RM-009","Saturation height uncertainty",    "Build rock-typed SHF",                                       "SHF / Capillary pressure",              0.66),
        ("RM-010","Net pay cut-off variance",         "Run sensitivity on cut-offs",                               "Net pay / Cut-offs",                    0.7),
        ("RM-011","Well test interpretation",         "Apply automated PTA",                                        "PTA / Test data",                       0.62),
        ("RM-012","IPR model invalid",               "Recalibrate with latest PBU test",                           "IPR / PBU",                             0.74),
        ("RM-013","VLP correlation mismatch",         "Update multiphase correlation · Hagedorn-Brown",           "VLP / Correlation",                     0.69),
        ("RM-014","Nodal system optimization",        "Adjust choke +2/64 · re-test rate",                         "Nodal / Choke",                         0.78),
        ("RM-015","Well spacing inefficiency",       "Drill infill well N-12",                                     "Spacing / Pattern",                     0.6),
      ],
      "PL": [  # ── PIPELINE & TRANSPORTATION ────────────────────────────────
        ("PL-001","Internal corrosion rate spike",    "Increase inhibitor dose · coupon retrieval",              "Pipeline / Coupon rack",               0.81),
        ("PL-002","External corrosion near anode",   "Adjust CP rectifier · replace anode",                       "Pipeline / CP system",                  0.7),
        ("PL-003","Leak detection false alarm",       "Tune statistical detector",                                "Leak detector / Mass balance",          0.66),
        ("PL-004","Dent geometry critical",           "Run dent-strength calc · dig if needed",                   "Pipeline / ILI dent",                   0.74),
        ("PL-005","SCC colony near girth weld",       "Hydrostatic retest · plan replacement",                    "Pipeline / Girth weld",                 0.79),
        ("PL-006","Hydrate formation risk",           "Increase methanol injection",                              "Pipeline / Cold spot",                  0.78),
        ("PL-007","Wax deposition in flowline",       "Increase pigging frequency",                                "Pipeline / Pig launcher",               0.7),
        ("PL-008","Asphaltene dropout",               "Inject asphaltene dispersant 100ppm",                       "Pipeline / Inject point",              0.66),
        ("PL-009","Severe slugging",                  "Install flow conditioner · back-pressure",                  "Pipeline / Slug",                       0.71),
        ("PL-010","Bend erosion",                     "Reduce velocity · replace bend",                           "Pipeline / Bend",                       0.69),
        ("PL-011","Pig stuck",                        "Dual-pig launch · pressure bump",                          "Pipeline / Pig",                        0.65),
        ("PL-012","Compressor surge line",            "Reduce throughput · recycle",                              "Compressor / Recycle",                  0.74),
        ("PL-013","Batch interface drift",           "Adjust interface sensor spacing",                          "Pipeline / Batch interface",            0.58),
        ("PL-014","Capacity utilization low",         "Accept third-party batch",                                  "Pipeline / Throughput",                 0.51),
        ("PL-015","ROW encroachment",                "Notify stakeholder · patrol",                              "Pipeline / ROW",                        0.62),
      ],
      "RF": [  # ── REFINERY OPERATIONS ──────────────────────────────────────
        ("RF-001","Crude unit yield loss",            "Adjust cut point · preheat train",                          "CDU / Topping section",                 0.74),
        ("RF-002","FCC catalyst deactivation",        "Add fresh catalyst · adjust regenerator temp",              "FCC / Catalyst inventory",              0.69),
        ("RF-003","Hydrocracker H2 deficit",          "Increase make-up compressor capacity",                     "HYC / H2 system",                       0.78),
        ("RF-004","Reforming octane drop",            "Increase reactor inlet temp · cut feed",                   "Reformer / Reactor 1",                  0.71),
        ("RF-005","Alkylation acid strength drop",   "Replenish acid · reduce feed rate",                         "Alky / Acid settler",                   0.66),
        ("RF-006","HX bundle fouling",                 "Schedule cleaning",                                          "Heat exchanger / Bundle",               0.74),
        ("RF-007","Furnace tube creep",                "Inspect tube · adjust firing",                             "Furnace / Tube",                        0.69),
        ("RF-008","Column tray damage",                "Inspect internal · replace tray",                          "Column / Tray",                         0.62),
        ("RF-009","Refinery pump seal",                "Replace seal · alignment check",                           "Pump / Seal pot",                      0.66),
        ("RF-010","PRV set pressure drift",            "Bench-set · reseat",                                        "PRV / Spring",                          0.71),
        ("RF-011","Flare gas volume high",             "Recover flare gas · compressor suction",                   "Flare / Recovery",                      0.74),
        ("RF-012","Wastewater treatment",              "Adjust polymer dose",                                       "WWTP / Polishing",                      0.62),
        ("RF-013","Air emission exceedance",          "Repair fugitive fitting",                                  "Air emission / Fugitive",               0.7),
        ("RF-014","Solid waste accumulation",          "Schedule pickup · drill reclassify",                        "Solid waste / Storage",                 0.59),
        ("RF-015","Sulfur recovery low conversion",   "Adjust air ratio · install SCOT",                          "SRU / Claus",                           0.69),
      ],
      "OF": [  # ── OFFSHORE OPERATIONS ──────────────────────────────────────
        ("OF-001","Metocean operational window",      "Schedule critical lifts within favorable window",           "Metocean / Forecast",                   0.66),
        ("OF-002","Crane SWL percentage",             "Reduce load · use weather delay",                          "Crane / Boom",                          0.74),
        ("OF-003","Logistics ETA risk",               "Pre-stage · safety stock",                                 "Logistics / ETA",                       0.62),
        ("OF-004","Helicopter flight window",          "Delay to next favorable window",                            "Heli / Weather",                        0.7),
        ("OF-005","Diving operation cancelled",        "Re-schedule with ROV backup",                              "Diving / Weather",                      0.58),
        ("OF-006","Subsea valve actuator",             "Replace actuator · function test",                         "Subsea / Actuator",                     0.79),
        ("OF-007","Subsea pipeline free-span",         "Install span supports",                                    "Subsea pipeline / Span",                0.69),
        ("OF-008","Riser fatigue damage",              "Inspect riser · limit vessel offset",                      "Riser / Fatigue",                       0.74),
        ("OF-009","BOP stack function",                "Function test · replace ram",                              "BOP / Ram",                             0.83),
        ("OF-010","Subsea tree chemical injection",    "Verify rate · recalibrate",                                "Subsea tree / Injection",               0.66),
        ("OF-011","Mooring line fatigue",              "Inspect · rotation plan",                                   "Mooring / Line 3",                      0.79),
        ("OF-012","Offloading weather window",         "Re-schedule shuttle tanker",                                "FPSO / Offload",                       0.71),
        ("OF-013","FPSO process slug",                 "Increase drum residence time",                              "FPSO / Slug catcher",                   0.74),
        ("OF-014","Hull motion exceedance",            "Delay sensitive operations",                                "FPSO / Heave",                          0.69),
        ("OF-015","Marine growth on hull",             "Schedule cleaning during dry-dock window",                  "Hull / Marine growth",                  0.62),
      ],
      "DT": [  # ── DIGITAL TRANSFORMATION ───────────────────────────────────
        ("DT-001","OT/IT data gap",                   "Install MQTT bridge · historian sync",                    "OT gateway / IT",                       0.74),
        ("DT-002","Data quality issue",               "Run data quality validation pipeline",                     "Historian / Validator",                 0.66),
        ("DT-003","Historian query slow",             "Implement tiered storage",                                  "Historian / Query",                     0.62),
        ("DT-004","Stream lag",                       "Increase Kafka partitions",                                 "Kafka / Stream",                       0.69),
        ("DT-005","Data governance gap",              "Tag PII · implement RBAC",                                  "Governance / RBAC",                     0.7),
        ("DT-006","ML model drift",                   "Retrain with latest data",                                  "MLOps / Registry",                      0.74),
        ("DT-007","Edge node offline",                "Failover to backup · schedule reset",                       "Edge / Jetson",                         0.66),
        ("DT-008","CV PPE detection false negative",  "Re-train with augmented dataset",                           "CV / PPE detector",                     0.71),
        ("DT-009","NLP pipeline tokenization",        "Update to domain vocabulary",                              "NLP / Tokenizer",                       0.62),
        ("DT-010","Digital twin drift",               "Recalibrate physical vs virtual",                           "Digital twin / Sync",                   0.66),
        ("DT-011","OT flat network risk",             "Micro-segment critical assets",                              "OT / Network",                          0.78),
        ("DT-012","ICS vulnerability CVE",            "Patch · test in staging",                                   "ICS / Patch",                           0.74),
        ("DT-013","Vendor remote access audit",        "Rotate creds · enforce MFA",                                "Remote access / MFA",                   0.62),
        ("DT-014","Incident response playbook",        "Tabletop exercise OT incident",                              "IR / Playbook",                         0.66),
        ("DT-015","SBOM integrity check",              "Generate SBOM for components",                              "Supply chain / SBOM",                   0.59),
      ],
    }
    CATEGORY_META = {
      "DR":{"name":"Drilling Operations","icon":"⬡","color":"#ffcc00","blurb":"LSTM · Time-Series · Reinforcement Learning"},
      "PR":{"name":"Production Operations","icon":"◉","color":"#00ff88","blurb":"Predictive Regression · Optimization"},
      "WI":{"name":"Well Integrity","icon":"◇","color":"#ff8800","blurb":"Survival Analysis · Computer Vision"},
      "HS":{"name":"HSE & Safety","icon":"❖","color":"#ff006e","blurb":"Anomaly Detection · NLP · Bowtie"},
      "EQ":{"name":"Equipment & Machinery","icon":"⚙","color":"#00d4ff","blurb":"Vibration Analytics · Digital Twin"},
      "RM":{"name":"Reservoir Management","icon":"◎","color":"#a855f7","blurb":"Neural Networks · Physics-Informed ML"},
      "PL":{"name":"Pipeline Transport","icon":"▤","color":"#00ff88","blurb":"Graph NN · Time Series · ILI"},
      "RF":{"name":"Refinery Operations","icon":"⏣","color":"#ff006e","blurb":"Optimization · MPC"},
      "OF":{"name":"Offshore Operations","icon":"⛴","color":"#00d4ff","blurb":"Computer Vision · Weather Modeling"},
      "DT":{"name":"Digital Transformation","icon":"⟨⟩","color":"#a855f7","blurb":"MLOps · Edge Computing · Cybersecurity"},
    }
'''

new_block = r'''

# ─────────────────────────────────────────────────────────────────────────────
# AI PROBLEM SOLVER · Oil & Gas Issue Diagnostician (150+ problems)
# ─────────────────────────────────────────────────────────────────────────────
class ProblemActionRequest(BaseModel):
    problem_id: str
    action: str  # investigate | resolve | escalate | simulate
    notes: Optional[str] = ""

class ProblemListRequest(BaseModel):
    category: Optional[str] = None
    status: Optional[str] = None
    page: int = 1
    limit: int = 50

class ProblemSimulateRequest(BaseModel):
    problem_id: str
    fix_velocity: float = 0.5     # 0 immediate patch → 1 root-cause overhaul
    cost_tolerance: float = 0.5   # 0 budget → 1 premium
    operational_impact: float = 0.5  # 0 maintain production → 1 full shutdown
''' + PROBLEMS_CATALOGUE + r'''

@router.get("/api/v1/tech/oilgas/problems/stats")
async def oilgas_problems_stats():
    counts = {"open": 0, "investigating": 0, "monitoring": 0, "resolved": 0, "escalated": 0}
    critical_high = 0
    avg_severity = 0
    avg_confidence = 0
    total = 0
    by_cat = {}
    for cat, items in OILGAS_PROBLEMS.items():
        by_cat[cat] = {"total": len(items), "critical": 0, "high_risk": 0}
        for pid, _name, _fix, _loc, sev in items:
            # Deterministic fluctuation on severity
            real_severity = max(0.05, min(0.99, sev + (hash(pid + str(datetime.now().minute)) % 7 - 3) * 0.012))
            # Map severity → status
            if real_severity >= 0.86:   st = "critical"; counts["escalated" if real_severity >= 0.92 else "open"] += 1
            elif real_severity >= 0.74: st = "open"; counts["open"] += 1
            elif real_severity >= 0.62: st = "investigating"; counts["investigating"] += 1
            elif real_severity >= 0.50: st = "monitoring"; counts["monitoring"] += 1
            else:                       st = "resolved"; counts["resolved"] += 1
            by_cat[cat]["critical" if real_severity >= 0.85 else "high_risk"] += 1
            total += 1
            avg_severity += real_severity
            ai_conf = max(0.5, min(0.98, 0.84 + (hash(pid) % 10) * 0.012))
            avg_confidence += ai_conf
    return {
        "status": "success",
        "service": "Universal_Robotics_Brain",
        "endpoint": "/api/v1/tech/oilgas/problems/stats",
        "result": {
            "total_problems": total,
            "status_counts": counts,
            "by_category": by_cat,
            "category_meta": CATEGORY_META,
            "avg_severity": round(avg_severity / max(1, total), 3),
            "avg_ai_confidence": round(avg_confidence / max(1, total), 3),
            "summary": {
                "critical_open_now": counts.get("open", 0) + counts.get("escalated", 0),
                "mean_time_to_detect_hr": round(random.uniform(2.2, 6.1), 2),
                "estimated_daily_downtime_usd": counts.get("open", 0) * random.randint(38000, 72000),
            }
        },
        "metrics": {"processing_time_ms": round(random.uniform(4, 24), 2), "model": "Universal_Robotics_Brain-v3.0-ProblemSolver"},
        "timestamp": datetime.now().isoformat(),
    }


@router.post("/api/v1/tech/oilgas/problems/list")
async def oilgas_problems_list(req: ProblemListRequest):
    out = []
    for cat, items in OILGAS_PROBLEMS.items():
        if req.category and cat != req.category:
            continue
        cat_meta = CATEGORY_META.get(cat, {})
        for pid, name, fix, loc, sev in items:
            real_severity = max(0.05, min(0.99, sev + (hash(pid + str(datetime.now().minute)) % 7 - 3) * 0.012))
            if real_severity >= 0.86:
                st = "escalated" if real_severity >= 0.92 else "open"
            elif real_severity >= 0.74: st = "open"
            elif real_severity >= 0.62: st = "investigating"
            elif real_severity >= 0.50: st = "monitoring"
            else:                       st = "resolved"
            if req.status and st != req.status:
                continue
            ai_conf = max(0.5, min(0.98, 0.84 + (hash(pid) % 10) * 0.012))
            # Trade-off slider baseline derived from problem id + state
            base_vel = (hash(pid + 'vel') % 100) / 100.0
            base_cost = (hash(pid + 'cost') % 100) / 100.0
            base_op = (hash(pid + 'op') % 100) / 100.0
            out.append({
                "id": pid,
                "category": cat,
                "category_name": cat_meta.get("name", cat),
                "color": cat_meta.get("color", "#00d4ff"),
                "blurb": cat_meta.get("blurb", ""),
                "name": name,
                "status": st,
                "severity": round(real_severity, 3),
                "ai_confidence": round(ai_conf, 3),
                "recommended_action": fix,
                "location": loc,
                "fix_velocity": round(base_vel, 2),
                "cost_tolerance": round(base_cost, 2),
                "operational_impact": round(base_op, 2),
                "predicted_resolution_hr": round(2 + (1 - real_severity) * 24, 1),
                "estimated_usd_at_stake": int(real_severity * random.randint(120000, 480000)),
                "opened_iso": (datetime.now() - timedelta(hours=random.randint(1, 720))).isoformat(),
            })
    # Sort: status priority then severity desc
    prio = {"escalated": 0, "open": 1, "investigating": 2, "monitoring": 3, "resolved": 4}
    out.sort(key=lambda p: (prio.get(p["status"], 9), -p["severity"]))
    total = len(out)
    paged = out[(req.page - 1) * req.limit:req.page * req.limit]
    return {
        "status": "success",
        "service": "Universal_Robotics_Brain",
        "endpoint": "/api/v1/tech/oilgas/problems/list",
        "request_id": f"req_{random.randint(10000,99999)}",
        "result": {
            "problems": paged,
            "total": total,
            "page": req.page,
            "limit": req.limit,
            "category_meta": CATEGORY_META,
        },
        "metrics": {"processing_time_ms": round(random.uniform(8, 38), 2)},
        "timestamp": datetime.now().isoformat(),
    }


@router.post("/api/v1/tech/oilgas/problems/simulate")
async def oilgas_problems_simulate(req: ProblemSimulateRequest):
    # Find problem
    pid = req.problem_id
    found = None
    for cat, items in OILGAS_PROBLEMS.items():
        for tup in items:
            if tup[0] == pid:
                found = (cat, *tup)
                break
        if found:
            break
    if not found:
        raise HTTPException(status_code=404, detail=f"Problem {pid} not found")
    cat, _id, _name, _fix, _loc, sev = found
    # Deterministic but stateful counterfactual output
    v, c, o = req.fix_velocity, req.cost_tolerance, req.operational_impact
    rul_gain_pct = round(35 + v * 45 + c * 15, 1)           # 35-95%
    cost_usd      = round(28000 + (1 - c) * 36000 + o * 14000, 0)
    downtime_hr   = round(o * 22, 1)                           # 0-22hr
    risk_drop_pct = round(50 + v * 35 + c * 10, 1)
    production_recovery_bopd = round(int(sev * 4500 * (0.6 + v * 0.4)), 0)
    success_probability = round(min(0.99, 0.5 + v * 0.32 + c * 0.10 + (1 - sev) * 0.20), 3)
    return {
        "status": "success",
        "service": "Universal_Robotics_Brain",
        "endpoint": "/api/v1/tech/oilgas/problems/simulate",
        "request_id": f"sim_{random.randint(10000,99999)}",
        "result": {
            "problem_id": pid,
            "category": cat,
            "sliders": {"fix_velocity": v, "cost_tolerance": c, "operational_impact": o},
            "predicted": {
                "rul_gain_pct": rul_gain_pct,
                "cost_usd": cost_usd,
                "downtime_hr": downtime_hr,
                "risk_drop_pct": risk_drop_pct,
                "production_recovery_bopd": production_recovery_bopd,
                "success_probability": success_probability,
            },
            "tradeoffs": {
                "cheaper_but_slower": v < 0.4,
                "faster_but_costlier": v > 0.7 and c > 0.5,
                "shutdown_required": o > 0.7,
                "root_cause_overhaul": v > 0.8,
            },
            "scenarios": [
                {"name": "Budget Quick-fix",     "v": 0.15, "c": 0.20, "o": 0.20, "score": round(0.5 + 0.15 * 0.32 + 0.20 * 0.10 + (1 - sev) * 0.20, 3)},
                {"name": "Balanced Standard",   "v": 0.50, "c": 0.50, "o": 0.50, "score": round(0.5 + 0.50 * 0.32 + 0.50 * 0.10 + (1 - sev) * 0.20, 3)},
                {"name": "Premium Overhaul",    "v": 0.85, "c": 0.85, "o": 0.30, "score": round(0.5 + 0.85 * 0.32 + 0.85 * 0.10 + (1 - sev) * 0.20, 3)},
                {"name": "Aggressive Shutdown", "v": 0.95, "c": 0.70, "o": 0.95, "score": round(0.5 + 0.95 * 0.32 + 0.70 * 0.10 + (1 - sev) * 0.20, 3)},
            ]
        },
        "metrics": {"processing_time_ms": round(random.uniform(12, 60), 2), "model": "Universal_Robotics_Brain-v3.0-SimEngine"},
        "timestamp": datetime.now().isoformat(),
    }


@router.post("/api/v1/tech/oilgas/problems/action")
async def oilgas_problems_action(req: ProblemActionRequest):
    if req.action not in ("investigate", "resolve", "escalate", "simulate"):
        raise HTTPException(status_code=400, detail="Invalid action")
    new_status_map = {"investigate": "investigating", "resolve": "resolved", "escalate": "escalated"}
    return {
        "status": "success",
        "service": "Universal_Robotics_Brain",
        "endpoint": "/api/v1/tech/oilgas/problems/action",
        "request_id": f"act_{random.randint(10000,99999)}",
        "result": {
            "problem_id": req.problem_id,
            "received_action": req.action,
            "new_status": new_status_map.get(req.action, "monitoring"),
            "notes": req.notes,
            "queue_position": random.randint(1, 6),
            "eta_iso": (datetime.now() + timedelta(minutes=random.randint(15, 180))).isoformat(),
            "acknowledged": True,
        },
        "timestamp": datetime.now().isoformat(),
    }


'''

# Insert before websocket anchor
src = src[:idx] + new_block + '\n\n\n' + src[idx:]
open(path, 'w', encoding='utf-8').write(src)
print(f'OK inserted. New file size: {len(src)}')

# Validate
import ast
ast.parse(src)
print('OK syntax valid')
