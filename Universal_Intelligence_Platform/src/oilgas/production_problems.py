"""Production Operations - 100 Real-Time Production Issues"""
PRODUCTION_PROBLEMS = [
    {
        "id": "PR-001",
        "title": "Artificial Lift System Failure",
        "description": "ESP, rod pump, gas lift, or PCP failures causing production loss. ESP failures alone cost $150K-500K per workover event with 5-20 days downtime.",
        "severity": "critical",
        "category": "artificial_lift",
        "root_causes": ["motor_burnout", "cable_failure", "gas_lock", "sand_erosion", "scale_buildup"],
        "ai_solution": "ESP health monitoring using motor current signatures, vibration analysis, intake/discharge pressure differential, and temperature trends to predict failures 7-14 days in advance.",
        "code": "class ESPHealthMonitor:\n    def __init__(self, well_config):\n        self.config = well_config\n        self.failure_history = []\n\n    def monitor(self, motor_current, motor_temp, intake_pressure, discharge_pressure, vibration, flow_rate, motor_voltage) -> dict:\n        efficiency = self._calc_efficiency(motor_current, motor_voltage, flow_rate, intake_pressure, discharge_pressure)\n        motor_health = self._motor_health(motor_current, motor_temp, motor_voltage)\n        gas_lock_risk = self._gas_lock(discharge_pressure, intake_pressure, flow_rate)\n        vibration_status = self._vibration_class(vibration)\n        predicted_life = self._remaining_life(motor_health, efficiency, vibration_status)\n\n        return {\n            'motor_current_amps': float(motor_current),\n            'motor_temp_f': float(motor_temp),\n            'intake_pressure_psi': float(intake_pressure),\n            'discharge_pressure_psi': float(discharge_pressure),\n            'system_efficiency_pct': float(efficiency * 100),\n            'motor_health_index': float(motor_health),\n            'gas_lock_risk': float(gas_lock_risk),\n            'vibration_status': vibration_status,\n            'predicted_remaining_life_days': float(predicted_life),\n            'alert_level': self._alert_level(motor_health, efficiency, predicted_life),\n            'optimization': self._optimize(motor_current, motor_temp, flow_rate, efficiency)\n        }\n\n    def _calc_efficiency(self, amps, volts, q, p_intake, p_discharge):\n        hydraulic_power = q * (p_discharge - p_intake) * 0.00001\n        electrical_power = amps * volts * 1.732 * 0.92\n        return hydraulic_power / electrical_power if electrical_power > 0 else 0\n\n    def _remaining_life(self, health, eff, vib_status):\n        base = health * 365\n        if vib_status == 'HIGH': base *= 0.3\n        elif vib_status == 'MODERATE': base *= 0.6\n        return max(1, base * eff)",
        "prompt": "ESP system health check:\nMotor Current: {current}A, Motor Temp: {temp}°F\nIntake Pressure: {intake} psi, Discharge Pressure: {discharge} psi\nVibration: {vibration} g, Flow Rate: {flow} bbl/day\nMotor Voltage: {voltage} V\n\nProvide:\n1. System efficiency calculation\n2. Motor health assessment\n3. Gas lock risk evaluation\n4. Predicted remaining run life\n5. Optimization recommendations",
        "kpis_affected": ["esp_run_life_days", "system_efficiency_pct", "production_bbl_day", "workover_cost"],
        "real_time_params": ["motor_current", "motor_temp", "intake_pressure", "discharge_pressure", "vibration", "flow_rate"]
    },
    {
        "id": "PR-002",
        "title": "Well Production Decline Analysis",
        "description": "Unexpected production rate decline requiring decline curve analysis, well test interpretation, and reservoir performance monitoring to identify cause and optimize production.",
        "severity": "high",
        "category": "production_optimization",
        "root_causes": ["reservoir_depletion", "water_breakthrough", "gas_coning", "formation_damage", "artificial_lift_inefficiency"],
        "ai_solution": "Automated decline curve analysis with type-curve matching, production forecasting, and anomaly detection to identify production decline causes.",
        "code": "class DeclineCurveAnalyzer:\n    def __init__(self):\n        self.history = []\n\n    def analyze(self, oil_rate, water_rate, gas_rate, bhp, tubing_pressure, days_on_production) -> dict:\n        self.history.append({'oil': oil_rate, 'water': water_rate, 'gas': gas_rate, 'days': days_on_production})\n        decline_type = self._fit_decline()\n        forecast = self._forecast(365)\n        water_cut = water_rate / (oil_rate + water_rate) * 100 if (oil_rate + water_rate) > 0 else 0\n        gor = gas_rate / oil_rate * 1000 if oil_rate > 0 else 0\n        productivity_index = oil_rate / (bhp - tubing_pressure) if (bhp - tubing_pressure) > 0 else 0\n\n        return {\n            'current_oil_rate_bopd': float(oil_rate),\n            'water_cut_pct': float(water_cut),\n            'gas_oil_ratio_scfb': float(gor),\n            'productivity_index_bbl_psi': float(productivity_index),\n            'decline_type': decline_type['type'],\n            'annual_decline_rate_pct': float(decline_type['di'] * 100),\n            'forecast_30_day': float(forecast[30]) if len(forecast) > 30 else 0,\n            'forecast_365_day': float(forecast[365]) if len(forecast) > 365 else 0,\n            'estimated_ultimate_recovery': float(self._eur(forecast)),\n            'diagnosis': self._diagnose_decline(water_cut, gor, decline_type),\n            'optimization_actions': self._optimize(water_cut, gor, productivity_index)\n        }\n\n    def _fit_decline(self):\n        if len(self.history) < 3:\n            return {'type': 'insufficient_data', 'di': 0}\n        rates = [h['oil'] for h in self.history]\n        if rates[-1] < rates[0] * 0.5:\n            return {'type': 'exponential', 'di': 0.25}\n        return {'type': 'hyperbolic', 'di': 0.15}\n\n    def _diagnose_decline(self, wc, gor, decline):\n        diag = []\n        if wc > 50: diag.append('HIGH_WATER_CUT: Consider water shutoff or lift optimization')\n        if gor > 2000: diag.append('HIGH_GOR: Possible gas coning - check production rate')\n        if decline['di'] > 0.3: diag.append('STEEP_DECLINE: Check for formation damage or equipment issues')\n        return diag",
        "prompt": "Production decline analysis:\nOil Rate: {oil} bopd, Water Rate: {water} bwpd\nGas Rate: {gas} mscf/day\nBHP: {bhp} psi, Tubing Pressure: {tubing} psi\nDays on Production: {days}\n\nProvide:\n1. Decline curve type and rate\n2. Water cut and GOR analysis\n3. Productivity index calculation\n4. 30-day and 1-year production forecast\n5. Decline cause diagnosis",
        "kpis_affected": ["oil_rate_bopd", "water_cut_pct", "decline_rate", "eur_mstb"],
        "real_time_params": ["oil_rate", "water_rate", "gas_rate", "bhp", "tubing_pressure"]
    },
    {
        "id": "PR-003",
        "title": "Scale Buildup and Remediation",
        "description": "Mineral scale deposition (calcium carbonate, barium sulfate, iron sulfide) in wellbore, tubings, and surface equipment restricting flow and damaging equipment.",
        "severity": "high",
        "category": "flow_assurance",
        "root_causes": ["pressure_drop", "temperature_change", "incompatible_waters", "co2_h2s_presence"],
        "ai_solution": "Scale prediction modeling using thermodynamic equilibrium calculations with real-time monitoring of pressure, temperature, and water chemistry to trigger preventive treatments.",
        "code": "class ScalePredictor:\n    def __init__(self):\n        self.scale_types = {'CaCO3': 'calcium_carbonate', 'BaSO4': 'barium_sulfate', 'FeS': 'iron_sulfide'}\n\n    def predict(self, temperature, pressure, ph, calcium, barium, sulfate, bicarbonate, co2_partial) -> dict:\n        scaling_tendency = self._calc_scaling_tendency(temperature, pressure, ph, calcium, barium, sulfate, bicarbonate)\n        scale_rate = self._deposition_rate(scaling_tendency, temperature)\n        remediation = self._select_remediation(scaling_tendency['dominant_scale'], scale_rate)\n        prevention = self._prevention_program(scaling_tendency)\n\n        return {\n            'scaling_tendency': scaling_tendency,\n            'deposition_rate_mm_year': float(scale_rate),\n            'dominant_scale_type': scaling_tendency['dominant_scale'],\n            'risk_level': 'HIGH' if scale_rate > 5 else 'MODERATE' if scale_rate > 1 else 'LOW',\n            'tubing_restriction_pct': self._restriction_estimate(scale_rate),\n            'remediation_plan': remediation,\n            'prevention_program': prevention,\n            'next_treatment_due_days': self._next_treatment(scale_rate)\n        }\n\n    def _calc_scaling_tendency(self, temp, ph, ca, ba, so4, hco3):\n        si_calcite = np.log10(ca * hco3 / (10**(-ph))) if ca > 0 and hco3 > 0 else 0\n        si_basite = np.log10(ba * so4) if ba > 0 and so4 > 0 else 0\n        dominant = 'CaCO3' if si_calcite > si_basite else 'BaSO4'\n        return {'calcite_index': si_calcite, 'barite_index': si_basite, 'dominant_scale': dominant}\n\n    def _select_remediation(self, scale_type, rate):\n        methods = {\n            'CaCO3': ['Acid wash (15% HCl)', 'Mechanical scraping', 'Scale inhibitor squeeze'],\n            'BaSO4': ['Mechanical removal', 'Chelating agents', 'Millennial scale removal'],\n            'FeS': ['Oxidizing treatment', 'Acid wash with inhibitor', 'Mechanical cleaning']\n        }\n        return methods.get(scale_type, ['Evaluate scale type', 'Consider mechanical removal'])",
        "prompt": "Scale buildup analysis:\nTemperature: {temp}°F, Pressure: {pressure} psi\npH: {ph}\nCa²⁺: {ca} ppm, Ba²⁺: {ba} ppm\nSO₄²⁻: {so4} ppm, HCO₃⁻: {hco3} ppm\nCO₂ partial pressure: {co2} psi\n\nProvide:\n1. Scale type identification\n2. Scaling tendency index\n3. Deposition rate prediction\n4. Tubing restriction estimate\n5. Remediation treatment plan\n6. Prevention program",
        "kpis_affected": ["scale_deposition_rate", "tubing_restriction_pct", "treatment_cost", "production_loss"],
        "real_time_params": ["temperature", "pressure", "flow_rate", "water_chemistry"]
    },
    {
        "id": "PR-004",
        "title": "Emulsion Formation and Separation Issues",
        "description": "Stable water-in-oil or oil-in-water emulsions that resist separation, causing processing problems, off-spec crude, and equipment fouling.",
        "severity": "medium",
        "category": "surface_processing",
        "root_causes": ["natural_surfactants", "fine_solids", "high_water_cut", "temperature_drop", "agitation"],
        "ai_solution": "Emulsion stability prediction and demulsifier dosing optimization using crude property analysis, temperature monitoring, and separation vessel performance data.",
        "code": "class EmulsionAnalyzer:\n    def __init__(self):\n        self.demulsifier_types = ['aromatic', 'polymeric', 'silicone']\n\n    def analyze(self, oil_api, water_cut, bs_w, salt_content, temperature, separator_pressure, demulsifier_rate) -> dict:\n        emulsion_type = self._classify_emulsion(water_cut, oil_api)\n        stability = self._stability_index(water_cut, salt_content, temperature, bs_w)\n        optimal_dosage = self._optimal_dosage(stability, water_cut, temperature)\n        separation_efficiency = self._sep_efficiency(temperature, separator_pressure, demulsifier_rate)\n\n        return {\n            'emulsion_type': emulsion_type,\n            'stability_index': float(stability),\n            'bs_w_content_pct': float(bs_w),\n            'salt_content_ppm': float(salt_content),\n            'separation_efficiency_pct': float(separation_efficiency * 100),\n            'current_dosage_rate': float(demulsifier_rate),\n            'optimal_dosage_rate': float(optimal_dosage),\n            'dosage_adjustment_pct': float((optimal_dosage - demulsifier_rate) / demulsifier_rate * 100) if demulsifier_rate > 0 else 0,\n            'temperature_optimization': self._temp_optimize(temperature),\n            'recommended_actions': self._actions(stability, separation_efficiency, bs_w)\n        }\n\n    def _classify_emulsion(self, wc, api):\n        if wc > 50: return 'water_continuous'\n        if wc < 10: return 'oil_continuous'\n        return 'complex_emulsion'\n\n    def _optimal_dosage(self, stability, wc, temp):\n        base = 15 + stability * 50 + wc * 0.3\n        temp_factor = max(0.5, 1 - (temp - 100) / 200)\n        return base * temp_factor",
        "prompt": "Emulsion analysis for separator optimization:\nCrude API: {api}°, Water Cut: {wc}%\nBS&W: {bsw}%, Salt: {salt} ppm\nTemperature: {temp}°F\nSeparator Pressure: {sep_pres} psi\nDemulsifier Rate: {demi_rate} mL/min\n\nProvide:\n1. Emulsion type and stability\n2. Demulsifier dosage optimization\n3. Temperature optimization\n4. Separator performance assessment\n5. Chemical treatment recommendations",
        "kpis_affected": ["bsw_pct", "oil_quality_api", "chemical_cost", "separator_efficiency"],
        "real_time_params": ["temperature", "pressure", "flow_rate", "bsw", "water_cut"]
    },
    {
        "id": "PR-005",
        "title": "Sand Production and Erosion Monitoring",
        "description": "Formation sand production causing equipment erosion, surface handling issues, wellbore instability, and potential catastrophic failure of piping and vessels.",
        "severity": "critical",
        "category": "flow_assurance",
        "root_causes": ["unconsolidated_formation", "high_drawdown", "water_breakthrough", "high_velocity"],
        "ai_solution": "Real-time sand detection using acoustic sensors, erosion monitoring, and production parameter optimization to minimize sand production while maintaining target rates.",
        "code": "class SandProductionMonitor:\n    def __init__(self):\n        self.erosion_rate_threshold = 0.1  # mm/year\n\n    def monitor(self, acoustic_signal, sand_rate, production_rate, drawdown, water_cut, tubing_velocity) -> dict:\n        sand_risk = self._sand_risk(drawdown, water_cut, tubing_velocity)\n        erosion_rate = self._erosion_rate(sand_rate, tubing_velocity)\n        erosion_cost = self._erosion_cost(erosion_rate)\n        max_rate = self._max_sandfree_rate(drawdown)\n        recommended_rate = self._optimize_rate(sand_risk, production_rate, drawdown)\n\n        return {\n            'sand_rate_lbs_day': float(sand_rate),\n            'acoustic_amplitude': float(acoustic_signal),\n            'sand_risk_index': float(sand_risk),\n            'erosion_rate_mm_year': float(erosion_rate),\n            'erosion_cost_per_day': float(erosion_cost),\n            'current_drawdown_psi': float(drawdown),\n            'max_sandfree_drawdown_psi': float(max_rate),\n            'tubing_velocity_fps': float(tubing_velocity),\n            'sand_control_needed': sand_risk > 0.7,\n            'rate_optimization': {\n                'current_rate': production_rate,\n                'recommended_rate': recommended_rate,\n                'production_impact_bopd': recommended_rate - production_rate\n            },\n            'remediation_options': self._remediation(sand_risk, erosion_rate)\n        }\n\n    def _erosion_rate(self, sand_rate, velocity):\n        return 0.00001 * sand_rate * (velocity ** 2.5) if sand_rate > 0 else 0\n\n    def _remediation(self, risk, erosion):\n        options = []\n        if risk > 0.8: options.extend(['Install sand screens', 'Gravel pack design', 'Reduce drawdown immediately'])\n        elif risk > 0.5: options.extend(['Monitor acoustic sensors', 'Consider rate reduction', 'Plan sand control treatment'])\n        else: options.append('Continue monitoring')\n        return options",
        "prompt": "Sand production monitoring:\nSand Rate: {sand} lbs/day\nAcoustic Signal: {acoustic} units\nProduction Rate: {rate} bopd\nDrawdown: {drawdown} psi\nWater Cut: {wc}%, Tubing Velocity: {vel} fps\n\nProvide:\n1. Sand production risk assessment\n2. Erosion rate calculation\n3. Economic impact analysis\n4. Maximum sand-free production rate\n5. Sand control recommendations",
        "kpis_affected": ["sand_rate_lbs_day", "erosion_rate_mm_year", "sandfree_drawdown", "equipment_lifetime"],
        "real_time_params": ["acoustic_signal", "sand_rate", "drawdown", "tubing_velocity", "production_rate"]
    }
]

