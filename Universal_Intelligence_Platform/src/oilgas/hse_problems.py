"""HSE (Health, Safety, Environment) - 100 Real-Time Production Issues"""
HSE_PROBLEMS = [
    {
        "id": "HS-001",
        "title": "H₂S Gas Detection and Response",
        "description": "Hydrogen sulfide detection at wellsite or facility requiring immediate response protocols, atmospheric monitoring, and personnel evacuation procedures.",
        "severity": "critical",
        "category": "gas_detection",
        "root_causes": ["formation_gas_release", "process_leak", "sour_water_stripping", "dead_leg_accumulation"],
        "ai_solution": "Multi-zone H₂S monitoring with atmospheric dispersion modeling, wind tracking, and automated evacuation zone determination.",
        "code": "class H2SDetectionSystem:\n    def __init__(self):\n        self.alarm_levels = {'TWA': 10, 'STEL': 15, 'CEILING': 20}  # ppm\n        self.evacuation_zones = {'red': 100, 'orange': 50, 'yellow': 20}\n\n    def monitor(self, h2s_concentration, wind_speed, wind_direction, temperature, humidity, personnel_locations) -> dict:\n        threat_level = self._threat_level(h2s_concentration)\n        dispersion = self._dispersion_model(h2s_concentration, wind_speed, temperature)\n        evacuation_zones = self._evacuation_zones(h2s_concentration, wind_speed, wind_direction)\n        affected_personnel = self._affected_personnel(evacuation_zones, personnel_locations)\n\n        return {\n            'h2s_ppm': float(h2s_concentration),\n            'threat_level': threat_level,\n            'twa_limit_exceeded': h2s_concentration > self.alarm_levels['TWA'],\n            'stel_limit_exceeded': h2s_concentration > self.alarm_levels['STEL'],\n            'dispersion_model': dispersion,\n            'evacuation_zones': evacuation_zones,\n            'affected_personnel_count': len(affected_personnel),\n            'affected_personnel': affected_personnel,\n            'emergency_actions': self._emergency_actions(threat_level, h2s_concentration),\n            'wind_direction': wind_direction,\n            'wind_speed_mph': float(wind_speed),\n            'shelter_in_place': h2s_concentration > 50 and h2s_concentration < 100,\n            'full_evacuation': h2s_concentration >= 100\n        }\n\n    def _threat_level(self, ppm):\n        if ppm >= 100: return 'IMMEDIATE_DANGER'\n        if ppm >= 50: return 'EMERGENCY'\n        if ppm >= 20: return 'WARNING'\n        if ppm >= 10: return 'ALERT'\n        return 'NORMAL'\n\n    def _emergency_actions(self, level, ppm):\n        if level == 'IMMEDIATE_DANGER':\n            return ['EVACUATE IMMEDIATELY', 'Sound 3-min alarm', 'Account all personnel', 'Call emergency services']\n        if level == 'EMERGENCY':\n            return ['Activate SCBA', 'Evacuate upwind', 'Shut in source if safe', 'Emergency coordinator notified']\n        if level == 'WARNING':\n            return ['Don SCBA', 'Evacuate non-essential', 'Increase monitoring', 'Check wind direction']\n        return ['Monitor continuously', 'Verify detector calibration', 'Log readings']",
        "prompt": "H₂S emergency situation:\nH₂S Concentration: {h2s} ppm at {location}\nWind: {wind_speed} mph from {wind_direction}\nTemperature: {temp}°F, Humidity: {humidity}%\nPersonnel at location: {personnel_count}\n\nProvide:\n1. Threat level classification\n2. Atmospheric dispersion prediction\n3. Required evacuation zone\n4. Emergency response actions\n5. Personnel accountability requirements",
        "kpis_affected": ["h2s_level_ppm", "response_time", "evacuation_time", "personnel_safety"],
        "real_time_params": ["h2s_concentration", "wind_speed", "wind_direction", "temperature", "personnel_locations"]
    },
    {
        "id": "HS-002",
        "title": "Process Safety Management (PSM) Deviation",
        "description": "Deviations from Process Safety Management standards including Management of Change (MOC) violations, procedure deviations, and safety system bypasses.",
        "severity": "critical",
        "category": "process_safety",
        "root_causes": ["procedure_violation", "moc_bypass", "safety_system_bypass", "inadequate_training", "poor_communication"],
        "ai_solution": "Automated PSM compliance monitoring using digital permit systems, procedure tracking, and safety system status integration.",
        "code": "class PSMComplianceMonitor:\n    def __init__(self):\n        self.psm_elements = ['MOC', 'PHA', 'PreStartup', 'MechIntegrity', 'HotWork', 'ConfinedSpace', 'Lockout', 'Contractors', 'Training', 'Incident', 'Emergency', 'Compliance']\n\n    def evaluate(self, active_permits, safety_bypasses, recent_mocs, training_status, equipment_inspections) -> dict:\n        deviations = self._check_deviations(active_permits, safety_bypasses, recent_mocs)\n        compliance_score = self._compliance_score(deviations, training_status, equipment_inspections)\n        risk_assessment = self._psm_risk(deviations, compliance_score)\n\n        return {\n            'compliance_score': float(compliance_score * 100),\n            'active_deviations': deviations,\n            'deviation_count': len(deviations),\n            'critical_deviations': [d for d in deviations if d['severity'] == 'CRITICAL'],\n            'safety_bypass_active': len(safety_bypasses) > 0,\n            'moc_status': self._moc_status(recent_mocs),\n            'training_compliance': float(training_status.get('compliance_pct', 0)),\n            'equipment_inspection_compliance': float(equipment_inspections.get('compliance_pct', 0)),\n            'risk_level': risk_assessment['level'],\n            'corrective_actions': self._corrective_actions(deviations),\n            'regulatory_notification': risk_assessment['notify_regulator']\n        }\n\n    def _check_deviations(self, permits, bypasses, mocs):\n        deviations = []\n        for b in bypasses:\n            deviations.append({'type': 'SAFETY_BYPASS', 'description': b, 'severity': 'CRITICAL'})\n        expired = [p for p in permits if p.get('expired')]\n        for p in expired:\n            deviations.append({'type': 'EXPIRED_PERMIT', 'description': p['type'], 'severity': 'HIGH'})\n        return deviations\n\n    def _compliance_score(self, deviations, training, equipment):\n        base = 1.0\n        base -= len(deviations) * 0.05\n        base -= (1 - training.get('compliance_pct', 100) / 100) * 0.1\n        base -= (1 - equipment.get('compliance_pct', 100) / 100) * 0.15\n        return max(0, min(1, base))",
        "prompt": "PSM compliance check:\nActive Permits: {permits}\nSafety Bypasses: {bypasses}\nRecent MOCs: {mocs}\nTraining Compliance: {training}%\nEquipment Inspection Compliance: {equipment}%\n\nProvide:\n1. Compliance score calculation\n2. Active deviations list\n3. Risk assessment\n4. Corrective actions required\n5. Regulatory notification requirements",
        "kpis_affected": ["psm_compliance_score", "deviation_count", "training_compliance", "safety_bypass_count"],
        "real_time_params": ["permits", "safety_bypasses", "mocs", "training_status", "equipment_inspections"]
    },
    {
        "id": "HS-003",
        "title": "Fire and Gas Detection System Monitoring",
        "description": "Fire detection, combustible gas, and toxic gas monitoring system health ensuring all detectors are operational and alarm set-points are appropriate.",
        "severity": "critical",
        "category": "fire_protection",
        "root_causes": ["detector_failure", "alarm_setpoint_miscalibration", "false_alarm", "system_degradation", "inadequate_coverage"],
        "ai_solution": "Fire and gas system health monitoring with automated detector testing, false alarm reduction, and coverage gap analysis.",
        "code": "class FireGasSystemMonitor:\n    def __init__(self):\n        self.detector_types = ['IR', 'UV', 'thermal', 'smoke', 'flame', 'combustible', 'toxic']\n\n    def monitor(self, detector_status, gas_readings, fire_zones, suppression_status) -> dict:\n        system_health = self._system_health(detector_status)\n        gas_threat = self._gas_threat_assessment(gas_readings)\n        fire_risk = self._fire_risk(fire_zones, gas_readings)\n        suppression_readiness = self._suppression_readiness(suppression_status)\n\n        return {\n            'system_health_score': float(system_health),\n            'total_detectors': len(detector_status),\n            'faulty_detectors': sum(1 for d in detector_status if d.get('fault')),\n            'detector_coverage_pct': float(self._coverage(detector_status)),\n            'gas_readings': gas_readings,\n            'gas_threat_level': gas_threat['level'],\n            'combustible_gas_alarm': gas_readings.get('combustible', 0) > 20,\n            'fire_zone_status': fire_zones,\n            'fire_risk_level': fire_risk,\n            'suppression_ready': suppression_readiness['ready'],\n            'suppression_issues': suppression_readiness['issues'],\n            'alarm_setpoints_valid': self._validate_setpoints(detector_status),\n            'maintenance_actions': self._maintenance_needed(detector_status, suppression_status)\n        }\n\n    def _system_health(self, detectors):\n        if not detectors: return 0\n        working = sum(1 for d in detectors if not d.get('fault'))\n        return working / len(detectors)\n\n    def _gas_threat_assessment(self, readings):\n        combustible = readings.get('combustible', 0)\n        h2s = readings.get('h2s', 0)\n        co = readings.get('co', 0)\n        if combustible > 60 or h2s > 50: return {'level': 'CRITICAL'}\n        if combustible > 20 or h2s > 10 or co > 35: return {'level': 'WARNING'}\n        return {'level': 'NORMAL'}",
        "prompt": "Fire and gas system health check:\nDetector Status: {detectors}\nGas Readings: {gas}\nFire Zone Status: {zones}\nSuppression System: {suppression}\n\nProvide:\n1. System health assessment\n2. Gas threat evaluation\n3. Fire risk determination\n4. Suppression readiness\n5. Maintenance requirements",
        "kpis_affected": ["f&g_system_health", "detector_coverage", "false_alarm_rate", "response_time"],
        "real_time_params": ["detector_readings", "gas_levels", "fire_zone_status", "suppression_status"]
    },
    {
        "id": "HS-004",
        "title": "Personnel Safety Monitoring",
        "description": "Real-time tracking and safety monitoring of personnel in hazardous areas including man-down detection, lone worker monitoring, and mustering verification.",
        "severity": "critical",
        "category": "personnel_safety",
        "root_causes": ["worker_injury", "unauthorized_access", "man_down", "exposure_event", "evacuation_accountability"],
        "ai_solution": "Automated personnel tracking with man-down detection, proximity alerts to hazardous areas, and real-time mustering during emergencies.",
        "code": "class PersonnelSafetyMonitor:\n    def __init__(self):\n        self.hazardous_zones = []\n        self.exclusion_zones = []\n\n    def track(self, personnel_locations, gas_levels, emergency_status, access_control) -> dict:\n        in_hazardous = self._in_hazardous_zones(personnel_locations)\n        man_down = self._man_down_detection(personnel_locations)\n        unauthorized = self._unauthorized_access(personnel_locations, access_control)\n        mustering_status = self._mustering(emergency_status, personnel_locations)\n\n        return {\n            'total_personnel': len(personnel_locations),\n            'personnel_in_hazardous': in_hazardous,\n            'man_down_alerts': man_down,\n            'unauthorized_access': unauthorized,\n            'emergency_mustering': mustering_status,\n            'accountability_rate': mustering_status.get('accounted_pct', 100),\n            'safety_score': self._safety_score(in_hazardous, man_down, unauthorized),\n            'evacuation_routes': self._check_routes(personnel_locations, gas_levels),\n            'ppe_compliance': self._ppe_check(personnel_locations)\n        }\n\n    def _man_down_detection(self, personnel):\n        alerts = []\n        for p in personnel:\n            if p.get('motion') == 'stationary' and p.get('duration_min', 0) > 5:\n                alerts.append({'id': p['id'], 'location': p['location'], 'duration': p['duration_min']})\n            if p.get('tilt_angle', 0) > 60:\n                alerts.append({'id': p['id'], 'location': p['location'], 'alert': 'POTENTIAL_FALL'})\n        return alerts\n\n    def _safety_score(self, hazardous, man_down, unauthorized):\n        score = 100\n        score -= len(hazardous) * 5\n        score -= len(man_down) * 15\n        score -= len(unauthorized) * 10\n        return max(0, score)",
        "prompt": "Personnel safety status:\nTotal Personnel: {count}\nLocations: {locations}\nEmergency Status: {emergency}\nAccess Control Log: {access}\n\nProvide:\n1. Personnel accountability\n2. Hazardous area exposure\n3. Man-down alerts\n4. Unauthorized access events\n5. Evacuation mustering status",
        "kpis_affected": ["personnel_safety_score", "accountability_rate", "response_time", "incident_count"],
        "real_time_params": ["personnel_locations", "motion_sensors", "access_control", "gas_levels"]
    },
    {
        "id": "HS-005",
        "title": "Environmental Emission Monitoring",
        "description": "Continuous monitoring of greenhouse gas emissions, VOCs, particulates, and other pollutants to ensure environmental compliance and minimize ecological impact.",
        "severity": "high",
        "category": "environmental",
        "root_causes": ["fugitive_emissions", "flaring", "venting", "equipment_leaks", "process_upsets"],
        "ai_solution": "Emission monitoring and prediction using continuous analyzer data, satellite observation integration, and emission factor modeling for regulatory reporting.",
        "code": "class EmissionMonitor:\n    def __init__(self):\n        self.limits = {'CO2': 50000, 'CH4': 100, 'NOx': 200, 'SO2': 100, 'VOC': 50, 'PM': 25}\n\n    def monitor(self, co2_rate, ch4_rate, nox_rate, so2_rate, voc_rate, pm_rate, flaring_rate, venting_rate) -> dict:\n        emissions = {'CO2': co2_rate, 'CH4': ch4_rate, 'NOX': nox_rate, 'SO2': so2_rate, 'VOC': voc_rate, 'PM': pm_rate}\n        violations = {k: v for k, v in emissions.items() if v > self.limits.get(k, float('inf'))}\n        ghg_total = self._ghg_total(co2_rate, ch4_rate)\n        compliance = len(violations) == 0\n\n        return {\n            'emissions': emissions,\n            'violations': violations,\n            'violation_count': len(violations),\n            'ghg_co2_equivalent': float(ghg_total),\n            'flaring_rate_mscf_day': float(flaring_rate),\            'venting_rate_mscf_day': float(venting_rate),\n            'compliance_status': 'COMPLIANT' if compliance else 'NON_COMPLIANT',\n            'excess_emission_report_required': not compliance,\n            'reduction_opportunities': self._reduction_opps(emissions, flaring_rate, venting_rate),\n            'carbon_intensity': self._carbon_intensity(co2_rate, ch4_rate, flaring_rate)\n        }\n\n    def _ghg_total(self, co2, ch4):\n        return co2 + ch4 * 28  # CO2 equivalent using GWP-100\n\n    def _reduction_opps(self, emissions, flaring, venting):\n        opps = []\n        if flaring > 100: opps.append('Gas capture/recovery for flaring reduction')\n        if venting > 50: opps.append('Leak detection and repair (LDAR) program')\n        if emissions.get('CH4', 0) > 10: opps.append('Methane emission reduction technology')\n        return opps",
        "prompt": "Environmental emission monitoring:\nCO₂: {co2} tons/day, CH₄: {ch4} tons/day\nNOₓ: {nox} tons/day, SO₂: {so2} tons/day\nVOC: {voc} tons/day, PM: {pm} tons/day\nFlaring: {flaring} mscf/day, Venting: {venting} mscf/day\n\nProvide:\n1. Emission inventory summary\n2. Regulatory compliance check\n3. GHG footprint calculation\n4. Violation assessment\n5. Reduction recommendations",
        "kpis_affected": ["total_emissions", "ghg_footprint", "compliance_status", "emission_intensity"],
        "real_time_params": ["emission_rates", "flaring_rate", "venting_rate", "ambient_conditions"]
    }
]

