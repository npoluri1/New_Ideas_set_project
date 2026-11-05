"""Offshore Operations - 100 Real-Time Production Issues"""
OFFSHORE_PROBLEMS = [
    {
        "id": "OF-001",
        "title": "Subsea Equipment Monitoring",
        "description": "Monitoring subsea trees, manifolds, flowlines, and umbilicals for integrity, performance, and maintenance needs in deepwater environments.",
        "severity": "critical",
        "category": "subsea_systems",
        "root_causes": ["hydraulic_leak", "electrical_fault", "connector_failure", "corrosion", "hydrate_formation"],
        "ai_solution": "Subsea equipment health monitoring using ROV data, acoustic monitoring, and predictive analytics for intervention planning.",
        "code": "class SubseaEquipmentMonitor:\n    def __init__(self):\n        self.equipment_types = ['tree', 'manifold', 'flowline', 'umbilical', 'jumpers']\n\n    def monitor(self, tree_status, manifold_pressure, flowline_temperature, umbilical_hydraulic, wellhead_pressure) -> dict:\n        equipment_health = self._assess_health(tree_status, manifold_pressure, flowline_temperature)\n        intervention_needed = self._intervention_assessment(equipment_health)\n        performance = self._performance_analysis(tree_status, wellhead_pressure)\n\n        return {\n            'equipment_health_scores': equipment_health,\n            'overall_health_index': float(np.mean(list(equipment_health.values()))),\n            'intervention_needed': intervention_needed['required'],\n            'intervention_type': intervention_needed['type'],\n            'intervention_urgency': intervention_needed['urgency'],\n            'performance_metrics': performance,\n            'estimated_remaining_life': float(intervention_needed['remaining_life']),\n            'maintenance_schedule': self._maintenance_schedule(equipment_health),\n            'risk_assessment': self._risk_assessment(equipment_health)\n        }\n\n    def _assess_health(self, tree, manifold_p, flowline_t):\n        return {\n            'subsea_tree': 0.9 if tree.get('choke_position') == 'NORMAL' else 0.6,\n            'manifold': min(1.0, manifold_p / 5000),\n            'flowline': 0.8 if flowline_t < 150 else 0.5,\n            'umbilical': 0.85\n        }\n\n    def _intervention_assessment(self, health):\n        min_health = min(health.values())\n        if min_health < 0.5: return {'required': True, 'type': 'IMMEDIATE_ROV', 'urgency': 'CRITICAL', 'remaining_life': 0}\n        if min_health < 0.7: return {'required': True, 'type': 'PLANNED_ROV', 'urgency': 'SCHEDULED', 'remaining_life': 90}\n        return {'required': False, 'type': 'NONE', 'urgency': 'MONITOR', 'remaining_life': 365}",
        "prompt": "Subsea equipment health monitoring:\nTree Status: {tree}\nManifold Pressure: {manifold} psi\nFlowline Temperature: {flowline}°F\nUmbilical Hydraulic: {umbilical} psi\nWellhead Pressure: {wellhead} psi\n\nProvide:\n1. Equipment health assessment\n2. Intervention planning\n3. Performance metrics\n4. Risk assessment\n5. Maintenance schedule",
        "kpis_affected": ["equipment_availability", "intervention_cost", "production_uptime", "maintenance_interval"],
        "real_time_params": ["subsea_pressure", "subsea_temperature", "hydraulic_pressure", "electrical_status"]
    },
    {
        "id": "OF-002",
        "title": "Riser Integrity Monitoring",
        "description": "Monitoring marine risers for fatigue, vortex-induced vibration, tension, and structural integrity in deepwater drilling and production.",
        "severity": "critical",
        "category": "riser_systems",
        "root_causes": ["fatigue_damage", "viv", "tension_loss", "buoyancy_loss", "clash_damage"],
        "ai_solution": "Riser integrity monitoring using strain gauges, VIV analysis, tension monitoring, and fatigue life prediction.",
        "code": "class RiserIntegrityMonitor:\n    def __init__(self, riser_config):\n        self.config = riser_config\n        self.fatigue_history = 0\n\n    def monitor(self, top_tension, strain_readings, viv_amplitude, vessel_offset, wave_height, current_profile) -> dict:\n        tension_status = self._tension_status(top_tension)\n        fatigue_damage = self._fatigue_damage(strain_readings, viv_amplitude, wave_height)\n        viv_assessment = self._viv_assessment(viv_amplitude, current_profile)\n        structural_integrity = self._structural_check(strain_readings, vessel_offset)\n        remaining_life = self._remaining_life(fatigue_damage)\n\n        return {\n            'top_tension_kips': float(top_tension),\n            'tension_status': tension_status,\n            'viv_amplitude_m': float(viv_amplitude),\n            'viv_assessment': viv_assessment,\n            'fatigue_damage_per_cycle': float(fatigue_damage),\n            'cumulative_fatigue_damage': float(self.fatigue_history),\n            'remaining_fatigue_life_pct': float(remaining_life * 100),\n            'structural_integrity_score': float(structural_integrity),\n            'vessel_offset_ft': float(vessel_offset),\n            'wave_height_ft': float(wave_height),\n            'alarms': self._alarms(tension_status, viv_assessment, remaining_life),\n            'recommended_actions': self._actions(tension_status, viv_assessment, structural_integrity)\n        }\n\n    def _tension_status(self, tension):\n        nominal = self.config.get('nominal_tension', 1000)\n        ratio = tension / nominal\n        if ratio < 0.8: return 'LOW_TENSION'\n        if ratio > 1.2: return 'HIGH_TENSION'\n        return 'NORMAL'\n\n    def _viv_assessment(self, amplitude, current):\n        if amplitude > 5: return 'SEVERE_VIV'\n        if amplitude > 2: return 'MODERATE_VIV'\n        if amplitude > 0.5: return 'MILD_VIV'\n        return 'NO_VIV'\n\n    def _remaining_life(self, damage):\n        self.fatigue_history += damage\n        return max(0, 1 - self.fatigue_history)\n\n    def _alarms(self, tension, viv, life):\n        alarms = []\n        if tension != 'NORMAL': alarms.append(f'TENSION_ALARM: {tension}')\n        if 'SEVERE' in viv: alarms.append('VIV_ALARM: Severe vibration detected')\n        if life < 0.2: alarms.append('FATIGUE_CRITICAL: Remaining life below 20%')\n        return alarms",
        "prompt": "Riser integrity monitoring:\nTop Tension: {tension} kips\nStrain Readings: {strain}\nVIV Amplitude: {viv} m\nVessel Offset: {offset} ft\nWave Height: {wave} ft\nCurrent Profile: {current}\n\nProvide:\n1. Tension adequacy assessment\n2. VIV evaluation\n3. Fatigue damage analysis\n4. Structural integrity check\n5. Remaining life prediction",
        "kpis_affected": ["riser_tension", "viv_amplitude", "fatigue_life", "structural_integrity"],
        "real_time_params": ["tension", "strain", "viv_amplitude", "vessel_offset", "environment"]
    },
    {
        "id": "OF-003",
        "title": "Dynamic Positioning System Monitoring",
        "description": "Monitoring vessel Dynamic Positioning (DP) system performance, redundancy, and station-keeping capability for offshore operations.",
        "severity": "critical",
        "category": "vessel_systems",
        "root_causes": ["thruster_failure", "position_reference_loss", "environmental_forces", "power_system_fault"],
        "ai_solution": "DP capability monitoring with environmental envelope analysis, redundancy assessment, and early warning for station-keeping degradation.",
        "code": "class DPMonitor:\n    def __init__(self):\n        self.dp_classes = {'DP1': 1, 'DP2': 2, 'DP3': 3}\n\n    def monitor(self, position_error, heading_error, wind_speed, wave_height, current_speed, thruster_status, power_status) -> dict:\n        capability = self._dp_capability(wind_speed, wave_height, current_speed)\n        redundancy = self._redundancy_assessment(thruster_status, power_status)\n        position_accuracy = self._position_accuracy(position_error, heading_error)\n        operational_envelope = self._operational_envelope(capability, wind_speed, wave_height)\n        station_keeping = self._station_keeping(position_error, heading_error, capability)\n\n        return {\n            'position_error_m': float(position_error),\n            'heading_error_deg': float(heading_error),\n            'dp_capability_index': float(capability),\n            'redundancy_status': redundancy,\n            'position_accuracy': position_accuracy,\n            'operational_envelope': operational_envelope,\n            'station_keeping_status': station_keeping,\n            'environmental_conditions': {\n                'wind_speed_knots': float(wind_speed),\n                'wave_height_m': float(wave_height),\n                'current_speed_knots': float(current_speed)\n            },\n            'thruster_status': thruster_status,\n            'power_system_health': power_status,\n            'alarms': self._alarms(station_keeping, redundancy, position_error),\n            'operational_limits': self._limits(capability)\n        }\n\n    def _dp_capability(self, wind, wave, current):\n        wind_factor = max(0, 1 - wind / 60)\n        wave_factor = max(0, 1 - wave / 10)\n        current_factor = max(0, 1 - current / 5)\n        return (wind_factor + wave_factor + current_factor) / 3\n\n    def _redundancy_assessment(self, thrusters, power):\n        working_thrusters = sum(1 for t in thrusters if t.get('status') == 'OPERATIONAL')\n        power_ok = power.get('redundancy', False)\n        return {'thrusters_available': working_thrusters, 'power_redundancy': power_ok, 'dp_class_adequate': working_thrusters >= 2 and power_ok}\n\n    def _alarms(self, keeping, redundancy, pos_error):\n        alarms = []\n        if keeping == 'CRITICAL': alarms.append('DP_POSITION_CRITICAL')\n        if not redundancy['dp_class_adequate']: alarms.append('DP_REDUNDANCY_LOST')\n        if pos_error > 5: alarms.append('DP_POSITION_DEVIATION')\n        return alarms",
        "prompt": "Dynamic Positioning status:\nPosition Error: {pos_error} m\nHeading Error: {heading_error}°\nWind: {wind} knots, Waves: {wave} m, Current: {current} knots\nThruster Status: {thrusters}\nPower System: {power}\n\nProvide:\n1. DP capability assessment\n2. Redundancy status\n3. Position accuracy\n4. Operational envelope\n5. Station-keeping assessment",
        "kpis_affected": ["position_accuracy", "dp_availability", "redundancy_status", "operational_uptime"],
        "real_time_params": ["position", "heading", "environment", "thruster_status", "power_status"]
    },
    {
        "id": "OF-004",
        "title": "FPSO Process System Monitoring",
        "description": "Floating Production Storage and Offloading (FPSO) vessel process system monitoring including separation, treatment, and storage operations.",
        "severity": "high",
        "category": "fpso_operations",
        "root_causes": ["separator_upset", "gas_system_issues", "water_treatment_problems", "storage_management"],
        "ai_solution": "FPSO process optimization using integrated monitoring of topsides processing, vessel motion effects, and storage management.",
        "code": "class FPSOProcessMonitor:\n    def __init__(self):\n        self.motion_effects = ['roll', 'pitch', 'heave']\n\n    def monitor(self, separator_levels, gas_system, water_treatment, storage_levels, vessel_motion, produced_water_quality) -> dict:\n        process_efficiency = self._process_efficiency(separator_levels, gas_system, water_treatment)\n        motion_impact = self._motion_impact(vessel_motion, separator_levels)\n        storage_management = self._storage_management(storage_levels)\n        environmental_compliance = self._environmental_check(produced_water_quality)\n        offloading_readiness = self._offloading_status(storage_levels)\n\n        return {\n            'process_efficiency_score': float(process_efficiency),\n            'separator_performance': separator_levels,\n            'gas_system_status': gas_system,\n            'water_treatment_status': water_treatment,\n            'motion_impact': motion_impact,\n            'storage_status': storage_management,\n            'environmental_compliance': environmental_compliance,\n            'offloading_readiness': offloading_readiness,\n            'optimization_recommendations': self._optimize(process_efficiency, motion_impact, storage_management),\n            'alarms': self._alarms(process_efficiency, environmental_compliance)\n        }\n\n    def _motion_impact(self, motion, separators):\n        roll = motion.get('roll', 0)\n        pitch = motion.get('pitch', 0)\n        if roll > 10 or pitch > 10: return {'impact': 'HIGH', 'separation_efficiency': 0.7}\n        if roll > 5 or pitch > 5: return {'impact': 'MODERATE', 'separation_efficiency': 0.85}\n        return {'impact': 'LOW', 'separation_efficiency': 0.95}\n\n    def _storage_management(self, levels):\n        total = sum(levels.values()) if levels else 0\n        capacity = levels.get('capacity', 1000000)\n        return {'current_level_bbl': total, 'capacity_bbl': capacity, 'utilization_pct': total / capacity * 100 if capacity > 0 else 0}\n\n    def _offloading_status(self, levels):\n        max_level = max(levels.values()) if levels else 0\n        return {'ready': max_level > 0.85, 'fps_level': max_level, 'tanker_required': max_level > 0.9}",
        "prompt": "FPSO process monitoring:\nSeparator Levels: {separators}\nGas System: {gas}\nWater Treatment: {water}\nStorage Levels: {storage}\nVessel Motion: {motion}\nProduced Water Quality: {pwq}\n\nProvide:\n1. Process efficiency assessment\n2. Motion impact analysis\n3. Storage management status\n4. Environmental compliance\n5. Offloading readiness",
        "kpis_affected": ["process_efficiency", "storage_utilization", "offloading_rate", "environmental_compliance"],
        "real_time_params": ["separator_levels", "gas_system", "water_treatment", "storage", "vessel_motion"]
    },
    {
        "id": "OF-005",
        "title": "Offshore Structural Health Monitoring",
        "description": "Monitoring structural integrity of offshore platforms including fatigue, corrosion, wave loading, and foundation stability.",
        "severity": "critical",
        "category": "structural_integrity",
        "root_causes": ["fatigue_accumulation", "corrosion_degradation", "storm_loading", "foundation_scour", "marine_growth"],
        "ai_solution": "Structural health monitoring using strain gauges, accelerometers, and environmental monitoring with fatigue life prediction.",
        "code": "class OffshoreStructuralMonitor:\n    def __init__(self, platform_config):\n        self.config = platform_config\n        self.fatigue_damage = 0\n\n    def monitor(self, strain_readings, acceleration, wave_height, wave_period, current_speed, air_gap) -> dict:\n        structural_response = self._structural_response(strain_readings, acceleration)\n        fatigue_assessment = self._fatigue_assessment(strain_readings, wave_height, wave_period)\n        environmental_loads = self._environmental_loads(wave_height, wave_period, current_speed)\n        air_gap_status = self._air_gap(air_gap, wave_height)\n        foundation_status = self._foundation_assessment()\n\n        return {\n            'structural_response': structural_response,\n            'fatigue_damage_rate': float(fatigue_assessment['rate']),\n            'cumulative_fatigue': float(self.fatigue_damage),\n            'remaining_fatigue_life_years': float(fatigue_assessment['remaining_life']),\n            'environmental_loads': environmental_loads,\n            'air_gap_status': air_gap_status,\n            'foundation_status': foundation_status,\n            'structural_health_score': float(self._health_score(structural_response, fatigue_assessment, air_gap_status)),\n            'alarms': self._alarms(structural_response, air_gap_status, fatigue_assessment),\n            'inspection_recommendations': self._inspection(structural_response, fatigue_assessment)\n        }\n\n    def _fatigue_assessment(self, strains, wave_h, wave_p):\n        stress_range = max(strains) - min(strains) if strains else 0\n        cycles_per_day = 86400 / wave_p if wave_p > 0 else 0\n        damage = stress_range ** 3 * cycles_per_day / 1e12\n        self.fatigue_damage += damage\n        return {'rate': damage, 'remaining_life': max(0, 25 * (1 - self.fatigue_damage))}\n\n    def _air_gap(self, gap, wave):\n        if gap < wave * 1.5: return {'status': 'CRITICAL', 'margin': gap - wave}\n        if gap < wave * 2.0: return {'status': 'WARNING', 'margin': gap - wave}\n        return {'status': 'ADEQUATE', 'margin': gap - wave}",
        "prompt": "Offshore structural health monitoring:\nStrain Readings: {strain}\nAcceleration: {accel}\nWave Height: {wave_h} m, Period: {wave_p} s\nCurrent Speed: {current} m/s\nAir Gap: {air_gap} m\n\nProvide:\n1. Structural response assessment\n2. Fatigue life prediction\n3. Environmental load analysis\n4. Air gap adequacy\n5. Foundation condition",
        "kpis_affected": ["structural_health", "fatigue_life", "air_gap", "foundation_integrity"],
        "real_time_params": ["strain", "acceleration", "wave_height", "wave_period", "air_gap"]
    }
]

