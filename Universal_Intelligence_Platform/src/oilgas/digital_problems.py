"""Digital Transformation - 100 Real-Time Production Issues"""
DIGITAL_PROBLEMS = [
    {
        "id": "DT-001",
        "title": "SCADA System Cybersecurity Hardening",
        "description": "Protecting Industrial Control Systems (ICS) and SCADA from cyber threats including ransomware, unauthorized access, and data manipulation.",
        "severity": "critical",
        "category": "cybersecurity",
        "root_causes": ["unpatched_systems", "weak_credentials", "network_segmentation_failure", "insider_threat", "supply_chain_attack"],
        "ai_solution": "ICS security monitoring using network traffic analysis, anomaly detection, and threat intelligence integration for real-time cyber threat detection.",
        "code": "class SCADACyberSecurityMonitor:\n    def __init__(self):\n        self.threat_intel = None\n        self.baseline_traffic = None\n\n    def monitor(self, network_traffic, authentication_logs, firmware_versions, patch_status, access_controls) -> dict:\n        threat_detection = self._detect_threats(network_traffic, authentication_logs)\n        vulnerability_assessment = self._assess_vulnerabilities(firmware_versions, patch_status)\n        compliance_status = self._check_compliance(access_controls, network_traffic)\n        risk_score = self._risk_score(threat_detection, vulnerability_assessment, compliance_status)\n\n        return {\n            'threat_detection': threat_detection,\n            'vulnerability_count': vulnerability_assessment['count'],\n            'critical_vulnerabilities': vulnerability_assessment['critical'],\n            'patch_compliance_pct': float(vulnerability_assessment['compliance']),\n            'network_segmentation': compliance_status['segmentation'],\n            'access_control_status': compliance_status['access'],\n            'risk_score': float(risk_score),\n            'security_status': 'SECURE' if risk_score < 0.3 else 'AT_RISK' if risk_score < 0.7 else 'CRITICAL',\n            'recommended_actions': self._actions(risk_score, threat_detection, vulnerability_assessment),\n            'incident_response': self._incident_response(threat_detection)\n        }\n\n    def _detect_threats(self, traffic, auth_logs):\n        anomalies = []\n        if len(auth_logs.get('failed', [])) > 10: anomalies.append('BRUTE_FORCE_ATTEMPT')\n        if traffic.get('unknown_destinations', 0) > 5: anomalies.append('C2_COMMUNICATION')\n        if traffic.get('data_exfiltration', 0) > 1000: anomalies.append('DATA_EXFILTRATION')\n        return {'anomalies': anomalies, 'threat_level': 'HIGH' if len(anomalies) > 2 else 'MEDIUM' if anomalies else 'LOW'}\n\n    def _risk_score(self, threats, vulns, compliance):\n        threat_score = {'HIGH': 0.8, 'MEDIUM': 0.4, 'LOW': 0.1}.get(threats['threat_level'], 0.1)\n        vuln_score = min(1.0, vulns['critical'] / 5)\n        comp_score = 1 - compliance.get('overall_score', 1)\n        return (threat_score + vuln_score + comp_score) / 3\n\n    def _actions(self, risk, threats, vulns):\n        actions = []\n        if risk > 0.7: actions.extend(['ISOLATE affected systems', 'Activate incident response', 'Notify CISO'])\n        if vulns['critical'] > 0: actions.extend(['Apply critical patches', 'Implement compensating controls'])\n        if threats['anomalies']: actions.extend(['Investigate anomalies', 'Block suspicious traffic'])\n        return actions",
        "prompt": "SCADA cybersecurity assessment:\nNetwork Traffic: {traffic}\nAuthentication Logs: {auth}\nFirmware Versions: {firmware}\nPatch Status: {patches}\nAccess Controls: {access}\n\nProvide:\n1. Threat detection status\n2. Vulnerability assessment\n3. Compliance status\n4. Risk score calculation\n5. Security actions required",
        "kpis_affected": ["cyber_risk_score", "patch_compliance", "threat_detection_rate", "incident_response_time"],
        "real_time_params": ["network_traffic", "authentication_logs", "firmware_versions", "access_controls"]
    },
    {
        "id": "DT-002",
        "title": "Digital Twin Calibration and Validation",
        "description": "Ensuring digital twin models accurately represent physical assets through continuous calibration, validation, and model updating.",
        "severity": "high",
        "category": "digital_twins",
        "root_causes": ["model_drift", "input_data_quality", "parameter_uncertainty", "boundary_conditions", "aging_effects"],
        "ai_solution": "Digital twin validation using real-time comparison, adaptive model updating, and uncertainty quantification.",
        "code": "class DigitalTwinValidator:\n    def __init__(self, model_config):\n        self.config = model_config\n        self.prediction_history = []\n\n    def validate(self, physical_data, model_predictions, model_parameters) -> dict:\n        accuracy = self._accuracy_assessment(physical_data, model_predictions)\n        drift = self._model_drift(physical_data, model_predictions)\n        calibration = self._calibration_status(accuracy, drift)\n        updating = self._updating_recommendation(calibration, accuracy)\n\n        return {\n            'model_accuracy': float(accuracy),\n            'prediction_error_pct': float(drift['error_pct']),\n            'model_drift_status': drift['status'],\n            'calibration_status': calibration,\n            'parameters_needing_update': updating['parameters'],\n            'recommended_calibration': updating['method'],\n            'confidence_interval': float(drift['confidence']),\n            'model_health': 'HEALTHY' if accuracy > 0.95 else 'DEGRADED' if accuracy > 0.85 else 'UNRELIABLE',\n            'update_priority': self._priority(calibration, accuracy)\n        }\n\n    def _accuracy_assessment(self, actual, predicted):\n        errors = [abs(a - p) / a if a > 0 else 0 for a, p in zip(actual.values(), predicted.values())]\n        return 1 - np.mean(errors) if errors else 0\n\n    def _model_drift(self, actual, predicted):\n        errors = [abs(a - p) for a, p in zip(actual.values(), predicted.values())]\n        error_pct = np.mean([e / a * 100 if a > 0 else 0 for e, a in zip(errors, actual.values())])\n        if error_pct > 10: return {'status': 'SIGNIFICANT_DRIFT', 'error_pct': error_pct, 'confidence': 0.7}\n        if error_pct > 5: return {'status': 'MODERATE_DRIFT', 'error_pct': error_pct, 'confidence': 0.85}\n        return {'status': 'MINIMAL_DRIFT', 'error_pct': error_pct, 'confidence': 0.95}",
        "prompt": "Digital twin validation:\nPhysical Data: {physical}\nModel Predictions: {predictions}\nModel Parameters: {parameters}\n\nProvide:\n1. Model accuracy assessment\n2. Drift detection analysis\n3. Calibration status\n4. Updating recommendations\n5. Confidence interval",
        "kpis_affected": ["model_accuracy", "prediction_error", "calibration_status", "update_frequency"],
        "real_time_params": ["physical_data", "model_predictions", "model_parameters", "boundary_conditions"]
    },
    {
        "id": "DT-003",
        "title": "IoT Sensor Network Health Management",
        "description": "Managing the health, calibration, and data quality of distributed IoT sensor networks in oil and gas operations.",
        "severity": "high",
        "category": "iot_infrastructure",
        "root_causes": ["sensor_drift", "battery_depletion", "communication_loss", "environmental_damage", "calibration_decay"],
        "ai_solution": "IoT sensor health monitoring with automated calibration verification, predictive maintenance, and data quality assessment.",
        "code": "class IoTNetworkHealthMonitor:\n    def __init__(self):\n        self.sensor_database = {}\n\n    def monitor(self, sensor_readings, battery_levels, signal_strength, calibration_status) -> dict:\n        network_health = self._network_health(sensor_readings, battery_levels, signal_strength)\n        data_quality = self._data_quality(sensor_readings, calibration_status)\n        maintenance_needs = self._maintenance_needs(battery_levels, calibration_status, signal_strength)\n        coverage_analysis = self._coverage_analysis(sensor_readings)\n\n        return {\n            'network_health_score': float(network_health),\n            'total_sensors': len(sensor_readings),\n            'online_sensors': sum(1 for s in sensor_readings.values() if s.get('status') == 'ONLINE')),\n            'offline_sensors': sum(1 for s in sensor_readings.values() if s.get('status') == 'OFFLINE'),\n            'data_quality_score': float(data_quality),\n            'calibration_compliance_pct': float(self._calibration_compliance(calibration_status)),\n            'low_battery_sensors': self._low_battery(battery_levels),\n            'weak_signal_sensors': self._weak_signal(signal_strength),\n            'maintenance_schedule': maintenance_needs,\n            'coverage_percentage': float(coverage_analysis),\n            'recommended_actions': self._actions(network_health, data_quality, maintenance_needs)\n        }\n\n    def _network_health(self, readings, batteries, signals):\n        online = sum(1 for s in readings.values() if s.get('status') == 'ONLINE')\n        return online / len(readings) if readings else 0\n\n    def _data_quality(self, readings, calibrations):\n        valid = sum(1 for s in readings.values() if s.get('quality') == 'GOOD')\n        return valid / len(readings) if readings else 0\n\n    def _low_battery(self, batteries):\n        return [s for s, level in batteries.items() if level < 20]",
        "prompt": "IoT sensor network health:\nSensor Readings: {readings}\nBattery Levels: {batteries}\nSignal Strength: {signals}\nCalibration Status: {calibration}\n\nProvide:\n1. Network health score\n2. Data quality assessment\n3. Maintenance requirements\n4. Coverage analysis\n5. Replacement schedule",
        "kpis_affected": ["sensor_uptime", "data_quality", "calibration_compliance", "maintenance_cost"],
        "real_time_params": ["sensor_readings", "battery_levels", "signal_strength", "calibration_data"]
    },
    {
        "id": "DT-004",
        "title": "Cloud Platform Performance Optimization",
        "description": "Optimizing cloud infrastructure performance for oil and gas data platforms including compute, storage, and network resources.",
        "severity": "medium",
        "category": "cloud_infrastructure",
        "root_causes": ["resource_overprovisioning", "inefficient_data_architecture", "network_latency", "cost_optimization"],
        "ai_solution": "Cloud resource optimization using performance monitoring, cost analysis, and auto-scaling recommendations.",
        "code": "class CloudPlatformOptimizer:\n    def __init__(self):\n        self.utilization_history = []\n\n    def optimize(self, cpu_utilization, memory_utilization, storage_usage, network_latency, cost_data) -> dict:\n        performance = self._performance_assessment(cpu_utilization, memory_utilization, network_latency)\n        cost_optimization = self._cost_optimization(cost_data, cpu_utilization, storage_usage)\n        scaling = self._scaling_recommendations(cpu_utilization, memory_utilization)\n        architecture = self._architecture_review(storage_usage, network_latency)\n\n        return {\n            'performance_score': float(performance),\n            'cpu_utilization_avg_pct': float(np.mean(cpu_utilization) if cpu_utilization else 0),\n            'memory_utilization_avg_pct': float(np.mean(memory_utilization) if memory_utilization else 0),\n            'storage_usage_tb': float(storage_usage),\n            'network_latency_ms': float(np.mean(network_latency) if network_latency else 0),\n            'monthly_cost_usd': float(cost_data.get('total', 0)),\n            'cost_optimization_potential': float(cost_optimization['savings']),\n            'scaling_recommendations': scaling,\n            'architecture_recommendations': architecture,\n            'right_sizing_opportunities': self._right_sizing(cpu_utilization, memory_utilization)\n        }\n\n    def _performance_assessment(self, cpu, mem, latency):\n        cpu_score = 1 - abs(np.mean(cpu) - 0.6) / 0.4 if cpu else 0.5\n        mem_score = 1 - abs(np.mean(mem) - 0.7) / 0.3 if mem else 0.5\n        latency_score = 1 - min(1, np.mean(latency) / 200) if latency else 0.5\n        return (cpu_score + mem_score + latency_score) / 3\n\n    def _cost_optimization(self, cost_data, cpu, storage):\n        current = cost_data.get('total', 0)\n        savings = current * 0.2 if np.mean(cpu) < 0.3 else 0\n        return {'current': current, 'savings': savings, 'recommended_spend': current - savings}",
        "prompt": "Cloud platform optimization:\nCPU Utilization: {cpu}%\nMemory Utilization: {mem}%\nStorage: {storage} TB\nNetwork Latency: {latency} ms\nCost Data: {cost}\n\nProvide:\n1. Performance assessment\n2. Cost optimization potential\n3. Scaling recommendations\n4. Architecture improvements\n5. Right-sizing opportunities",
        "kpis_affected": ["platform_performance", "cost_efficiency", "availability", "scalability"],
        "real_time_params": ["cpu_utilization", "memory_utilization", "storage_usage", "network_latency", "cost_data"]
    },
    {
        "id": "DT-005",
        "title": "AI/ML Model Deployment and Monitoring",
        "description": "Managing the lifecycle of AI/ML models in production including deployment, monitoring, retraining, and performance degradation detection.",
        "severity": "high",
        "category": "ai_operations",
        "root_causes": ["model_drift", "data_drift", "concept_drift", "overfitting", "production_mismatch"],
        "ai_solution": "MLOps platform for model lifecycle management with automated drift detection, retraining triggers, and performance monitoring.",
        "code": "class MLOpsMonitor:\n    def __init__(self):\n        self.model_registry = {}\n\n    def monitor(self, model_performance, data_drift_metrics, prediction_distribution, ground_truth) -> dict:\n        model_health = self._model_health(model_performance, ground_truth)\n        drift_status = self._drift_detection(data_drift_metrics, prediction_distribution)\n        lifecycle = self._lifecycle_status(model_health, drift_status)\n        retraining = self._retraining_needed(model_health, drift_status)\n\n        return {\n            'model_health_score': float(model_health),\n            'data_drift_status': drift_status['data'],\n            'concept_drift_status': drift_status['concept'],\n            'prediction_drift_status': drift_status['prediction'],\n            'model_accuracy': float(model_performance.get('accuracy', 0)),\n            'model_f1_score': float(model_performance.get('f1', 0)),\n            'lifecycle_status': lifecycle,\n            'retraining_needed': retraining['needed'],\n            'retraining_urgency': retraining['urgency'],\n            'recommended_actions': self._actions(model_health, drift_status, retraining),\n            'monitoring_recommendations': self._monitoring(drift_status)\n        }\n\n    def _drift_detection(self, data_drift, pred_dist):\n        data_status = 'NO_DRIFT' if data_drift.get('score', 0) < 0.1 else 'DRIFT_DETECTED'\n        concept_status = 'NO_DRIFT' if data_drift.get('concept_score', 0) < 0.1 else 'DRIFT_DETECTED'\n        pred_status = 'NO_DRIFT' if pred_dist.get('ks_statistic', 0) < 0.1 else 'DRIFT_DETECTED'\n        return {'data': data_status, 'concept': concept_status, 'prediction': pred_status}\n\n    def _retraining_needed(self, health, drift):\n        if health < 0.8 or any('DRIFT' in v for v in drift.values()):\n            urgency = 'HIGH' if health < 0.6 else 'MEDIUM'\n            return {'needed': True, 'urgency': urgency}\n        return {'needed': False, 'urgency': 'LOW'}",
        "prompt": "AI/ML model monitoring:\nModel Performance: {performance}\nData Drift Metrics: {drift}\nPrediction Distribution: {predictions}\nGround Truth: {truth}\n\nProvide:\n1. Model health assessment\n2. Drift detection analysis\n3. Lifecycle status\n4. Retraining requirements\n5. Monitoring recommendations",
        "kpis_affected": ["model_accuracy", "drift_score", "retraining_frequency", "prediction_reliability"],
        "real_time_params": ["model_performance", "data_drift", "prediction_distribution", "ground_truth"]
    }
]