# Generate remaining HSE problems
_hse_categories = {
    "personal_safety": [
        ("Fall protection compliance", "verify fall protection in elevated work areas", "high"),
        ("Confined space entry monitoring", "manage atmospheric testing and rescue readiness", "critical"),
        ("Lock-out/tag-out compliance", "ensure proper isolation during maintenance", "critical"),
        ("Scaffolding safety inspection", "verify scaffold erection and inspection", "medium"),
        ("Crane and lifting operations", "monitor crane lifts and personnel safety", "high"),
        ("Hand and power tool safety", "verify tool condition and operator training", "medium"),
        ("Electrical safety compliance", "manage electrical work permits and LOTO", "high"),
        ("PPE compliance monitoring", "verify proper PPE usage in work areas", "medium"),
    ],
    "process_safety_mgt": [
        ("Management of Change tracking", "ensure all changes go through MOC process", "critical"),
        ("Pre-Startup Safety Review", "verify PSSR completion before startup", "high"),
        ("Process Hazard Analysis", "maintain PHA recommendations and actions", "high"),
        ("Mechanical Integrity program", "manage inspection and testing schedules", "high"),
        ("Operating Procedures compliance", "verify current procedures are in use", "medium"),
        ("Safety Training documentation", "ensure all personnel are trained", "high"),
        ("Contractor Safety management", "manage contractor safety performance", "medium"),
        ("Emergency Planning and Response", "maintain and test emergency plans", "high"),
    ],
    "environmental_compliance": [
        ("Air permit compliance", "monitor against air quality permits", "high"),
        ("Water discharge compliance", "ensure produced water meets discharge limits", "high"),
        ("Solid waste management", "track and dispose of waste properly", "medium"),
        ("Spill Prevention Plan", "maintain and test spill response capability", "high"),
        ("Greenhouse gas reporting", "accurate GHG emissions inventory", "high"),
        ("Environmental Impact Assessment", "assess and mitigate operational impacts", "medium"),
        ("Biodiversity monitoring", "track impact on local ecosystems", "medium"),
        ("Noise level compliance", "monitor and mitigate noise pollution", "low"),
    ],
    "emergency_response": [
        ("Emergency Response Plan testing", "drill and validate emergency procedures", "high"),
        ("Fire response capability", "ensure adequate fire fighting resources", "critical"),
        ("Medical emergency response", "verify first aid and medical evacuation", "high"),
        ("Well control emergency", "maintain blowout response capability", "critical"),
        ("Hazmat response capability", "ensure hazmat team and equipment ready", "high"),
        ("Search and rescue readiness", "maintain SAR equipment and training", "high"),
        ("Evacuation route maintenance", "keep evacuation paths clear and marked", "medium"),
        ("Communication system testing", "verify emergency communication systems", "high"),
    ],
    "incident_management": [
        ("Near-miss reporting system", "encourage and track near-miss reports", "medium"),
        ("Incident investigation process", "root cause analysis for all incidents", "high"),
        ("Corrective action tracking", "ensure CAPA implementation", "high"),
        ("Safety meeting documentation", "track and follow up on safety meetings", "low"),
        ("Safety observation program", "structured behavioral safety observations", "medium"),
        ("Leading indicator tracking", "proactive safety metrics monitoring", "high"),
        ("Lagging indicator analysis", "analyze injury and incident trends", "high"),
        ("Safety culture assessment", "evaluate organizational safety culture", "medium"),
    ],
    "occupational_health": [
        ("Heat stress monitoring", "prevent heat-related illnesses", "high"),
        ("Noise exposure monitoring", "protect against hearing damage", "medium"),
        ("Respiratory protection", "manage respiratory protection program", "high"),
        ("Radiation exposure tracking", "monitor radiation workers", "high"),
        ("Chemical exposure monitoring", "track chemical exposure limits", "high"),
        ("Ergonomic risk assessment", "prevent musculoskeletal injuries", "low"),
        ("Fatigue management", "prevent fatigue-related incidents", "high"),
        ("Substance abuse prevention", "maintain fitness for duty", "medium"),
    ],
    "security": [
        ("Perimeter security monitoring", "detect unauthorized facility access", "high"),
        ("Access control management", "verify credentials at controlled points", "medium"),
        ("CCTV monitoring", "surveillance of critical areas", "medium"),
        ("Visitor management", "track and escort visitors", "low"),
        ("Cargo and vehicle screening", "inspect incoming vehicles and cargo", "medium"),
        ("Cybersecurity for safety systems", "protect safety-critical systems", "critical"),
        ("Threat assessment", "evaluate and respond to security threats", "high"),
        ("Emergency communication", "secure emergency communication channels", "high"),
    ],
    "regulatory_compliance": [
        ("OSHA compliance tracking", "ensure compliance with OSHA regulations", "high"),
        ("EPA compliance monitoring", "verify EPA regulation compliance", "high"),
        ("State regulatory compliance", "meet state-specific requirements", "medium"),
        ("International standards compliance", "meet ISO and other international standards", "medium"),
        ("Permit to work system", "manage all work permits", "high"),
        ("Regulatory inspection readiness", "prepare for regulatory inspections", "high"),
        ("Regulatory reporting", "submit required regulatory reports", "high"),
        ("Compliance training", "ensure compliance-related training", "medium"),
    ],
    "waste_management": [
        ("Hazardous waste tracking", "manage RCRA hazardous waste", "high"),
        ("Non-hazardous waste management", "proper disposal of non-hazardous waste", "medium"),
        ("Waste minimization program", "reduce waste generation at source", "medium"),
        ("Waste characterization", "properly characterize all waste streams", "medium"),
        ("Waste disposal vendor management", "ensure proper disposal by contractors", "medium"),
        ("Waste manifest tracking", "track waste from generation to disposal", "medium"),
        ("Recycling and recovery", "maximize recycling opportunities", "low"),
        ("Waste reduction targets", "track and meet waste reduction goals", "low"),
    ],
    "safety_leadership": [
        ("Safety leadership visibility", "demonstrate management safety commitment", "medium"),
        ("Safety culture metrics", "measure and improve safety culture", "high"),
        ("Safety communication", "effective safety information sharing", "medium"),
        ("Safety recognition program", "recognize safe behaviors and performance", "low"),
        ("Safety meeting effectiveness", "ensure productive safety meetings", "low"),
        ("Safety change management", "manage safety improvements effectively", "medium"),
        ("Safety resource allocation", "adequate safety budget and resources", "medium"),
        ("Safety performance reviews", "regular management safety reviews", "high"),
    ]
}

