import re
from typing import Any, Dict, List


DOMAIN_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "healthcare": {
        "keywords": ["medical", "health", "diagnos", "hospital", "clinical", "drug", "biotech",
                     "genomic", "cancer", "surgery", "doctor", "patient", "mental", "longevity",
                     "nano_medicine", "protein", "biolog", "surgical", "imaging", "therapy",
                     "biomarker", "healthcare", "disease", "treatment", "therapeutic"],
        "endpoints": [
            {
                "route": "/predict/diagnosis",
                "methods": ["POST"],
                "summary": "AI-powered diagnosis prediction from patient data",
                "request_model": "PatientData",
                "response_fields": ["diagnosis", "confidence", "recommendations", "severity"],
                "description": "Analyzes patient symptoms and medical history to predict likely diagnosis"
            },
            {
                "route": "/analyze/imaging",
                "methods": ["POST"],
                "summary": "Medical imaging analysis (X-ray, MRI, CT scan)",
                "request_model": "ImageAnalysisRequest",
                "response_fields": ["findings", "abnormalities", "confidence_map", "biomarkers"],
                "description": "Processes medical images using computer vision to detect abnormalities"
            },
            {
                "route": "/recommend/treatment",
                "methods": ["POST"],
                "summary": "AI-optimized treatment plan recommendations",
                "request_model": "TreatmentRequest",
                "response_fields": ["treatment_plan", "alternatives", "side_effects", "success_probability"],
                "description": "Generates personalized treatment plans based on patient profile and evidence"
            },
            {
                "route": "/monitor/patient",
                "methods": ["POST"],
                "summary": "Real-time patient vitals monitoring and alerts",
                "request_model": "VitalsStream",
                "response_fields": ["status", "alerts", "trends", "intervention_needed"],
                "description": "Continuous monitoring of patient vitals with anomaly detection"
            },
            {
                "route": "/predict/outcomes",
                "methods": ["POST"],
                "summary": "Patient outcome prediction and risk scoring",
                "request_model": "OutcomeRequest",
                "response_fields": ["risk_score", "predicted_outcome", "confidence_interval", "key_factors"],
                "description": "Predicts patient outcomes using historical data and ML models"
            },
        ]
    },
    "finance": {
        "keywords": ["bank", "financial", "trading", "investment", "portfolio", "risk", "credit",
                     "loan", "insurance", "wealth", "treasury", "payment", "fraud", "market",
                     "reinsurance", "underwriting", "claims", "pricing", "revenue", "banking",
                     "mortgage", "asset", "derivative", "forex", "financ", "capital", "equity",
                     "bond", "commodity", "audit", "accounting", "fiscal"],
        "endpoints": [
            {
                "route": "/predict/risk",
                "methods": ["POST"],
                "summary": "Financial risk assessment and scoring",
                "request_model": "RiskAssessmentRequest",
                "response_fields": ["risk_score", "risk_factors", "mitigation_strategies", "var"],
                "description": "Evaluates financial risk using ML models and historical patterns"
            },
            {
                "route": "/analyze/market",
                "methods": ["POST"],
                "summary": "Market analysis and trend prediction",
                "request_model": "MarketQuery",
                "response_fields": ["trends", "sentiment", "forecasts", "anomalies"],
                "description": "Analyzes market data for trends, sentiment, and predictive signals"
            },
            {
                "route": "/optimize/portfolio",
                "methods": ["POST"],
                "summary": "Portfolio optimization and asset allocation",
                "request_model": "PortfolioRequest",
                "response_fields": ["allocation", "expected_return", "volatility", "sharpe_ratio"],
                "description": "Optimizes portfolio allocation using modern portfolio theory and ML"
            },
            {
                "route": "/detect/fraud",
                "methods": ["POST"],
                "summary": "Real-time fraud detection in transactions",
                "request_model": "TransactionData",
                "response_fields": ["fraud_probability", "risk_indicators", "action_required", "score_breakdown"],
                "description": "Detects anomalous transactions using ensemble ML models"
            },
            {
                "route": "/forecast/revenue",
                "methods": ["POST"],
                "summary": "Revenue forecasting and financial projection",
                "request_model": "ForecastRequest",
                "response_fields": ["projections", "confidence_intervals", "seasonal_patterns", "growth_rate"],
                "description": "Generates revenue forecasts using time series analysis and ML"
            },
        ]
    },
    "robotics": {
        "keywords": ["robot", "drone", "humanoid", "underwater", "coordination", "fleet",
                     "motion", "control", "manipulator", "actuator", "sensor_fusion",
                     "ros", "kinematics", "end_effector", "gripper", "locomotion"],
        "endpoints": [
            {
                "route": "/control/motion",
                "methods": ["POST"],
                "summary": "Motion planning and trajectory control",
                "request_model": "MotionCommand",
                "response_fields": ["trajectory", "joint_angles", "velocity_profile", "collision_status"],
                "description": "Generates smooth motion trajectories with collision avoidance"
            },
            {
                "route": "/perceive/environment",
                "methods": ["POST"],
                "summary": "Environment perception and object detection",
                "request_model": "SensorData",
                "response_fields": ["detected_objects", "obstacle_map", "depth_estimation", "semantic_labels"],
                "description": "Processes sensor data for environment understanding and mapping"
            },
            {
                "route": "/plan/task",
                "methods": ["POST"],
                "summary": "Task planning and decomposition for robots",
                "request_model": "TaskSpecification",
                "response_fields": ["task_sequence", "resource_allocation", "estimated_duration", "dependencies"],
                "description": "Decomposes high-level tasks into executable robot primitives"
            },
            {
                "route": "/coordinate/swarm",
                "methods": ["POST"],
                "summary": "Multi-robot swarm coordination and task allocation",
                "request_model": "SwarmCommand",
                "response_fields": ["assignments", "formation", "communication_graph", "conflict_resolution"],
                "description": "Coordinates multiple robots for collaborative task execution"
            },
            {
                "route": "/simulate/kinematics",
                "methods": ["POST"],
                "summary": "Kinematic and dynamic simulation for robots",
                "request_model": "SimulationParams",
                "response_fields": ["forward_kinematics", "inverse_kinematics", "torque_requirements", "workspace"],
                "description": "Simulates robot kinematics and dynamics for validation"
            },
        ]
    },
    "transportation": {
        "keywords": ["vehicle", "traffic", "route", "fleet", "logistics", "delivery", "drone",
                     "autonomous", "railway", "cargo", "last_mile", "smart_transport"],
        "endpoints": [
            {
                "route": "/optimize/route",
                "methods": ["POST"],
                "summary": "Intelligent route optimization for fleets",
                "request_model": "RouteRequest",
                "response_fields": ["optimal_route", "eta", "fuel_efficiency", "traffic_conditions"],
                "description": "Computes optimal routes considering traffic, constraints, and priorities"
            },
            {
                "route": "/predict/traffic",
                "methods": ["POST"],
                "summary": "Traffic flow prediction and congestion analysis",
                "request_model": "TrafficQuery",
                "response_fields": ["congestion_levels", "flow_prediction", "incident_impact", "alternate_routes"],
                "description": "Predicts traffic patterns using historical and real-time data"
            },
            {
                "route": "/manage/fleet",
                "methods": ["POST"],
                "summary": "Fleet management and vehicle allocation",
                "request_model": "FleetCommand",
                "response_fields": ["allocations", "utilization", "maintenance_schedule", "driver_assignments"],
                "description": "Manages vehicle fleet allocation, scheduling, and maintenance"
            },
            {
                "route": "/control/autonomous",
                "methods": ["POST"],
                "summary": "Autonomous vehicle navigation and control",
                "request_model": "NavigationCommand",
                "response_fields": ["steering", "throttle", "brake", "path_plan"],
                "description": "Provides navigation commands for autonomous vehicle control"
            },
            {
                "route": "/schedule/transit",
                "methods": ["POST"],
                "summary": "Public transit scheduling and optimization",
                "request_model": "TransitRequest",
                "response_fields": ["schedule", "capacity_planning", "delay_predictions", "passenger_flow"],
                "description": "Optimizes public transit schedules and capacity allocation"
            },
        ]
    },
    "energy": {
        "keywords": ["energy", "power", "grid", "renewable", "solar", "wind", "carbon", "smart_grid",
                     "power_plant", "electric", "spectrum", "5g", "6g", "telecom"],
        "endpoints": [
            {
                "route": "/forecast/demand",
                "methods": ["POST"],
                "summary": "Energy demand forecasting",
                "request_model": "DemandQuery",
                "response_fields": ["predicted_demand", "peak_times", "confidence_intervals", "seasonal_patterns"],
                "description": "Forecasts energy demand using time series and weather data"
            },
            {
                "route": "/optimize/smart_grid",
                "methods": ["POST"],
                "summary": "Smart grid load balancing and optimization",
                "request_model": "GridState",
                "response_fields": ["load_distribution", "voltage_stability", "fault_prediction", "optimal_flow"],
                "description": "Balances grid load and predicts faults for grid stability"
            },
            {
                "route": "/predict/renewable",
                "methods": ["POST"],
                "summary": "Renewable energy generation prediction",
                "request_model": "WeatherData",
                "response_fields": ["expected_output", "variability", "efficiency_metrics", "curtailment_risk"],
                "description": "Predicts renewable energy output from solar/wind based on weather"
            },
            {
                "route": "/trade/energy",
                "methods": ["POST"],
                "summary": "Energy trading and market optimization",
                "request_model": "TradeRequest",
                "response_fields": ["optimal_strategy", "price_prediction", "volume_allocation", "profit_estimate"],
                "description": "Optimizes energy trading strategies in wholesale markets"
            },
            {
                "route": "/monitor/emissions",
                "methods": ["POST"],
                "summary": "Carbon emissions monitoring and reduction insights",
                "request_model": "EmissionsData",
                "response_fields": ["carbon_footprint", "reduction_opportunities", "compliance_status", "offsets"],
                "description": "Tracks and analyzes carbon emissions with reduction recommendations"
            },
        ]
    },
    "education": {
        "keywords": ["learning", "education", "curriculum", "teacher", "exam", "student", "skill",
                     "training", "course", "knowledge", "tutor", "classroom", "academic"],
        "endpoints": [
            {
                "route": "/personalize/learning",
                "methods": ["POST"],
                "summary": "Personalized learning path generation",
                "request_model": "LearnerProfile",
                "response_fields": ["learning_path", "recommended_modules", "difficulty_level", "estimated_duration"],
                "description": "Creates adaptive learning paths based on student profile and progress"
            },
            {
                "route": "/generate/curriculum",
                "methods": ["POST"],
                "summary": "AI-assisted curriculum generation",
                "request_model": "CurriculumRequest",
                "response_fields": ["modules", "objectives", "assessments", "resources"],
                "description": "Generates structured curriculum with learning objectives and materials"
            },
            {
                "route": "/assess/knowledge",
                "methods": ["POST"],
                "summary": "Knowledge assessment and skill gap analysis",
                "request_model": "AssessmentRequest",
                "response_fields": ["score", "skill_gaps", "mastery_level", "improvement_areas"],
                "description": "Evaluates learner knowledge and identifies skill gaps"
            },
            {
                "route": "/generate/questions",
                "methods": ["POST"],
                "summary": "AI question generation for exams and quizzes",
                "request_model": "QuestionRequest",
                "response_fields": ["questions", "difficulty_distribution", "topic_coverage", "answer_key"],
                "description": "Generates assessment questions with varying difficulty levels"
            },
            {
                "route": "/predict/performance",
                "methods": ["POST"],
                "summary": "Student performance prediction and intervention",
                "request_model": "StudentData",
                "response_fields": ["predicted_performance", "risk_factors", "intervention_strategies", "progress_trend"],
                "description": "Predicts academic performance and recommends interventions"
            },
        ]
    },
    "security": {
        "keywords": ["security", "cyber", "threat", "malware", "phishing", "identity", "encryption",
                     "zero_trust", "network_security", "fraud_detection", "compliance", "safety"],
        "endpoints": [
            {
                "route": "/detect/threat",
                "methods": ["POST"],
                "summary": "Real-time threat detection and analysis",
                "request_model": "SecurityEvent",
                "response_fields": ["threat_level", "attack_vector", "affected_assets", "mitigation_steps"],
                "description": "Detects security threats using ML-based anomaly detection"
            },
            {
                "route": "/analyze/malware",
                "methods": ["POST"],
                "summary": "Malware analysis and classification",
                "request_model": "FileAnalysis",
                "response_fields": ["classification", "behavioral_indicators", "risk_score", "family"],
                "description": "Analyzes files and binaries for malware classification"
            },
            {
                "route": "/monitor/network",
                "methods": ["POST"],
                "summary": "Network traffic monitoring and intrusion detection",
                "request_model": "NetworkTraffic",
                "response_fields": ["anomalies", "intrusion_alerts", "traffic_patterns", "bandwidth_analysis"],
                "description": "Monitors network traffic for suspicious patterns and intrusions"
            },
            {
                "route": "/assess/vulnerability",
                "methods": ["POST"],
                "summary": "Vulnerability assessment and risk scoring",
                "request_model": "VulnerabilityRequest",
                "response_fields": ["vulnerabilities", "cvss_scores", "patch_priority", "exploit_probability"],
                "description": "Assesses system vulnerabilities and prioritizes remediation"
            },
            {
                "route": "/respond/incident",
                "methods": ["POST"],
                "summary": "Automated incident response and containment",
                "request_model": "IncidentData",
                "response_fields": ["response_plan", "containment_steps", "forensic_artifacts", "recovery_steps"],
                "description": "Orchestrates automated incident response workflows"
            },
        ]
    },
    "manufacturing": {
        "keywords": ["manufacturing", "factory", "production", "quality", "semiconductor", "wafer",
                     "inventory", "electronics", "assembly", "chip", "vlsi", "eda",
                     "fabrication", "cnc", "plc", "scada", "mes", "throughput", "automation",
                      "warehouse", "industrial", "supply_chain"],
        "endpoints": [
            {
                "route": "/optimize/production",
                "methods": ["POST"],
                "summary": "Production line optimization and scheduling",
                "request_model": "ProductionRequest",
                "response_fields": ["optimal_schedule", "throughput", "bottlenecks", "resource_utilization"],
                "description": "Optimizes production schedules and resource allocation"
            },
            {
                "route": "/inspect/quality",
                "methods": ["POST"],
                "summary": "AI-powered quality inspection",
                "request_model": "InspectionData",
                "response_fields": ["defects", "quality_score", "defect_locations", "pass_fail"],
                "description": "Detects defects in manufactured products using computer vision"
            },
            {
                "route": "/predict/maintenance",
                "methods": ["POST"],
                "summary": "Predictive maintenance for industrial equipment",
                "request_model": "EquipmentStatus",
                "response_fields": ["failure_probability", "remaining_useful_life", "maintenance_priority", "root_cause"],
                "description": "Predicts equipment failures before they occur using sensor data"
            },
            {
                "route": "/plan/inventory",
                "methods": ["POST"],
                "summary": "Inventory optimization and demand planning",
                "request_model": "InventoryRequest",
                "response_fields": ["reorder_points", "safety_stock", "optimal_levels", "stockout_risk"],
                "description": "Optimizes inventory levels using demand forecasting"
            },
            {
                "route": "/simulate/process",
                "methods": ["POST"],
                "summary": "Manufacturing process simulation",
                "request_model": "ProcessParams",
                "response_fields": ["simulated_output", "cycle_time", "defect_rate", "cost_analysis"],
                "description": "Simulates manufacturing processes for optimization and validation"
            },
        ]
    },
    "agriculture": {
        "keywords": ["agriculture", "farm", "crop", "yield", "food", "soil", "irrigation",
                     "livestock", "aquaculture", "greenhouse", "fertilizer", "pesticide",
                     "agronom", "harvest", "planting", "orchard", "vineyard", "pasture"],
        "endpoints": [
            {
                "route": "/monitor/crops",
                "methods": ["POST"],
                "summary": "Crop health monitoring via satellite imagery",
                "request_model": "ImageryData",
                "response_fields": ["health_index", "pest_risk", "nutrient_deficiency", "growth_stage"],
                "description": "Analyzes satellite/drone imagery to assess crop health"
            },
            {
                "route": "/predict/yield",
                "methods": ["POST"],
                "summary": "Crop yield prediction",
                "request_model": "FieldData",
                "response_fields": ["predicted_yield", "confidence", "key_factors", "comparison"],
                "description": "Predicts crop yields using weather, soil, and historical data"
            },
            {
                "route": "/optimize/irrigation",
                "methods": ["POST"],
                "summary": "Smart irrigation optimization",
                "request_model": "IrrigationRequest",
                "response_fields": ["schedule", "water_requirement", "soil_moisture_forecast", "savings"],
                "description": "Optimizes irrigation schedules based on soil and weather data"
            },
            {
                "route": "/detect/pests",
                "methods": ["POST"],
                "summary": "Pest and disease detection",
                "request_model": "FieldImage",
                "response_fields": ["detected_pests", "severity", "treatment_recommendations", "spread_risk"],
                "description": "Detects pests and diseases in crops using image recognition"
            },
            {
                "route": "/plan/planting",
                "methods": ["POST"],
                "summary": "Optimal planting schedule and crop rotation",
                "request_model": "PlantingRequest",
                "response_fields": ["optimal_window", "crop_rotation_plan", "soil_preparation", "expected_harvest"],
                "description": "Recommends optimal planting times and crop rotation strategies"
            },
        ]
    },
    "climate": {
        "keywords": ["climate", "environment", "weather", "disaster", "carbon", "water", "waste",
                     "pollution", "ecolog", "sustainability", "emission", "biodiversity",
                     "recycling", "conservation", "renewable", "deforestation", "ocean",
                     "atmospheric", "meteorolog", "seismic", "flood", "drought", "wildfire"],
        "endpoints": [
            {
                "route": "/predict/weather",
                "methods": ["POST"],
                "summary": "Weather pattern prediction and analysis",
                "request_model": "WeatherQuery",
                "response_fields": ["forecast", "confidence", "anomalies", "extreme_event_risk"],
                "description": "Predicts weather patterns using climate models and ML"
            },
            {
                "route": "/monitor/environment",
                "methods": ["POST"],
                "summary": "Environmental monitoring and pollution tracking",
                "request_model": "EnvironmentData",
                "response_fields": ["air_quality", "water_quality", "pollution_sources", "trends"],
                "description": "Monitors environmental parameters and predicts pollution levels"
            },
            {
                "route": "/model/climate",
                "methods": ["POST"],
                "summary": "Climate change impact modeling",
                "request_model": "ScenarioParams",
                "response_fields": ["temperature_projections", "sea_level_rise", "ecosystem_impact", "timeline"],
                "description": "Models climate change scenarios and their regional impacts"
            },
            {
                "route": "/assess/disaster",
                "methods": ["POST"],
                "summary": "Natural disaster risk assessment",
                "request_model": "LocationData",
                "response_fields": ["risk_score", "hazard_types", "vulnerability", "preparedness_recommendations"],
                "description": "Assesses natural disaster risks and recommends mitigation"
            },
            {
                "route": "/optimize/waste",
                "methods": ["POST"],
                "summary": "Waste management and recycling optimization",
                "request_model": "WasteData",
                "response_fields": ["collection_route", "recycling_rate", "diversion_strategies", "cost_optimization"],
                "description": "Optimizes waste collection routes and recycling processes"
            },
        ]
    },
    "quantum": {
        "keywords": ["quantum", "qiskit", "qubit", "quantum_circuit"],
        "endpoints": [
            {
                "route": "/simulate/circuit",
                "methods": ["POST"],
                "summary": "Quantum circuit simulation",
                "request_model": "CircuitSpec",
                "response_fields": ["state_vector", "probabilities", "entropy", "execution_time"],
                "description": "Simulates quantum circuits with configurable qubit counts"
            },
            {
                "route": "/optimize/quantum",
                "methods": ["POST"],
                "summary": "Quantum optimization (QAOA/VQE)",
                "request_model": "OptimizationProblem",
                "response_fields": ["optimal_solution", "energy", "convergence", "circuit_depth"],
                "description": "Solves optimization problems using quantum algorithms"
            },
            {
                "route": "/design/chip",
                "methods": ["POST"],
                "summary": "Quantum chip design and layout optimization",
                "request_model": "ChipDesignParams",
                "response_fields": ["layout", "error_rates", "connectivity", "performance_estimate"],
                "description": "Optimizes quantum processor chip layout and connectivity"
            },
            {
                "route": "/analyze/materials",
                "methods": ["POST"],
                "summary": "Quantum materials discovery analysis",
                "request_model": "MaterialSpec",
                "response_fields": ["band_structure", "properties", "stability", "synthesis_feasibility"],
                "description": "Analyzes material properties using quantum simulations"
            },
            {
                "route": "/encrypt/quantum",
                "methods": ["POST"],
                "summary": "Quantum cryptography and key distribution",
                "request_model": "CryptoRequest",
                "response_fields": ["key", "security_level", "error_rate", "protocol"],
                "description": "Implements quantum key distribution and cryptographic protocols"
            },
        ]
    },
    "software": {
        "keywords": ["code", "developer", "devops", "testing", "debug", "compiler", "api", "kubernetes",
                     "kafka", "database", "microservice", "sre", "observability", "documentation",
                     "legacy", "migration", "release"],
        "endpoints": [
            {
                "route": "/generate/code",
                "methods": ["POST"],
                "summary": "AI code generation from natural language",
                "request_model": "CodeRequest",
                "response_fields": ["generated_code", "language", "explanation", "test_suggestions"],
                "description": "Generates code from natural language descriptions using LLMs"
            },
            {
                "route": "/analyze/performance",
                "methods": ["POST"],
                "summary": "Code performance analysis and optimization",
                "request_model": "PerformanceRequest",
                "response_fields": ["bottlenecks", "optimization_suggestions", "complexity_analysis", "memory_profile"],
                "description": "Analyzes code for performance bottlenecks and optimization opportunities"
            },
            {
                "route": "/detect/bugs",
                "methods": ["POST"],
                "summary": "Automated bug detection and root cause analysis",
                "request_model": "BugReport",
                "response_fields": ["potential_bugs", "severity", "fix_suggestions", "affected_components"],
                "description": "Detects bugs and identifies root causes in source code"
            },
            {
                "route": "/migrate/legacy",
                "methods": ["POST"],
                "summary": "Legacy system migration assistance",
                "request_model": "MigrationRequest",
                "response_fields": ["migration_plan", "compatibility_issues", "api_mappings", "risk_assessment"],
                "description": "Plans and assists with legacy system modernization"
            },
            {
                "route": "/monitor/system",
                "methods": ["POST"],
                "summary": "System observability and monitoring",
                "request_model": "TelemetryData",
                "response_fields": ["system_health", "anomalies", "predicted_issues", "remediation_steps"],
                "description": "Monitors system telemetry and predicts potential failures"
            },
        ]
    },
    "governance": {
        "keywords": ["government", "citizen", "civic", "policy", "regulation", "compliance", "permit",
                     "smart_city", "public", "national", "legal", "tax"],
        "endpoints": [
            {
                "route": "/analyze/policy",
                "methods": ["POST"],
                "summary": "Policy impact analysis and simulation",
                "request_model": "PolicyRequest",
                "response_fields": ["impact_assessment", "stakeholder_effects", "cost_benefit", "implementation_roadmap"],
                "description": "Analyzes and simulates the impact of policy decisions"
            },
            {
                "route": "/automate/permit",
                "methods": ["POST"],
                "summary": "Permit and license automation",
                "request_model": "PermitApplication",
                "response_fields": ["eligibility", "processing_steps", "required_documents", "estimated_timeline"],
                "description": "Automates permit application review and approval workflows"
            },
            {
                "route": "/optimize/citizen",
                "methods": ["POST"],
                "summary": "Citizen service optimization",
                "request_model": "ServiceRequest",
                "response_fields": ["recommended_services", "eligibility", "application_assistance", "status_tracking"],
                "description": "Optimizes citizen service delivery and personalizes recommendations"
            },
            {
                "route": "/model/budget",
                "methods": ["POST"],
                "summary": "Budget allocation and resource optimization",
                "request_model": "BudgetRequest",
                "response_fields": ["allocation_plan", "efficiency_metrics", "priority_areas", "forecast"],
                "description": "Optimizes government budget allocation across departments"
            },
            {
                "route": "/assess/regulation",
                "methods": ["POST"],
                "summary": "Regulatory compliance assessment",
                "request_model": "ComplianceRequest",
                "response_fields": ["compliance_status", "gaps", "remediation_steps", "deadlines"],
                "description": "Assesses organizational compliance with regulations and standards"
            },
        ]
    },
    "general": {
        "keywords": [],
        "endpoints": [
            {
                "route": "/process",
                "methods": ["POST"],
                "summary": "General purpose AI processing endpoint",
                "request_model": "ProcessRequest",
                "response_fields": ["result", "confidence", "processing_time", "model_used"],
                "description": "Processes input data using AI stack core technologies"
            },
            {
                "route": "/analyze",
                "methods": ["POST"],
                "summary": "Data analysis and insight generation",
                "request_model": "AnalysisRequest",
                "response_fields": ["insights", "patterns", "recommendations", "visualization_data"],
                "description": "Analyzes data to generate actionable insights and patterns"
            },
            {
                "route": "/predict",
                "methods": ["POST"],
                "summary": "Prediction and forecasting endpoint",
                "request_model": "PredictionRequest",
                "response_fields": ["predictions", "confidence_intervals", "feature_importance", "model_metrics"],
                "description": "Generates predictions using trained ML models"
            },
            {
                "route": "/optimize",
                "methods": ["POST"],
                "summary": "Optimization and resource allocation",
                "request_model": "OptimizationRequest",
                "response_fields": ["optimal_solution", "constraints_satisfied", "objective_value", "trade_offs"],
                "description": "Solves optimization problems with configurable objectives and constraints"
            },
            {
                "route": "/status",
                "methods": ["GET"],
                "summary": "System status and health metrics",
                "request_model": None,
                "response_fields": ["status", "uptime", "active_models", "queue_depth", "version"],
                "description": "Returns system health status and performance metrics"
            },
        ]
    },
}


