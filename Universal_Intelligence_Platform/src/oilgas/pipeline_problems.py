"""Pipeline & Transportation - 100 Real-Time Production Issues"""
PIPELINE_PROBLEMS = [
    {
        "id": "PL-001",
        "title": "Pipeline Leak Detection and Localization",
        "description": "Detection and precise localization of pipeline leaks using SCADA data, mass balance, acoustic sensors, and computational pipeline monitoring.",
        "severity": "critical",
        "category": "leak_detection",
        "root_causes": ["corrosion", "third_party_damage", "material_defect", "ground_movement", "fatigue"],
        "ai_solution": "Multi-method leak detection combining mass balance, negative pressure wave, acoustic emission, and machine learning for high sensitivity and low false alarm rate.",
        "code": "class PipelineLeakDetector:\n    def __init__(self):\n        self.methods = ['mass_balance', 'negative_pressure', 'acoustic', 'statistical']\n        self.sensitivity = 0.01  # 1% of flow rate\n\n    def detect(self, flow_in, flow_out, pressure_up, pressure_down, temperature, acoustic_data, scada_data) -> dict:\n        mass_balance = self._mass_balance(flow_in, flow_out)\n        pressure_wave = self._negative_pressure_wave(pressure_up, pressure_down, acoustic_data)\n        acoustic_result = self._acoustic_analysis(acoustic_data)\n        ml_result = self._ml_detection(scada_data)\n\n        leak_detected = any([mass_balance['leak'], pressure_wave['leak'], acoustic_result['leak'], ml_result['leak']])\n        confidence = self._confidence_score(mass_balance, pressure_wave, acoustic_result, ml_result)\n        location = self._localize(mass_balance, pressure_wave, acoustic_result)\n\n        return {\n            'leak_detected': leak_detected,\n            'confidence': float(confidence),\n            'location_estimate': location,\n            'mass_balance_result': mass_balance,\n            'pressure_wave_result': pressure_wave,\n            'acoustic_result': acoustic_result,\n            'ml_result': ml_result,\n            'estimated_leak_rate': float(mass_balance.get('leak_rate', 0)),\n            'response_actions': self._response_actions(leak_detected, confidence, mass_balance.get('leak_rate', 0))\n        }\n\n    def _mass_balance(self, q_in, q_out):\n        diff = q_in - q_out\n        threshold = q_in * self.sensitivity\n        return {'difference': diff, 'threshold': threshold, 'leak': abs(diff) > threshold, 'leak_rate': max(0, diff)}\n\n    def _negative_pressure_wave(self, p_up, p_down, acoustic):\n        rate_of_change = (p_up - p_down) / 100  # simplified\n        return {'pressure_slope': rate_of_change, 'leak': rate_of_change < -0.5, 'arrival_time': 0}\n\n    def _confidence_score(self, *results):\n        votes = sum(1 for r in results if r.get('leak'))\n        return votes / len(results)\n\n    def _response_actions(self, detected, confidence, rate):\n        if detected and confidence > 0.7:\n            return ['IMMEDIATE: Section isolation', 'Emergency response team', 'Notify authorities', 'Investigate leak source']\n        if detected and confidence > 0.4:\n            return ['Verify with field inspection', 'Increase monitoring frequency', 'Check recent activities near pipeline']\n        return ['Continue routine monitoring']",
        "prompt": "Pipeline leak detection analysis:\nFlow In: {flow_in} bbl/hr, Flow Out: {flow_out} bbl/hr\nUpstream Pressure: {p_up} psi, Downstream: {p_down} psi\nTemperature: {temp}°F\nAcoustic Data: {acoustic}\nSCADA Data: {scada}\n\nProvide:\n1. Leak detection probability\n2. Confidence level\n3. Estimated leak location\n4. Leak rate estimation\n5. Emergency response actions",
        "kpis_affected": ["leak_detection_rate", "false_alarm_rate", "response_time", "pipeline_availability"],
        "real_time_params": ["flow_rate", "pressure", "temperature", "acoustic_emission", "mass_balance"]
    },
    {
        "id": "PL-002",
        "title": "Pipeline Integrity Assessment",
        "description": "Continuous evaluation of pipeline condition using inline inspection data, corrosion growth modeling, and remaining life prediction.",
        "severity": "high",
        "category": "integrity_management",
        "root_causes": ["internal_corrosion", "external_corrosion", "erosion", "stress_corrosion_cracking", "manufacturing_defects"],
        "ai_solution": "Integrity assessment using inspection data integration, corrosion growth modeling, and risk-based assessment prioritization.",
        "code": "class PipelineIntegrityAssessor:\n    def __init__(self, pipeline_config):\n        self.config = pipeline_config\n\n    def assess(self, wall_thickness, corrosion_depth, crack_length, dent_depth, coating_condition) -> dict:\n        maop = self._maop_calculation(wall_thickness, corrosion_depth)\n        remaining_strength = self._remaining_strength(wall_thickness, corrosion_depth, crack_length)\n        corrosion_growth = self._corrosion_growth(corrosion_depth)\n        remaining_life = self._remaining_life(wall_thickness, corrosion_depth, corrosion_growth)\n        risk_score = self._risk_score(maop, remaining_strength, remaining_life)\n\n        return {\n            'maop_psi': float(maop),\n            'design_pressure_psi': float(self.config['design_pressure']),\n            'remaining_strength_pct': float(remaining_strength * 100),\n            'wall_thickness_remaining_in': float(wall_thickness - corrosion_depth),\n            'corrosion_rate_mpy': float(corrosion_growth),\n            'remaining_life_years': float(remaining_life),\n            'risk_score': float(risk_score),\n            'integrity_status': 'ACCEPTABLE' if risk_score < 0.3 else 'MONITOR' if risk_score < 0.7 else 'INTERVENE',\n            'repair_priority': self._repair_priority(risk_score, remaining_life),\n            'recommended_actions': self._actions(risk_score, remaining_life, remaining_strength)\n        }\n\n    def _maop_calculation(self, wt, depth):\n        effective = wt - depth\n        return 2 * self.config['yield_strength'] * effective / self.config['diameter'] * 0.875\n\n    def _remaining_strength(self, wt, depth, crack):\n        remaining = wt - depth\n        return remaining / wt if wt > 0 else 0\n\n    def _remaining_life(self, wt, depth, growth):\n        min_thickness = self.config['min_wall']\n        remaining = wt - depth - min_thickness\n        return max(0, remaining / (growth / 1000)) if growth > 0 else 999\n\n    def _actions(self, risk, life, strength):\n        if risk > 0.7: return ['URGENT: Hydrotest or repair', 'Reduce operating pressure', 'Schedule emergency repair']\n        if risk > 0.3: return ['Monitor corrosion growth', 'Plan repair during next shutdown', 'Consider sleeve installation']\n        return ['Continue integrity monitoring', 'Schedule next inspection']",
        "prompt": "Pipeline integrity assessment:\nWall Thickness: {wt} in, Corrosion Depth: {depth} in\nCrack Length: {crack} in, Dent Depth: {dent} in\nCoating Condition: {coating}\nDesign Pressure: {dp} psi\n\nProvide:\n1. MAOP calculation\n2. Remaining strength assessment\n3. Corrosion growth rate\n4. Remaining life prediction\n5. Risk-based repair prioritization",
        "kpis_affected": ["pipeline_integrity", "remaining_life", "risk_score", "repair_cost"],
        "real_time_params": ["wall_thickness", "corrosion_depth", "pressure", "temperature", "flow_rate"]
    },
    {
        "id": "PL-003",
        "title": "Pipeline Flow Optimization",
        "description": "Optimizing pipeline throughput, pressure management, and energy consumption while maintaining product quality and delivery schedules.",
        "severity": "medium",
        "category": "operations",
        "root_causes": ["hydraulic_inefficiency", "compressor_pump_performance", "batch_sequencing", "demand_variability"],
        "ai_solution": "Pipeline hydraulic modeling with real-time optimization of pump/compressor operations and batch scheduling.",
        "code": "class PipelineFlowOptimizer:\n    def __init__(self, pipeline_config):\n        self.config = pipeline_config\n\n    def optimize(self, flow_rate, pressure_profile, pump_power, product_batch, temperature) -> dict:\n        hydraulic_efficiency = self._hydraulic_efficiency(flow_rate, pressure_profile, pump_power)\n        energy_consumption = self._energy_analysis(pump_power, flow_rate)\n        throughput_optimization = self._throughput_optimize(flow_rate, pressure_profile)\n        batch_schedule = self._batch_optimize(product_batch)\n\n        return {\n            'hydraulic_efficiency_pct': float(hydraulic_efficiency * 100),\n            'energy_per_barrel_kwh': float(energy_consumption['per_barrel']),\n            'pump_power_kw': float(pump_power),\n            'throughput_optimization': throughput_optimization,\n            'pressure_optimization': self._pressure_optimize(pressure_profile),\n            'batch_schedule': batch_schedule,\n            'energy_savings_potential': float(energy_consumption['savings']),\n            'recommended_pump_settings': self._pump_settings(flow_rate, pressure_profile)\n        }\n\n    def _hydraulic_efficiency(self, q, pressures, power):\n        hydraulic_power = q * 5.615 * sum(pressures) / 1000 * 0.00001\n        return hydraulic_power / power if power > 0 else 0\n\n    def _energy_analysis(self, power, q):\n        per_barrel = power / (q * 5.615) if q > 0 else 0\n        return {'per_barrel': per_barrel, 'savings': per_barrel * 0.15}\n\n    def _pressure_optimize(self, profile):\n        return {'optimal_profile': profile, 'adjustments': []}",
        "prompt": "Pipeline flow optimization:\nFlow Rate: {flow} bbl/day\nPressure Profile: {pressure}\nPump Power: {power} kW\nProduct Batch: {batch}\nTemperature: {temp}°F\n\nProvide:\n1. Hydraulic efficiency analysis\n2. Energy consumption assessment\n3. Throughput optimization\n4. Pump settings optimization\n5. Energy savings opportunities",
        "kpis_affected": ["throughput", "energy_per_barrel", "pump_efficiency", "delivery_schedule"],
        "real_time_params": ["flow_rate", "pressure", "pump_power", "temperature", "product_properties"]
    },
    {
        "id": "PL-004",
        "title": "Batch Interface Tracking",
        "description": "Tracking product interfaces in multi-product pipelines to minimize contamination and ensure product quality at delivery points.",
        "severity": "medium",
        "category": "product_quality",
        "root_causes": ["interface_mixing", "incorrect_sequencing", "flow_turbulence", "inadequate_separator"],
        "ai_solution": "Interface tracking using real-time densitometry, colorimetry, and flow modeling to optimize batch sequencing and cut points.",
        "code": "class BatchInterfaceTracker:\n    def __init__(self):\n        self.interface_history = []\n\n    def track(self, density, viscosity, color, flow_rate, batch_position) -> dict:\n        interface_detected = self._detect_interface(density, viscosity, color)\n        mixing_length = self._mixing_length(flow_rate)\n        quality_status = self._quality_status(density, viscosity)\n        cut_point = self._optimal_cut(batch_position, interface_detected)\n\n        return {\n            'interface_detected': interface_detected,\n            'mixing_length_miles': float(mixing_length),\n            'product_quality': quality_status,\n            'optimal_cut_point': cut_point,\n            'contamination_volume_bbl': float(self._contamination_vol(mixing_length)),\n            'batch_schedule_adjustment': self._schedule_adjustment(interface_detected),\n            'delivery_quality_compliance': quality_status['compliant']\n        }\n\n    def _detect_interface(self, density, viscosity, color):\n        return density > 0.05 or viscosity > 0.1  # simplified thresholds\n\n    def _quality_status(self, density, viscosity):\n        compliant = abs(density - 0.85) < 0.01 and abs(viscosity - 10) < 2\n        return {'density': density, 'viscosity': viscosity, 'compliant': compliant}\n\n    def _optimal_cut(self, position, interface):\n        if interface: return position * 0.98  # cut early\n        return position",
        "prompt": "Batch interface tracking:\nDensity: {density} g/cm³, Viscosity: {visc} cSt\nColor Index: {color}, Flow Rate: {flow} bbl/day\nBatch Position: {position} miles\n\nProvide:\n1. Interface detection status\n2. Mixing length estimation\n3. Product quality compliance\n4. Optimal cut point\n5. Contamination minimization",
        "kpis_affected": ["interface_detection", "contamination_volume", "product_quality", "batch_efficiency"],
        "real_time_params": ["density", "viscosity", "color", "flow_rate", "temperature"]
    },
    {
        "id": "PL-005",
        "title": "Pipeline Cathodic Protection Monitoring",
        "description": "Monitoring cathodic protection systems to prevent external corrosion of buried pipelines including impressed current and sacrificial anode systems.",
        "severity": "high",
        "category": "corrosion_protection",
        "root_causes": ["rectifier_failure", "anode_depletion", "soil_resistance_change", "coating_damage", "stray_current"],
        "ai_solution": "CP monitoring with automated survey analysis, rectifier health monitoring, and coating condition assessment.",
        "code": "class CathodicProtectionMonitor:\n    def __init__(self):\n        self.protection_criteria = {'pipe_to_soil': -0.85, 'polarization_shift': 0.1}\n\n    def monitor(self, pipe_to_soil_potential, rectifier_current, anode_resistance, coating_condition, survey_data) -> dict:\n        protection_status = self._protection_status(pipe_to_soil_potential)\n        rectifier_health = self._rectifier_health(rectifier_current, anode_resistance)\n        coating_condition = self._assess_coating(coating_condition)\n        risk_areas = self._identify_risk(survey_data)\n\n        return {\n            'pipe_to_soil_potential_mv': float(pipe_to_soil_potential),\n            'protection_adequate': protection_status['adequate'],\n            'protection_status': protection_status['status'],\n            'rectifier_current_amp': float(rectifier_current),\n            'rectifier_health': rectifier_health,\n            'anode_resistance_ohm': float(anode_resistance),\n            'coating_condition': coating_condition,\n            'risk_areas': risk_areas,\n            'maintenance_actions': self._maintenance(protection_status, rectifier_health, risk_areas),\n            'survey_schedule': self._survey_schedule(protection_status)\n        }\n\n    def _protection_status(self, pts):\n        if pts < -0.85: return {'adequate': True, 'status': 'PROTECTED'}\n        if pts < -0.75: return {'adequate': False, 'status': 'MARGINAL'}\n        return {'adequate': False, 'status': 'UNPROTECTED'}\n\n    def _maintenance(self, prot, rect, risk):\n        actions = []\n        if not prot['adequate']: actions.extend(['Adjust rectifier output', 'Check anode condition', 'Consider additional anodes'])\n        if rect == 'FAULTY': actions.append('Repair or replace rectifier')\n        if risk: actions.append(f'Investigate risk areas: {risk}')\n        return actions",
        "prompt": "Cathodic protection monitoring:\nPipe-to-Soil Potential: {pts} mV\nRectifier Current: {current} A\nAnode Resistance: {resistance} Ω\nCoating Condition: {coating}\nSurvey Data: {survey}\n\nProvide:\n1. Protection adequacy assessment\n2. Rectifier system health\n3. Coating condition evaluation\n4. Risk area identification\n5. Maintenance recommendations",
        "kpis_affected": ["protection_status", "corrosion_rate", "system_uptime", "maintenance_cost"],
        "real_time_params": ["pipe_to_soil_potential", "rectifier_current", "anode_resistance", "soil_resistance"]
    }
]