# Generate remaining offshore problems
_of_categories = {
    "drilling_operations": [
        ("Deepwater drilling hazard management", "manage deepwater drilling hazards", "critical"),
        ("Riser gas handling", "manage gas kicks in riser", "critical"),
        ("Subsea BOP monitoring", "monitor subsea blowout preventer", "critical"),
        ("Managed pressure drilling offshore", "implement MPD in offshore wells", "high"),
        ("Top drive operations monitoring", "monitor top drive performance", "high"),
        ("Offshore well control", "maintain well control capability", "critical"),
        ("Marine drilling riser operations", "manage drilling riser systems", "high"),
        ("Subsea wellhead integrity", "monitor subsea wellhead condition", "critical"),
    ],
    "production_operations": [
        ("Subsea production system optimization", "optimize subsea production", "high"),
        ("Deepwater flow assurance", "manage flow in deepwater systems", "critical"),
        ("Hydrate management deepwater", "prevent hydrate formation", "critical"),
        ("Subsea separation optimization", "optimize subsea processing", "high"),
        ("Riser production monitoring", "monitor production through risers", "high"),
        ("Offshore artificial lift optimization", "optimize lift in offshore wells", "high"),
        ("Multi-phase flow measurement", "measure multi-phase flows offshore", "medium"),
        ("Offshore well testing", "perform well tests offshore", "medium"),
    ],
    "marine_operations": [
        ("Vessel weather window forecasting", "forecast weather for marine ops", "high"),
        ("Offshore logistics optimization", "optimize offshore logistics", "high"),
        ("Crane operations safety", "manage crane lift safety", "high"),
        ("Supply vessel scheduling", "optimize supply vessel operations", "medium"),
        ("Personnel transfer operations", "manage crew transfers", "medium"),
        ("Diving operations management", "manage diving operations", "critical"),
        ("ROV operations monitoring", "monitor ROV operations", "high"),
        ("Marine warranty surveyor liaison", "manage warranty surveys", "medium"),
    ],
    "safety_emergency": [
        ("Helideck operations safety", "manage helideck operations", "high"),
        ("Lifeboat and LSA maintenance", "maintain life-saving appliances", "high"),
        ("Emergency response coordination", "coordinate offshore emergencies", "critical"),
        ("Fire and gas system offshore", "maintain F&G systems offshore", "critical"),
        ("Offshore evacuation planning", "plan evacuation procedures", "high"),
        ("Marine pollution response", "manage spill response offshore", "critical"),
        ("Weather emergency preparation", "prepare for severe weather", "high"),
        ("Search and rescue coordination", "manage SAR operations", "critical"),
    ],
    "environmental": [
        ("Offshore discharge monitoring", "monitor offshore discharges", "high"),
        ("Marine ecosystem protection", "protect marine environment", "high"),
        ("Underwater noise monitoring", "manage underwater noise", "medium"),
        ("Ballast water management", "manage ballast water compliance", "medium"),
        ("Offshore emission reporting", "report offshore emissions", "high"),
        ("Arctic operations environmental", "manage Arctic environmental risks", "critical"),
        ("Coral reef impact assessment", "assess impact on coral", "medium"),
        ("Marine mammal monitoring", "monitor marine mammals", "medium"),
    ],
    "mooring_systems": [
        ("Spread mooring system monitoring", "monitor spread mooring", "critical"),
        ("Single point mooring operations", "manage SPM operations", "high"),
        ("Mooring line tension monitoring", "monitor mooring tensions", "critical"),
        ("Turret mooring system health", "monitor turret systems", "high"),
        ("Mooring inspection planning", "plan mooring inspections", "medium"),
        ("Catenary riser monitoring", "monitor SCR conditions", "high"),
        ("Flexible riser monitoring", "assess flexible riser condition", "high"),
        ("Mooring replacement planning", "plan mooring line replacement", "medium"),
    ],
    "topsides": [
        ("Topside process optimization", "optimize topsides processing", "high"),
        ("Living quarters environmental", "manage accommodation conditions", "medium"),
        ("Helideck structural assessment", "verify helideck integrity", "high"),
        ("Flare system offshore", "manage offshore flare systems", "high"),
        ("Ventilation system monitoring", "ensure adequate ventilation", "medium"),
        ("Seawater system monitoring", "manage seawater cooling systems", "medium"),
        ("Saltwater disposal management", "manage produced water discharge", "high"),
        ("Chemical injection optimization", "optimize chemical injection", "medium"),
    ],
    "offshore_systems": [
        ("Umbilical system monitoring", "monitor subsea umbilicals", "high"),
        ("Riser emergency disconnect", "manage ESD procedures", "critical"),
        ("Subsea control system health", "monitor subsea controls", "high"),
        ("Hydraulic power unit monitoring", "manage hydraulic systems", "medium"),
        ("Subsea power distribution", "manage subsea power supply", "high"),
        ("Communication system reliability", "ensure offshore comms", "high"),
        ("Navigation and positioning systems", "maintain positioning accuracy", "high"),
        ("Alarm management systems", "manage offshore alarm systems", "high"),
    ],
    "decommissioning": [
        ("Platform decommissioning planning", "plan platform removal", "medium"),
        ("Subsea equipment removal", "manage subsea decommissioning", "medium"),
        ("Well plugging and abandonment", "perform well P&A offshore", "high"),
        ("Site clearance assessment", "assess site clearance", "medium"),
        ("Environmental restoration", "restore offshore environment", "medium"),
        ("Decommissioning cost estimation", "estimate decom costs", "medium"),
        ("Regulatory compliance offshore", "meet offshore regulations", "high"),
        ("Stakeholder management", "manage stakeholder relations", "medium"),
    ]
}

