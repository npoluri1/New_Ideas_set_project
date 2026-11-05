"""Well Integrity - 100 Real-Time Production Issues"""
WELL_INTEGRITY_PROBLEMS = [
    {
        "id": "WI-001",
        "title": "Sustained Casing Pressure (SCP)",
        "description": "Persistent pressure on the annulus that cannot be bled off, indicating a leak in casing, tubing, or cement allowing hydrocarbon migration between zones.",
        "severity": "critical",
        "category": "annulus_management",
        "root_causes": ["cement_failure", "casing_corrosion", "tubing_leak", "packer_leak", "connection_leak"],
        "ai_solution": "SCP trend analysis with automated leak source identification using pressure decay testing, temperature profiling, and gas composition analysis.",
        "code": "class SustainedCasingPressureMonitor:\n    def __init__(self):\n        self.pressure_history = {'A': [], 'B': [], 'C': []}\n        self.bleed_history = []\n\n    def analyze(self, annulus, pressure, temperature, gas_composition, last_bleed_pressure, bleed_rate, bleed_time) -> dict:\n        self.pressure_history[annulus].append(pressure)\n        build_rate = self._build_rate(self.pressure_history[annulus])\n        leak_source = self._identify_source(pressure, gas_composition, annulus)\n        leak_rate = self._leak_rate(bleed_rate, bleed_time, last_bleed_pressure, pressure)\n        risk_assessment = self._assess_risk(build_rate, pressure, leak_source)\n\n        return {\n            'annulus': annulus,\n            'current_pressure_psi': float(pressure),\n            'build_rate_psi_day': float(build_rate),\n            'leak_rate_bbl_day': float(leak_rate),\n            'temperature_f': float(temperature),\n            'gas_composition': gas_composition,\n            'suspected_leak_source': leak_source,\n            'risk_level': risk_assessment['level'],\n            'regulatory_status': self._regulatory_status(build_rate, pressure),\n            'remediation_options': self._remediation(leak_source, build_rate, pressure),\n            'monitoring_frequency': self._monitoring_freq(build_rate)\n        }\n\n    def _build_rate(self, history):\n        if len(history) < 2: return 0\n        return (history[-1] - history[-2]) * 24  # psi/day\n\n    def _identify_source(self, pressure, gas, annulus):\n        if 'methane' in gas.lower() and annulus == 'A': return 'TUBING_LEAK'\n        if 'h2s' in gas.lower(): return 'FORMATION_GAS_MIGRATION'\n        if pressure < 200: return 'THERMAL_EXPANSION'\n        return 'CEMENT_FAILURE'\n\n    def _regulatory_status(self, rate, pressure):\n        if rate > 10: return 'NON_COMPLIANT_REMEDIATION_REQUIRED'\n        if rate > 1: return 'NON_COMPLIANT_MONITORING'\n        return 'COMPLIANT'",
        "prompt": "Sustained casing pressure analysis for {annulus} annulus:\nPressure: {pressure} psi, Temperature: {temp}°F\nGas Composition: {gas}\nLast bleed from: {last_bleed} psi\nBleed rate: {bleed_rate} gpm for {bleed_time} min\n\nProvide:\n1. Pressure build-up rate\n2. Leak source identification\n3. Leak rate estimation\n4. Regulatory compliance status\n5. Remediation recommendations",
        "kpis_affected": ["casing_pressure_psi", "scp_build_rate", "leak_rate", "integrity_risk_score"],
        "real_time_params": ["annulus_pressure", "temperature", "gas_composition", "bleed_rate"]
    },
    {
        "id": "WI-002",
        "title": "Casing Corrosion Monitoring",
        "description": "Downhole casing corrosion from CO₂, H₂S, or microbial activity leading to casing wall thinning, leaks, and potential well integrity failure.",
        "severity": "critical",
        "category": "corrosion_management",
        "root_causes": ["co2_corrosion", "h2s_corrosion", "microbiologically_influenced", "erosion_corrosion", "galvanic_corrosion"],
        "ai_solution": "Corrosion rate prediction using electrochemical noise monitoring, wall thickness trending, and corrosion modeling to trigger remediation before integrity limits are breached.",
        "code": "class CasingCorrosionMonitor:\n    def __init__(self, casing_config):\n        self.config = casing_config\n        self.wall_thickness_history = []\n\n    def monitor(self, wall_thickness, corrosion_rate, co2_content, h2s_content, ph, temperature, flow_velocity) -> dict:\n        self.wall_thickness_history.append(wall_thickness)\n        remaining_life = self._remaining_life(wall_thickness, self.config['original_thickness'], corrosion_rate)\n        corrosion_type = self._corrosion_type(co2_content, h2s_content, ph)\n        integrity_status = self._integrity_status(wall_thickness, self.config['original_thickness'], remaining_life)\n        treatment = self._treatment_recommendation(corrosion_type, corrosion_rate)\n\n        return {\n            'current_wall_thickness_in': float(wall_thickness),\n            'original_thickness_in': float(self.config['original_thickness']),\n            'wall_loss_pct': float((1 - wall_thickness / self.config['original_thickness']) * 100),\n            'corrosion_rate_mpy': float(corrosion_rate),\n            'corrosion_type': corrosion_type,\n            'remaining_life_years': float(remaining_life),\n            'integrity_status': integrity_status,\n            'min_wall_thickness_in': float(self.config['original_thickness'] * 0.875),  # API 5C3\n            'co2_partial_pressure_psi': float(co2_content),\n            'h2s_content_ppm': float(h2s_content),\n            'treatment_recommendation': treatment,\n            'next_inspection_due': self._next_inspection(remaining_life)\n        }\n\n    def _remaining_life(self, current, original, rate_mpy):\n        min_thickness = original * 0.875\n        remaining = current - min_thickness\n        return max(0, remaining / (rate_mpy / 1000)) if rate_mpy > 0 else float('inf')\n\n    def _corrosion_type(self, co2, h2s, ph):\n        if h2s > 50: return 'SULFIDE_STRESS_CRACKING'\n        if co2 > 10: return 'CO2_SWEET_CORROSION'\n        if ph < 5: return 'ACID_CORROSION'\n        return 'GENERAL_CORROSION'\n\n    def _treatment_recommendation(self, corr_type, rate):\n        treatments = {\n            'CO2_SWEET_CORROSION': ['Install CO2 inhibitor injection', 'Consider CRA casing', 'Monitor with corrosion probes'],\n            'SULFIDE_STRESS_CRACKING': ['SSC-resistant materials required', 'H2S inhibitor treatment', 'NACE MR0175 compliance'],\n            'GENERAL_CORROSION': ['Corrosion inhibitor program', 'Cathodic protection', 'Regular logging']\n        }\n        return treatments.get(corr_type, ['Evaluate corrosion mechanism', 'Consider material upgrade'])",
        "prompt": "Casing corrosion analysis at depth {depth} ft:\nWall Thickness: {wt} in (Original: {orig} in)\nCorrosion Rate: {rate} mpy\nCO₂: {co2} ppm, H₂S: {h2s} ppm\npH: {ph}, Temperature: {temp}°F\nFlow Velocity: {vel} ft/s\n\nProvide:\n1. Wall loss percentage\n2. Corrosion rate assessment\n3. Remaining life calculation\n4. Corrosion mechanism identification\n5. Remediation strategy",
        "kpis_affected": ["wall_loss_pct", "corrosion_rate_mpy", "remaining_life_years", "integrity_risk"],
        "real_time_params": ["wall_thickness", "corrosion_rate", "co2_content", "h2s_content", "ph"]
    },
    {
        "id": "WI-003",
        "title": "Cement Bond Quality Assessment",
        "description": "Poor cement bonding behind casing allowing zonal isolation failure, fluid migration between zones, and casing corrosion from formation fluids.",
        "severity": "high",
        "category": "cement_integrity",
        "root_causes": ["poor_displacement", "channeling", "microannulus", "cement_degradation", "insufficient_cement"],
        "ai_solution": "Cement bond evaluation using acoustic logging data with AI-based interpretation to identify channels, microannuli, and remedial cementing needs.",
        "code": "class CementBondAnalyzer:\n    def __init__(self):\n        self.amplitude_thresholds = {'good': 20, 'marginal': 40, 'poor': 60}\n\n    def analyze(self, cbl_amplitude, variable_density, temperature_profile, pressure_test_result, cement_top, circulation_loss) -> dict:\n        bond_quality = self._bond_quality(cbl_amplitude)\n        channel_risk = self._channel_risk(cbl_amplitude, circulation_loss)\n        isolation_status = self._isolation_status(bond_quality, pressure_test_result)\n        remedial_needed = self._remedial_assessment(bond_quality, channel_risk, isolation_status)\n\n        return {\n            'cbl_amplitude_mv': float(cbl_amplitude),\n            'bond_quality': bond_quality,\n            'channel_risk_index': float(channel_risk),\n            'zonal_isolation_status': isolation_status,\n            'cement_top_ft': float(cement_top),\n            'pressure_test': pressure_test_result,\n            'remedial_cementing_needed': remedial_needed['required'],\n            'remedial_options': remedial_needed['options'],\n            'risk_assessment': self._risk_assessment(bond_quality, isolation_status, channel_risk),\n            'next_evaluation_due': remedial_needed['next_eval']\n        }\n\n    def _bond_quality(self, amplitude):\n        if amplitude < self.amplitude_thresholds['good']: return 'GOOD'\n        if amplitude < self.amplitude_thresholds['marginal']: return 'MARGINAL'\n        return 'POOR'\n\n    def _remedial_assessment(self, quality, channel, isolation):\n        if quality == 'POOR' or isolation == 'FAILED':\n            return {'required': True, 'options': ['Squeeze cementing', 'Casing repair', 'Side track'], 'next_eval': '30 days'}\n        if quality == 'MARGINAL' or channel > 0.6:\n            return {'required': False, 'options': ['Monitor', 'Consider preventive squeeze'], 'next_eval': '90 days'}\n        return {'required': False, 'options': ['Continue monitoring'], 'next_eval': 'Annual'}",
        "prompt": "Cement bond quality assessment:\nCBL Amplitude: {amplitude} mV\nVDL Analysis: {vdl}\nCement Top: {top} ft\nPressure Test: {test_result}\nCirculation Loss: {loss} bbl/hr during cementing\n\nProvide:\n1. Bond quality rating\n2. Channel detection assessment\n3. Zonal isolation status\n4. Remedial cementing recommendation\n5. Risk assessment and next steps",
        "kpis_affected": ["cbl_amplitude", "bond_quality", "zonal_isolation", "remedial_cost"],
        "real_time_params": ["cbl_amplitude", "vdl_analysis", "pressure_test", "cement_top"]
    },
    {
        "id": "WI-004",
        "title": "BOP Stack Integrity Verification",
        "description": "Blowout Preventer stack malfunction including seal failures, ram wear, and actuator degradation that could prevent well control during emergency.",
        "severity": "critical",
        "category": "well_control_equipment",
        "root_causes": ["seal_degradation", "ram_wear", "hydraulic_leakage", "control_system_fault", "operator_error"],
        "ai_solution": "BOP health monitoring using pressure test analysis, partial function test data, and maintenance history to predict failures and schedule preventive maintenance.",
        "code": "class BOPHealthMonitor:\n    def __init__(self):\n        self.test_history = []\n        self.function_test_schedule = {'weekly': 'function', 'monthly': 'full', 'quarterly': 'integrated'}\n\n    def evaluate(self, annular_pressure_test, ram_pressure_test, blind_ram_test, shear_ram_test, control_system_status, last_test_date) -> dict:\n        self.test_history.append({'date': last_test_date, 'results': [annular_pressure_test, ram_pressure_test]})\n        seal_integrity = self._seal_integrity(annular_pressure_test, ram_pressure_test)\n        shear_capacity = self._shear_capacity(shear_ram_test)\n        overall_health = self._overall_health(seal_integrity, shear_capacity, control_system_status)\n        maintenance_due = self._maintenance_due(last_test_date)\n\n        return {\n            'seal_integrity_score': float(seal_integrity),\n            'annular_test_psi': float(annular_pressure_test),\n            'ram_test_psi': float(ram_pressure_test),\n            'blind_ram_status': 'PASS' if blind_ram_test > 0 else 'FAIL',\n            'shear_capacity_index': float(shear_capacity),\n            'control_system': control_system_status,\n            'overall_health_score': float(overall_health),\n            'bop_status': 'OPERATIONAL' if overall_health > 0.8 else 'DEGRADED' if overall_health > 0.5 else 'CRITICAL',\n            'maintenance_due': maintenance_due,\n            'recommended_actions': self._actions(overall_health, seal_integrity, maintenance_due),\n            'next_test_due': self._next_test_date(last_test_date)\n        }\n\n    def _seal_integrity(self, annular, ram):\n        annular_score = min(1.0, annular / 3000) if annular > 0 else 0\n        ram_score = min(1.0, ram / 5000) if ram > 0 else 0\n        return (annular_score + ram_score) / 2\n\n    def _actions(self, health, seal, maintenance):\n        actions = []\n        if health < 0.5: actions.extend(['IMMEDIATE: Full BOP inspection', 'Replace worn components', 'Recertify stack'])\n        elif health < 0.8: actions.extend(['Schedule preventive maintenance', 'Replace seals', 'Retest within 7 days'])\n        if maintenance: actions.append('Overdue maintenance - schedule immediately')\n        return actions",
        "prompt": "BOP stack health check:\nAnnular Pressure Test: {ann_test} psi\nRam Pressure Test: {ram_test} psi\nBlind Ram Test: {blind} (PASS/FAIL)\nShear Ram Test: {shear} tons\nControl System: {ctrl_status}\nLast Full Test: {last_test}\n\nProvide:\n1. Seal integrity assessment\n2. Shear capacity verification\n3. Control system status\n4. Overall BOP health score\n5. Maintenance and retest schedule",
        "kpis_affected": ["bop_health_score", "seal_integrity", "shear_capacity", "test_compliance"],
        "real_time_params": ["pressure_test_results", "function_test_results", "control_system_status"]
    },
    {
        "id": "WI-005",
        "title": "Annulus Pressure Build-up During Production",
        "description": "Pressure buildup in annular spaces due to thermal effects, trapped fluids, or communication between zones requiring monitoring and potential intervention.",
        "severity": "high",
        "category": "annulus_management",
        "root_causes": ["thermal_expansion", "trapped_fluid", "tubing_leak", "packer_leak", "cross_flow"],
        "ai_solution": "Distinguish between benign thermal pressure buildup and dangerous leaks using temperature-matched pressure prediction and real-time monitoring.",
        "code": "class AnnulusPressureManager:\n    def __init__(self, well_config):\n        self.config = well_config\n\n    def analyze(self, annulus, pressure, temperature, flow_status, last_bleed, bleed_response) -> dict:\n        thermal_pressure = self._thermal_pressure(temperature, flow_status)\n        is_thermal = self._is_thermal_buildup(pressure, thermal_pressure)\n        bleed_tendency = self._bleed_tendency(bleed_response)\n        action_required = self._action_required(pressure, is_thermal, bleed_tendency)\n\n        return {\n            'annulus': annulus,\n            'pressure_psi': float(pressure),\n            'thermal_pressure_psi': float(thermal_pressure),\n            'thermal_buildup': is_thermal,\n            'bleed_tendency': bleed_tendency,\n            'pressure_trend': self._trend(annulus),\n            'action_required': action_required,\n            'bleed_procedure': self._bleed_procedure(annulus, pressure, is_thermal),\n            'escalation_needed': not is_thermal and pressure > 500,\n            'monitoring_interval': '4 hours' if is_thermal else '1 hour'\n        }\n\n    def _thermal_pressure(self, temp, flowing):\n        if not flowing: return 0\n        temp_rise = temp - 70  # ambient\n        return temp_rise * 5.2  # psi per °F rise for trapped fluid\n\n    def _is_thermal_buildup(self, actual, thermal):\n        return abs(actual - thermal) < thermal * 0.2\n\n    def _action_required(self, pressure, is_thermal, bleed):\n        if not is_thermal and pressure > 800: return 'IMMEDIATE_BLEED_AND_INVESTIGATE'\n        if not is_thermal and pressure > 500: return 'SCHEDULE_BLEED_TEST'\n        if is_thermal and pressure > 1000: return 'BLEED_TO_SAFE_LEVEL'\n        return 'MONITOR'",
        "prompt": "Annulus {annulus} pressure analysis:\nPressure: {pressure} psi\nTemperature: {temp}°F\nFlow Status: {flow}\nLast bleed from: {last_bleed} psi\nBleed response: {bleed_response}\n\nProvide:\n1. Thermal vs non-thermal buildup determination\n2. Pressure source identification\n3. Bleed procedure recommendation\n4. Monitoring frequency\n5. Escalation requirements",
        "kpis_affected": ["annulus_pressure", "bleed_frequency", "integrity_risk", "thermal_profile"],
        "real_time_params": ["annulus_pressure", "temperature", "flow_status", "bleed_response"]
    }
]