# Generate remaining digital transformation problems
_dt_categories = {
    "data_management": [
        ("Data lake architecture optimization", "optimize data lake storage and access", "high"),
        ("Data quality governance", "ensure enterprise data quality", "high"),
        ("Real-time data streaming", "implement Apache Kafka/Kinesis pipelines", "high"),
        ("Data warehouse modernization", "upgrade data warehouse architecture", "medium"),
        ("Master data management", "maintain consistent master data", "high"),
        ("Data lifecycle management", "manage data retention and archival", "medium"),
        ("Metadata management", "implement enterprise metadata catalog", "medium"),
        ("Data integration platform", "build unified data integration layer", "high"),
    ],
    "edge_computing": [
        ("Edge device management", "manage distributed edge devices", "high"),
        ("Edge analytics deployment", "deploy analytics at the edge", "high"),
        ("Edge-cloud synchronization", "sync data between edge and cloud", "medium"),
        ("Edge security hardening", "secure edge computing devices", "critical"),
        ("Edge network connectivity", "manage edge connectivity", "high"),
        ("Edge firmware management", "update edge device firmware", "medium"),
        ("Edge computing resource optimization", "optimize edge compute resources", "medium"),
        ("Edge data filtering and compression", "reduce data transmission needs", "medium"),
    ],
    "analytics_platforms": [
        ("Business intelligence dashboard deployment", "deploy BI dashboards", "medium"),
        ("Predictive analytics platform", "build predictive analytics capabilities", "high"),
        ("Prescriptive analytics implementation", "implement optimization algorithms", "high"),
        ("Real-time analytics engine", "deploy streaming analytics", "high"),
        ("Geospatial analytics", "implement GIS-based analytics", "medium"),
        ("Natural language processing", "deploy NLP for document analysis", "medium"),
        ("Computer vision for inspections", "deploy CV for visual inspections", "high"),
        ("Time series analytics", "implement time series forecasting", "high"),
    ],
    "automation": [
        ("Robotic Process Automation (RPA)", "automate repetitive tasks", "medium"),
        ("Workflow automation", "automate business workflows", "high"),
        ("Automated reporting", "generate automated reports", "medium"),
        ("Intelligent document processing", "process documents automatically", "medium"),
        ("Automated data entry", "eliminate manual data entry", "medium"),
        ("Process mining and optimization", "discover and optimize processes", "high"),
        ("Chatbot and virtual assistant", "deploy conversational AI", "medium"),
        ("Automated quality control", "implement automated QC", "high"),
    ],
    "network_infrastructure": [
        ("5G network deployment", "deploy 5G for industrial applications", "high"),
        ("Network security monitoring", "monitor network for threats", "critical"),
        ("Bandwidth optimization", "optimize network bandwidth usage", "medium"),
        ("Network redundancy management", "ensure network resilience", "high"),
        ("Wireless network management", "manage industrial wireless networks", "medium"),
        ("Network performance monitoring", "monitor network performance", "medium"),
        ("Software-defined networking", "implement SDN for flexibility", "medium"),
        ("Network automation", "automate network configuration", "medium"),
    ],
    "enterprise_systems": [
        ("ERP integration optimization", "optimize ERP system integration", "high"),
        ("CMMS/EAM system optimization", "optimize maintenance systems", "high"),
        ("LIMS implementation and optimization", "optimize lab systems", "medium"),
        ("MES system deployment", "implement manufacturing execution", "medium"),
        ("Supply chain management system", "optimize SC management", "high"),
        ("Customer relationship management", "implement CRM for O&G", "medium"),
        ("Enterprise data catalog", "build data discovery platform", "medium"),
        ("Digital collaboration platform", "deploy collaboration tools", "low"),
    ],
    "emerging_technologies": [
        ("Blockchain for supply chain", "implement blockchain tracking", "medium"),
        ("Augmented reality for maintenance", "deploy AR for field workers", "medium"),
        ("Virtual reality training", "implement VR-based training", "medium"),
        ("Drone and autonomous vehicle integration", "integrate autonomous systems", "high"),
        ("Quantum computing readiness", "prepare for quantum computing", "low"),
        ("Digital twin advanced applications", "expand digital twin usage", "high"),
        ("5G-enabled applications", "develop 5G use cases", "medium"),
        ("Edge AI deployment", "deploy AI at the edge", "high"),
    ],
    "data_science": [
        ("Machine learning model lifecycle", "manage ML model lifecycle", "high"),
        ("Feature engineering automation", "automate feature engineering", "medium"),
        ("AutoML implementation", "deploy automated ML", "medium"),
        ("Model interpretability", "implement explainable AI", "high"),
        ("A/B testing framework", "deploy experimentation platform", "medium"),
        ("Data science collaboration tools", "enable team collaboration", "medium"),
        ("MLOps pipeline automation", "automate ML operations", "high"),
        ("AI ethics and governance", "implement AI governance", "high"),
    ],
    "digital_literacy": [
        ("Digital skills training", "upskill workforce digitally", "high"),
        ("Change management for digital", "manage digital transformation change", "high"),
        ("Digital culture development", "build digital-first culture", "medium"),
        ("Innovation program management", "manage digital innovation", "medium"),
        ("Vendor and partner management", "manage technology vendors", "medium"),
        ("Digital KPI dashboard", "track digital transformation metrics", "high"),
        ("IT/OT convergence", "bridge IT and OT teams", "high"),
        ("Governance and compliance automation", "automate compliance processes", "high"),
    ],
    "smart_field": [
        ("Smart well optimization", "optimize intelligent well completions", "high"),
        ("Autonomous operations roadmap", "plan autonomous operations", "medium"),
        ("Connected worker solutions", "deploy connected worker platforms", "medium"),
        ("Integrated operations center", "build integrated operations center", "high"),
        ("Remote operations enablement", "enable remote facility operations", "high"),
        ("Field data capture digitization", "digitize field data capture", "medium"),
        ("Smart inspection solutions", "deploy smart inspection technology", "medium"),
        ("Predictive maintenance platform", "deploy enterprise PdM", "high"),
    ]
}