_counter = 6
for category, items in _of_categories.items():
    for title, desc, severity in items:
        OFFSHORE_PROBLEMS.append({
            "id": f"OF-{_counter:03d}",
            "title": title,
            "description": f"{title}: {desc}. Offshore operations safety and optimization.",
            "severity": severity,
            "category": category,
            "root_causes": [category],
            "ai_solution": f"AI-powered {title.lower()} for offshore operational excellence and safety.",
            "code": f"class {title.replace(' ', '').replace('-', '')}Monitor:\n    def __init__(self):\n        self.safety_threshold = 0.9\n\n    def monitor(self, **kwargs) -> dict:\n        status = self._evaluate(kwargs)\n        return {{'safety_score': status, 'operational': status > self.safety_threshold}}",
            "prompt": f"Monitor {title.lower()} with parameters: {{params}}. Provide operational status and safety assessment.",
            "kpis_affected": ["operational_uptime", "safety_score", "environmental_compliance", "cost"],
            "real_time_params": ["pressure", "temperature", "flow_rate", "structural_data", "environment"]
        })
        _counter += 1

# Additional offshore problems
_EXTRA_OFFSHORE = [
    {"id": "OF-086", "title": "Offshore logistics optimization", "description": "Optimize helicopter and vessel logistics for personnel and material transport.", "severity": "medium", "category": "marine_operations", "root_causes": ["weather_delays", "inefficient_scheduling", "capacity_constraints"], "ai_solution": "Logistics optimization using weather forecasting, demand prediction, and resource scheduling.", "code": "class OffshoreLogistics:\n    def optimize(self, weather, demand, resources):\n        return {'optimized_schedule': {}, 'cost_savings': 10}", "prompt": "Optimize offshore logistics for field={field}", "kpis_affected": ["transport_cost", "schedule_efficiency", "personnel_safety"], "real_time_params": ["weather_data", "demand_data", "resource_status"]},
    {"id": "OF-087", "title": "Subsea production system optimization", "description": "Optimize subsea production systems including manifolds, trees, and flowlines.", "severity": "high", "category": "production_operations", "root_causes": ["flow_assurance", "equipment_degradation", "hydraulic_issues"], "ai_solution": "Subsea production optimization using real-time monitoring and flow modeling.", "code": "class SubseaProductionOptimizer:\n    def optimize(self, production_data, equipment_data):\n        return {'optimization_potential': 15, 'critical_issues': []}", "prompt": "Optimize subsea production for field={field}", "kpis_affected": ["production_rate", "equipment_availability", "flow_assurance"], "real_time_params": ["pressure", "temperature", "flow_rate", "equipment_status"]},
    {"id": "OF-088", "title": "FPSO storage management", "description": "Optimize FPSO oil storage and offloading operations for maximum efficiency.", "severity": "medium", "category": "fpso_operations", "root_causes": ["tank_utilization", "offloading_delays", "cargo_compatibility"], "ai_solution": "FPSO storage optimization using tank management and offloading scheduling algorithms.", "code": "class FPSOStorageManager:\n    def manage(self, tank_levels, offloading_schedule):\n        return {'optimal_sequencing': {}, 'offloading_readiness': True}", "prompt": "Manage FPSO storage for vessel={vessel}", "kpis_affected": ["tank_utilization", "offloading_efficiency", "storage_capacity"], "real_time_params": ["tank_levels", "offloading_data", "production_data"]},
    {"id": "OF-089", "title": "Offshore weather window forecasting", "description": "Forecast weather windows for offshore operations including crane lifts and marine operations.", "severity": "high", "category": "marine_operations", "root_causes": ["weather_variability", "operational_planning", "safety_limits"], "ai_solution": "Weather window forecasting using ensemble weather models and operational criteria.", "code": "class WeatherWindowForecaster:\n    def forecast(self, weather_data, operational_limits):\n        return {'next_window': '48_hours', 'duration': '72_hours', 'confidence': 0.85}", "prompt": "Forecast weather window for operations={operations}", "kpis_affected": ["weather_forecast_accuracy", "operational_planning", "safety"], "real_time_params": ["weather_data", "wave_data", "wind_data"]},
    {"id": "OF-090", "title": "Offshore structural fatigue monitoring", "description": "Monitor structural fatigue in offshore platforms using strain gauges and environmental data.", "severity": "critical", "category": "structural_integrity", "root_causes": ["wave_loading", "current_forces", "vortex_induced_vibration"], "ai_solution": "Fatigue monitoring using real-time strain data and environmental loading models.", "code": "class StructuralFatigueMonitor:\n    def monitor(self, strain_data, environmental_data):\n        return {'fatigue_damage_rate': 0.001, 'remaining_life_years': 20}", "prompt": "Monitor structural fatigue for platform={platform}", "kpis_affected": ["fatigue_life", "structural_integrity", "inspection_planning"], "real_time_params": ["strain_data", "wave_data", "current_data"]},
    {"id": "OF-091", "title": "Offshore crane operations monitoring", "description": "Monitor offshore crane operations for safety and efficiency including load tracking.", "severity": "high", "category": "marine_operations", "root_causes": ["overloading", "wind_effects", "mechanical_failure"], "ai_solution": "Crane operations monitoring with real-time load tracking and environmental limits.", "code": "class CraneMonitor:\n    def monitor(self, crane_data, environmental_data):\n        return {'load_status': 'WITHIN_LIMITS', 'wind_status': 'ACCEPTABLE'}", "prompt": "Monitor crane operations for platform={platform}", "kpis_affected": ["crane_safety", "operational_efficiency", "maintenance_planning"], "real_time_params": ["load_data", "wind_data", "crane_status"]},
    {"id": "OF-092", "title": "Offshore diving operations management", "description": "Manage diving operations including safety monitoring, gas supply, and decompression.", "severity": "critical", "category": "marine_operations", "root_causes": ["diver_safety", "equipment_failure", "decompression_risk"], "ai_solution": "Diving operations management with real-time diver monitoring and safety systems.", "code": "class DivingManager:\n    def manage(self, diver_data, equipment_data):\n        return {'diver_status': 'SAFE', 'decompression_status': 'NORMAL'}", "prompt": "Manage diving operations for site={site}", "kpis_affected": ["diver_safety", "operation_efficiency", "decompression_compliance"], "real_time_params": ["diver_vitals", "gas_supply", "depth", "time"]},
    {"id": "OF-093", "title": "Offshore ROV operations monitoring", "description": "Monitor ROV operations including positioning, manipulation, and data collection.", "severity": "high", "category": "marine_operations", "root_causes": ["positioning_error", "manipulator_fault", "communication_loss"], "ai_solution": "ROV operations monitoring with autonomous positioning and task tracking.", "code": "class ROVMonitor:\n    def monitor(self, rov_data, task_data):\n        return {'rov_status': 'OPERATIONAL', 'task_progress': 0.75}", "prompt": "Monitor ROV operations for field={field}", "kpis_affected": ["rov_availability", "task_completion", "data_quality"], "real_time_params": ["position", "depth", "manipulator_status", "camera_feed"]},
    {"id": "OF-094", "title": "Offshore environmental monitoring", "description": "Monitor offshore environmental conditions including metocean, air quality, and marine life.", "severity": "medium", "category": "environmental", "root_causes": ["environmental_disruption", "regulatory_compliance", "marine_life_impact"], "ai_solution": "Integrated environmental monitoring with compliance tracking and impact assessment.", "code": "class OffshoreEnvironmentalMonitor:\n    def monitor(self, metocean_data, air_data, marine_data):\n        return {'environmental_status': 'COMPLIANT', 'impact_score': 0.1}", "prompt": "Monitor environmental conditions for platform={platform}", "kpis_affected": ["environmental_compliance", "marine_impact", "air_quality"], "real_time_params": ["metocean_data", "air_quality", "marine_surveys"]},
    {"id": "OF-095", "title": "Offshore helideck operations management", "description": "Manage helideck operations including landing conditions, fuel, and safety systems.", "severity": "high", "category": "safety_emergency", "root_causes": ["weather_conditions", "fuel_management", "safety_system_failure"], "ai_solution": "Helideck operations management with weather monitoring and safety system checks.", "code": "class HelideckManager:\n    def manage(self, weather_data, safety_data, fuel_data):\n        return {'landing_status': 'OPEN', 'fuel_status': 'ADEQUATE', 'safety_status': 'READY'}", "prompt": "Manage helideck operations for platform={platform}", "kpis_affected": ["helideck_availability", "safety_compliance", "fuel_management"], "real_time_params": ["wind_data", "visibility", "safety_systems", "fuel_level"]},
    {"id": "OF-096", "title": "Offshore mooring system inspection", "description": "Plan and execute mooring system inspections including chain, wire rope, and synthetic components.", "severity": "high", "category": "mooring_systems", "root_causes": ["mooring_line_wear", "corrosion", "marine_growth"], "ai_solution": "Mooring inspection planning using risk-based inspection and condition monitoring.", "code": "class MooringInspector:\n    def inspect(self, mooring_data, inspection_data):\n        return {'inspection_status': 'COMPLETE', 'defects_found': 2, 'risk_level': 'MODERATE'}", "prompt": "Inspect mooring system for vessel={vessel}", "kpis_affected": ["mooring_condition", "inspection_coverage", "replacement_planning"], "real_time_params": ["mooring_tension", "chain_wear", "corrosion_rate"]},
    {"id": "OF-097", "title": "Offshore power generation optimization", "description": "Optimize offshore power generation for reliability and fuel efficiency.", "severity": "medium", "category": "topsides", "root_causes": ["generator_inefficiency", "load_imbalance", "fuel_consumption"], "ai_solution": "Power generation optimization using load balancing, maintenance scheduling, and efficiency monitoring.", "code": "class PowerOptimizer:\n    def optimize(self, generator_data, load_data):\n        return {'efficiency_improvement': 5, 'fuel_savings': 10}", "prompt": "Optimize power generation for platform={platform}", "kpis_affected": ["power_efficiency", "fuel_consumption", "availability"], "real_time_params": ["generator_status", "load_distribution", "fuel_consumption"]},
    {"id": "OF-98", "title": "Offshore corrosion management system", "description": "Integrated corrosion management system for offshore structures and equipment.", "severity": "high", "category": "structural_integrity", "root_causes": ["corrosion_mechanisms", "cathodic_protection_failure", "coating_damage"], "ai_solution": "Corrosion management system integrating monitoring, modeling, and maintenance planning.", "code": "class OffshoreCorrosionManager:\n    def manage(self, corrosion_data, cp_data, coating_data):\n        return {'corrosion_status': 'CONTROLLED', 'maintenance_priority': []}", "prompt": "Manage corrosion for platform={platform}", "kpis_affected": ["corrosion_rate", "cp_compliance", "coating_condition"], "real_time_params": ["corrosion_data", "cp_data", "coating_data"]},
    {"id": "OF-099", "title": "Offshore emergency response coordination", "description": "Coordinate emergency response across multiple offshore installations and vessels.", "severity": "critical", "category": "safety_emergency", "root_causes": ["communication_gaps", "resource_constraints", "coordination_delays"], "ai_solution": "Emergency response coordination platform with real-time resource tracking and communication.", "code": "class EmergencyCoordinator:\n    def coordinate(self, emergency_data, resource_data):\n        return {'response_status': 'ACTIVATED', 'resources_deployed': [], 'eta': 30}", "prompt": "Coordinate emergency response for incident={incident}", "kpis_affected": ["response_time", "resource_utilization", "communication_effectiveness"], "real_time_params": ["emergency_data", "resource_data", "weather_data"]},
    {"id": "OF-100", "title": "Offshore decommissioning planning", "description": "Plan and optimize offshore facility decommissioning including well P&A and structure removal.", "severity": "high", "category": "decommissioning", "root_causes": ["decommissioning_costs", "environmental_requirements", "regulatory_compliance"], "ai_solution": "Decommissioning optimization using cost modeling, environmental assessment, and scheduling.", "code": "class DecommissioningPlanner:\n    def plan(self, facility_data, regulatory_requirements):\n        return {'decommissioning_plan': {}, 'estimated_cost': 50000000, 'timeline': '5_years'}", "prompt": "Plan decommissioning for facility={facility}", "kpis_affected": ["decommissioning_cost", "environmental_restoration", "regulatory_compliance"], "real_time_params": ["facility_data", "well_data", "environmental_data"]},
]