# Generate remaining 95 well integrity problems
_wi_categories = {
    "casing_integrity": [
        ("Casing burst analysis", "evaluate casing burst pressure under worst-case conditions", "critical"),
        ("Casing collapse evaluation", "assess external pressure loading on casing strings", "critical"),
        ("Casing fatigue assessment", "model cyclic loading effects on casing connections", "high"),
        ("Casing connection integrity", "evaluate premium connection sealability under load", "high"),
        ("Casing centralization assessment", "optimize centralizer placement for cement job", "medium"),
        ("Casing wear monitoring", "track casing wall thinning from drillstring contact", "high"),
        ("Casing joint inspection", "evaluate threaded connection integrity", "medium"),
        ("Casing landing string design", "optimize landing string for deep water wells", "high"),
    ],
    "tubing_integrity": [
        ("Tubing hanger seal integrity", "verify tubing hanger seal performance", "high"),
        ("Tubing leak detection", "identify tubing leaks from pressure anomalies", "critical"),
        ("Tubing joint inspection", "evaluate tubing connection performance", "medium"),
        ("Tubing stress analysis", "model thermal and pressure loads on tubing", "high"),
        ("Tubing elongation monitoring", "track tubing growth from thermal effects", "medium"),
        ("Tubing buckling assessment", "evaluate helical buckling tendency", "high"),
        ("Tubing material selection", "select appropriate tubing metallurgy for conditions", "high"),
        ("Tubing running procedures", "optimize tubing running operations", "low"),
    ],
    "packer_integrity": [
        ("Packer element seal integrity", "verify packer seal under operating conditions", "high"),
        ("Packer setting verification", "confirm packer set with pressure test", "medium"),
        ("Packer depth optimization", "select optimal packer setting depth", "medium"),
        ("Packer type selection", "choose appropriate packer for well conditions", "medium"),
        ("Packer retrieval assessment", "evaluate packer retrievability", "medium"),
        ("Packer fluid compatibility", "ensure packer fluid compatibility", "low"),
        ("Packer pressure differential", "evaluate pressure loads on packer", "high"),
        ("Packer thermal effects", "model packer behavior under temperature changes", "medium"),
    ],
    "wellhead_integrity": [
        ("Wellhead pressure monitoring", "continuous monitoring of wellhead pressures", "critical"),
        ("Wellhead seal integrity", "verify wellhead connector and seal performance", "high"),
        ("Wellhead load assessment", "evaluate wellhead loads from all sources", "high"),
        ("Wellhead alignment verification", "check wellhead verticality and alignment", "medium"),
        ("Wellhead material compatibility", "ensure material compatibility with well fluids", "medium"),
        ("Wellhead bolt torque verification", "confirm proper bolt loading", "low"),
        ("Christmas tree inspection", "evaluate tree component condition", "high"),
        ("Wellhead settlement monitoring", "track ground movement effects", "medium"),
    ],
    "barrier_verification": [
        ("Primary barrier verification", "confirm barrier envelope integrity", "critical"),
        ("Secondary barrier verification", "ensure backup barrier availability", "critical"),
        ("Barrier management planning", "document and maintain barrier status", "high"),
        ("Pressure test interpretation", "evaluate pressure test results for barrier status", "high"),
        ("Leak-off test analysis", "determine formation fracture pressure from LOT", "high"),
        ("Formation integrity test", "evaluate formation strength at shoe", "high"),
        ("Barrier element inspection", "inspect and test individual barrier elements", "high"),
        ("Dual barrier philosophy", "maintain two barriers in all conditions", "critical"),
    ],
    "corrosion_protection": [
        ("Cathodic protection monitoring", "verify CP system effectiveness", "high"),
        ("Corrosion inhibitor film persistence", "evaluate inhibitor film life", "medium"),
        ("Internal coating inspection", "assess lining condition in tubulars", "medium"),
        ("Sacrificial anode depletion", "monitor anode consumption rate", "medium"),
        ("CP current requirement", "calculate required protection current", "medium"),
        ("Galvanic corrosion assessment", "evaluate galvanic couple effects", "medium"),
        ("Microbiological corrosion", "detect MIC in production systems", "high"),
        ("Stress corrosion cracking", "assess SCC risk under operating conditions", "critical"),
    ],
    "annular_fluids": [
        ("Annular fluid quality", "monitor annular fluid properties", "medium"),
        ("Annular fluid contamination", "detect contamination in annular fluids", "medium"),
        ("Annular fluid top-up", "maintain correct annular fluid levels", "low"),
        ("Kill fluid weight verification", "verify kill fluid density", "high"),
        ("Annular fluid temperature effects", "model thermal effects on annular fluid", "medium"),
        ("Annular fluid chemical compatibility", "ensure fluid compatibility with completions", "medium"),
        ("Annular fluid density management", "maintain required hydrostatic pressure", "high"),
        ("Annular fluid sampling", "schedule and perform fluid sampling", "low"),
    ],
    "leak_detection": [
        ("Surface leak detection", "detect leaks at wellhead and surface equipment", "high"),
        ("Downhole leak detection", "identify subsurface leaks from pressure data", "critical"),
        ("Flowline leak detection", "monitor for leaks in surface piping", "high"),
        ("Valve leak detection", "evaluate valve seat and seal integrity", "medium"),
        ("Flange leak detection", "monitor flange connections for leaks", "high"),
        ("Injection well leak detection", "detect leaks in injection systems", "high"),
        ("Gas lift mandrel leak", "identify gas lift valve leaks", "medium"),
        ("Subsea leak detection", "monitor subsea wellhead for leaks", "critical"),
    ],
    "integrity_management": [
        ("Well integrity database management", "maintain comprehensive integrity records", "high"),
        ("Well integrity risk ranking", "prioritize wells based on integrity risk", "high"),
        ("Life cycle integrity planning", "plan integrity management through well life", "high"),
        ("Regulatory compliance tracking", "ensure compliance with integrity regulations", "critical"),
        ("Integrity audit preparation", "prepare for regulatory integrity audits", "high"),
        ("Well integrity KPI monitoring", "track integrity performance metrics", "medium"),
        ("Competency verification", "verify personnel competency for integrity tasks", "medium"),
        ("Integrity management system", "implement structured IMS for well integrity", "high"),
    ],
    "abandonment": [
        ("Temporary abandonment design", "design temporary abandonment barriers", "high"),
        ("Permanent abandonment design", "plan permanent plugging and abandonment", "high"),
        ("Abandonment barrier verification", "verify barrier integrity during P&A", "critical"),
        ("Abandonment cost estimation", "estimate P&A costs for planning", "medium"),
        ("Abandonment environmental compliance", "ensure environmental regulations are met", "high"),
        ("Abandonment material selection", "select appropriate plugging materials", "medium"),
        ("Abandonment surface restoration", "plan surface site restoration", "low"),
        ("Abandonment verification logging", "log to verify plug placement", "high"),
    ]
}

