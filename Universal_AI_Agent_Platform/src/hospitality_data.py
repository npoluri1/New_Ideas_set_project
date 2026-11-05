"""
hospitality_data.py — Real Hospitality Knowledge Base
Room types, loyalty tiers, dynamic pricing rules, demand forecasting factors,
sentiment keywords, SLA definitions, competitor metrics, training modules,
maintenance schedules, marketing channels, event types, cuisine types,
wellness services, property amenities.
"""

from typing import Dict, List, Any

# ═══════════════════════════════════════════════════════════════════════════════
# CATEGORY MODULES — Organized by hospitality domain
# ═══════════════════════════════════════════════════════════════════════════════

GUEST_EXPERIENCE_CATEGORIES: Dict[str, Dict[str, Any]] = {
    "booking": {
        "name": "Booking Management",
        "features": ["reservation Processing", "upsell recommendations", "loyalty points", "personalization scoring"],
        "description": "End-to-end booking lifecycle with AI-powered personalization",
    },
    "checkin": {
        "name": "Digital Check-in",
        "features": ["room assignment", "pre-registration", "key provisioning", "upgrade eligibility"],
        "description": "Contactless arrival experience with preference-based room assignment",
    },
    "guest_requests": {
        "name": "Guest Request Management",
        "features": ["request classification", "department routing", "SLA tracking", "response generation"],
        "description": "AI-powered guest request handling with intelligent routing",
    },
    "checkout": {
        "name": "Departure & Checkout",
        "features": ["bill settlement", "feedback collection", "loyalty update", "re-engagement"],
        "description": "Seamless departure with retention-focused follow-up",
    },
    "personalization": {
        "name": "Guest Personalization",
        "features": ["preference matching", "amenity scoring", "sentiment analysis", "journey mapping"],
        "description": "Deep personalization engine for tailored experiences",
    },
}

OPERATIONS_CATEGORIES: Dict[str, Dict[str, Any]] = {
    "housekeeping": {
        "name": "Housekeeping Operations",
        "features": ["room scheduling", "staff assignment", "inspection tracking", "supply management"],
        "description": "Optimized housekeeping with priority-based room assignment",
    },
    "inventory": {
        "name": "Inventory Management",
        "features": ["par level monitoring", "reorder alerts", "waste tracking", "cost analysis"],
        "description": "Real-time inventory with predictive reordering",
    },
    "procurement": {
        "name": "Procurement & Supply Chain",
        "features": ["supplier selection", "cost optimization", "delivery scheduling", "quality tracking"],
        "description": "Intelligent procurement with vendor optimization",
    },
    "food_safety": {
        "name": "Food Safety Compliance",
        "features": ["temperature monitoring", "shelf life tracking", "HACCP compliance", "incident logging"],
        "description": "Automated food safety with real-time monitoring alerts",
    },
    "task_management": {
        "name": "Task Management",
        "features": ["task creation", "priority routing", "staff assignment", "completion tracking"],
        "description": "AI-driven task prioritization and staff allocation",
    },
}

REVENUE_CATEGORIES: Dict[str, Dict[str, Any]] = {
    "dynamic_pricing": {
        "name": "Dynamic Pricing",
        "features": ["demand analysis", "competitor monitoring", "rate optimization", "yield management"],
        "description": "AI-powered pricing with multi-factor demand analysis",
    },
    "upselling": {
        "name": "Upsell & Cross-sell",
        "features": ["personalized offers", "probability scoring", "revenue optimization", "A/B testing"],
        "description": "Intelligent upsell engine with guest-profile-based targeting",
    },
    "forecasting": {
        "name": "Revenue Forecasting",
        "features": ["demand prediction", "channel optimization", "restriction management", "budget alignment"],
        "description": "Multi-horizon revenue forecasting with trend analysis",
    },
    "channel_management": {
        "name": "Channel Management",
        "features": ["OTA optimization", "direct booking incentives", "commission analysis", "rate parity"],
        "description": "Channel mix optimization for maximum net revenue",
    },
}

STAFF_CATEGORIES: Dict[str, Dict[str, Any]] = {
    "scheduling": {
        "name": "Staff Scheduling",
        "features": ["demand-based scheduling", "skill matching", "preference consideration", "overtime optimization"],
        "description": "AI-optimized scheduling aligned with forecasted demand",
    },
    "training": {
        "name": "Training & Development",
        "features": ["personalized paths", "certification tracking", "prerequisite checking", "completion analytics"],
        "description": "Adaptive training programs with competency tracking",
    },
    "performance": {
        "name": "Performance Management",
        "features": ["productivity metrics", "guest feedback scores", "KPI dashboards", "recognition triggers"],
        "description": "Data-driven performance tracking with actionable insights",
    },
    "recruitment": {
        "name": "Recruitment",
        "features": ["role matching", "shift coverage analysis", "attrition prediction", "onboarding workflows"],
        "description": "Intelligent staffing with coverage gap analysis",
    },
}