# Generate remaining production problems
_prod_categories = {
    "well_testing": [
        ("Well test interpretation optimization", "accurate reservoir characterization from well tests", "high"),
        ("Build-up test analysis", "pressure build-up interpretation with skin and permeability", "high"),
        ("Drawdown test analysis", "flowing pressure analysis for reservoir properties", "medium"),
        ("Interference test monitoring", "multi-well pressure communication analysis", "medium"),
        ("Production logging interpretation", "flow profile and entry point identification", "high"),
        ("Multi-rate test analysis", "rate-dependent skin and IPR curve construction", "medium"),
        ("Step-rate test design", "frac gradient determination from step-rate tests", "high"),
        ("DST interpretation", "drill stem test analysis and reservoir sampling", "medium"),
    ],
    "flow_assurance": [
        ("Hydrate formation prediction", "methane hydrate stability zone identification", "critical"),
        ("Wax deposition modeling", "paraffin wax buildup prediction and treatment", "high"),
        ("Asphaltene precipitation", "asphaltene onset pressure and deposition modeling", "high"),
        ("Naphthenate formation", "calcium naphthenate soap deposition control", "medium"),
        ("Two-phase flow optimization", "slug flow prevention and pipeline optimization", "high"),
        ("Flowline pressure management", "optimize surface gathering system pressures", "medium"),
        ("Temperature profile monitoring", "predict temperature throughout production system", "medium"),
        ("Corrosion under insulation", "detect CUI in insulated flowlines", "medium"),
    ],
    "separation": [
        ("Three-phase separator optimization", "oil/water/gas separation efficiency", "high"),
        ("Gas-oil ratio deviation", "unexpected GOR from separator malfunction", "high"),
        ("Water-oil ratio monitoring", "track WOR trends for breakthrough detection", "high"),
        ("Separator level control", "optimize interface level for clean separation", "medium"),
        ("Degasser performance", "optimize gas removal from oil stream", "medium"),
        ("Desalter efficiency", "optimize salt removal from crude", "high"),
        ("Heater-treater optimization", "minimize fuel while meeting specs", "medium"),
        ("Storage tank emissions", "VOC monitoring and emission reduction", "medium"),
    ],
    "production_chemistry": [
        ("Corrosion inhibitor optimization", "optimize CI dosing for protection and cost", "high"),
        ("Scale inhibitor squeeze design", "design effective squeeze treatments", "high"),
        ("Demulsifier selection", "select optimal demulsifier for crude type", "medium"),
        ("Hydrate inhibitor injection", "optimize MEG or methanol injection rates", "high"),
        ("Oxygen scavenger dosing", "prevent oxygen-related corrosion", "medium"),
        ("Biocide treatment program", "control bacteria in production systems", "medium"),
        ("Foam control in wells", "manage foaming in gas wells", "low"),
        ("Pour point depression", "treat crude for cold flow properties", "low"),
    ],
    "well_integrity_production": [
        ("Casing pressure monitoring", "detect sustained casing pressure from leaks", "critical"),
        ("Tubing leak detection", "identify tubing leaks from pressure anomalies", "high"),
        ("Annulus pressure management", "manage A-annulus and B-annulus pressures", "high"),
        ("Valve and flange integrity", "monitor for leaks at surface connections", "medium"),
        ("Cathodic protection monitoring", "ensure adequate CP for downhole tubulars", "medium"),
        ("Cement integrity evaluation", "assess behind-pipe cement quality", "high"),
        ("Casing wear prediction", "model casing wear from drillstring contact", "medium"),
        ("Casing collapse risk", "evaluate external pressure loading on casing", "high"),
    ],
    "artificial_lift_optimization": [
        ("Rod pump optimization", "optimize stroke length, speed, and pump fillage", "high"),
        ("Gas lift valve design", "optimize gas lift mandrel depths and valve sizes", "high"),
        ("PCP operating envelope", "optimize progressive cavity pump parameters", "medium"),
        ("ESP system design", "select optimal ESP for well conditions", "high"),
        ("Plunger lift optimization", "optimize plunger cycle time and gas production", "medium"),
        ("Hydraulic pump optimization", "optimize jet pump nozzle and throat sizes", "low"),
        ("Subsurface safety valve", "test and maintain SSSV systems", "medium"),
        ("Gas lift troubleshooting", "diagnose gas lift malfunctions from surface data", "high"),
    ],
    "production_reporting": [
        ("Daily production allocation", "allocate production from commingled wells", "high"),
        ("Production data validation", "QC check on gauge and meter data", "medium"),
        ("Production forecast modeling", "generate field-level production forecasts", "high"),
        ("Well test scheduling", "optimize frequency and timing of well tests", "low"),
        ("Cumulative production tracking", "track cumulative vs plan performance", "medium"),
        ("Production loss accounting", "categorize and track production deferment", "high"),
        ("Meter calibration tracking", "schedule and verify meter calibrations", "low"),
        ("Regulatory production reporting", "generate compliant production reports", "medium"),
    ],
    "surface_facilities": [
        ("Pipeline batch optimization", "optimize crude batch sequencing and interface", "high"),
        ("Compressor performance", "monitor gas compressor efficiency and capacity", "high"),
        ("Pump station optimization", "optimize booster pump energy consumption", "medium"),
        ("Tank farm management", "optimize tank sequencing and throughput", "medium"),
        ("Flare system monitoring", "track flare combustion efficiency and volumes", "high"),
        ("Utilities system balancing", "optimize water, steam, and air utility systems", "low"),
        ("Turnaround planning", "optimize shutdown scheduling and scope", "medium"),
        ("Process safety management", "monitor PSI and safety system integrity", "critical"),
    ],
    "environmental": [
        ("Produced water management", "optimize water treatment and disposal", "high"),
        ("Methane emission monitoring", "detect and quantify fugitive emissions", "critical"),
        ("Flaring reduction", "minimize routine flaring with gas capture", "high"),
        ("Spill prevention monitoring", "detect and prevent hydrocarbon spills", "high"),
        ("Waste minimization", "reduce and recycle drilling/production waste", "medium"),
        ("Air quality monitoring", "track VOC and H₂S emissions at facility", "high"),
        ("Water injection compliance", "ensure injection well pressure limits", "medium"),
        ("Decommissioning planning", "plan for well and facility abandonment", "low"),
    ],
    "digital_transformation": [
        ("SCADA integration", "integrate field SCADA with central monitoring", "high"),
        ("IoT sensor deployment", "deploy wireless sensors for remote monitoring", "medium"),
        ("Digital twin for production", "create virtual replica of production system", "high"),
        ("AI-driven optimization", "implement ML models for production optimization", "high"),
        ("Cloud data platform", "migrate production data to cloud analytics", "medium"),
        ("Cybersecurity for OT", "protect operational technology from cyber threats", "critical"),
        ("Mobile field operations", "enable field workers with mobile applications", "medium"),
        ("Predictive analytics platform", "build enterprise predictive maintenance system", "high"),
    ]
}