_counter = 6
for category, items in _hse_categories.items():
    for title, desc, severity in items:
        HSE_PROBLEMS.append({
            "id": f"HS-{_counter:03d}",
            "title": title,
            "description": f"{title}: {desc}. Critical HSE monitoring and compliance for oil and gas operations.",
            "severity": severity,
            "category": category,
            "root_causes": [category],
            "ai_solution": f"AI-powered {title.lower()} for proactive HSE management and regulatory compliance.",
            "code": f"class {title.replace(' ', '').replace('-', '')}Monitor:\n    def __init__(self):\n        self.compliance_threshold = 0.95\n\n    def check(self, **kwargs) -> dict:\n        status = self._evaluate(kwargs)\n        return {{'compliance': status, 'action_required': status < self.compliance_threshold}}",
            "prompt": f"Assess {title.lower()} status: {{params}}. Provide compliance assessment, gap analysis, and corrective actions.",
            "kpis_affected": ["safety_score", "compliance_rate", "incident_rate"],
            "real_time_params": ["sensor_data", "personnel_data", "environmental_data", "equipment_status"]
        })
        _counter += 1

# Additional HSE problems
_EXTRA_HSE = [
    {"id": "HS-091", "title": "Workplace Exposure Monitoring", "description": "Monitor and control worker exposure to hazardous substances including H2S, CO, and VOCs.", "severity": "high", "category": "occupational_health", "root_causes": ["inadequate_ventilation", "process_leak", "ppe_failure"], "ai_solution": "Continuous personal exposure monitoring with real-time alerts and trend analysis.", "code": "class ExposureMonitor:\n    def monitor(self, personal_monitors, area_monitors):\n        return {'exposure_status': 'WITHIN_LIMITS', 'trending': 'STABLE'}", "prompt": "Monitor workplace exposure levels", "kpis_affected": ["exposure_levels", "compliance_rate", "health_risk"], "real_time_params": ["personal_monitors", "area_monitors", "ventilation_rate"]},
    {"id": "HS-092", "title": "Process Safety Indicator Tracking", "description": "Track leading and lagging process safety indicators for proactive safety management.", "severity": "high", "category": "process_safety", "root_causes": ["indicator_neglect", "reactive_safety"], "ai_solution": "Automated PSI tracking dashboard with leading indicator analytics and trend alerts.", "code": "class PSITracker:\n    def track(self, leading_indicators, lagging_indicators):\n        return {'psi_score': 0.92, 'trending': 'IMPROVING'}", "prompt": "Track process safety indicators", "kpis_affected": ["psi_score", "leading_indicators", "safety_performance"], "real_time_params": ["leading_data", "lagging_data", "near_miss_data"]},
    {"id": "HS-093", "title": "Safety Culture Assessment", "description": "Assess organizational safety culture through surveys, observations, and behavioral analysis.", "severity": "medium", "category": "safety_leadership", "root_causes": ["culture_degradation", "leadership_gap", "reporting_fear"], "ai_solution": "Safety culture analytics using survey data, incident patterns, and behavioral metrics.", "code": "class SafetyCultureAssessor:\n    def assess(self, survey_data, incident_data):\n        return {'culture_score': 0.78, 'areas_for_improvement': ['reporting']}", "prompt": "Assess safety culture for organization={org}", "kpis_affected": ["culture_score", "reporting_rate", "engagement"], "real_time_params": ["survey_data", "incident_data", "observation_data"]},
    {"id": "HS-094", "title": "Contractor Safety Management", "description": "Manage contractor safety performance including prequalification, monitoring, and evaluation.", "severity": "high", "category": "personal_safety", "root_causes": ["contractor_noncompliance", "inadequate_supervision"], "ai_solution": "Contractor safety management system with automated qualification and performance tracking.", "code": "class ContractorSafetyManager:\n    def manage(self, contractor_data, incident_data):\n        return {'contractor_score': 0.85, 'qualified': True}", "prompt": "Manage contractor safety for contractor={contractor}", "kpis_affected": ["contractor_score", "qualification_rate", "incident_rate"], "real_time_params": ["contractor_data", "incident_data", "inspection_data"]},
    {"id": "HS-095", "title": "Safety Meeting Effectiveness Tracking", "description": "Track and improve safety meeting effectiveness through follow-up and action tracking.", "severity": "low", "category": "safety_leadership", "root_causes": ["ineffective_meetings", "poor_followup"], "ai_solution": "Safety meeting analytics with action item tracking and effectiveness metrics.", "code": "class SafetyMeetingTracker:\n    def track(self, meeting_data, action_items):\n        return {'effectiveness_score': 0.82, 'completion_rate': 0.9}", "prompt": "Track safety meeting effectiveness", "kpis_affected": ["meeting_effectiveness", "action_completion", "participation"], "real_time_params": ["meeting_data", "action_items", "attendance"]},
    {"id": "HS-096", "title": "Process Hazard Analysis Management", "description": "Manage PHA studies, recommendations, and resolution of recommendations.", "severity": "high", "category": "process_safety_mgt", "root_causes": ["outdated_pha", "unresolved_recommendations"], "ai_solution": "PHA lifecycle management with automated tracking and compliance verification.", "code": "class PHAManager:\n    def manage(self, pha_studies, recommendations):\n        return {'compliance_status': 'CURRENT', 'open_recommendations': 3}", "prompt": "Manage PHA for facility={facility}", "kpis_affected": ["pha_compliance", "recommendation_closure", "risk_reduction"], "real_time_params": ["pha_data", "recommendation_status", "implementation_progress"]},
    {"id": "HS-097", "title": "Workplace Health Surveillance", "description": "Manage health surveillance programs including medical examinations and biomonitoring.", "severity": "medium", "category": "occupational_health", "root_causes": ["health_degradation", "exposure_effects", "inadequate_surveillance"], "ai_solution": "Health surveillance management system with automated scheduling and trend analysis.", "code": "class HealthSurveillanceManager:\n    def manage(self, employee_health_data, exposure_data):\n        return {'surveillance_compliance': 0.95, 'abnormal_findings': 2}", "prompt": "Manage health surveillance program", "kpis_affected": ["surveillance_compliance", "health_trends", "exposure_health_correlation"], "real_time_params": ["medical_data", "exposure_data", "biomonitoring_data"]},
    {"id": "HS-098", "title": "Environmental Impact Monitoring", "description": "Monitor and assess environmental impact of oil and gas operations on air, water, and soil.", "severity": "high", "category": "environmental", "root_causes": ["emissions", "discharges", "spills"], "ai_solution": "Integrated environmental monitoring with impact assessment and compliance tracking.", "code": "class EnvironmentalImpactMonitor:\n    def monitor(self, air_data, water_data, soil_data):\n        return {'impact_score': 0.15, 'compliance': 'COMPLIANT'}", "prompt": "Monitor environmental impact for facility={facility}", "kpis_affected": ["environmental_impact", "compliance", "community_relations"], "real_time_params": ["air_quality", "water_quality", "soil_data", "emission_data"]},
    {"id": "HS-099", "title": "Safety Performance Benchmarking", "description": "Benchmark safety performance against industry standards and best practices.", "severity": "medium", "category": "safety_leadership", "root_causes": ["performance_gap", "lack_of_benchmarking"], "ai_solution": "Safety benchmarking platform with industry comparison and improvement targeting.", "code": "class SafetyBenchmark:\n    def benchmark(self, company_metrics, industry_data):\n        return {'performance_vs_industry': 'ABOVE_AVERAGE', 'improvement_areas': ['near_miss_reporting']}", "prompt": "Benchmark safety performance", "kpis_affected": ["trir", "ltir", "safety_maturity", "benchmark_rank"], "real_time_params": ["company_metrics", "industry_data", "best_practices"]},
    {"id": "HS-100", "title": "Emergency Response Drill Analytics", "description": "Analyze emergency response drill performance for continuous improvement.", "severity": "medium", "category": "emergency_response", "root_causes": ["inadequate_preparedness", "procedure_gaps"], "ai_solution": "Drill performance analytics with response time analysis and improvement tracking.", "code": "class DrillAnalytics:\n    def analyze(self, drill_data, response_times):\n        return {'drill_score': 0.88, 'improvement_needed': ['communication']}", "prompt": "Analyze emergency drill performance", "kpis_affected": ["drill_score", "response_time", "preparedness_level"], "real_time_params": ["drill_data", "response_times", "participation_data"]},
]