FACILITIES_CATEGORIES: Dict[str, Dict[str, Any]] = {
    "maintenance": {
        "name": "Maintenance Management",
        "features": ["ticket routing", "preventive scheduling", "vendor management", "cost tracking"],
        "description": "Proactive maintenance with predictive scheduling",
    },
    "energy": {
        "name": "Energy Management",
        "features": ["consumption analysis", "efficiency scoring", "savings recommendations", "benchmark comparison"],
        "description": "AI-driven energy optimization with sustainability tracking",
    },
    "safety": {
        "name": "Safety & Compliance",
        "features": ["fire safety", "access control", "emergency protocols", "inspection scheduling"],
        "description": "Automated safety compliance with proactive alerting",
    },
    "renovation": {
        "name": "Renovation Planning",
        "features": ["project tracking", "budget management", "disruption minimization", "ROI forecasting"],
        "description": "Strategic renovation with revenue impact analysis",
    },
}

ANALYTICS_CATEGORIES: Dict[str, Dict[str, Any]] = {
    "dashboards": {
        "name": "KPI Dashboards",
        "features": ["occupancy tracking", "revenue metrics", "guest satisfaction", "operational efficiency"],
        "description": "Real-time dashboards with trend analysis and benchmarking",
    },
    "sentiment": {
        "name": "Guest Sentiment Analysis",
        "features": ["review analysis", "topic extraction", "trend tracking", "response prioritization"],
        "description": "NLP-powered sentiment analysis across guest touchpoints",
    },
    "forecasting": {
        "name": "Demand Forecasting",
        "features": ["occupancy prediction", "revenue projection", "event impact analysis", "seasonal modeling"],
        "description": "Multi-horizon demand and revenue forecasting",
    },
    "benchmarking": {
        "name": "Competitive Benchmarking",
        "features": ["market position", "rate comparison", "RevPAR analysis", "market share"],
        "description": "Competitive intelligence with market-level analytics",
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# ROOM TYPES — Industry-standard classifications
# ═══════════════════════════════════════════════════════════════════════════════

ROOM_TYPES: Dict[str, Dict[str, Any]] = {
    "standard": {
        "name": "Standard Room",
        "base_rate": 150.0,
        "max_occupancy": 2,
        "sqft": 300,
        "amenities": ["queen_bed", "wifi", "tv", "minibar", "safe"],
        "floor_range": [2, 6],
        "upgrade_eligible": True,
    },
    "superior": {
        "name": "Superior Room",
        "base_rate": 220.0,
        "max_occupancy": 3,
        "sqft": 380,
        "amenities": ["king_bed", "wifi", "tv", "minibar", "safe", "city_view", "bathrobe"],
        "floor_range": [5, 10],
        "upgrade_eligible": True,
    },
    "deluxe": {
        "name": "Deluxe Room",
        "base_rate": 320.0,
        "max_occupancy": 3,
        "sqft": 450,
        "amenities": ["king_bed", "wifi", "smart_tv", "minibar", "safe", "city_view", "bathrobe", "espresso_machine", "rain_shower"],
        "floor_range": [8, 15],
        "upgrade_eligible": True,
    },
    "suite": {
        "name": "Suite",
        "base_rate": 550.0,
        "max_occupancy": 4,
        "sqft": 700,
        "amenities": ["king_bed", "wifi", "smart_tv", "full_bar", "safe", "panoramic_view", "bathrobe", "espresso_machine", "rain_shower", "living_area", "sofa_bed"],
        "floor_range": [12, 25],
        "upgrade_eligible": False,
    },
    "presidential": {
        "name": "Presidential Suite",
        "base_rate": 1500.0,
        "max_occupancy": 4,
        "sqft": 1500,
        "amenities": ["king_bed", "wifi", "smart_tv", "full_bar", "safe", "panoramic_view", "bathrobe", "espresso_machine", "rain_shower", "living_area", "dining_area", "piano", "butler_service", "private_elevator", "rooftop_access"],
        "floor_range": [25, 30],
        "upgrade_eligible": False,
    },
    "family": {
        "name": "Family Room",
        "base_rate": 280.0,
        "max_occupancy": 5,
        "sqft": 500,
        "amenities": ["two_beds", "wifi", "tv", "minibar", "safe", "child_proof", "game_console", "extra_towels"],
        "floor_range": [3, 8],
        "upgrade_eligible": True,
    },
    "accessible": {
        "name": "Accessible Room",
        "base_rate": 150.0,
        "max_occupancy": 2,
        "sqft": 350,
        "amenities": ["queen_bed", "wifi", "tv", "minibar", "safe", "wheelchair_access", "roll_in_shower", "grab_bars"],
        "floor_range": [1, 4],
        "upgrade_eligible": True,
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# LOYALTY TIERS — Based on stay frequency and total spend
# ═══════════════════════════════════════════════════════════════════════════════

LOYALTY_TIERS: Dict[str, Dict[str, Any]] = {
    "bronze": {
        "name": "Bronze",
        "min_stays": 0,
        "min_lifetime_value": 0,
        "points_multiplier": 1.0,
        "perks": ["welcome_drink", "late_checkout_1hr", "wifi_upgrade"],
        "upgrade_probability": 0.05,
        "color": "#CD7F32",
    },
    "silver": {
        "name": "Silver",
        "min_stays": 5,
        "min_lifetime_value": 2000,
        "points_multiplier": 1.5,
        "perks": ["welcome_drink", "late_checkout_2hr", "wifi_upgrade", "room_upgrade_subject_to_avail", "priority_checkin"],
        "upgrade_probability": 0.15,
        "color": "#C0C0C0",
    },
    "gold": {
        "name": "Gold",
        "min_stays": 15,
        "min_lifetime_value": 10000,
        "points_multiplier": 2.0,
        "perks": ["welcome_amenity", "late_checkout_3hr", "free_wifi", "room_upgrade_priority", "priority_checkin", "lounge_access", "early_checkin"],
        "upgrade_probability": 0.30,
        "color": "#FFD700",
    },
    "platinum": {
        "name": "Platinum",
        "min_stays": 30,
        "min_lifetime_value": 30000,
        "points_multiplier": 3.0,
        "perks": ["premium_welcome", "guaranteed_late_checkout", "free_wifi", "guaranteed_upgrade", "priority_checkin", "lounge_access", "early_checkin", "spa_credit", "dining_credit", "personal_concierge"],
        "upgrade_probability": 0.60,
        "color": "#E5E4E2",
    },
    "diamond": {
        "name": "Diamond",
        "min_stays": 50,
        "min_lifetime_value": 75000,
        "points_multiplier": 5.0,
        "perks": ["luxury_welcome", "unlimited_late_checkout", "free_wifi", "guaranteed_best_upgrade", "priority_checkin", "executive_lounge", "early_checkin", "spa_unlimited", "dining_complimentary", "butler_service", "private_transfer", "custom_experience"],
        "upgrade_probability": 0.85,
        "color": "#B9F2FF",
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# DYNAMIC PRICING RULES — Multi-factor rate optimization
# ═══════════════════════════════════════════════════════════════════════════════

DYNAMIC_PRICING_RULES: Dict[str, Any] = {
    "base_factors": {
        "demand_multiplier_range": [0.7, 2.0],
        "day_of_week_factors": {
            "monday": 0.85,
            "tuesday": 0.90,
            "wednesday": 0.90,
            "thursday": 0.95,
            "friday": 1.15,
            "saturday": 1.25,
            "sunday": 1.05,
        },
        "season_factors": {
            "peak_summer": 1.35,
            "shoulder_spring": 1.10,
            "shoulder_fall": 1.10,
            "off_season_winter": 0.80,
            "holiday_week": 1.50,
        },
        "occupancy_factors": {
            "below_30": 0.75,
            "30_to_50": 0.85,
            "50_to_70": 1.00,
            "70_to_85": 1.15,
            "85_to_95": 1.35,
            "above_95": 1.60,
        },
        "length_of_stay_discounts": {
            "3_nights": 0.97,
            "5_nights": 0.94,
            "7_nights": 0.90,
            "14_nights": 0.85,
            "30_nights": 0.78,
        },
    },
    "constraints": {
        "max_increase_pct": 40,
        "max_decrease_pct": 30,
        "min_rate_floor_pct": 60,
        "rate_change_cooldown_hours": 4,
        "max_rate_per_night": 5000,
    },
    "competitor_weight": 0.25,
    "historical_weight": 0.35,
    "demand_weight": 0.40,
}

# ═══════════════════════════════════════════════════════════════════════════════
# DEMAND FORECAST FACTORS — Weighted moving average with trend/seasonality
# ═══════════════════════════════════════════════════════════════════════════════

DEMAND_FORECAST_FACTORS: Dict[str, Any] = {
    "weights": {
        "day_1": 0.30,
        "day_2": 0.25,
        "day_3": 0.20,
        "day_4": 0.15,
        "day_5": 0.10,
    },
    "trend_sensitivity": 0.3,
    "seasonal_index": {
        "jan": 0.65, "feb": 0.70, "mar": 0.85, "apr": 1.00,
        "may": 1.10, "jun": 1.20, "jul": 1.35, "aug": 1.30,
        "sep": 1.05, "oct": 0.95, "nov": 0.80, "dec": 0.90,
    },
    "event_impacts": {
        "major_conference": 1.40,
        "local_festival": 1.25,
        "sports_event": 1.30,
        "convention": 1.35,
        "holiday_weekend": 1.50,
    },
    "weather_impacts": {
        "sunny": 1.05,
        "rainy": 0.90,
        "extreme_heat": 0.85,
        "pleasant": 1.10,
    },
    "confidence_interval_pct": 12,
}

# ═══════════════════════════════════════════════════════════════════════════════
# GUEST SENTIMENT KEYWORDS — Positive/negative sentiment scoring
# ═══════════════════════════════════════════════════════════════════════════════

GUEST_SENTIMENT_KEYWORDS: Dict[str, Any] = {
    "positive": {
        "strong": {
            "words": ["exceptional", "outstanding", "phenomenal", "luxurious", "impeccable", "world-class", "breathtaking", "extraordinary", "magnificent", "flawless"],
            "weight": 2.0,
        },
        "moderate": {
            "words": ["excellent", "wonderful", "amazing", "beautiful", "comfortable", "friendly", "helpful", "clean", "spacious", "quiet", "perfect", "great", "lovely", "fantastic", "delicious"],
            "weight": 1.0,
        },
        "mild": {
            "words": ["good", "nice", "pleasant", "fine", "okay", "adequate", "satisfactory", "decent", "acceptable"],
            "weight": 0.4,
        },
    },
    "negative": {
        "strong": {
            "words": ["terrible", "horrible", "disgusting", "worst", "unacceptable", "outrageous", "appalling", "dangerous", "filthy", "ruined", "disaster", "nightmare"],
            "weight": -2.0,
        },
        "moderate": {
            "words": ["bad", "dirty", "noisy", "rude", "slow", "cold", "broken", "disappointing", "overpriced", "uncomfortable", "smelly", "stained", "loud", "cramped", "outdated"],
            "weight": -1.0,
        },
        "mild": {
            "words": ["mediocre", "average", "meh", "lacking", "could be better", "not great", "underwhelming", "basic", "ordinary"],
            "weight": -0.4,
        },
    },
    "aspects": {
        "room": ["room", "bed", "bathroom", "shower", "towel", "pillow", "mattress", "furniture", "decor"],
        "service": ["staff", "service", "reception", "concierge", "housekeeping", "waiter", "manager", "bellboy"],
        "dining": ["restaurant", "food", "breakfast", "dinner", "lunch", "buffet", "menu", "chef", "coffee", "bar"],
        "facilities": ["pool", "gym", "spa", "parking", "elevator", "lobby", "wifi", "aircon", "view"],
        "value": ["price", "value", "worth", "expensive", "cheap", "overpriced", "bargain", "cost"],
        "location": ["location", "area", "neighborhood", "district", "accessible", "convenient", "distance"],
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# SERVICE LEVEL AGREEMENTS — Response and resolution time targets
# ═══════════════════════════════════════════════════════════════════════════════

SERVICE_LEVEL_AGREEMENTS: Dict[str, Dict[str, Any]] = {
    "vip_complaint": {
        "response_minutes": 5,
        "resolution_minutes": 30,
        "escalation_threshold_minutes": 10,
        "priority": "critical",
    },
    "maintenance_urgent": {
        "response_minutes": 15,
        "resolution_minutes": 60,
        "escalation_threshold_minutes": 30,
        "priority": "high",
    },
    "housekeeping_request": {
        "response_minutes": 10,
        "resolution_minutes": 30,
        "escalation_threshold_minutes": 20,
        "priority": "medium",
    },
    "dining_order": {
        "response_minutes": 5,
        "resolution_minutes": 45,
        "escalation_threshold_minutes": 15,
        "priority": "medium",
    },
    "general_inquiry": {
        "response_minutes": 15,
        "resolution_minutes": 120,
        "escalation_threshold_minutes": 60,
        "priority": "low",
    },
    "noise_complaint": {
        "response_minutes": 10,
        "resolution_minutes": 20,
        "escalation_threshold_minutes": 15,
        "priority": "medium",
    },
    "lost_and_found": {
        "response_minutes": 30,
        "resolution_minutes": 240,
        "escalation_threshold_minutes": 120,
        "priority": "low",
    },
    "concierge_request": {
        "response_minutes": 10,
        "resolution_minutes": 180,
        "escalation_threshold_minutes": 30,
        "priority": "medium",
    },
    "safety_emergency": {
        "response_minutes": 1,
        "resolution_minutes": 15,
        "escalation_threshold_minutes": 5,
        "priority": "critical",
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# COMPETITOR METRICS — Market benchmarking data
# ═══════════════════════════════════════════════════════════════════════════════

COMPETITOR_METRICS: Dict[str, Dict[str, Any]] = {
    "market_average": {
        "occupancy_pct": 72.5,
        "adr": 195.0,
        "revpar": 141.4,
        "satisfaction_score": 4.2,
        "nps": 38,
    },
    "luxury_segment": {
        "occupancy_pct": 68.0,
        "adr": 425.0,
        "revpar": 289.0,
        "satisfaction_score": 4.5,
        "nps": 52,
    },
    "upper_midscale": {
        "occupancy_pct": 75.0,
        "adr": 180.0,
        "revpar": 135.0,
        "satisfaction_score": 4.0,
        "nps": 35,
    },
    "budget_segment": {
        "occupancy_pct": 80.0,
        "adr": 95.0,
        "revpar": 76.0,
        "satisfaction_score": 3.8,
        "nps": 28,
    },
    "local_competitors": [
        {"name": "Grand Horizon Hotel", "stars": 5, "occupancy_pct": 70, "adr": 380, "satisfaction": 4.4, "distance_km": 1.2},
        {"name": "Marina Bay Suites", "stars": 5, "occupancy_pct": 65, "adr": 450, "satisfaction": 4.6, "distance_km": 2.8},
        {"name": "City Central Inn", "stars": 3, "occupancy_pct": 82, "adr": 110, "satisfaction": 3.9, "distance_km": 0.8},
        {"name": "Riverside Lodge", "stars": 4, "occupancy_pct": 73, "adr": 210, "satisfaction": 4.1, "distance_km": 3.5},
        {"name": "Downtown Express", "stars": 3, "occupancy_pct": 78, "adr": 120, "satisfaction": 3.7, "distance_km": 1.5},
    ],
}

# ═══════════════════════════════════════════════════════════════════════════════
# TRAINING MODULES — Staff development curriculum
# ═══════════════════════════════════════════════════════════════════════════════

TRAINING_MODULES: Dict[str, Dict[str, Any]] = {
    "guest_service_fundamentals": {
        "name": "Guest Service Fundamentals",
        "department": "all",
        "duration_hours": 8,
        "difficulty": "beginner",
        "prerequisites": [],
        "certification": True,
        "topics": ["greeting standards", "phone etiquette", "complaint resolution", "VIP protocols"],
        "passing_score": 80,
    },
    "upselling_techniques": {
        "name": "Advanced Upselling Techniques",
        "department": "front_desk",
        "duration_hours": 4,
        "difficulty": "intermediate",
        "prerequisites": ["guest_service_fundamentals"],
        "certification": True,
        "topics": ["room upgrade strategies", "package promotion", "cross-selling F&B", "read-the-guest"],
        "passing_score": 85,
    },
    "housekeeping_standards": {
        "name": "Housekeeping Excellence Standards",
        "department": "housekeeping",
        "duration_hours": 12,
        "difficulty": "beginner",
        "prerequisites": [],
        "certification": True,
        "topics": ["room cleaning protocol", "inspection checklist", "chemical safety", "linen management", "time optimization"],
        "passing_score": 80,
    },
    "food_safety_level1": {
        "name": "Food Safety Level 1",
        "department": "food_beverage",
        "duration_hours": 6,
        "difficulty": "beginner",
        "prerequisites": [],
        "certification": True,
        "topics": ["HACCP principles", "temperature control", "cross-contamination", "personal hygiene", "allergen management"],
        "passing_score": 90,
    },
    "revenue_management": {
        "name": "Revenue Management Certification",
        "department": "revenue",
        "duration_hours": 16,
        "difficulty": "advanced",
        "prerequisites": ["guest_service_fundamentals", "upselling_techniques"],
        "certification": True,
        "topics": ["yield management", "competitive analysis", "channel optimization", "forecasting", "dynamic pricing"],
        "passing_score": 85,
    },
    "leadership_excellence": {
        "name": "Hospitality Leadership Excellence",
        "department": "management",
        "duration_hours": 20,
        "difficulty": "advanced",
        "prerequisites": ["guest_service_fundamentals"],
        "certification": True,
        "topics": ["team management", "conflict resolution", "performance coaching", "change management", "financial acumen"],
        "passing_score": 80,
    },
    "safety_emergency_response": {
        "name": "Safety & Emergency Response",
        "department": "all",
        "duration_hours": 4,
        "difficulty": "beginner",
        "prerequisites": [],
        "certification": True,
        "topics": ["fire evacuation", "medical emergency", "security protocols", "natural disaster", "incident reporting"],
        "passing_score": 90,
    },
    "spa_wellness_operations": {
        "name": "Spa & Wellness Operations",
        "department": "spa",
        "duration_hours": 10,
        "difficulty": "intermediate",
        "prerequisites": ["guest_service_fundamentals"],
        "certification": True,
        "topics": ["treatment protocols", "hygiene standards", "guest consultation", "product knowledge", "booking management"],
        "passing_score": 85,
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# MAINTENANCE SCHEDULES — Preventive maintenance cycles
# ═══════════════════════════════════════════════════════════════════════════════

MAINTENANCE_SCHEDULES: Dict[str, Dict[str, Any]] = {
    "hvac": {
        "name": "HVAC System Maintenance",
        "interval_days": 90,
        "estimated_duration_hours": 4,
        "priority": "high",
        "vendor_required": True,
        "cost_estimate": 350,
        "tasks": ["filter_replacement", "refrigerant_check", "duct_cleaning", "thermostat_calibration", "efficiency_test"],
    },
    "elevator": {
        "name": "Elevator Inspection & Maintenance",
        "interval_days": 30,
        "estimated_duration_hours": 6,
        "priority": "critical",
        "vendor_required": True,
        "cost_estimate": 800,
        "tasks": ["cable_inspection", "door_mechanism", "safety_brakes", "emergency_phone", "load_test"],
    },
    "plumbing": {
        "name": "Plumbing System Check",
        "interval_days": 180,
        "estimated_duration_hours": 8,
        "priority": "medium",
        "vendor_required": True,
        "cost_estimate": 500,
        "tasks": ["pipe_inspection", "water_pressure_test", "drain_cleaning", "water_heater_flush", "backflow_prevention"],
    },
    "fire_safety": {
        "name": "Fire Safety System Inspection",
        "interval_days": 365,
        "estimated_duration_hours": 12,
        "priority": "critical",
        "vendor_required": True,
        "cost_estimate": 1200,
        "tasks": ["sprinkler_test", "alarm_test", "extinguisher_check", "exit_sign_verification", "evacuation_drill"],
    },
    "electrical": {
        "name": "Electrical System Audit",
        "interval_days": 365,
        "estimated_duration_hours": 10,
        "priority": "high",
        "vendor_required": True,
        "cost_estimate": 900,
        "tasks": ["panel_inspection", "outlet_testing", "generator_test", "ups_check", "lighting_audit"],
    },
    "pool": {
        "name": "Swimming Pool Maintenance",
        "interval_days": 7,
        "estimated_duration_hours": 2,
        "priority": "high",
        "vendor_required": False,
        "cost_estimate": 75,
        "tasks": ["chemical_balance", "filter_clean", "tile_inspection", "safety_equipment", "pump_service"],
    },
    "roof": {
        "name": "Roof Inspection",
        "interval_days": 180,
        "estimated_duration_hours": 6,
        "priority": "medium",
        "vendor_required": True,
        "cost_estimate": 600,
        "tasks": ["membrane_inspection", "drain_clearing", "sealant_check", "weatherproofing", "structural_assessment"],
    },
    "room_refresh": {
        "name": "Guest Room Deep Refresh",
        "interval_days": 365,
        "estimated_duration_hours": 16,
        "priority": "medium",
        "vendor_required": False,
        "cost_estimate": 2000,
        "tasks": ["paint_touchup", "carpet_cleaning", "fixture_replacement", "electronics_update", "furniture_refinishing"],
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# MARKETING CHANNELS — Distribution and communication channels
# ═══════════════════════════════════════════════════════════════════════════════

MARKETING_CHANNELS: Dict[str, Dict[str, Any]] = {
    "email": {
        "name": "Email Marketing",
        "open_rate_pct": 22.5,
        "click_rate_pct": 3.8,
        "conversion_rate_pct": 1.2,
        "cost_per_send": 0.003,
        "best_send_times": ["10:00", "14:00", "19:00"],
        "segment_targets": ["loyalty_members", "past_guests", "newsletter_subscribers"],
    },
    "sms": {
        "name": "SMS/WhatsApp",
        "open_rate_pct": 98.0,
        "click_rate_pct": 19.0,
        "conversion_rate_pct": 4.5,
        "cost_per_send": 0.01,
        "best_send_times": ["09:00", "12:00", "17:00"],
        "segment_targets": ["in_house_guests", "loyalty_platinum", "upcoming_arrivals"],
    },
    "social_media": {
        "name": "Social Media (Instagram/Facebook)",
        "engagement_rate_pct": 3.5,
        "conversion_rate_pct": 0.8,
        "cost_per_click": 0.80,
        "best_post_times": ["11:00", "13:00", "19:00"],
        "segment_targets": ["prospective_guests", "travel_enthusiasts", "local_market"],
    },
    "paid_search": {
        "name": "Google Ads / PPC",
        "ctr_pct": 3.2,
        "conversion_rate_pct": 2.8,
        "cost_per_click": 1.50,
        "best_campaign_times": ["continuous"],
        "segment_targets": ["high_intent_searchers", "competitor_conquest", "retargeting"],
    },
    "loyalty_program": {
        "name": "Loyalty Program Communications",
        "engagement_rate_pct": 35.0,
        "conversion_rate_pct": 8.0,
        "cost_per_send": 0.001,
        "best_send_times": ["post_stay_24h", "tier_anniversary", "birthday"],
        "segment_targets": ["active_loyalty_members", "at_risk_churn", "upgrade_eligible"],
    },
    "direct_mail": {
        "name": "Direct Mail / Print",
        "response_rate_pct": 4.4,
        "conversion_rate_pct": 1.0,
        "cost_per_piece": 0.75,
        "best_send_times": ["seasonal_launch", "quarterly"],
        "segment_targets": ["vip_guests", "corporate_accounts", "event_planners"],
    },
    "push_notification": {
        "name": "Mobile App Push Notifications",
        "open_rate_pct": 15.0,
        "click_rate_pct": 7.0,
        "conversion_rate_pct": 3.2,
        "cost_per_send": 0.0005,
        "best_send_times": ["08:00", "12:00", "18:00", "21:00"],
        "segment_targets": ["app_users", "in_house_guests", "nearby_prospects"],
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# EVENT TYPES — Events affecting demand and pricing
# ═══════════════════════════════════════════════════════════════════════════════

EVENT_TYPES: Dict[str, Dict[str, Any]] = {
    "major_convention": {
        "name": "Major Convention",
        "demand_impact_pct": 40,
        "adr_impact_pct": 25,
        "lead_time_days": 120,
        "duration_days": 5,
        "affected_area_radius_km": 10,
    },
    "international_conference": {
        "name": "International Conference",
        "demand_impact_pct": 35,
        "adr_impact_pct": 20,
        "lead_time_days": 90,
        "duration_days": 3,
        "affected_area_radius_km": 8,
    },
    "music_festival": {
        "name": "Music Festival",
        "demand_impact_pct": 55,
        "adr_impact_pct": 35,
        "lead_time_days": 60,
        "duration_days": 3,
        "affected_area_radius_km": 15,
    },
    "sports_event": {
        "name": "Major Sports Event",
        "demand_impact_pct": 45,
        "adr_impact_pct": 30,
        "lead_time_days": 30,
        "duration_days": 2,
        "affected_area_radius_km": 12,
    },
    "public_holiday": {
        "name": "Public Holiday",
        "demand_impact_pct": 50,
        "adr_impact_pct": 40,
        "lead_time_days": 0,
        "duration_days": 3,
        "affected_area_radius_km": 999,
    },
    "exhibition": {
        "name": "Trade Exhibition",
        "demand_impact_pct": 30,
        "adr_impact_pct": 15,
        "lead_time_days": 60,
        "duration_days": 4,
        "affected_area_radius_km": 8,
    },
    "local_festival": {
        "name": "Local Cultural Festival",
        "demand_impact_pct": 25,
        "adr_impact_pct": 15,
        "lead_time_days": 30,
        "duration_days": 2,
        "affected_area_radius_km": 5,
    },
    "wedding_season": {
        "name": "Wedding Season",
        "demand_impact_pct": 20,
        "adr_impact_pct": 10,
        "lead_time_days": 180,
        "duration_days": 90,
        "affected_area_radius_km": 20,
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# CUISINE TYPES — F&B offerings
# ═══════════════════════════════════════════════════════════════════════════════

CUISINE_TYPES: Dict[str, Dict[str, Any]] = {
    "fine_dining": {
        "name": "Fine Dining",
        "avg_check_pp": 85,
        "service_style": "à la carte",
        "dress_code": "smart casual to formal",
        "hours": "18:00-23:00",
    },
    "all_day_dining": {
        "name": "All-Day Dining Restaurant",
        "avg_check_pp": 35,
        "service_style": "buffet and à la carte",
        "dress_code": "casual",
        "hours": "06:00-23:00",
    },
    "casual_dining": {
        "name": "Casual Dining",
        "avg_check_pp": 25,
        "service_style": "à la carte",
        "dress_code": "casual",
        "hours": "11:00-22:00",
    },
    "bar_lounge": {
        "name": "Bar & Lounge",
        "avg_check_pp": 18,
        "service_style": "bar service",
        "dress_code": "smart casual",
        "hours": "16:00-02:00",
    },
    "poolside": {
        "name": "Poolside Service",
        "avg_check_pp": 20,
        "service_style": "casual service",
        "dress_code": "swimwear appropriate",
        "hours": "10:00-19:00",
    },
    "room_service": {
        "name": "In-Room Dining",
        "avg_check_pp": 45,
        "service_style": "carte blanche",
        "dress_code": "none",
        "hours": "24 hours",
        "surcharge_pct": 20,
    },
    "coffee_shop": {
        "name": "Coffee Shop & Bakery",
        "avg_check_pp": 10,
        "service_style": "counter service",
        "dress_code": "casual",
        "hours": "06:00-21:00",
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# WELLNESS SERVICES — Spa and wellness offerings
# ═══════════════════════════════════════════════════════════════════════════════

WELLNESS_SERVICES: Dict[str, Dict[str, Any]] = {
    "massage_classic": {
        "name": "Classic Massage",
        "duration_minutes": 60,
        "price": 120,
        "category": "massage",
        "intensity": "moderate",
    },
    "massage_deep_tissue": {
        "name": "Deep Tissue Massage",
        "duration_minutes": 90,
        "price": 180,
        "category": "massage",
        "intensity": "intense",
    },
    "facial_hydrating": {
        "name": "Hydrating Facial",
        "duration_minutes": 60,
        "price": 150,
        "category": "facial",
        "intensity": "gentle",
    },
    "body_scrub": {
        "name": "Exfoliating Body Scrub",
        "duration_minutes": 45,
        "price": 110,
        "category": "body_treatment",
        "intensity": "moderate",
    },
    "couples_package": {
        "name": "Couples Retreat Package",
        "duration_minutes": 120,
        "price": 350,
        "category": "package",
        "intensity": "moderate",
        "includes": ["massage", "facial", "champagne"],
    },
    "yoga_class": {
        "name": "Morning Yoga Session",
        "duration_minutes": 60,
        "price": 25,
        "category": "fitness",
        "intensity": "moderate",
    },
    "personal_training": {
        "name": "Personal Training Session",
        "duration_minutes": 60,
        "price": 80,
        "category": "fitness",
        "intensity": "intense",
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# PROPERTY AMENITIES — Available property facilities
# ═══════════════════════════════════════════════════════════════════════════════

PROPERTY_AMENITIES: Dict[str, Dict[str, Any]] = {
    "pool_outdoor": {"name": "Outdoor Pool", "category": "recreation", "capacity": 80, "hours": "07:00-22:00"},
    "pool_indoor": {"name": "Indoor Pool", "category": "recreation", "capacity": 40, "hours": "06:00-23:00"},
    "fitness_center": {"name": "Fitness Center", "category": "recreation", "capacity": 30, "hours": "24 hours"},
    "spa": {"name": "Spa & Wellness Center", "category": "wellness", "capacity": 20, "hours": "09:00-21:00"},
    "business_center": {"name": "Business Center", "category": "business", "capacity": 15, "hours": "24 hours"},
    "conference_room_small": {"name": "Meeting Room (10 pax)", "category": "business", "capacity": 10, "hours": "07:00-22:00"},
    "conference_room_large": {"name": "Ballroom (500 pax)", "category": "business", "capacity": 500, "hours": "07:00-23:00"},
    "restaurant_fine": {"name": "Fine Dining Restaurant", "category": "dining", "capacity": 60, "hours": "18:00-23:00"},
    "restaurant_casual": {"name": "Casual Dining", "category": "dining", "capacity": 120, "hours": "06:00-23:00"},
    "bar": {"name": "Rooftop Bar", "category": "dining", "capacity": 50, "hours": "16:00-02:00"},
    "kids_club": {"name": "Kids Club", "category": "family", "capacity": 25, "hours": "09:00-18:00"},
    "parking": {"name": "Valet & Self Parking", "category": "transport", "capacity": 200, "hours": "24 hours"},
    "concierge": {"name": "Concierge Desk", "category": "service", "capacity": 5, "hours": "24 hours"},
    "laundry": {"name": "Laundry & Dry Cleaning", "category": "service", "capacity": 0, "hours": "07:00-19:00"},
    "garden": {"name": "Garden & Terrace", "category": "recreation", "capacity": 100, "hours": "24 hours"},
}
