"""Equipment & Machinery - 100 Real-Time Production Issues"""
EQUIPMENT_PROBLEMS = [
    {
        "id": "EQ-001",
        "title": "Centrifugal Pump Cavitation",
        "description": "Formation and collapse of vapor bubbles in pump suction causing performance degradation, noise, vibration, and impeller damage.",
        "severity": "high",
        "category": "rotating_equipment",
        "root_causes": ["low_suction_pressure", "high_fluid_temperature", "plugged_strainer", "undersized_suction"],
        "ai_solution": "Cavitation detection using vibration analysis, acoustic emission monitoring, and NPSH margin tracking to prevent damage.",
        "code": "class CavitationDetector:\n    def __init__(self):\n        self.npshr_cache = {}\n\n    def analyze(self, suction_pressure, discharge_pressure, flow_rate, vibration, temperature, fluid_vapor_pressure, pump_speed) -> dict:\n        npsh_available = self._npsh_a(suction_pressure, fluid_vapor_pressure, temperature)\n        npsh_required = self._npsh_r(pump_speed, flow_rate)\n        cavitation_index = npsh_available / npsh_required if npsh_required > 0 else 1\n        vibration_signature = self._vibration_analysis(vibration)\n\n        return {\n            'npsh_available_psi': float(npsh_available),\n            'npsh_required_psi': float(npsh_required),\n            'cavitation_index': float(cavitation_index),\n            'cavitation_detected': cavitation_index < 1.0,\n            'cavitation_severity': 'SEVERE' if cavitation_index < 0.7 else 'MODERATE' if cavitation_index < 1.0 else 'NONE',\n            'vibration_signature': vibration_signature,\n            'impeller_damage_risk': float(max(0, (1 - cavitation_index) * 100)),\n            'performance_degradation_pct': float(max(0, (1 - min(1, cavitation_index)) * 30)),\n            'corrective_actions': self._actions(cavitation_index, suction_pressure, temperature)\n        }\n\n    def _npsh_a(self, p_suction, p_vapor, temp):\n        return (p_suction - p_vapor) * 0.433 - (temp - 60) * 0.01\n\n    def _actions(self, index, p_suction, temp):\n        if index < 0.7:\n            return ['IMMEDIATE: Reduce flow rate', 'Increase suction pressure', 'Check for plugged strainer', 'Verify suction line size']\n        if index < 1.0:\n            return ['Monitor vibration trends', 'Check suction strainer', 'Verify fluid level in supply tank']\n        return ['Normal operation - continue monitoring']",
        "prompt": "Cavitation analysis for pump:\nSuction Pressure: {suction} psi, Discharge: {discharge} psi\nFlow Rate: {flow} gpm, Temperature: {temp}°F\nVibration: {vibration} mm/s RMS\nFluid Vapor Pressure: {vp} psi, Pump Speed: {speed} RPM\n\nProvide:\n1. NPSH available vs required\n2. Cavitation index and severity\n3. Impeller damage assessment\n4. Performance impact\n5. Corrective actions",
        "kpis_affected": ["pump_efficiency", "vibration_level", "npsh_margin", "impeller_life"],
        "real_time_params": ["suction_pressure", "discharge_pressure", "flow_rate", "vibration", "temperature"]
    },
    {
        "id": "EQ-002",
        "title": "Compressor Performance Degradation",
        "description": "Gas compressor efficiency loss due to fouling, valve leakage, seal degradation, or intercooler fouling reducing capacity and increasing energy consumption.",
        "severity": "high",
        "category": "rotating_equipment",
        "root_causes": ["fouling", "valve_leakage", "seal_wear", "intercooler_fouling", "gas_composition_change"],
        "ai_solution": "Compressor performance monitoring using thermodynamic analysis, valve impact detection, and predictive maintenance scheduling.",
        "code": "class CompressorHealthMonitor:\n    def __init__(self):\n        self.design_curve = None\n\n    def analyze(self, suction_pressure, discharge_pressure, suction_temp, discharge_temp, flow_rate, power_consumption, vibration, valve_temps) -> dict:\n        poly_efficiency = self._polytropic_efficiency(suction_pressure, discharge_pressure, suction_temp, discharge_temp)\n        capacity_ratio = self._capacity_ratio(flow_rate)\n        power_specific = power_consumption / flow_rate if flow_rate > 0 else float('inf')\n        valve_health = self._valve_health(valve_temps, vibration)\n        fouling_index = self._fouling_index(poly_efficiency, capacity_ratio)\n\n        return {\n            'polytropic_efficiency_pct': float(poly_efficiency * 100),\n            'capacity_utilization_pct': float(capacity_ratio * 100),\n            'specific_power_kwh_mmscf': float(power_specific),\n            'valve_health_status': valve_health,\n            'fouling_index': float(fouling_index),\n            'performance_degradation_pct': float((1 - poly_efficiency / 0.82) * 100),\n            'energy_waste_pct': float(max(0, (1 - poly_efficiency / 0.82) * 100)),\n            'maintenance_actions': self._maintenance(fouling_index, valve_health),\n            'cleaning_schedule': self._cleaning_schedule(fouling_index)\n        }\n\n    def _polytropic_efficiency(self, p1, p2, t1, t2):\n        k = 1.4  # specific heat ratio\n        poly_exp = np.log(p2/p1) / np.log(t2/t1) if t2 > t1 and p2 > p1 else 1\n        efficiency = (k - 1) / k * poly_exp / (poly_exp - 1) if poly_exp > 1 else 0.5\n        return min(0.85, max(0.3, efficiency))\n\n    def _maintenance(self, fouling, valves):\n        actions = []\n        if fouling > 0.3: actions.append('Schedule compressor washing')\n        if any(v == 'DEGRADED' for v in valves.values()): actions.append('Inspect and replace worn valves')\n        return actions",
        "prompt": "Compressor performance analysis:\nSuction: {suction_p} psi @ {suction_t}°F\nDischarge: {discharge_p} psi @ {discharge_t}°F\nFlow: {flow} mscf/day, Power: {power} kW\nVibration: {vibration} mm/s\nValve Temperatures: {valves}\n\nProvide:\n1. Polytropic efficiency calculation\n2. Capacity utilization\n3. Valve health assessment\n4. Fouling detection\n5. Energy optimization opportunities",
        "kpis_affected": ["compressor_efficiency", "energy_consumption", "maintenance_interval", "capacity_available"],
        "real_time_params": ["suction_pressure", "discharge_pressure", "temperature", "power", "vibration"]
    },
    {
        "id": "EQ-003",
        "title": "Heat Exchanger Fouling",
        "description": "Progressive fouling of heat exchanger surfaces reducing thermal efficiency, increasing pressure drop, and potentially causing overheating or process upsets.",
        "severity": "medium",
        "category": "static_equipment",
        "root_causes": ["scaling", "biological_fouling", "particulate_deposition", "corrosion_products", "process_contamination"],
        "ai_solution": "Fouling factor monitoring and predictive cleaning optimization using temperature and pressure drop trending.",
        "code": "class HeatExchangerFoulingMonitor:\n    def __init__(self):\n        self.baseline_fouling_factor = 0.0001\n\n    def analyze(self, hot_inlet_temp, hot_outlet_temp, cold_inlet_temp, cold_outlet_temp, hot_flow, cold_flow, pressure_drop_hot, pressure_drop_cold) -> dict:\n        effectiveness = self._effectiveness(hot_inlet_temp, hot_outlet_temp, cold_inlet_temp, cold_outlet_temp)\n        fouling_factor = self._fouling_factor(effectiveness, hot_inlet_temp, cold_inlet_temp)\n        cleanliness_index = self._cleanliness(fouling_factor)\n        thermal_resistance = self._thermal_resistance(fouling_factor)\n\n        return {\n            'effectiveness_pct': float(effectiveness * 100),\n            'fouling_factor': float(fouling_factor),\n            'cleanliness_index': float(cleanliness_index),\n            'thermal_resistance': float(thermal_resistance),\n            'heat_duty_reduction_pct': float((1 - effectiveness / 0.85) * 100),\n            'energy_loss_cost_per_day': float(self._energy_cost(effectiveness)),\n            'cleaning_needed': fouling_factor > 0.0005,\n            'optimal_cleaning_date': self._next_cleaning(fouling_factor),\n            'cleaning_method': self._recommend_cleaning(fouling_factor)\n        }\n\n    def _effectiveness(self, th_in, th_out, tc_in, tc_out):\n        hot_drop = th_in - th_out\n        cold_rise = tc_out - tc_in\n        max_possible = th_in - tc_in\n        return cold_rise / max_possible if max_possible > 0 else 0\n\n    def _recommend_cleaning(self, fouling):\n        if fouling > 0.001: return 'Chemical cleaning recommended'\n        if fouling > 0.0005: return 'Mechanical cleaning acceptable'\n        return 'No cleaning needed'",
        "prompt": "Heat exchanger fouling analysis:\nHot Side: {hot_in}°F → {hot_out}°F at {hot_flow} gpm\nCold Side: {cold_in}°F → {cold_out}°F at {cold_flow} gpm\nHot Pressure Drop: {dp_hot} psi\nCold Pressure Drop: {dp_cold} psi\n\nProvide:\n1. Thermal effectiveness\n2. Fouling factor assessment\n3. Heat duty reduction\n4. Energy cost impact\n5. Optimal cleaning schedule",
        "kpis_affected": ["heat_exchanger_effectiveness", "fouling_factor", "energy_consumption", "cleaning_cost"],
        "real_time_params": ["inlet_temps", "outlet_temps", "flow_rates", "pressure_drops"]
    },
    {
        "id": "EQ-004",
        "title": "Boiler Tube Failure Prediction",
        "description": "Premature boiler tube failures from overheating, corrosion, erosion, or fatigue requiring predictive monitoring to prevent unplanned outages.",
        "severity": "high",
        "category": "thermal_equipment",
        "root_causes": ["overheating", "hydrogen_damage", "caustic_gouging", "erosion", "fatigue"],
        "ai_solution": "Tube condition monitoring using non-destructive testing data, operating condition analysis, and failure mode prediction.",
        "code": "class BoilerTubeMonitor:\n    def __init__(self):\n        self.tube_materials = {}\n\n    def analyze(self, tube_thickness, metal_temperature, steam_quality, water_chemistry, gas_composition, flow_distribution) -> dict:\n        remaining_life = self._remaining_life(tube_thickness, metal_temperature)\n        failure_mode = self._failure_mode(metal_temperature, water_chemistry, gas_composition)\n        risk_assessment = self._risk_assessment(remaining_life, failure_mode, tube_thickness)\n\n        return {\n            'wall_thickness_remaining_in': float(tube_thickness),\n            'metal_temperature_f': float(metal_temperature),\n            'remaining_life_hours': float(remaining_life),\n            'failure_mode': failure_mode,\n            'risk_level': risk_assessment['level'],\n            'probability_of_failure': float(risk_assessment['probability']),\n            'tube_condition': 'GOOD' if tube_thickness > 0.15 else 'MARGINAL' if tube_thickness > 0.1 else 'CRITICAL',\n            'recommended_actions': self._actions(risk_assessment, failure_mode),\n            'inspection_interval': self._inspection_interval(risk_assessment)\n        }\n\n    def _remaining_life(self, thickness, temp):\n        # Larson-Miller parameter approach (simplified)\n        design_thickness = 0.125\n        remaining = thickness - design_thickness\n        if remaining <= 0: return 0\n        temp_factor = max(1, (temp - 800) / 100)\n        return remaining * 100000 / temp_factor\n\n    def _failure_mode(self, temp, water_chem, gas):\n        if temp > 900: return 'OVERHEATING'\n        if water_chem.get('ph', 7) < 8: return 'ACID_CORROSION'\n        if 'H2' in gas: return 'HYDROGEN_DAMAGE'\n        return 'GENERAL_WEAR'",
        "prompt": "Boiler tube condition assessment:\nWall Thickness: {thickness} in\nMetal Temperature: {temp}°F\nWater Chemistry: pH {ph}, O2: {o2} ppb\nGas Composition: {gas}\nTube Material: {material}\nOperating Hours: {hours}\n\nProvide:\n1. Remaining life calculation\n2. Failure mode identification\n3. Risk assessment\n4. Replacement priority\n5. Inspection recommendations",
        "kpis_affected": ["tube_thickness", "remaining_life", "failure_probability", "availability"],
        "real_time_params": ["metal_temperature", "steam_pressure", "water_chemistry", "gas_composition"]
    },
    {
        "id": "EQ-005",
        "title": "Turbine Vibration Monitoring",
        "description": "Gas or steam turbine vibration exceeding acceptable levels indicating rotor imbalance, bearing wear, blade damage, or resonance conditions.",
        "severity": "critical",
        "category": "rotating_equipment",
        "root_causes": ["rotor_imbalance", "bearing_wear", "blade_damage", "misalignment", "resonance"],
        "ai_solution": "Advanced vibration analysis with orbit tracking, modal analysis, and predictive bearing life modeling.",
        "code": "class TurbineVibrationMonitor:\n    def __init__(self):\n        self.alarm_levels = {'normal': 3.0, 'alert': 5.0, 'danger': 7.0}  # mm/s RMS\n\n    def analyze(self, vibration_x, vibration_y, bearing_temp, oil_temperature, rpm, axial_position) -> dict:\n        vibration_total = np.sqrt(vibration_x**2 + vibration_y**2)\n        orbit_analysis = self._orbit(vibration_x, vibration_y)\n        bearing_health = self._bearing_health(bearing_temp, oil_temperature)\n        frequency_analysis = self._frequency_signature(vibration_x, rpm)\n        predicted_bearing_life = self._bearing_life(bearing_temp, vibration_total)\n\n        return {\n            'vibration_rms_mm_s': float(vibration_total),\n            'vibration_status': self._vibration_status(vibration_total),\n            'orbit_analysis': orbit_analysis,\n            'bearing_health_index': float(bearing_health),\n            'bearing_temp_f': float(bearing_temp),\n            'oil_temp_f': float(oil_temperature),\n            'frequency_signature': frequency_analysis,\n            'predicted_bearing_life_hours': float(predicted_bearing_life),\n            'axial_position_mm': float(axial_position),\n            'imbalance_detected': frequency_analysis.get('1x_amplitude', 0) > 3,\n            'bearing_wear_detected': bearing_health < 0.6,\n            'shutdown_recommendation': vibration_total > self.alarm_levels['danger'],\n            'corrective_actions': self._actions(vibration_total, bearing_health, frequency_analysis)\n        }\n\n    def _vibration_status(self, vib):\n        if vib > self.alarm_levels['danger']: return 'DANGER'\n        if vib > self.alarm_levels['alert']: return 'ALERT'\n        return 'NORMAL'\n\n    def _bearing_health(self, b_temp, oil_temp):\n        temp_score = max(0, 1 - (b_temp - 150) / 150)\n        oil_score = max(0, 1 - (oil_temp - 120) / 100)\n        return (temp_score + oil_score) / 2\n\n    def _actions(self, vib, bearing, freq):\n        if vib > 7: return ['IMMEDIATE SHUTDOWN', 'Inspect rotor and bearings', 'Check alignment']\n        if vib > 5: return ['Reduce load', 'Increase monitoring', 'Schedule inspection']\n        if bearing < 0.5: return ['Plan bearing replacement', 'Check lubrication', 'Monitor temperature']\n        return ['Continue monitoring']",
        "prompt": "Turbine vibration analysis:\nVibration X: {vx} mm/s, Y: {vy} mm/s\nBearing Temp: {btemp}°F, Oil Temp: {otemp}°F\nSpeed: {rpm} RPM\nAxial Position: {axial} mm\n\nProvide:\n1. Vibration severity assessment\n2. Orbit analysis\n3. Bearing health evaluation\n4. Frequency signature analysis\n5. Predicted bearing life\n6. Shutdown recommendation",
        "kpis_affected": ["vibration_level", "bearing_life", "turbine_availability", "mtbf"],
        "real_time_params": ["vibration", "bearing_temperature", "oil_temperature", "rpm", "axial_position"]
    }
]