# Generate remaining pipeline problems
_pl_categories = {
    "pipeline_operations": [
        ("Pipeline start-up and shut-down", "manage safe start-up and shutdown procedures", "high"),
        ("Pipeline pigging operations", "optimize and monitor pipeline pigging", "medium"),
        ("Pipeline drying operations", "manage pipeline drying before commissioning", "low"),
        ("Pipeline hydrostatic testing", "perform and analyze pressure tests", "high"),
        ("Pipeline inertia management", "manage pressure surges during valve operations", "high"),
        ("Pipeline product segregation", "maintain product quality during transport", "medium"),
        ("Pipeline demand optimization", "match supply with delivery schedules", "medium"),
        ("Pipeline maintenance planning", "schedule preventive maintenance activities", "medium"),
    ],
    "corrosion_management": [
        ("Internal corrosion monitoring", "track internal corrosion rates", "high"),
        ("External corrosion monitoring", "assess external corrosion threats", "high"),
        ("Microbiological corrosion control", "manage MIC in pipelines", "high"),
        ("Corrosion inhibitor optimization", "optimize inhibitor injection rates", "high"),
        ("Corrosion probe data analysis", "interpret corrosion probe readings", "medium"),
        ("Corrosion under insulation detection", "identify CUI in insulated lines", "high"),
        ("Galvanic corrosion assessment", "evaluate galvanic coupling effects", "medium"),
        ("Stress corrosion cracking monitoring", "monitor for SCC in pipelines", "critical"),
    ],
    "integrity_management": [
        ("Risk-based inspection planning", "prioritize inspection based on risk", "high"),
        ("Fitness-for-service assessment", "evaluate pipeline condition against standards", "high"),
        ("Defect assessment and repair", "evaluate and repair defects", "high"),
        ("Pressure testing and requalification", "requalify pipeline through pressure testing", "high"),
        ("In-line inspection data analysis", "interpret ILI data accurately", "high"),
        ("External assessment methods", "use ECDA/DCDA for external assessment", "high"),
        ("Repair and rehabilitation", "select and implement repair methods", "high"),
        ("Decommissioning assessment", "plan pipeline decommissioning", "medium"),
    ],
    "monitoring_systems": [
        ("SCADA system optimization", "optimize SCADA data acquisition", "high"),
        ("Fiber optic monitoring", "deploy and interpret DTS/DAS systems", "high"),
        ("Satellite monitoring", "use satellite imagery for ROW monitoring", "medium"),
        ("Drone inspection systems", "deploy drones for pipeline inspection", "medium"),
        ("Acoustic emission monitoring", "monitor acoustic signatures", "high"),
        ("Ground penetrating radar", "locate and assess buried pipelines", "medium"),
        ("Real-time transient modeling", "model pipeline hydraulics in real-time", "high"),
        ("Integrated leak detection systems", "combine multiple detection methods", "critical"),
    ],
    "product_quality": [
        ("Product specification compliance", "ensure products meet specifications", "high"),
        ("Contamination prevention", "prevent cross-contamination", "high"),
        ("Water removal from pipelines", "manage water in hydrocarbon pipelines", "medium"),
        ("Batch tracking and scheduling", "optimize batch sequencing", "medium"),
        ("Product loss accounting", "track product losses through pipeline", "high"),
        ("Measurement and metering", "ensure accurate flow measurement", "high"),
        ("Product blending optimization", "optimize product blending in-line", "medium"),
        ("Quality lab integration", "integrate lab results with pipeline ops", "medium"),
    ],
    "safety_systems": [
        ("Emergency shutdown systems", "manage pipeline ESD systems", "critical"),
        ("Pressure relief systems", "maintain pressure relief devices", "critical"),
        ("Fire and gas detection", "protect pipeline facilities", "high"),
        ("Emergency response planning", "maintain emergency response capability", "high"),
        ("Public awareness programs", "inform public about pipeline safety", "medium"),
        ("Damage prevention programs", "prevent third-party damage", "high"),
        ("Operating procedures management", "maintain current operating procedures", "medium"),
        ("Incident investigation", "investigate pipeline incidents", "high"),
    ],
    "environmental": [
        ("Right-of-way monitoring", "maintain pipeline ROW condition", "medium"),
        ("Environmental compliance", "meet environmental regulations", "high"),
        ("Spill response planning", "prepare for potential spills", "high"),
        ("Wetland and water crossing protection", "protect sensitive areas", "high"),
        ("Air emission monitoring", "monitor facility emissions", "medium"),
        ("Noise monitoring", "manage noise at compressor stations", "low"),
        ("Wildlife impact mitigation", "minimize impact on wildlife", "low"),
        ("Reclamation and restoration", "restore disturbed areas", "low"),
    ],
    "compression_and_pumping": [
        ("Compressor station optimization", "optimize compressor performance", "high"),
        ("Pump station operations", "manage pump station efficiency", "high"),
        ("Gas turbine performance", "monitor gas turbine health", "high"),
        ("Motor and drive monitoring", "track electrical drive condition", "medium"),
        ("Cooling system management", "maintain cooling systems", "medium"),
        ("Fuel gas system optimization", "minimize fuel gas consumption", "medium"),
        ("Lubrication system monitoring", "manage lubrication systems", "low"),
        ("Vibration monitoring", "track rotating equipment vibration", "high"),
    ],
    "planning_and_scheduling": [
        ("Batch scheduling optimization", "optimize batch sequencing", "high"),
        ("Capacity planning", "plan for future capacity needs", "medium"),
        ("Demand forecasting", "predict pipeline demand", "high"),
        ("Maintenance scheduling", "optimize maintenance windows", "medium"),
        ("Turnaround planning", "plan major maintenance events", "medium"),
        ("Capital project planning", "plan pipeline expansion projects", "medium"),
        ("Workforce scheduling", "optimize workforce allocation", "low"),
        ("Budget planning and tracking", "manage pipeline budgets", "medium"),
    ],
    "regulatory_compliance": [
        ("DOT compliance", "meet DOT pipeline safety regulations", "critical"),
        ("PHMSA reporting", "submit required PHMSA reports", "high"),
        ("State regulatory compliance", "meet state-specific requirements", "high"),
        ("Environmental permits", "maintain environmental permits", "high"),
        ("Right-of-way agreements", "comply with ROW agreements", "medium"),
        ("Safety management systems", "implement SMS for pipelines", "high"),
        ("Audit preparation", "prepare for regulatory audits", "high"),
        ("Compliance training", "ensure personnel compliance training", "medium"),
    ]
}