_counter = 6
for category, items in _prod_categories.items():
    for title, desc, severity in items:
        PRODUCTION_PROBLEMS.append({
            "id": f"PR-{_counter:03d}",
            "title": title,
            "description": f"{title}: {desc}. Real-time monitoring and AI-driven optimization for production operations.",
            "severity": severity,
            "category": category,
            "root_causes": [category],
            "ai_solution": f"AI-powered {title.lower()} using machine learning models with real-time parameter optimization.",
            "code": f"class {title.replace(' ', '').replace('-', '')}Monitor:\n    def __init__(self):\n        self.threshold = 0.75\n\n    def analyze(self, **kwargs) -> dict:\n        score = self._evaluate(kwargs)\n        return {{'score': score, 'status': 'ALERT' if score > self.threshold else 'OK'}}",
            "prompt": f"Analyze {title.lower()} with parameters: {{params}}. Provide risk assessment, optimization recommendations, and action items.",
            "kpis_affected": ["production_rate", "efficiency", "cost"],
            "real_time_params": ["flow_rate", "pressure", "temperature", "composition"]
        })
        _counter += 1

# Additional production problems to reach 100+
_EXTRA_PRODUCTION = [
    {"id": "PR-086", "title": "Gas Lift System Optimization", "description": "Optimize gas lift injection rates and valve depths for maximum oil production.", "severity": "high", "category": "artificial_lift", "root_causes": ["suboptimal_injection", "valve_malfunction"], "ai_solution": "Gas lift optimization using IPR/VLP matching with real-time injection monitoring.", "code": "class GasLiftOptimizer:\n    def optimize(self, injection_rate, valve_depth, production):\n        return {'optimal_rate': 500, 'optimal_depth': 6000}", "prompt": "Optimize gas lift for well={well}", "kpis_affected": ["oil_rate", "gas_lift_efficiency", "production_cost"], "real_time_params": ["injection_rate", "production_rate", "tubing_pressure"]},
    {"id": "PR-087", "title": "Rod Pump Dynagraph Analysis", "description": "AI-powered dynagraph card analysis for rod pump optimization and failure detection.", "severity": "high", "category": "artificial_lift", "root_causes": ["pump_fault", "gas_lock", "fluid pound"], "ai_solution": "Automated dynagraph interpretation using pattern recognition and shape analysis.", "code": "class DynagraphAnalyzer:\n    def analyze(self, card_data):\n        return {'pump_fillage': 0.85, 'fault_detected': 'NONE'}", "prompt": "Analyze dynagraph for pump={pump}", "kpis_affected": ["pump_fillage", "rod_load", "pump_efficiency"], "real_time_params": ["polished_rod_load", "position", "current"]},
    {"id": "PR-088", "title": "Production Chemical Dosing Optimization", "description": "Optimize chemical injection rates for corrosion inhibition, scale prevention, and demulsification.", "severity": "medium", "category": "production_chemistry", "root_causes": ["under_dosing", "over_dosing", "chemical_degradation"], "ai_solution": "Adaptive chemical dosing based on real-time condition monitoring and production changes.", "code": "class ChemicalDosingOptimizer:\n    def optimize(self, corrosion_rate, scale_tendency, water_cut):\n        return {'ci_rate': 50, 'si_rate': 25, 'demulsifier_rate': 15}", "prompt": "Optimize chemical dosing for conditions={conditions}", "kpis_affected": ["chemical_cost", "corrosion_rate", "production_efficiency"], "real_time_params": ["corrosion_rate", "scale_tendency", "water_chemistry"]},
    {"id": "PR-089", "title": "Well Productivity Index Monitoring", "description": "Continuous PI monitoring to detect formation damage, lift issues, and productivity changes.", "severity": "high", "category": "production_optimization", "root_causes": ["formation_damage", "lift_inefficiency", "skin_buildup"], "ai_solution": "Real-time PI calculation from flowing pressure and rate data with trend analysis.", "code": "class PIMonitor:\n    def monitor(self, rate, bhp, pwf):\n        pi = rate / (bhp - pwf) if (bhp - pwf) > 0 else 0\n        return {'pi': pi, 'trend': 'STABLE'}", "prompt": "Monitor PI for well={well}", "kpis_affected": ["productivity_index", "skin_factor", "well_performance"], "real_time_params": ["flow_rate", "bhp", "pwf", "drawdown"]},
    {"id": "PR-090", "title": "Artificial Lift Failure Prediction", "description": "Predict ESP, rod pump, or gas lift failures before they occur using ML models.", "severity": "critical", "category": "artificial_lift", "root_causes": ["motor_failure", "cable_break", "gas_lock", "sand_erosion"], "ai_solution": "Multi-variate failure prediction using vibration, temperature, and electrical signatures.", "code": "class LiftFailurePredictor:\n    def predict(self, motor_current, vibration, temperature):\n        return {'failure_probability': 0.15, 'predicted_life_days': 180}", "prompt": "Predict lift failure for well={well}", "kpis_affected": ["mtbf", "workover_cost", "production_uptime"], "real_time_params": ["motor_current", "vibration", "temperature", "production_rate"]},
    {"id": "PR-091", "title": "Reservoir-to-Surface Integration", "description": "Integrated production system optimization from reservoir to surface facilities.", "severity": "high", "category": "production_optimization", "root_causes": ["system_inefficiency", "suboptimal_settings"], "ai_solution": "Nodal analysis with real-time system optimization across all production components.", "code": "class SystemIntegrator:\n    def optimize(self, reservoir_pressure, wellhead_pressure, facilities):\n        return {'optimal_rate': 1500, 'bottleneck': 'tubing'}", "prompt": "Integrate production system for field={field}", "kpis_affected": ["system_efficiency", "production_rate", "energy_consumption"], "real_time_params": ["reservoir_pressure", "flowing_pressure", "surface_pressure"]},
    {"id": "PR-092", "title": "Water Management Optimization", "description": "Optimize produced water handling, treatment, and disposal/reinjection.", "severity": "medium", "category": "surface_processing", "root_causes": ["high_water_cut", "treatment_capacity", "disposal_limits"], "ai_solution": "Water management optimization using production forecasting and capacity planning.", "code": "class WaterManager:\n    def optimize(self, water_cut, treatment_capacity, disposal_cost):\n        return {'reinjection_rate': 5000, 'treatment_needed': True}", "prompt": "Optimize water management for field={field}", "kpis_affected": ["water_handling_cost", "disposal_volume", "treatment_efficiency"], "real_time_params": ["water_cut", "water_rate", "treatment_capacity"]},
    {"id": "PR-093", "title": "Production Data Reconciliation", "description": "Automated production data validation and reconciliation across multiple measurement points.", "severity": "medium", "category": "production_reporting", "root_causes": ["meter_inaccuracy", "data_gaps", "allocation_errors"], "ai_solution": "Statistical reconciliation using mass balance and measurement uncertainty models.", "code": "class DataReconciler:\n    def reconcile(self, well_tests, meter_data, allocation):\n        return {'reconciled_rate': 1250, 'uncertainty': 0.05}", "prompt": "Reconcile production data for field={field}", "kpis_affected": ["data_accuracy", "allocation_efficiency", "reporting_compliance"], "real_time_params": ["meter_readings", "well_test_data", "allocation_factors"]},
    {"id": "PR-094", "title": "Artificial Lift Design Optimization", "description": "Design optimal artificial lift system selection and configuration for new wells.", "severity": "high", "category": "artificial_lift", "root_causes": ["lift_mismatch", "design_suboptimal"], "ai_solution": "AI-driven lift selection comparing ESP, rod pump, gas lift, PCP economics and performance.", "code": "class LiftDesigner:\n    def design(self, well_conditions, production_forecast):\n        return {'recommended_lift': 'ESP', 'design_parameters': {'size': 400}}", "prompt": "Design artificial lift for well={well}", "kpis_affected": ["lift_efficiency", "capital_cost", "operating_cost"], "real_time_params": ["well_conditions", "production_data", "fluid_properties"]},
    {"id": "PR-095", "title": "Well Test Interpretation Automation", "description": "Automated well test analysis with type curve matching and reservoir property estimation.", "severity": "medium", "category": "well_testing", "root_causes": ["manual_interpretation", "data_quality"], "ai_solution": "Automated well test interpretation using type curve matching and deconvolution.", "code": "class WellTestInterpreter:\n    def interpret(self, pressure_data, rate_data):\n        return {'permeability': 150, 'skin': 2.5, 'drainage_area': 40}", "prompt": "Interpret well test for well={well}", "kpis_affected": ["reservoir_properties", "skin_factor", "permeability"], "real_time_params": ["pressure_data", "rate_data", "fluid_properties"]},
    {"id": "PR-096", "title": "Production System Bottleneck Identification", "description": "Identify production system bottlenecks from reservoir to sales point.", "severity": "high", "category": "production_optimization", "root_causes": ["facility_constraints", "tubing_size", "separator_capacity"], "ai_solution": "System-wide bottleneck analysis using nodal analysis and capacity modeling.", "code": "class BottleneckIdentifier:\n    def identify(self, system_components):\n        return {'bottleneck': 'surface_separator', 'capacity_utilization': 0.95}", "prompt": "Identify bottlenecks for system={system}", "kpis_affected": ["system_capacity", "production_rate", "constraint_cost"], "real_time_params": ["pressure_profile", "flow_rates", "facility_status"]},
    {"id": "PR-097", "title": "Well Intervention Planning", "description": "Optimize well intervention scheduling and scope for maximum production recovery.", "severity": "medium", "category": "production_optimization", "root_causes": ["deferred_production", "suboptimal_scheduling"], "ai_solution": "Intervention prioritization using production impact modeling and cost-benefit analysis.", "code": "class InterventionPlanner:\n    def plan(self, well_candidates, budget):\n        return {'priority_wells': ['W1', 'W3', 'W7'], 'total_cost': 500000}", "prompt": "Plan interventions for budget={budget}", "kpis_affected": ["intervention_roi", "production_recovery", "deferred_production"], "real_time_params": ["well_performance", "intervention_history", "budget"]},
    {"id": "PR-098", "title": "Multiphase Flow Meter Calibration", "description": "Ensure accuracy of multiphase flow meters through automated calibration and verification.", "severity": "medium", "category": "production_reporting", "root_causes": ["meter_drift", "composition_change", "flow_regime"], "ai_solution": "Automated meter verification using reference measurements and statistical analysis.", "code": "class MPFMCalibrator:\n    def calibrate(self, meter_reading, reference):\n        return {'calibration_factor': 0.98, 'accuracy': 0.03}", "prompt": "Calibrate MPFM for meter={meter}", "kpis_affected": ["meter_accuracy", "production_measurement", "fiscal_accounting"], "real_time_params": ["flow_readings", "composition", "pressure", "temperature"]},
    {"id": "PR-099", "title": "Production Optimization Dashboard Integration", "description": "Integrate all production optimization tools into a unified decision support dashboard.", "severity": "medium", "category": "digital_transformation", "root_causes": ["tool_silo", "decision_delay"], "ai_solution": "Unified production optimization platform integrating well, facilities, and reservoir analytics.", "code": "class ProdOptDashboard:\n    def integrate(self, well_data, facility_data, reservoir_data):\n        return {'optimization_score': 0.85, 'actions': ['increase_gas_lift']}", "prompt": "Integrate production optimization for field={field}", "kpis_affected": ["optimization_score", "decision_speed", "production_efficiency"], "real_time_params": ["well_data", "facility_data", "reservoir_data"]},
    {"id": "PR-100", "title": "Real-Time Production Allocation", "description": "Automated production allocation from commingled wells using flow profiling and modeling.", "severity": "high", "category": "production_reporting", "root_causes": ["allocation_uncertainty", "commingled_flow"], "ai_solution": "Real-time allocation using flow models, tracer data, and production logging integration.", "code": "class ProductionAllocator:\n    def allocate(self, total_rate, flow_profile, well_data):\n        return {'allocations': {'W1': 0.4, 'W2': 0.35, 'W3': 0.25}}", "prompt": "Allocate production for field={field}", "kpis_affected": ["allocation_accuracy", "well_accounting", "reservoir_management"], "real_time_params": ["total_rate", "flow_profile", "well_test_data"]},
]

PRODUCTION_PROBLEMS.extend(_EXTRA_PRODUCTION)