_counter = 6
for category, items in _dt_categories.items():
    for title, desc, severity in items:
        DIGITAL_PROBLEMS.append({
            "id": f"DT-{_counter:03d}",
            "title": title,
            "description": f"{title}: {desc}. Digital transformation and technology innovation for oil and gas.",
            "severity": severity,
            "category": category,
            "root_causes": [category],
            "ai_solution": f"AI-powered {title.lower()} for digital transformation excellence.",
            "code": f"class {title.replace(' ', '').replace('-', '')}Manager:\n    def __init__(self):\n        self.maturity_threshold = 0.7\n\n    def assess(self, **kwargs) -> dict:\n        maturity = self._evaluate(kwargs)\n        return {{'maturity_level': maturity, 'transformation_ready': maturity > self.maturity_threshold}}",
            "prompt": f"Assess {title.lower()} maturity: {{params}}. Provide maturity assessment and transformation roadmap.",
            "kpis_affected": ["digital_maturity", "adoption_rate", "roi", "operational_efficiency"],
            "real_time_params": ["system_performance", "user_adoption", "data_quality", "integration_status"]
        })
        _counter += 1

# Additional digital problems
_EXTRA_DIGITAL = [
    {"id": "DT-086", "title": "Industrial IoT platform deployment", "description": "Deploy scalable IoT platform for oil and gas operations with edge computing integration.", "severity": "high", "category": "iot_infrastructure", "root_causes": ["platform_silos", "integration_complexity", "scalability_issues"], "ai_solution": "IoT platform architecture with edge computing, fog layers, and cloud integration.", "code": "class IoTPlatformDeployer:\n    def deploy(self, requirements, infrastructure):\n        return {'platform_status': 'DEPLOYED', 'devices_connected': 1000}", "prompt": "Deploy IoT platform for operations={operations}", "kpis_affected": ["device_connectivity", "data_throughput", "platform_availability"], "real_time_params": ["device_data", "network_status", "platform_metrics"]},
    {"id": "DT-087", "title": "AI-powered predictive maintenance platform", "description": "Deploy enterprise predictive maintenance platform using machine learning and IoT data.", "severity": "high", "category": "ai_operations", "root_causes": ["reactive_maintenance", "model_accuracy", "data_quality"], "ai_solution": "PdM platform with automated model training, deployment, and monitoring.", "code": "class PdMPlatform:\n    def deploy(self, equipment_data, failure_history):\n        return {'prediction_accuracy': 0.85, 'maintenance_savings': 2000000}", "prompt": "Deploy PdM platform for facility={facility}", "kpis_affected": ["prediction_accuracy", "maintenance_cost", "equipment_availability"], "real_time_params": ["equipment_data", "sensor_data", "failure_history"]},
    {"id": "DT-088", "title": "Cloud-native SCADA migration", "description": "Migrate traditional SCADA systems to cloud-native architecture for scalability.", "severity": "high", "category": "cloud_infrastructure", "root_causes": ["legacy_systems", "scalability_limits", "maintenance_burden"], "ai_solution": "Cloud SCADA migration with hybrid architecture and phased transition plan.", "code": "class CloudSCADA:\n    def migrate(self, legacy_system, cloud_config):\n        return {'migration_status': 'IN_PROGRESS', 'downtime': 0}", "prompt": "Migrate SCADA to cloud for facility={facility}", "kpis_affected": ["system_availability", "scalability", "cost_reduction"], "real_time_params": ["system_performance", "data_flow", "user_access"]},
    {"id": "DT-089", "title": "Digital workforce enablement", "description": "Enable field workforce with mobile applications and digital workflows.", "severity": "medium", "category": "digital_literacy", "root_causes": ["paper_processes", "inefficient_workflows", "data_silos"], "ai_solution": "Digital workforce platform with mobile apps, offline capability, and workflow automation.", "code": "class DigitalWorkforce:\n    def enable(self, workforce_data, workflow_requirements):\n        return {'adoption_rate': 0.75, 'productivity_gain': 20}", "prompt": "Enable digital workforce for organization={org}", "kpis_affected": ["adoption_rate", "productivity", "data_quality"], "real_time_params": ["user_activity", "workflow_data", "device_status"]},
    {"id": "DT-090", "title": "Augmented reality maintenance support", "description": "Deploy AR systems for remote expert assistance and maintenance guidance.", "severity": "medium", "category": "emerging_technologies", "root_causes": ["expert_scarcity", "maintenance_errors", "training_gaps"], "ai_solution": "AR maintenance platform with remote expert support and step-by-step guidance.", "code": "class ARMaintenance:\n    def support(self, technician_data, equipment_data):\n        return {'ar_session_active': True, 'expert_connected': True}", "prompt": "Deploy AR maintenance for equipment={equipment}", "kpis_affected": ["maintenance_efficiency", "first_time_fix", "expert_availability"], "real_time_params": ["technician_location", "equipment_status", "ar_session_data"]},
    {"id": "DT-091", "title": "Blockchain-based supply chain tracking", "description": "Implement blockchain for transparent and secure supply chain tracking in oil and gas.", "severity": "medium", "category": "emerging_technologies", "root_causes": ["supply_chain_opacity", "fraud_risk", "compliance_burden"], "ai_solution": "Blockchain platform for supply chain traceability with smart contracts.", "code": "class SupplyChainBlockchain:\n    def track(self, transaction_data, product_data):\n        return {'transactions_recorded': 1000, 'verification_status': 'VERIFIED'}", "prompt": "Track supply chain using blockchain for product={product}", "kpis_affected": ["traceability", "compliance", "fraud_prevention"], "real_time_params": ["transaction_data", "product_data", "verification_data"]},
    {"id": "DT-092", "title": "5G-enabled remote operations", "description": "Deploy 5G networks for high-bandwidth, low-latency remote operations.", "severity": "high", "category": "network_infrastructure", "root_causes": ["bandwidth_limitations", "latency_requirements", "remote_operations_need"], "ai_solution": "5G network deployment with edge computing for real-time remote operations.", "code": "class FiveGDeployment:\n    def deploy(self, coverage_requirements, operational_needs):\n        return {'network_status': 'OPERATIONAL', 'coverage': 0.95}", "prompt": "Deploy 5G for operations={operations}", "kpis_affected": ["network_coverage", "latency", "bandwidth"], "real_time_params": ["network_performance", "user_activity", "application_requirements"]},
    {"id": "DT-093", "title": "Data lake architecture optimization", "description": "Optimize data lake architecture for oil and gas data types and access patterns.", "severity": "high", "category": "data_management", "root_causes": ["data_silos", "slow_queries", "storage_costs"], "ai_solution": "Data lake optimization with tiered storage, indexing, and query acceleration.", "code": "class DataLakeOptimizer:\n    def optimize(self, data_volume, query_patterns):\n        return {'query_performance_improvement': 50, 'storage_cost_reduction': 30}", "prompt": "Optimize data lake for data={data_type}", "kpis_affected": ["query_performance", "storage_cost", "data_accessibility"], "real_time_params": ["data_volume", "query_patterns", "storage_tiers"]},
    {"id": "DT-094", "title": "Real-time production dashboard deployment", "description": "Deploy real-time production dashboards with actionable insights and KPI tracking.", "severity": "high", "category": "analytics_platforms", "root_causes": ["data_lag", "insufficient_visualization", "decision_delays"], "ai_solution": "Real-time dashboard platform with streaming analytics and automated alerting.", "code": "class ProductionDashboard:\n    def deploy(self, data_sources, kpi_definitions):\n        return {'dashboard_status': 'LIVE', 'data_latency': '<1_second'}", "prompt": "Deploy production dashboard for field={field}", "kpis_affected": ["data_latency", "decision_speed", "kpi_visibility"], "real_time_params": ["production_data", "equipment_data", "environmental_data"]},
    {"id": "DT-095", "title": "Machine learning model governance", "description": "Implement ML model governance for model lifecycle, fairness, and compliance.", "severity": "high", "category": "ai_operations", "root_causes": ["model_bias", "lack_of_explainability", "compliance_gaps"], "ai_solution": "ML governance platform with model registry, versioning, and explainability tools.", "code": "class MLGovernance:\n    def govern(self, model_registry, compliance_requirements):\n        return {'governance_score': 0.88, 'models_governed': 50}", "prompt": "Implement ML governance for models={models}", "kpis_affected": ["governance_score", "model_fairness", "compliance"], "real_time_params": ["model_performance", "bias_metrics", "compliance_status"]},
    {"id": "DT-096", "title": "Edge analytics for remote facilities", "description": "Deploy edge analytics for remote facilities with limited connectivity.", "severity": "high", "category": "edge_computing", "root_causes": ["connectivity_limits", "data_volume", "latency_requirements"], "ai_solution": "Edge analytics platform with local processing, storage, and sync capabilities.", "code": "class EdgeAnalytics:\n    def deploy(self, facility_data, connectivity_data):\n        return {'edge_status': 'OPERATIONAL', 'local_processing': 0.85}", "prompt": "Deploy edge analytics for facility={facility}", "kpis_affected": ["processing_latency", "connectivity_usage", "analytics_coverage"], "real_time_params": ["sensor_data", "connectivity_status", "processing_load"]},
    {"id": "DT-097", "title": "Cybersecurity operations center (SOC)", "description": "Deploy SOC for oil and gas operations with OT-specific threat detection.", "severity": "critical", "category": "cybersecurity", "root_causes": ["cyber_threats", "ot_system_vulnerability", "lack_of_visibility"], "ai_solution": "Oil and gas SOC with OT-aware threat detection and response capabilities.", "code": "class OilGasSOC:\n    def monitor(self, ot_network, it_network, threat_intel):\n        return {'threats_detected': 0, 'response_status': 'READY'}", "prompt": "Deploy SOC for operations={operations}", "kpis_affected": ["threat_detection", "response_time", "incident_count"], "real_time_params": ["network_traffic", "threat_intel", "asset_inventory"]},
    {"id": "DT-098", "title": "Digital twin for reservoir simulation", "description": "Deploy real-time digital twin for reservoir simulation and production forecasting.", "severity": "high", "category": "digital_twins", "root_causes": ["model_inaccuracy", "data_lag", "decision_delays"], "ai_solution": "Real-time reservoir digital twin with automated model updating and scenario simulation.", "code": "class ReservoirDigitalTwin:\n    def simulate(self, scenario, current_state):\n        return {'forecast_accuracy': 0.92, 'scenario_results': {}}", "prompt": "Deploy digital twin for reservoir={reservoir}", "kpis_affected": ["forecast_accuracy", "decision_speed", "recovery_optimization"], "real_time_params": ["reservoir_data", "production_data", "injection_data"]},
    {"id": "DT-099", "title": "Autonomous inspection systems", "description": "Deploy autonomous drones and robots for facility inspection and monitoring.", "severity": "high", "category": "emerging_technologies", "root_causes": ["manual_inspection_risk", "inspection_frequency", "data_quality"], "ai_solution": "Autonomous inspection systems with AI-powered defect detection and reporting.", "code": "class AutonomousInspector:\n    def inspect(self, inspection_area, defect_library):\n        return {'inspection_status': 'COMPLETE', 'defects_found': 5}", "prompt": "Deploy autonomous inspection for facility={facility}", "kpis_affected": ["inspection_frequency", "defect_detection", "safety_improvement"], "real_time_params": ["inspection_data", "defect_data", "environmental_data"]},
    {"id": "DT-100", "title": "Enterprise digital transformation roadmap", "description": "Develop and execute comprehensive digital transformation roadmap for oil and gas operations.", "severity": "high", "category": "digital_literacy", "root_causes": ["digital_maturity_gap", "change_resistance", "resource_constraints"], "ai_solution": "Digital transformation roadmap with maturity assessment, use case prioritization, and ROI modeling.", "code": "class DigitalRoadmap:\n    def develop(self, current_state, target_state):\n        return {'maturity_score': 0.65, 'roadmap': {}, 'investment_required': 5000000}", "prompt": "Develop digital transformation roadmap for organization={org}", "kpis_affected": ["digital_maturity", "transformation_progress", "roi"], "real_time_params": ["current_state", "industry_benchmarks", "investment_data"]},
]

DIGITAL_PROBLEMS.extend(_EXTRA_DIGITAL)