_counter = 6
for category, items in _pl_categories.items():
    for title, desc, severity in items:
        PIPELINE_PROBLEMS.append({
            "id": f"PL-{_counter:03d}",
            "title": title,
            "description": f"{title}: {desc}. Pipeline transportation optimization and integrity management.",
            "severity": severity,
            "category": category,
            "root_causes": [category],
            "ai_solution": f"AI-powered {title.lower()} for pipeline transportation excellence.",
            "code": f"class {title.replace(' ', '').replace('-', '')}Monitor:\n    def __init__(self):\n        self.threshold = 0.75\n\n    def analyze(self, **kwargs) -> dict:\n        status = self._evaluate(kwargs)\n        return {{'status': 'OK' if status > self.threshold else 'NEEDS_ATTENTION', 'score': status}}",
            "prompt": f"Analyze {title.lower()} with parameters: {{params}}. Provide assessment and optimization recommendations.",
            "kpis_affected": ["pipeline_availability", "throughput", "safety_score", "cost_per_barrel"],
            "real_time_params": ["flow_rate", "pressure", "temperature", "composition", "equipment_status"]
        })
        _counter += 1

# Additional pipeline problems
_EXTRA_PIPELINE = [
    {"id": "PL-086", "title": "Pipeline pigging optimization", "description": "Optimize pigging operations for cleaning, inspection, and batch separation.", "severity": "medium", "category": "pipeline_operations", "root_causes": ["wax_buildup", "scale_deposition", "batch_mixing"], "ai_solution": "AI-driven pigging schedule optimization based on flow performance and deposit modeling.", "code": "class PiggingOptimizer:\n    def optimize(self, deposit_rate, flow_performance):\n        return {'optimal_frequency': 'monthly', 'pig_type': 'smart_pig'}", "prompt": "Optimize pigging for pipeline={pipeline}", "kpis_affected": ["throughput", "maintenance_cost", "pipeline_integrity"], "real_time_params": ["flow_rate", "pressure_drop", "deposit_thickness"]},
    {"id": "PL-087", "title": "Pipeline surge analysis", "description": "Analyze and prevent pressure surges from valve operations and pump starts/stops.", "severity": "high", "category": "pipeline_operations", "root_causes": ["rapid_valve_closure", "pump_trip", "power_failure"], "ai_solution": "Real-time surge analysis with automated valve speed control and surge protection.", "code": "class SurgeAnalyzer:\n    def analyze(self, valve_speed, pump_status):\n        return {'surge_risk': 'LOW', 'max_pressure': 1050}", "prompt": "Analyze surge risk for pipeline={pipeline}", "kpis_affected": ["surge_pressure", "pipeline_integrity", "safety"], "real_time_params": ["valve_position", "pump_speed", "pressure"]},
    {"id": "PL-088", "title": "Pipeline wax deposition modeling", "description": "Model and predict wax deposition in crude oil pipelines for pigging optimization.", "severity": "high", "category": "flow_assurance", "root_causes": ["wax_crystallization", "cold_pipeline", "insufficient_insulation"], "ai_solution": "Wax deposition modeling using thermal-hydraulic simulation and deposit growth prediction.", "code": "class WaxDepositionModel:\n    def model(self, temperature, flow_rate, wax_content):\n        return {'deposition_rate': 0.5, 'pigging_needed_days': 30}", "prompt": "Model wax deposition for pipeline={pipeline}", "kpis_affected": ["deposition_rate", "pressure_drop", "pigging_frequency"], "real_time_params": ["temperature", "flow_rate", "wax_content", "oil_composition"]},
    {"id": "PL-089", "title": "Pipeline leak detection system validation", "description": "Validate and calibrate leak detection systems for maximum sensitivity and minimum false alarms.", "severity": "high", "category": "leak_detection", "root_causes": ["calibration_drift", "environmental_interference", "sensor_degradation"], "ai_solution": "Automated leak detection system validation using statistical analysis and simulated leaks.", "code": "class LeakDetectionValidator:\n    def validate(self, lds_data, simulated_leaks):\n        return {'sensitivity': 0.95, 'false_alarm_rate': 0.01}", "prompt": "Validate leak detection system for pipeline={pipeline}", "kpis_affected": ["detection_sensitivity", "false_alarm_rate", "response_time"], "real_time_params": ["lds_data", "simulated_data", "environmental_data"]},
    {"id": "PL-090", "title": "Pipeline right-of-way monitoring", "description": "Monitor pipeline right-of-way for encroachment, vegetation, and third-party activities.", "severity": "medium", "category": "integrity_management", "root_causes": ["encroachment", "vegetation_intrusion", "construction_near_pipeline"], "ai_solution": "ROW monitoring using satellite imagery, drones, and ground patrol data integration.", "code": "class ROWMonitor:\n    def monitor(self, satellite_data, patrol_data):\n        return {'encroachments': 2, 'risk_level': 'MODERATE'}", "prompt": "Monitor ROW for pipeline={pipeline}", "kpis_affected": ["encroachment_count", "damage_prevention", "safety_score"], "real_time_params": ["satellite_data", "patrol_data", "call_before_you_dig"]},
    {"id": "PL-091", "title": "Pipeline compressor station optimization", "description": "Optimize gas compressor station operations for maximum throughput and minimum fuel consumption.", "severity": "high", "category": "compression_and_pumping", "root_causes": ["inefficient_operation", "high_fuel_consumption", "maintenance_issues"], "ai_solution": "Compressor station optimization using real-time performance monitoring and load balancing.", "code": "class CompressorStationOptimizer:\n    def optimize(self, compressor_data, pipeline_demand):\n        return {'optimal_load_share': {'C1': 0.6, 'C2': 0.4}, 'fuel_savings': 0.1}", "prompt": "Optimize compressor station for station={station}", "kpis_affected": ["fuel_efficiency", "throughput", "maintenance_cost"], "real_time_params": ["compressor_data", "demand", "fuel_consumption"]},
    {"id": "PL-092", "title": "Pipeline product quality monitoring", "description": "Monitor pipeline product quality including density, viscosity, and contamination.", "severity": "medium", "category": "product_quality", "root_causes": ["contamination", "interface_mixing", "off_spec_product"], "ai_solution": "Real-time product quality monitoring using inline analyzers and sampling systems.", "code": "class ProductQualityMonitor:\n    def monitor(self, analyzer_data, specifications):\n        return {'quality_status': 'ON_SPEC', 'deviations': []}", "prompt": "Monitor product quality for pipeline={pipeline}", "kpis_affected": ["product_quality", "specification_compliance", "customer_satisfaction"], "real_time_params": ["density", "viscosity", "sulfur_content", "water_content"]},
    {"id": "PL-093", "title": "Pipeline emergency response planning", "description": "Develop and maintain pipeline emergency response plans with community coordination.", "severity": "critical", "category": "safety_systems", "root_causes": ["inadequate_plans", "community_unawareness", "response_delays"], "ai_solution": "Emergency response plan optimization using scenario modeling and community engagement tracking.", "code": "class EmergencyResponsePlanner:\n    def plan(self, pipeline_data, community_data):\n        return {'plan_status': 'CURRENT', 'drill_frequency': 'semi_annual'}", "prompt": "Plan emergency response for pipeline={pipeline}", "kpis_affected": ["response_time", "community_safety", "plan_compliance"], "real_time_params": ["pipeline_data", "community_data", "drill_data"]},
    {"id": "PL-094", "title": "Pipeline environmental impact monitoring", "description": "Monitor environmental conditions along pipeline route for impact assessment.", "severity": "medium", "category": "environmental", "root_causes": ["ecosystem_disruption", "soil_erosion", "water_contamination"], "ai_solution": "Environmental monitoring using remote sensing, ground sensors, and ecological surveys.", "code": "class EnvironmentalMonitor:\n    def monitor(self, environmental_data):\n        return {'impact_score': 0.15, 'compliance': 'COMPLIANT'}", "prompt": "Monitor environmental impact for pipeline={pipeline}", "kpis_affected": ["environmental_impact", "compliance", "biodiversity"], "real_time_params": ["water_quality", "soil_data", "vegetation_data"]},
    {"id": "PL-095", "title": "Pipeline cathodic protection survey", "description": "Automated CP survey execution and analysis for pipeline corrosion prevention.", "severity": "high", "category": "corrosion_management", "root_causes": ["cp_system_failure", "anode_depletion", "coating_damage"], "ai_solution": "Automated CP survey with data analysis and compliance reporting.", "code": "class CPSurvey:\n    def survey(self, survey_data, criteria):\n        return {'compliance_rate': 0.95, 'problem_areas': 3}", "prompt": "Execute CP survey for pipeline={pipeline}", "kpis_affected": ["cp_compliance", "corrosion_rate", "anode_life"], "real_time_params": ["pipe_to_soil_potential", "rectifier_current", "soil_resistance"]},
    {"id": "PL-096", "title": "Pipeline valve maintenance optimization", "description": "Optimize valve testing and maintenance schedules for pipeline isolation capabilities.", "severity": "high", "category": "pipeline_operations", "root_causes": ["valve_malfunction", "inadequate_testing", "corrosion"], "ai_solution": "Valve maintenance optimization using condition monitoring and criticality analysis.", "code": "class ValveMaintenanceOptimizer:\n    def optimize(self, valve_condition, criticality):\n        return {'maintenance_priority': 'HIGH', 'next_test': '30_days'}", "prompt": "Optimize valve maintenance for pipeline={pipeline}", "kpis_affected": ["valve_reliability", "isolation_capability", "maintenance_cost"], "real_time_params": ["valve_condition", "test_results", "operating_history"]},
    {"id": "PL-097", "title": "Pipeline smart pig data analysis", "description": "Analyze inline inspection data for defect identification and integrity assessment.", "severity": "high", "category": "integrity_management", "root_causes": ["data_volume", "defect_complexity", "analysis_delay"], "ai_solution": "AI-powered ILI data analysis for automated defect detection and risk ranking.", "code": "class ILIAnalyzer:\n    def analyze(self, ili_data, pipeline_data):\n        return {'defects_found': 25, 'critical_defects': 2, 'risk_ranking': []}", "prompt": "Analyze ILI data for pipeline={pipeline}", "kpis_affected": ["defect_detection", "risk_ranking", "analysis_speed"], "real_time_params": ["ili_data", "pipeline_data", "corrosion_data"]},
    {"id": "PL-098", "title": "Pipeline hydraulic modeling", "description": "Real-time hydraulic modeling for pipeline operations optimization and planning.", "severity": "medium", "category": "pipeline_operations", "root_causes": ["model_inaccuracy", "unsteady_state", "demand_variability"], "ai_solution": "Real-time hydraulic model calibration and optimization using SCADA data integration.", "code": "class HydraulicModel:\n    def model(self, scada_data, pipeline_config):\n        return {'model_accuracy': 0.95, 'optimization_potential': 0.1}", "prompt": "Run hydraulic model for pipeline={pipeline}", "kpis_affected": ["model_accuracy", "throughput_optimization", "energy_efficiency"], "real_time_params": ["pressure", "flow_rate", "temperature", "composition"]},
    {"id": "PL-099", "title": "Pipeline asset integrity management system", "description": "Integrated pipeline integrity management system combining all integrity data sources.", "severity": "high", "category": "integrity_management", "root_causes": ["data_silos", "incomplete_assessment", "delayed_response"], "ai_solution": "Integrated AIM system with automated risk assessment and maintenance planning.", "code": "class AIMSystem:\n    def manage(self, integrity_data):\n        return {'overall_integrity_score': 0.88, 'high_risk_segments': 5}", "prompt": "Manage pipeline integrity for pipeline={pipeline}", "kpis_affected": ["integrity_score", "risk_management", "maintenance_planning"], "real_time_params": ["inspection_data", "corrosion_data", "operating_data"]},
    {"id": "PL-100", "title": "Pipeline digital twin deployment", "description": "Deploy and maintain digital twin for pipeline operations simulation and optimization.", "severity": "high", "category": "monitoring_systems", "root_causes": ["model_drift", "data_quality", "integration_complexity"], "ai_solution": "Pipeline digital twin with real-time calibration and scenario simulation capabilities.", "code": "class PipelineDigitalTwin:\n    def simulate(self, scenario, current_state):\n        return {'simulation_results': {}, 'recommendations': []}", "prompt": "Deploy digital twin for pipeline={pipeline}", "kpis_affected": ["model_accuracy", "simulation_speed", "decision_support"], "real_time_params": ["scada_data", "weather_data", "demand_data"]},
]

PIPELINE_PROBLEMS.extend(_EXTRA_PIPELINE)