HSE_PROBLEMS.extend(_EXTRA_HSE)

# Additional HSE problems to reach 100+
_EXTRA_HSE_2 = [
    {"id": "HS-101", "title": "Workplace ergonomic assessment", "description": "Assess and mitigate ergonomic risks in oil and gas work environments.", "severity": "low", "category": "occupational_health", "root_causes": ["repetitive_tasks", "poor_posture", "heavy_lifting"], "ai_solution": "Ergonomic assessment tools with risk scoring and intervention recommendations.", "code": "class ErgonomicAssessor:\n    def assess(self, task_data, worker_data):\n        return {'risk_score': 0.3, 'interventions': []}", "prompt": "Assess workplace ergonomics", "kpis_affected": ["injury_rate", "worker_comfort", "productivity"], "real_time_params": ["task_data", "worker_data", "environment_data"]},
    {"id": "HS-102", "title": "Confined space atmospheric monitoring", "description": "Monitor atmospheric conditions in confined spaces for worker safety.", "severity": "critical", "category": "personal_safety", "root_causes": ["oxygen_deficiency", "toxic_gas", "flammable_atmosphere"], "ai_solution": "Real-time confined space atmospheric monitoring with automatic alerts and evacuation triggers.", "code": "class ConfinedSpaceMonitor:\n    def monitor(self, atmospheric_data):\n        return {'o2_level': 20.9, 'h2s_level': 0, 'lel_level': 0, 'status': 'SAFE'}", "prompt": "Monitor confined space atmosphere", "kpis_affected": ["atmospheric_safety", "entry_permits", "worker_safety"], "real_time_params": ["o2", "h2s", "co", "lel", "temperature"]},
    {"id": "HS-103", "title": "Workplace noise exposure monitoring", "description": "Monitor and control workplace noise exposure for hearing conservation.", "severity": "medium", "category": "occupational_health", "root_causes": ["high_noise_equipment", "inadequate_hearing_protection"], "ai_solution": "Noise monitoring system with exposure tracking and engineering control recommendations.", "code": "class NoiseMonitor:\n    def monitor(self, noise_levels, exposure_time):\n        return {'exposure_level': 85, 'hearing_protection_required': True}", "prompt": "Monitor workplace noise exposure", "kpis_affected": ["noise_levels", "exposure_compliance", "hearing_loss_incidents"], "real_time_params": ["noise_levels", "exposure_time", "hearing_protection"]},
    {"id": "HS-104", "title": "Radiation safety monitoring", "description": "Monitor radiation exposure for workers in naturally occurring radioactive material (NORM) environments.", "severity": "high", "category": "occupational_health", "root_causes": ["norm_exposure", "inadequate_shielding", "improper_handling"], "ai_solution": "Radiation monitoring system with dose tracking and contamination detection.", "code": "class RadiationMonitor:\n    def monitor(self, radiation_data, worker_doses):\n        return {'radiation_level': 0.5, 'dose_status': 'WITHIN_LIMITS'}", "prompt": "Monitor radiation exposure", "kpis_affected": ["radiation_levels", "dose_compliance", "contamination"], "real_time_params": ["radiation_levels", "worker_doses", "contamination_data"]},
    {"id": "HS-105", "title": "Industrial hygiene monitoring program", "description": "Comprehensive industrial hygiene monitoring for chemical, physical, and biological hazards.", "severity": "high", "category": "occupational_health", "root_causes": ["chemical_exposure", "biological_hazards", "physical_hazards"], "ai_solution": "Integrated IH monitoring program with automated sampling scheduling and analysis.", "code": "class IHMonitor:\n    def monitor(self, sampling_data, exposure_limits):\n        return {'compliance_status': 'COMPLIANT', 'exceedances': []}", "prompt": "Monitor industrial hygiene for facility={facility}", "kpis_affected": ["exposure_compliance", "hazard_identification", "program_effectiveness"], "real_time_params": ["sampling_data", "exposure_limits", "worker_data"]},
    {"id": "HS-106", "title": "Fire protection system monitoring", "description": "Monitor fire detection, suppression, and extinguishing systems for readiness.", "severity": "critical", "category": "fire_protection", "root_causes": ["system_degradation", "inadequate_maintenance", "detector_failure"], "ai_solution": "Fire protection system monitoring with automated testing and maintenance scheduling.", "code": "class FireProtectionMonitor:\n    def monitor(self, system_data, test_results):\n        return {'system_status': 'READY', 'maintenance_needed': False}", "prompt": "Monitor fire protection systems", "kpis_affected": ["system_readiness", "test_compliance", "response_time"], "real_time_params": ["detector_status", "suppression_system", "test_results"]},
    {"id": "HS-107", "title": "Safety leadership development", "description": "Develop safety leadership capabilities through training, coaching, and assessment.", "severity": "medium", "category": "safety_leadership", "root_causes": ["leadership_gaps", "safety_culture", "training_needs"], "ai_solution": "Safety leadership development program with competency assessment and tracking.", "code": "class SafetyLeadershipDev:\n    def develop(self, leader_assessment, development_plan):\n        return {'competency_score': 0.8, 'development_areas': ['visibility', 'communication']}", "prompt": "Develop safety leadership for organization={org}", "kpis_affected": ["leadership_competency", "safety_culture", "incident_rate"], "real_time_params": ["assessment_data", "training_data", "safety_performance"]},
    {"id": "HS-108", "title": "Process safety incident investigation", "description": "Conduct thorough process safety incident investigations using systematic methodologies.", "severity": "high", "category": "process_safety", "root_causes": ["root_cause_complexity", "investigation_gaps", "lesson_sharing"], "ai_solution": "AI-assisted incident investigation using bow-tie analysis, fault trees, and causal factor analysis.", "code": "class ProcessSafetyInvestigator:\n    def investigate(self, incident_data, evidence):\n        return {'root_causes': [], 'barriers_failed': [], 'recommendations': []}", "prompt": "Investigate process safety incident={incident}", "kpis_affected": ["investigation_quality", "root_cause_identification", "prevention_effectiveness"], "real_time_params": ["incident_data", "evidence", "witness_statements"]},
    {"id": "HS-109", "title": "Hazardous materials management", "description": "Manage hazardous materials including inventory, labeling, SDS, and disposal.", "severity": "high", "category": "environmental", "root_causes": ["improper_storage", "inadequate_labeling", "disposal_violations"], "ai_solution": "Hazardous materials management system with inventory tracking and compliance automation.", "code": "class HazMatManager:\n    def manage(self, inventory_data, compliance_data):\n        return {'inventory_count': 500, 'compliance_status': 'COMPLIANT', 'disposal_schedule': {}}", "prompt": "Manage hazardous materials for facility={facility}", "kpis_affected": ["inventory_accuracy", "compliance_rate", "disposal_compliance"], "real_time_params": ["inventory_data", "sds_data", "compliance_data"]},
    {"id": "HS-110", "title": "Workplace violence prevention", "description": "Prevent workplace violence through threat assessment, training, and security measures.", "severity": "high", "category": "personal_safety", "root_causes": ["threat_indicators", "inadequate_security", "training_gaps"], "ai_solution": "Workplace violence prevention program with threat assessment and response planning.", "code": "class ViolencePreventor:\n    def assess(self, threat_data, security_data):\n        return {'threat_level': 'LOW', 'security_measures': 'ADEQUATE'}", "prompt": "Prevent workplace violence for facility={facility}", "kpis_affected": ["threat_assessment", "incident_rate", "employee_safety"], "real_time_params": ["threat_data", "security_data", "employee_concerns"]},
]

HSE_PROBLEMS.extend(_EXTRA_HSE_2)