# Generate remaining equipment problems
_eq_categories = {
    "pumps": [
        ("Pump seal failure prediction", "detect mechanical seal degradation before failure", "high"),
        ("Pump bearing degradation", "monitor bearing condition and predict remaining life", "high"),
        ("Pump impeller erosion", "track impeller wear from erosion and cavitation", "medium"),
        ("Pump alignment verification", "check and maintain proper shaft alignment", "medium"),
        ("Pump curve deviation", "compare actual performance to design curve", "medium"),
        ("Pump cavitation monitoring", "detect and prevent cavitation damage", "high"),
        ("Pump motor overload", "prevent motor damage from overload conditions", "high"),
        ("Pump flow control optimization", "optimize variable speed drive operation", "medium"),
    ],
    "compressors": [
        ("Reciprocating compressor valve condition", "monitor valve wear and leakage", "high"),
        ("Centrifugal compressor surge detection", "prevent surge conditions", "critical"),
        ("Compressor lube oil system", "monitor oil quality and supply", "high"),
        ("Compressor intercooler efficiency", "track intercooler performance", "medium"),
        ("Compressor gas seal monitoring", "verify dry gas seal condition", "high"),
        ("Compressor antisurge control", "optimize antisurge valve operation", "high"),
        ("Compressor vibration analysis", "detect mechanical issues from vibration", "high"),
        ("Compressor power optimization", "minimize energy consumption", "medium"),
    ],
    "turbines": [
        ("Turbine blade monitoring", "detect blade erosion and damage", "high"),
        ("Turbine combustion monitoring", "optimize combustion efficiency", "high"),
        ("Turbine exhaust temperature", "monitor exhaust for hot spots", "high"),
        ("Turbine lube oil system", "ensure proper lubrication", "high"),
        ("Turbine governor control", "verify speed control accuracy", "medium"),
        ("Turbine inlet filter monitoring", "track filter condition", "low"),
        ("Turbine cooling system", "maintain cooling water system", "medium"),
        ("Turbine emission monitoring", "ensure emission compliance", "high"),
    ],
    "electrical": [
        ("Transformer health monitoring", "monitor insulation and temperature", "high"),
        ("Motor insulation resistance", "test motor windings", "medium"),
        ("Power quality monitoring", "track voltage, frequency, harmonics", "medium"),
        ("Switchgear condition assessment", "evaluate switchgear health", "high"),
        ("Cable insulation monitoring", "detect cable degradation", "medium"),
        ("Grounding system verification", "verify grounding integrity", "medium"),
        ("Battery and UPS monitoring", "ensure backup power readiness", "high"),
        ("Generator protection systems", "verify relay settings and operation", "high"),
    ],
    "vessels": [
        ("Pressure vessel inspection scheduling", "manage API 510 inspections", "high"),
        ("Vessel corrosion monitoring", "track vessel wall thinning", "high"),
        ("Vessel level instrument calibration", "verify level measurements", "medium"),
        ("Vessel relief valve testing", "ensure PSV functionality", "critical"),
        ("Vessel drum level control", "maintain proper liquid levels", "medium"),
        ("Vessel foaming detection", "detect and prevent foaming", "medium"),
        ("Vessel interface control", "manage liquid-liquid interfaces", "medium"),
        ("Vessel metallurgical assessment", "evaluate material condition", "high"),
    ],
    "towers_columns": [
        ("Tower tray efficiency monitoring", "evaluate distillation performance", "high"),
        ("Tower flooding detection", "prevent column flooding and weeping", "high"),
        ("Tower pressure profile", "monitor column pressure balance", "medium"),
        ("Tower temperature profile", "track temperature distribution", "medium"),
        ("Tower reboiler performance", "optimize reboiler duty", "medium"),
        ("Tower condenser efficiency", "monitor condenser performance", "medium"),
        ("Tower distributor condition", "verify liquid distribution", "medium"),
        ("Tower packing degradation", "assess packing condition", "medium"),
    ],
    "piping": [
        ("Pipe erosion monitoring", "track wall thinning from erosion", "high"),
        ("Pipe stress analysis", "evaluate piping stress from thermal loads", "high"),
        ("Pipe vibration monitoring", "prevent vibration-induced fatigue", "high"),
        ("Pipe support inspection", "verify support condition", "low"),
        ("Pipe insulation monitoring", "detect insulation failure", "low"),
        ("Pipe valve condition assessment", "evaluate valve performance", "medium"),
        ("Pipe expansion joint monitoring", "track joint condition", "medium"),
        ("Pipe corrosion under insulation", "detect CUI", "high"),
    ],
    "material_handling": [
        ("Conveyor belt condition", "monitor belt wear and alignment", "low"),
        ("Crane wire rope inspection", "check wire rope condition", "high"),
        ("Forklift maintenance tracking", "schedule and perform maintenance", "low"),
        ("Hopper and bin level monitoring", "track material levels", "low"),
        ("Elevator and gripper condition", "monitor handling equipment", "low"),
        ("Pneumatic conveying optimization", "optimize conveying parameters", "low"),
        ("Hydraulic system health", "monitor hydraulic fluid and components", "medium"),
        ("Lubrication system management", "ensure proper lubrication", "medium"),
    ],
    "instruments": [
        ("Control valve diagnostics", "evaluate valve performance and positioner", "medium"),
        ("Level transmitter calibration", "verify level measurement accuracy", "medium"),
        ("Pressure transmitter calibration", "ensure pressure measurement accuracy", "medium"),
        ("Temperature sensor validation", "verify temperature readings", "medium"),
        ("Flow meter accuracy", "check flow measurement accuracy", "high"),
        ("Analytical instrument calibration", "calibrate gas/liquid analyzers", "medium"),
        ("Safety instrumented systems", "verify SIS functionality", "critical"),
        ("DCS/SCADA system health", "monitor control system performance", "high"),
    ],
    "auxiliary": [
        ("Cooling tower performance", "optimize cooling water temperature", "medium"),
        ("Boiler feedwater treatment", "ensure water quality standards", "high"),
        ("Air compressor system", "maintain plant air supply", "medium"),
        ("Nitrogen generation system", "ensure N2 supply for purging", "medium"),
        ("Emergency generator testing", "verify backup power readiness", "high"),
        ("Fire water system", "maintain fire protection water supply", "critical"),
        ("Waste water treatment", "ensure effluent compliance", "high"),
        ("HVAC system performance", "maintain facility environmental control", "low"),
    ]
}