OFFSHORE_PROBLEMS.extend(_EXTRA_OFFSHORE)

# Additional offshore problems to reach 100+
_EXTRA_OFFSHORE_2 = [
    {"id": "OF-101", "title": "Offshore asset integrity management", "description": "Comprehensive integrity management for offshore structures, equipment, and systems.", "severity": "high", "category": "structural_integrity", "root_causes": ["integrity_degradation", "inspection_gaps", "maintenance_delays"], "ai_solution": "Asset integrity management system integrating inspection, maintenance, and risk assessment.", "code": "class IntegrityManager:\n    def manage(self, asset_data, inspection_data, maintenance_data):\n        return {'integrity_status': 'ACCEPTABLE', 'risk_ranking': []}", "prompt": "Manage asset integrity for platform={platform}", "kpis_affected": ["integrity_score", "inspection_compliance", "maintenance_effectiveness"], "real_time_params": ["asset_condition", "inspection_results", "maintenance_history"]},
    {"id": "OF-102", "title": "Offshore cybersecurity protection", "description": "Protect offshore operational technology (OT) and IT systems from cyber threats.", "severity": "critical", "category": "digital_technology", "root_causes": ["cyber_vulnerabilities", "network_intrusion", "data_breach"], "ai_solution": "Offshore cybersecurity monitoring with threat detection and incident response.", "code": "class OffshoreCybersecurityManager:\n    def protect(self, network_data, threat_data):\n        return {'security_status': 'SECURE', 'threat_level': 'LOW', 'vulnerabilities': 0}", "prompt": "Protect offshore systems from cyber threats", "kpis_affected": ["security_score", "threat_detection", "incident_response_time"], "real_time_params": ["network_traffic", "threat_intel", "system_logs"]},
    {"id": "OF-103", "title": "Offshore renewable energy integration", "description": "Integrate renewable energy sources (wind, solar) with offshore oil and gas operations.", "severity": "medium", "category": "topsides", "root_causes": ["energy_transition", "carbon_reduction", "cost_optimization"], "ai_solution": "Hybrid power system optimization integrating renewables with traditional generation.", "code": "class RenewableIntegrator:\n    def integrate(self, renewable_data, conventional_data, load_data):\n        return {'renewable_share': 0.3, 'carbon_reduction': 0.25, 'cost_savings': 0.15}", "prompt": "Integrate renewable energy for platform={platform}", "kpis_affected": ["renewable_penetration", "carbon_footprint", "energy_cost"], "real_time_params": ["wind_data", "solar_data", "load_data", "grid_data"]},
]

OFFSHORE_PROBLEMS.extend(_EXTRA_OFFSHORE_2)