def match_domain(project_name: str) -> str:
    """Match a project name to the best domain template based on keywords.

    Uses weighted scoring:
      - Base keyword match: +1 point
      - Longer keywords (>=6 chars) get +0.5 bonus for specificity
      - Keywords appearing earlier in the name get positional bonus
      - Domain with highest total score wins.
    """
    name_lower = project_name.lower().replace("_", " ").replace("-", " ")
    words = name_lower.split()

    scores = {}
    for domain, config in DOMAIN_TEMPLATES.items():
        score = 0.0
        for keyword in config["keywords"]:
            kw = keyword.lower()
            if kw in name_lower:
                pos_bonus = 0.0
                for i, w in enumerate(words):
                    if kw in w or w in kw:
                        pos_bonus = max(pos_bonus, 1.0 / (i + 1))
                specificity = 0.5 if len(kw) >= 6 else 0.0
                score += 1.0 + specificity + pos_bonus
        if score > 0:
            scores[domain] = score

    if not scores:
        return "general"

    best = max(scores, key=scores.get)
    return best


def get_domain_endpoints(project_name: str) -> list:
    """Get domain-appropriate endpoints for a project name."""
    domain = match_domain(project_name)
    return DOMAIN_TEMPLATES[domain]["endpoints"]


def get_endpoint_slug(project_name: str) -> str:
    """Convert project name to URL-friendly slug."""
    slug = project_name.lower()
    slug = slug.replace("_", "-")
    slug = slug.replace("ai-", "ai/")
    slug = re.sub(r'[^a-z0-9/]', '', slug)
    slug = re.sub(r'/+', '/', slug)
    slug = slug.strip('/')
    return slug