_counter = 6
for category, items in _eq_categories.items():
    for title, desc, severity in items:
        EQUIPMENT_PROBLEMS.append({
            "id": f"EQ-{_counter:03d}",
            "title": title,
            "description": f"{title}: {desc}. Real-time equipment health monitoring and predictive maintenance.",
            "severity": severity,
            "category": category,
            "root_causes": [category],
            "ai_solution": f"AI-powered {title.lower()} using vibration analysis, thermal imaging, and machine learning for predictive maintenance.",
            "code": f"class {title.replace(' ', '').replace('-', '')}Monitor:\n    def __init__(self):\n        self.alarm_threshold = 0.75\n\n    def monitor(self, **kwargs) -> dict:\n        health = self._evaluate(kwargs)\n        return {{'health_score': health, 'maintenance_needed': health < self.alarm_threshold}}",
            "prompt": f"Analyze {title.lower()} status: {{params}}. Provide health assessment, remaining life prediction, and maintenance recommendations.",
            "kpis_affected": ["equipment_availability", "mtbf", "maintenance_cost", "energy_efficiency"],
            "real_time_params": ["vibration", "temperature", "pressure", "flow_rate", "power"]
        })
        _counter += 1

# Additional equipment problems
_EXTRA_EQUIPMENT = [
    {"id": "EQ-086", "title": "Predictive Maintenance Scheduling", "description": "Optimize maintenance scheduling based on equipment condition and production impact.", "severity": "high", "category": "maintenance_planning", "root_causes": ["reactive_maintenance", "suboptimal_scheduling"], "ai_solution": "AI-driven maintenance scheduling that balances equipment health with production requirements.", "code": "class MaintenanceScheduler:\n    def schedule(self, equipment_health, production_plan):\n        return {'optimal_window': 'Week_12', 'priority': 'HIGH'}", "prompt": "Schedule maintenance for equipment={equipment}", "kpis_affected": ["maintenance_cost", "equipment_availability", "production_impact"], "real_time_params": ["equipment_health", "production_plan", "resource_availability"]},
    {"id": "EQ-087", "title": "Rotating Equipment Alignment Monitoring", "description": "Continuous alignment monitoring for pumps, compressors, and turbines.", "severity": "high", "category": "rotating_equipment", "root_causes": ["misalignment", "foundation_settlement", "thermal_growth"], "ai_solution": "Real-time laser alignment monitoring with thermal growth compensation.", "code": "class AlignmentMonitor:\n    def monitor(self, offset, angular, temperature):\n        return {'alignment_status': 'ACCEPTABLE', 'correction_needed': False}", "prompt": "Monitor equipment alignment", "kpis_affected": ["alignment_accuracy", "vibration_level", "seal_life"], "real_time_params": ["offset", "angular", "temperature", "vibration"]},
    {"id": "EQ-088", "title": "Motor Health Assessment", "description": "Comprehensive motor health assessment using electrical signature analysis.", "severity": "high", "category": "electrical", "root_causes": ["insulation_degradation", "bearing_failure", "rotor_bar_damage"], "ai_solution": "Motor current signature analysis with insulation life prediction.", "code": "class MotorHealthAssessor:\n    def assess(self, current_signature, insulation_resistance):\n        return {'motor_health': 0.88, 'remaining_life_years': 5}", "prompt": "Assess motor health for motor={motor}", "kpis_affected": ["motor_health", "insulation_life", "failure_probability"], "real_time_params": ["current", "vibration", "temperature", "insulation"]},
    {"id": "EQ-089", "title": "Heat Exchanger Performance Optimization", "description": "Optimize heat exchanger performance through fouling monitoring and cleaning scheduling.", "severity": "medium", "category": "static_equipment", "root_causes": ["fouling", "bypass", "flow_maldistribution"], "ai_solution": "Heat exchanger performance optimization with predictive fouling models.", "code": "class HeatExchangerOptimizer:\n    def optimize(self, effectiveness, pressure_drop):\n        return {'cleaning_needed': False, 'efficiency_loss': 0.02}", "prompt": "Optimize heat exchanger performance", "kpis_affected": ["effectiveness", "energy_efficiency", "cleaning_cost"], "real_time_params": ["temperatures", "flow_rates", "pressure_drops"]},
    {"id": "EQ-090", "title": "Pressure Relief Device Monitoring", "description": "Monitor pressure relief valves and rupture discs for proper function.", "severity": "critical", "category": "safety_equipment", "root_causes": ["valve_sticking", "corrosion", "improper_set_pressure"], "ai_solution": "Continuous PRV monitoring with lift detection and performance trending.", "code": "class PRVMonitor:\n    def monitor(self, prv_data, process_conditions):\n        return {'prv_status': 'READY', 'next_test_due': '6_months'}", "prompt": "Monitor pressure relief devices", "kpis_affected": ["prv_availability", "test_compliance", "overpressure_protection"], "real_time_params": ["process_pressure", "prv_position", "temperature"]},
    {"id": "EQ-091", "title": "Transformer Health Monitoring", "description": "Monitor power transformer health using dissolved gas analysis and electrical testing.", "severity": "high", "category": "electrical", "root_causes": ["insulation_degradation", "overheating", "partial_discharge"], "ai_solution": "Transformer health index calculation using DGA, temperature, and load analysis.", "code": "class TransformerHealthMonitor:\n    def monitor(self, dga_data, temperature, load):\n        return {'health_index': 0.82, 'fault_type': 'NONE_DETECTED'}", "prompt": "Monitor transformer health for transformer={transformer}", "kpis_affected": ["transformer_health", "insulation_life", "failure_probability"], "real_time_params": ["dga", "temperature", "load", "insulation_resistance"]},
    {"id": "EQ-092", "title": "Boiler Combustion Optimization", "description": "Optimize boiler combustion efficiency for minimum emissions and maximum heat transfer.", "severity": "medium", "category": "thermal_equipment", "root_causes": ["excess_air", "poor_mixing", "burner_degradation"], "ai_solution": "Combustion optimization using O2 trimming, burner management, and efficiency modeling.", "code": "class CombustionOptimizer:\n    def optimize(self, o2_level, co_level, nox_level):\n        return {'optimal_o2': 3.5, 'efficiency_gain': 0.02}", "prompt": "Optimize boiler combustion", "kpis_affected": ["combustion_efficiency", "emissions", "fuel_cost"], "real_time_params": ["o2", "co", "nox", "temperature", "fuel_flow"]},
    {"id": "EQ-093", "title": "Instrument Air System Monitoring", "description": "Monitor instrument air quality including pressure, dew point, and oil content.", "severity": "medium", "category": "utilities", "root_causes": ["compressor_failure", "dryer_malfunction", "contamination"], "ai_solution": "Instrument air system monitoring with quality trending and predictive maintenance.", "code": "class InstrumentAirMonitor:\n    def monitor(self, pressure, dew_point, oil_content):\n        return {'air_quality': 'ACCEPTABLE', 'system_health': 0.9}", "prompt": "Monitor instrument air system", "kpis_affected": ["air_quality", "system_reliability", "instrument_protection"], "real_time_params": ["pressure", "dew_point", "oil_content", "flow_rate"]},
    {"id": "EQ-094", "title": "Emergency Shutdown System Testing", "description": "Automated ESD system testing and performance verification.", "severity": "critical", "category": "safety_equipment", "root_causes": ["valve_malfunction", "logic_solver_fault", "sensor_failure"], "ai_solution": "Automated ESD testing with partial stroke testing and full function verification.", "code": "class ESDTester:\n    def test(self, esd_data, process_data):\n        return {'esd_status': 'PASS', 'response_time': 2.5}", "prompt": "Test emergency shutdown system", "kpis_affected": ["esd_availability", "response_time", "sil_level"], "real_time_params": ["valve_position", "logic_solver_status", "sensor_status"]},
    {"id": "EQ-095", "title": "Corrosion Monitoring Integration", "description": "Integrate all corrosion monitoring data for comprehensive corrosion management.", "severity": "high", "category": "corrosion", "root_causes": ["multiple_corrosion_mechanisms", "data_silos"], "ai_solution": "Integrated corrosion monitoring platform combining probes, coupons, and online analyzers.", "code": "class CorrosionIntegrator:\n    def integrate(self, probe_data, coupon_data, analyzer_data):\n        return {'corrosion_rate': 3.5, 'trend': 'STABLE', 'alerts': []}", "prompt": "Integrate corrosion monitoring data", "kpis_affected": ["corrosion_rate", "monitoring_coverage", "alert_response"], "real_time_params": ["probe_data", "coupon_data", "analyzer_data"]},
    {"id": "EQ-096", "title": "Vibration-Based Condition Monitoring", "description": "Enterprise vibration monitoring program for all rotating equipment.", "severity": "high", "category": "rotating_equipment", "root_causes": ["imbalance", "misalignment", "bearing_defect", "looseness"], "ai_solution": "Enterprise vibration monitoring with automated diagnosis and trending.", "code": "class VibrationConditionMonitor:\n    def monitor(self, vibration_data, equipment_data):\n        return {'overall_condition': 'GOOD', 'alerts': []}", "prompt": "Monitor vibration conditions for plant={plant}", "kpis_affected": ["vibration_levels", "failure_prediction", "maintenance_planning"], "real_time_params": ["vibration_spectra", "temperature", "operating_conditions"]},
    {"id": "EQ-097", "title": "Compressed Air System Optimization", "description": "Optimize compressed air system for energy efficiency and pressure stability.", "severity": "medium", "category": "utilities", "root_causes": ["leaks", "inefficient_control", "oversizing"], "ai_solution": "Compressed air system optimization with leak detection and control optimization.", "code": "class CompressedAirOptimizer:\n    def optimize(self, pressure, flow, power):\n        return {'energy_savings': 15, 'leak_reduction': 20}", "prompt": "Optimize compressed air system", "kpis_affected": ["energy_consumption", "pressure_stability", "leak_rate"], "real_time_params": ["pressure", "flow_rate", "power", "leak_data"]},
    {"id": "EQ-098", "title": "Lubrication System Management", "description": "Optimize lubrication schedules and oil quality for rotating equipment.", "severity": "medium", "category": "maintenance", "root_causes": ["inadequate_lubrication", "oil_degradation", "contamination"], "ai_solution": "Automated lubrication management with oil analysis trending and scheduling.", "code": "class LubricationManager:\n    def manage(self, oil_analysis, operating_conditions):\n        return {'lubrication_status': 'ADEQUATE', 'oil_change_due': '30_days'}", "prompt": "Manage lubrication for equipment={equipment}", "kpis_affected": ["lubrication_quality", "equipment_life", "maintenance_cost"], "real_time_params": ["oil_analysis", "operating_hours", "temperature"]},
    {"id": "EQ-099", "title": "Seal and Gasket Integrity Monitoring", "description": "Monitor mechanical seals, gaskets, and flange connections for leak prevention.", "severity": "high", "category": "static_equipment", "root_causes": ["seal_degradation", "gasket_failure", "bolt_relaxation"], "ai_solution": "Seal integrity monitoring using acoustic emission and leak detection sensors.", "code": "class SealIntegrityMonitor:\n    def monitor(self, seal_data, process_conditions):\n        return {'seal_health': 0.85, 'leak_detected': False}", "prompt": "Monitor seal integrity for equipment={equipment}", "kpis_affected": ["seal_life", "leak_detection", "emission_compliance"], "real_time_params": ["seal_pressure", "seal_temperature", "leak_rate"]},
    {"id": "EQ-100", "title": "Equipment Lifecycle Management", "description": "Comprehensive equipment lifecycle management from procurement to decommissioning.", "severity": "medium", "category": "asset_management", "root_causes": ["poor_lifecycle_planning", "premature_replacement"], "ai_solution": "Equipment lifecycle optimization using condition data, cost analysis, and replacement modeling.", "code": "class LifecycleManager:\n    def manage(self, equipment_data, cost_data):\n        return {'optimal_replacement_year': 2028, 'remaining_value': 0.65}", "prompt": "Manage equipment lifecycle for equipment={equipment}", "kpis_affected": ["lifecycle_cost", "reliability", "capital_efficiency"], "real_time_params": ["condition_data", "maintenance_history", "cost_data"]},
]

EQUIPMENT_PROBLEMS.extend(_EXTRA_EQUIPMENT)