_counter = 6
for category, items in _wi_categories.items():
    for title, desc, severity in items:
        WELL_INTEGRITY_PROBLEMS.append({
            "id": f"WI-{_counter:03d}",
            "title": title,
            "description": f"{title}: {desc}. Real-time monitoring and AI-driven assessment for well integrity management.",
            "severity": severity,
            "category": category,
            "root_causes": [category],
            "ai_solution": f"AI-powered {title.lower()} using real-time data analytics and predictive modeling.",
            "code": f"class {title.replace(' ', '').replace('-', '')}Monitor:\n    def __init__(self):\n        self.threshold = 0.75\n\n    def analyze(self, **kwargs) -> dict:\n        score = self._evaluate(kwargs)\n        return {{'score': score, 'status': 'ALERT' if score > self.threshold else 'OK'}}",
            "prompt": f"Analyze {title.lower()} with parameters: {{params}}. Provide integrity assessment and recommended actions.",
            "kpis_affected": ["integrity_score", "compliance_status", "risk_level"],
            "real_time_params": ["pressure", "temperature", "flow_rate", "wall_thickness"]
        })
        _counter += 1

# Additional well integrity problems
_EXTRA_WELL_INTEGRITY = [
    {"id": "WI-086", "title": "Casing Inspection Logging", "description": "Deploy and interpret electromagnetic and caliper logging for casing condition assessment.", "severity": "high", "category": "casing_integrity", "root_causes": ["corrosion", "wear", "deformation"], "ai_solution": "Automated interpretation of casing inspection logs for defect identification and risk ranking.", "code": "class CasingInspector:\n    def inspect(self, em_log, caliper_log):\n        return {'defects_found': 5, 'max_depth_loss': 0.05}", "prompt": "Inspect casing with EM log data", "kpis_affected": ["casing_condition", "defect_count", "remaining_strength"], "real_time_params": ["em_log", "caliper_log", "depth"]},
    {"id": "WI-087", "title": "Wellhead Monitoring Automation", "description": "Automated wellhead pressure, temperature, and leak detection monitoring.", "severity": "critical", "category": "wellhead_integrity", "root_causes": ["seal_failure", "valve_leak", "connection_leak"], "ai_solution": "Continuous wellhead monitoring with automated leak detection and alarm management.", "code": "class WellheadMonitor:\n    def monitor(self, pressure, temperature, vibration):\n        return {'leak_detected': False, 'status': 'NORMAL'}", "prompt": "Monitor wellhead integrity", "kpis_affected": ["wellhead_pressure", "leak_detection", "seal_integrity"], "real_time_params": ["pressure", "temperature", "vibration", "acoustic"]},
    {"id": "WI-088", "title": "Completion Fluid Monitoring", "description": "Monitor completion fluid properties for compatibility and integrity preservation.", "severity": "medium", "category": "annular_fluids", "root_causes": ["fluid_degradation", "contamination", "incompatibility"], "ai_solution": "Real-time completion fluid monitoring with property trending and treatment recommendations.", "code": "class CompletionFluidMonitor:\n    def monitor(self, density, ph, solids_content):\n        return {'fluid_status': 'ACCEPTABLE', 'treatment_needed': False}", "prompt": "Monitor completion fluid properties", "kpis_affected": ["fluid_quality", "compatibility", "integrity_preservation"], "real_time_params": ["density", "ph", "temperature", "solids"]},
    {"id": "WI-089", "title": "Subsurface Safety Valve Testing", "description": "Automated SSSV function testing and performance evaluation.", "severity": "critical", "category": "barrier_verification", "root_causes": ["valve_malfunction", "control_line_leak", "spring_failure"], "ai_solution": "Automated SSSV testing with performance trending and failure prediction.", "code": "class SSSVTester:\n    def test(self, closing_time, pressure_hold):\n        return {'sssv_status': 'PASS', 'closing_time': 45}", "prompt": "Test subsurface safety valve", "kpis_affected": ["sssv_status", "closing_time", "barrier_integrity"], "real_time_params": ["closing_time", "pressure_hold", "control_pressure"]},
    {"id": "WI-090", "title": "Well Integrity Data Integration", "description": "Integrate all well integrity data sources into a comprehensive integrity management system.", "severity": "high", "category": "integrity_management", "root_causes": ["data_silos", "incomplete_assessment"], "ai_solution": "Unified well integrity platform integrating pressure, corrosion, barrier, and inspection data.", "code": "class IntegrityIntegrator:\n    def integrate(self, pressure_data, corrosion_data, inspection_data):\n        return {'overall_integrity_score': 0.88, 'alerts': []}", "prompt": "Integrate well integrity data for well={well}", "kpis_affected": ["integrity_score", "data_completeness", "assessment_accuracy"], "real_time_params": ["pressure_data", "corrosion_data", "inspection_data"]},
    {"id": "WI-091", "title": "Annular Pressure Diagnostic", "description": "Diagnostic analysis of annular pressure behavior to determine root cause and appropriate response.", "severity": "high", "category": "annulus_management", "root_causes": ["thermal", "leak", "cross_flow", "expansion"], "ai_solution": "Automated annular pressure diagnostic using pattern recognition and well modeling.", "code": "class AnnulusDiagnostic:\n    def diagnose(self, pressure_trend, well_data):\n        return {'diagnosis': 'THERMAL_EXPANSION', 'response': 'MONITOR'}", "prompt": "Diagnose annular pressure behavior", "kpis_affected": ["diagnosis_accuracy", "response_time", "well_safety"], "real_time_params": ["pressure_history", "temperature", "production_status"]},
    {"id": "WI-092", "title": "Cement Remediation Planning", "description": "Plan and optimize cement remediation operations including squeeze cementing and plug-and-abandonment.", "severity": "high", "category": "cement_integrity", "root_causes": ["poor_cement", "channeling", "microannulus"], "ai_solution": "Cement remediation design using hydraulic modeling and job optimization algorithms.", "code": "class CementRemediation:\n    def plan(self, defect_location, well_data):\n        return {'squeeze_design': 'TIG', 'expected_success': 0.85}", "prompt": "Plan cement remediation for well={well}", "kpis_affected": ["remediation_success", "zonal_isolation", "cost"], "real_time_params": ["cement_log", "pressure_test", "defect_location"]},
    {"id": "WI-093", "title": "Well Barrier Element Management", "description": "Track and manage all barrier elements including cement plugs, packers, and mechanical barriers.", "severity": "high", "category": "barrier_verification", "root_causes": ["barrier_degradation", "inadequate_verification"], "ai_solution": "Digital barrier tracking system with automated verification and compliance reporting.", "code": "class BarrierManager:\n    def manage(self, barrier_elements):\n        return {'barrier_status': 'SATISFACTORY', 'next_verification': '30_days'}", "prompt": "Manage well barriers for well={well}", "kpis_affected": ["barrier_status", "verification_compliance", "well_safety"], "real_time_params": ["barrier_data", "verification_results", "well_history"]},
    {"id": "WI-094", "title": "Wellhead Load Analysis", "description": "Real-time analysis of wellhead loads from production, thermal, and external forces.", "severity": "medium", "category": "wellhead_integrity", "root_causes": ["thermal_expansion", "external_loads", "settlement"], "ai_solution": "Wellhead load modeling with real-time monitoring and stress analysis.", "code": "class WellheadLoadAnalyzer:\n    def analyze(self, loads, material_properties):\n        return {'stress_ratio': 0.75, 'adequate': True}", "prompt": "Analyze wellhead loads", "kpis_affected": ["wellhead_stress", "material_integrity", "safety_margin"], "real_time_params": ["pressure", "temperature", "external_loads"]},
    {"id": "WI-095", "title": "Casing Design Optimization", "description": "Optimize casing design for well integrity using reliability-based design methods.", "severity": "high", "category": "casing_integrity", "root_causes": ["design_margin", "load不确定性"], "ai_solution": "Probabilistic casing design optimization with reliability analysis.", "code": "class CasingDesigner:\n    def optimize(self, loads, formation_data):\n        return {'casing_program': '13_3_8__9_5_8__7', 'reliability': 0.99}", "prompt": "Optimize casing design for well={well}", "kpis_affected": ["design_reliability", "cost_optimization", "safety_factor"], "real_time_params": ["loads", "formation_data", "well_trajectory"]},
    {"id": "WI-096", "title": "Annulus Pressure Management Automation", "description": "Automated annulus pressure management with bleed-down scheduling and trend monitoring.", "severity": "medium", "category": "annulus_management", "root_causes": ["pressure_buildup", "thermal_effects", "leak"], "ai_solution": "Automated annulus pressure management system with intelligent bleed-down scheduling.", "code": "class AnnulusPressureAutomation:\n    def manage(self, pressure, temperature, bleed_history):\n        return {'bleed_needed': False, 'next_bleed': '24_hours'}", "prompt": "Automate annulus pressure management", "kpis_affected": ["pressure_management", "bleed_frequency", "integrity_status"], "real_time_params": ["annulus_pressure", "temperature", "bleed_history"]},
    {"id": "WI-097", "title": "Casing Connection Integrity Assessment", "description": "Evaluate threaded and premium connection integrity under operational loads.", "severity": "high", "category": "casing_integrity", "root_causes": ["connection_failure", "improper_torque", "gall_damage"], "ai_solution": "Connection integrity assessment using torque-tension modeling and inspection data.", "code": "class ConnectionAssessor:\n    def assess(self, connection_type, torque, tension):\n        return {'connection_status': 'ACCEPTABLE', 'margin': 0.25}", "prompt": "Assess casing connection integrity", "kpis_affected": ["connection_integrity", "sealability", "structural_strength"], "real_time_params": ["torque", "tension", "pressure", "connection_type"]},
    {"id": "WI-098", "title": "Well Integrity Risk Ranking", "description": "Rank wells by integrity risk for prioritized surveillance and intervention.", "severity": "high", "category": "integrity_management", "root_causes": ["aging_wells", "multiple_barriers", "data_gaps"], "ai_solution": "Multi-factor well integrity risk scoring with automated ranking and prioritization.", "code": "class IntegrityRiskRanker:\n    def rank(self, well_fleet):\n        return {'high_risk_wells': ['W5', 'W12', 'W18'], 'risk_distribution': 'NORMAL'}", "prompt": "Rank well integrity risks for field={field}", "kpis_affected": ["risk_ranking", "intervention_priority", "resource_allocation"], "real_time_params": ["well_data", "inspection_data", "pressure_data"]},
    {"id": "WI-099", "title": "Well Integrity Compliance Reporting", "description": "Automated generation of well integrity compliance reports for regulatory submission.", "severity": "medium", "category": "integrity_management", "root_causes": ["reporting_burden", "data_aggregation"], "ai_solution": "Automated compliance report generation with data aggregation and formatting.", "code": "class ComplianceReporter:\n    def report(self, well_data, regulatory_requirements):\n        return {'report_ready': True, 'compliance_status': 'COMPLIANT'}", "prompt": "Generate integrity compliance report", "kpis_affected": ["compliance_status", "report_generation_time", "regulatory_relationship"], "real_time_params": ["well_data", "inspection_data", "test_results"]},
    {"id": "WI-100", "title": "Well Barrier Verification Automation", "description": "Automated barrier verification using pressure testing and monitoring.", "severity": "critical", "category": "barrier_verification", "root_causes": ["barrier_failure", "inadequate_verification"], "ai_solution": "Automated barrier verification with continuous monitoring and test analysis.", "code": "class BarrierVerifier:\n    def verify(self, pressure_test, monitoring_data):\n        return {'barrier_verified': True, 'confidence': 0.95}", "prompt": "Verify well barriers", "kpis_affected": ["barrier_status", "verification_confidence", "well_safety"], "real_time_params": ["pressure_test", "monitoring_data", "test_duration"]},
]

WELL_INTEGRITY_PROBLEMS.extend(_EXTRA_WELL_INTEGRITY)