def get_project_port(index: int) -> int:
    """Get unique port for a project index (8000 + index)."""
    return 8000 + index


def get_project_spec_for_directory(dir_name: str) -> Optional[Dict[str, Any]]:
    """
    Create a ProjectSpec dict from a directory name.
    Used by extended_app.py to auto-register all 256 projects.
    Returns None for non-project directories.
    """
    from shared.orchestrator import ProjectCategory, ModelTier
    from shared.domain_templates import match_domain

    if dir_name in ("shared", "tests", "node_modules", ".git", "__pycache__", "venv", ".venv"):
        return None

    domain = match_domain(dir_name)
    endpoints = DOMAIN_TEMPLATES[domain]["endpoints"]

    # Determine category
    category_map = {
        "healthcare": ProjectCategory.HEALTHCARE,
        "finance": ProjectCategory.FINANCE,
        "robotics": ProjectCategory.ROBOTICS,
        "transportation": ProjectCategory.INDUSTRY,
        "energy": ProjectCategory.INDUSTRY,
        "education": ProjectCategory.AI,
        "security": ProjectCategory.CYBERSECURITY,
        "manufacturing": ProjectCategory.MANUFACTURING,
        "agriculture": ProjectCategory.INDUSTRY,
        "climate": ProjectCategory.INDUSTRY,
        "quantum": ProjectCategory.QUANTUM,
        "software": ProjectCategory.INFRASTRUCTURE,
        "governance": ProjectCategory.AI,
    }

    # Check for specific keywords
    name_lower = dir_name.lower()
    if "quantum" in name_lower:
        category = ProjectCategory.QUANTUM
    elif "robot" in name_lower or "drone" in name_lower or "humanoid" in name_lower:
        category = ProjectCategory.ROBOTICS
    elif "cyber" in name_lower or "security" in name_lower or "fraud" in name_lower or "threat" in name_lower:
        category = ProjectCategory.CYBERSECURITY
    elif "health" in name_lower or "medical" in name_lower or "drug" in name_lower or "hospital" in name_lower or "clinical" in name_lower or "doctor" in name_lower or "cancer" in name_lower or "biotech" in name_lower or "genom" in name_lower or "surgery" in name_lower:
        category = ProjectCategory.HEALTHCARE
    elif "quantum" in name_lower:
        category = ProjectCategory.QUANTUM
    elif "finance" in name_lower or "bank" in name_lower or "trading" in name_lower or "investment" in name_lower or "insurance" in name_lower or "reinsurance" in name_lower or "underwriting" in name_lower or "wealth" in name_lower or "payment" in name_lower or "credit" in name_lower or "loan" in name_lower or "risk" in name_lower:
        category = ProjectCategory.FINANCE
    elif "manufactur" in name_lower or "factory" in name_lower or "industrial" in name_lower or "warehouse" in name_lower or "semiconductor" in name_lower or "wafer" in name_lower:
        category = ProjectCategory.MANUFACTURING
    elif "autonomous" in name_lower:
        category = ProjectCategory.AUTONOMOUS
    elif "digital" in name_lower and "twin" in name_lower:
        category = ProjectCategory.DIGITAL_TWIN
    elif "agi" in name_lower or "conscious" in name_lower or "civilization" in name_lower or "universe" in name_lower or "universal" in name_lower:
        category = ProjectCategory.AGI
    elif "infrastructure" in name_lower or "cloud" in name_lower or "kubernetes" in name_lower or "kafka" in name_lower or "devops" in name_lower or "sre" in name_lower:
        category = ProjectCategory.INFRASTRUCTURE
    else:
        category = category_map.get(domain, ProjectCategory.AI)

    # Determine model tier
    if "quantum" in name_lower or "agi" in name_lower or "universal" in name_lower or "conscious" in name_lower:
        model_tier = ModelTier.PREMIUM
    elif "agent" in name_lower or "assistant" in name_lower:
        model_tier = ModelTier.PREMIUM
    else:
        model_tier = ModelTier.FREE

    # Create display name
    display_name = dir_name.replace("_", " ").replace("AI", "AI").title()

    # Agents from endpoints with enriched prompts
    agents = []
    for i, ep in enumerate(endpoints[:3]):
        ep_route = ep['route'].split('/')[-1]
        ep_desc = ep.get("description", f"Agent for {ep['route']}")
        enriched_prompt = (
            f"You are {display_name} — a specialized {domain} AI system operating in the "
            f"{category.value} domain. Your specific role is to handle the '{ep_route}' endpoint.\n\n"
            f"## Your Role\n{ep_desc}\n\n"
            f"## Domain Context\n"
            f"You are part of {display_name}, which operates in the {domain} space with capabilities "
            f"including AI agents, MCP tools, vector knowledge bases, and LangGraph workflows.\n\n"
            f"## Operating Guidelines\n"
            f"1. Apply {domain} domain expertise in all responses\n"
            f"2. Use MCP tools and RAG knowledge bases when available\n"
            f"3. Coordinate with other agents in the {display_name} ecosystem\n"
            f"4. Follow {domain} regulations and best practices\n"
            f"5. Provide confidence levels and source attribution\n\n"
            f"Model tier: {model_tier.value} | Domain: {domain} | Project: {display_name}"
        )
        agents.append({
            "name": f"{dir_name}_{ep_route}_agent",
            "description": ep_desc,
            "capabilities": ["chat", "reasoning", "tools"],
            "model": "gpt-4o" if model_tier == ModelTier.PREMIUM else "llama-3.2-3b",
            "tier": model_tier.value,
            "prompt": enriched_prompt,
        })

    # MCP tools from endpoints
    mcp_tools = []
    for i, ep in enumerate(endpoints[:5]):
        mcp_tools.append({
            "name": f"{dir_name}_{ep['route'].split('/')[-1]}",
            "description": ep.get("description", ""),
            "properties": {"input": {"type": "string", "description": "Input data"}},
            "required": ["input"],
        })

    return {
        "name": dir_name,
        "display_name": display_name,
        "description": f"AI-powered {domain} platform: {display_name}. Features: {', '.join(e['summary'] for e in endpoints[:3])}",
        "category": category,
        "tech_stack": [f"FastAPI", f"Python", f"shared_core", f"{domain}_domain", f"{model_tier.value}_model"],
        "agents": agents,
        "workflows": [
            {
                "name": f"{dir_name}_workflow",
                "description": f"Main workflow for {display_name}",
                "nodes": [
                    {"name": "input_processor", "type": "transform", "next": ["analyzer"]},
                    {"name": "analyzer", "type": "agent", "next": ["output_formatter"]},
                    {"name": "output_formatter", "type": "transform", "next": []},
                ],
            }
        ],
        "mcp_tools": mcp_tools,
        "rag_collections": [f"{dir_name}_knowledge"],
        "quantum_algorithms": ["quantum_approximate_optimization"] if category == ProjectCategory.QUANTUM else [],
        "robot_types": ["industrial", "mobile"] if category == ProjectCategory.ROBOTICS else [],
        "requires_realtime": True,
        "model_tier": model_tier,
        "use_quantum": category == ProjectCategory.QUANTUM or "quantum" in name_lower,
        "use_robotics": category == ProjectCategory.ROBOTICS or "robot" in name_lower or "drone" in name_lower,
        "use_rag": True,
        "use_mcp": True,
        "use_langgraph": True,
    }
