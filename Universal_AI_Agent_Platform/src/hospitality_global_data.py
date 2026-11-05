import hashlib


# =============================================================================
# HOSPITALITY VERTICALS
# =============================================================================

HOSPITALITY_VERTICALS = {
    "hotels_and_resorts": {
        "segments": [
            "luxury_hotels", "boutique_hotels", "budget_hotels", "business_hotels",
            "resort_properties", "airport_hotels", "conference_hotels", "spa_hotels",
            "beach_resorts", "mountain_resorts", "city_center_hotels", "suburban_hotels",
            "heritage_hotels", "design_hotels", "extended_stay_hotels", "aparthotels",
            "capsule_hotels", "treehouse_resorts", "overwater_bungalows", "safari_lodges",
            "wellness_retreats", "golf_resorts", "all_inclusive_resorts", "eco_lodges",
            "private_island_resorts", "ice_hotels"
        ],
        "features": [
            "dynamic_pricing_engine", "intelligent_room_allocation", "automated_check_in",
            "personalized_guest_profiling", "predictive_maintenance_scheduling",
            "ai_concierge_services", "multi_language_support", "real_time_revenue_management",
            "automated_housekeeping_optimization", "guest_sentiment_analysis",
            "smart_energy_management", "contactless_service_delivery",
            "loyalty_program_intelligence", "group_booking_optimization",
            "event_space_utilization_tracking", "upselling_recommendation_engine",
            "predictive_demand_forecasting", "automated_quality_assurance",
            "cross_property_analytics", "mobile_keyless_entry_integration",
            "virtual_concierge_avatar", "real_time_competitor_pricing",
            "automated_maintenance_workflows", "guest_journey_personalization",
            "integrated_channel_management"
        ],
        "description": "Full spectrum hotel and resort operations spanning luxury to budget, with comprehensive AI-driven features for guest experience, revenue optimization, and operational excellence."
    },
    "short_term_rentals": {
        "segments": [
            "vacation_rentals", "urban_apartments", "beachfront_villas", "mountain_cabins",
            "treehouse_rentals", "houseboats", "glamping_sites", "farm_stays",
            "castle_rentals", "tiny_houses", "penthouse_rentals", "co_living_spaces",
            "countryside_cottages", "lakeside_properties", "ski_lodges",
            "ranch_retreats", "container_homes", "yacht_charters",
            "historic_estates", "island_rentals", "desert_retreats",
            "wine_country_properties", "urban_lofts"
        ],
        "features": [
            "automated_guest_screening", "dynamic_nightly_pricing",
            "smart_lock_management", "self_check_in_automation",
            "cleaning_crew_optimization", "local_experience_recommendations",
            "damage_protection_assessment", "multi_platform_rate_sync",
            "guest_communication_automation", "neighborhood_noise_monitoring",
            "seasonal_demand_prediction", "amenity_inventory_tracking",
            "review_response_automation", "compliance_permit_management",
            "turnover_time_optimization", "guest_loyalty_program"
        ],
        "description": "Short-term rental management featuring automated operations, dynamic pricing, guest screening, and multi-platform distribution for property owners and managers."
    },
    "food_and_beverage": {
        "segments": [
            "fine_dining", "casual_dining", "fast_casual", "quick_service_restaurants",
            "cafe_and_coffee_shops", "bars_and_lounges", "room_service_operations",
            "banquet_catering", "cloud_kitchens", "ghost_restaurants", "food_courts",
            "bakery_and_pastry", "wine_bars", "craft_breweries", "juice_and_smoothie_bars",
            "farm_to_table_restaurants", "pop_up_dining", "hotel_restaurant_ops",
            "airline_catering", "institutional_dining"
        ],
        "features": [
            "ai_menu_engineering", "demand_driven_inventory", "kitchen_display_optimization",
            "allergen_management_system", "food_cost_analytics", "reservation_intelligence",
            "personalized_menu_recommendations", "wine_pairing_suggestions",
            "table_turnover_optimization", "waste_reduction_analytics",
            "delivery_platform_integration", "chef_special_rotation_ai",
            "seasonal_menu_planning", "nutritional_analysis_engine",
            "sustainable_sourcing_tracker", "real_time_order_management",
            "customer_taste_profiling", "cross_sell_recommendations"
        ],
        "description": "Restaurant and food service operations leveraging AI for menu optimization, waste reduction, kitchen efficiency, and personalized dining experiences."
    },
    "events_and_entertainment": {
        "segments": [
            "weddings", "corporate_events", "concerts_and_festivals", "conferences_and_expos",
            "sports_events", "private_parties", "gala_dinners", "product_launches",
            "virtual_events", "hybrid_events", "cultural_events", "charity_functions",
            "trade_shows", "awards_ceremonies", "networking_events", "food_festivals",
            "art_exhibitions", "theater_performances", "theme_park_events", "destination_events"
        ],
        "features": [
            "event_space_recommendation_ai", "dynamic_ticketing_pricing",
            "crowd_management_analytics", "sponsor_matching_engine",
            "event_timeline_optimization", "vendor_management_platform",
            "attendee_engagement_tracking", "virtual_hybrid_integration",
            "event_success_prediction", "weather_contingency_planning",
            "transportation_coordination", "menu_customization_engine",
            "audio_visual_requirements_tracker", "seating_arrangement_ai",
            "budget_optimization_tool", "post_event_analytics",
            "talent_booking_intelligence", "venue_availability_predictor"
        ],
        "description": "Event planning and entertainment management with AI-driven venue selection, crowd analytics, ticketing optimization, and hybrid event capabilities."
    },
    "transportation_and_travel": {
        "segments": [
            "airport_transfers", "limousine_services", "ride_sharing_partnerships",
            "luxury_coach_services", "car_rental_integration", "helicopter_transfers",
            "yacht_shuttles", "sightseeing_tours", "private_jet_coordination",
            "train_ticket_concierge", "bicycle_rentals", "motorcycle_rentals",
            "wheelchair_accessible_transport", "group_transport_coordination",
            "cruise_ship_transfers", "bus_charter_services", "EV_charging_shuttles",
            "ski_lift_passes", "water_taxi_services", "shared_mobility_services"
        ],
        "features": [
            "real_time_vehicle_tracking", "dynamic_route_optimization",
            "multi_modal_journey_planning", "transfer_time_prediction",
            "driver_quality_scoring", "fare_comparison_engine",
            "group_transport_coordinator", "luggage_tracking_system",
            "flight_delay_adaptive_pricing", "carbon_offset_calculator",
            "accessibility_matching_engine", "luxury_vehicle_availability",
            "local_traffic_prediction", "preferred_driver_matching",
            "seamless_payment_integration"
        ],
        "description": "Travel and transportation services including airport transfers, sightseeing, and multi-modal journey planning with real-time tracking and carbon offset features."
    },
    "tourism_and_attractions": {
        "segments": [
            "cultural_heritage_sites", "natural_wonders", "theme_parks",
            "museums_and_galleries", "adventure_tourism", "wildlife_safaris",
            "diving_and_water_sports", "walking_tours", "food_tours",
            "historical_landmarks", "religious_sites", "botanical_gardens",
            "aquariums_and_zoos", "observation_decks", "vineyard_tours",
            "eco_tourism_experiences"
        ],
        "features": [
            "personalized_itinerary_builder", "real_time_crowd_density_map",
            "multilingual_audio_guide_ai", "augmented_reality_experiences",
            "dynamic_ticket_bundling", "peak_time_prediction",
            "accessibility_route_planning", "cultural_context_enrichment",
            "weather_adaptive_scheduling", "photo_spot_recommendation",
            "local_expert_matching", "queue_time_prediction",
            "sustainable_tourism_scoring", "family_friendly_filtering",
            "experience_rating_prediction"
        ],
        "description": "Tourism and attraction management with AI-powered itinerary planning, crowd prediction, AR experiences, and sustainable tourism scoring."
    },
    "hospitality_technology": {
        "segments": [
            "property_management_systems", "revenue_management_systems",
            "channel_managers", "booking_engines", "guest_experience_platforms",
            "operational_analytics", "staff_scheduling_software",
            "inventory_management", "crm_platforms", "loyalty_programs",
            "point_of_sale_systems", "smart_room_technology",
            "voice_assistant_integration", "virtual_reality_tours",
            "blockchain_payments", "biometric_access_control",
            "predictive_analytics_platforms", "guest_feedback_systems",
            "housekeeping_management", "energy_management_systems"
        ],
        "features": [
            "unified_api_gateway", "real_time_data_sync",
            "ai_model_deployment_pipeline", "automated_integration_testing",
            "cross_system_data_fusion", "predictive_system_monitoring",
            "natural_language_query_interface", "automated_report_generation",
            "scalable_microservices_architecture", "zero_downtime_deployment",
            "multi_tenant_data_isolation", "real_time_dashboard_builder",
            "anomaly_detection_pipeline", "automated_compliance_checking",
            "plugin_marketplace_framework"
        ],
        "description": "Hospitality technology infrastructure including PMS, RMS, channel managers, guest experience platforms, and AI/ML deployment pipelines."
    },
    "luxury_and_premium": {
        "segments": [
            "ultra_luxury_hotels", "private_villas", "yacht_charters",
            "private_jet_services", "personal_shopping_concierge",
            "bespoke_travel_planning", "fine_wine_and_spirits",
            "luxury_wellness_retreats", "private_dining_experiences",
            "heritage_properties", "art_advisory_services",
            "luxury_automobile_rentals", "exclusive_members_clubs",
            "honeymoon_packages", "VIP_event_access", "bespoke_gift_curation"
        ],
        "features": [
            "ultra_personalized_guest_profiles", "predictive_preference_learning",
            "exclusive_experience_curator", "real_time_concierge_ai",
            "luxury_brand_partnership_engine", "white_glove_service_automation",
            "private_experience_matching", "sentiment_driven_surprise_delight",
            "luxury_price_sensitivity_analyzer", "vip_treatment_protocols",
            "bespoke_journey_orchestration", "discretion_management_system",
            "heritage_storytelling_engine"
        ],
        "description": "Ultra-premium and luxury hospitality segment featuring bespoke services, predictive personalization, white-glove automation, and exclusive experience curation."
    },
    "family_and_children": {
        "segments": [
            "family_resorts", "kid_friendly_hotels", "family_restaurants",
            "family_entertainment_centers", "water_parks",
            "children_educational_programs", "family_spa_programs",
            "teen_activity_programs", "family_adventure_tours"
        ],
        "features": [
            "age_appropriate_activity_recommender", "child_safety_monitoring",
            "family_dietary_accommodation", "kid_friendly_menu_planning",
            "supervision_ratio_tracking", "family_room_configuration_ai",
            "childcare_service_matching", "educational_experience_design",
            "family_budget_optimizer"
        ],
        "description": "Family-focused hospitality with child safety, age-appropriate activities, family dining, and educational program design."
    },
    "eco_and_sustainability": {
        "segments": [
            "eco_lodges", "carbon_neutral_hotels", "sustainable_restaurants",
            "green_meeting_venues", "regenerative_tourism",
            "zero_waste_operations", "community_based_tourism"
        ],
        "features": [
            "carbon_footprint_tracker", "waste_reduction_analytics",
            "renewable_energy_optimizer", "water_conservation_monitoring",
            "sustainable_sourcing_scorer", "green_certification_manager",
            "community_impact_assessment", "biodiversity_monitoring",
            "guest_sustainability_engagement"
        ],
        "description": "Eco-conscious hospitality operations with carbon tracking, waste reduction, renewable energy optimization, and sustainability certification management."
    }
}


# =============================================================================
# HEALTHCARE VERTICALS
# =============================================================================

HEALTHCARE_VERTICALS = {
    "medical_tourism": {
        "segments": [
            "cosmetic_surgery_packages", "dental_tourism", "orthopedic_treatment",
            "cardiac_care_tourism", "fertility_treatment", "wellness_screening_packages",
            "alternative_medicine_tourism", "ophthalmology_packages",
            "weight_management_tourism", "mental_health_retreats",
            "rehabilitation_tourism", "telemedicine_pre_screening"
        ],
        "features": [
            "treatment_package_recommender", "medical_provider_matching",
            "travel_and_accommodation_bundling", "post_treatment_recovery_planning",
            "multilingual_medical_translation", "insurance_claim_facilitation",
            "medical_record_transfer_system", "follow_up_care_coordination",
            "cost_comparison_engine", "quality_certification_verifier",
            "visa_assistance_integration", "medical_visa_processing",
            "companion_accommodation_planner", "medication_travel_compliance",
            "emergency_medical_evacuation_link"
        ],
        "description": "Medical tourism facilitation with treatment package matching, provider vetting, travel coordination, and post-treatment care planning."
    },
    "hospital_hospitality": {
        "segments": [
            "patient_guest_services", "family_accommodation", "visiting_hours_management",
            "meal_service_optimization", "discharge_planning_support",
            "medical_concierge_services", "patient_transport", "hospitality_training_staff",
            "grief_support_services", "pediatric_hospitality"
        ],
        "features": [
            "patient_comfort_assessment", "family_support_service_matching",
            "hospital_meal_customization", "discharge_readiness_prediction",
            "medical_bill_transparency_tool", "caregiver_respite_coordination",
            "medical_terminology_simplifier", "emotional_wellbeing_monitoring",
            "room_environment_optimization", "visitor_flow_management",
            "patient_satisfaction_prediction"
        ],
        "description": "Hospital hospitality management focusing on patient comfort, family support, meal customization, and emotional wellbeing during hospital stays."
    },
    "wellness_and_spa": {
        "segments": [
            "destination_spas", "medical_spas", "day_spas", "thermal_bath_spas",
            "ayurveda_retreats", "traditional_chinese_medicine", "hydro_therapy_centers",
            "nail_and_beauty_salons", "mindfulness_retreats", "yoga_retreats",
            "detox_programs", "fitness_retreats", "holistic_healing_centers",
            "cruise_ship_spa_operations", "hotel_spa_operations", "urban_wellness_centers"
        ],
        "features": [
            "personalized_wellness_assessment", "treatment_recommender_ai",
            "therapist_skill_matching", "wellness_journey_tracking",
            "product_recommendation_engine", "appointment_optimization",
            "wellness_goal_progress_tracking", "holistic_health_profile",
            "contraindication_safety_checker", "wellness_package_customizer",
            "return_visit_prediction"
        ],
        "description": "Wellness and spa operations with personalized assessments, treatment matching, wellness journey tracking, and holistic health profiling."
    },
    "long_term_care": {
        "segments": [
            "assisted_living", "nursing_homes", "memory_care", "rehabilitation_centers",
            "continuing_care_communities", "hospice_care", "palliative_care",
            "home_health_services", "adult_day_care", "respite_care"
        ],
        "features": [
            "care_plan_customization", "activity_program_design",
            "dietary_requirement_management", "medication_reminder_system",
            "family_communication_portal", "care_level_assessment",
            "fall_risk_prediction", "social_engagement_tracking",
            "regulatory_compliance_monitoring", "transition_of_care_coordination"
        ],
        "description": "Long-term care facility management including assisted living, memory care, and palliative care with comprehensive resident wellbeing tracking."
    },
    "mental_health": {
        "segments": [
            "anxiety_treatment_programs", "depression_support", "ptsd_recovery",
            "substance_abuse_recovery", "stress_management", "grief_counseling",
            "cognitive_behavioral_therapy", "art_and_music_therapy",
            "mindfulness_programs", "digital_detox_retreats"
        ],
        "features": [
            "mood_tracking_intelligence", "therapist_matching_ai",
            "progress_outcome_measurement", "crisis_intervention_protocols",
            "medication_adherence_monitoring", "peer_support_group_matching",
            "personalized_coping_strategies", "trigger_pattern_recognition",
            "family_education_resource_center"
        ],
        "description": "Mental health programs including anxiety, PTSD, substance abuse recovery with AI-driven therapist matching, progress tracking, and crisis intervention."
    },
    "healthcare_facilities": {
        "segments": [
            "diagnostic_centers", "outpatient_clinics", "ambulatory_surgery_centers",
            "rehabilitation_hospitals", "urgent_care_centers", "imaging_centers",
            "laboratory_services", "infusion_centers", "sleep_studies_centers",
            "cardiac_rehabilitation", "pulmonary_rehabilitation"
        ],
        "features": [
            "patient_flow_optimization", "wait_time_prediction",
            "equipment_utilization_tracking", "staff_scheduling_ai",
            "insurance_pre_authorization_automation", "referral_management_system",
            "quality_outcome_reporting", "facility_capacity_planning",
            "infection_control_monitoring", "patient_safety_dashboard",
            "regulatory_accreditation_tracker"
        ],
        "description": "Healthcare facility management with patient flow optimization, equipment tracking, infection control, and regulatory compliance monitoring."
    },
    "senior_living": {
        "segments": [
            "independent_living_communities", "active_adult_communities",
            "continuing_care_retirement", "affordable_senior_housing",
            "senior_cohousing", "senior_friendly_urban_apartments",
            "rural_retirement_communities"
        ],
        "features": [
            "social_activity_recommender", "health_metric_correlation",
            "transportation_coordination", "fall_prevention_system",
            "cognitive_stimulation_programs", "technology_literacy_training",
            "intergenerational_programming", "end_of_life_planning_support",
            "caregiver_burnout_detection", "community_engagement_scorer"
        ],
        "description": "Senior living community management with social activity design, health monitoring, transportation coordination, and caregiver support systems."
    }
}


# =============================================================================
# GLOBAL FEATURE CATEGORIES
# =============================================================================

GLOBAL_FEATURE_CATEGORIES = {
    "guest_experience": {
        "subcategories": {
            "pre_arrival": [
                "smart_travel_planning", "personalized_pre_arrival_communication",
                "preference_profiling", "transportation_arrangement_ai",
                "room_customization_preview", "experience_booking_concierge",
                "digital_itinerary_builder"
            ],
            "arrival": [
                "biometric_check_in", "keyless_room_access",
                "welcome_experience_personalization", "luggage_handling_automation",
                "real_time_room_readiness"
            ],
            "in_stay": [
                "ai_concierge_24_7", "smart_room_controls",
                "personalized_dining_recommendations", "local_experience_curation",
                "real_time_issue_resolution", "sentiment_responsive_service",
                "predictive_guest_needs"
            ],
            "departure": [
                "express_checkout_automation", "digital_receipt_management",
                "feedback_collection_ai", "transportation_coordinator"
            ],
            "post_stay": [
                "personalized_follow_up", "loyalty_reward_optimization",
                "re_engagement_campaign_engine"
            ]
        },
        "total_features": 15_000_000,
        "description": "Guest-facing features spanning the entire guest journey from pre-arrival planning through post-stay re-engagement."
    },
    "operations": {
        "subcategories": {
            "housekeeping": [
                "ai_room_inspection", "cleaning_schedule_optimization",
                "linen_inventory_prediction", "eco_friendly_product_recommender"
            ],
            "maintenance": [
                "predictive_maintenance_ai", "work_order_prioritization",
                "vendor_management_portal"
            ],
            "food_and_beverage": [
                "inventory_waste_reduction", "menu_engineering_ai",
                "staff_scheduling_optimizer"
            ],
            "procurement": [
                "smart_procurement_bot", "supplier_comparison_engine"
            ]
        },
        "total_features": 15_000_000,
        "description": "Back-of-house operational features for housekeeping, maintenance, F&B, and procurement optimization."
    },
    "revenue": {
        "subcategories": {
            "pricing": [
                "dynamic_room_pricing", "group_rate_optimizer",
                "rate_parity_monitor"
            ],
            "upselling": [
                "ai_upsell_recommender", "cross_sell_intelligence",
                "ancillary_revenue_optimizer"
            ],
            "channel": [
                "channel_performance_analyzer", "direct_booking_incentivizer",
                "meta_search_bid_optimizer"
            ]
        },
        "total_features": 15_000_000,
        "description": "Revenue management features including dynamic pricing, upselling intelligence, and channel performance optimization."
    },
    "healthcare_integration": {
        "subcategories": {
            "patient_care": [
                "care_plan_coordination", "clinical_outcome_tracker",
                "patient_feedback_loop"
            ],
            "wellness": [
                "holistic_wellness_assessment", "treatment_recommender_ai",
                "wellness_outcome_analytics"
            ],
            "rehabilitation": [
                "rehab_program_customizer", "progress_monitoring_ai",
                "family_care_portal"
            ]
        },
        "total_features": 15_000_000,
        "description": "Healthcare integration features for patient care coordination, wellness assessment, and rehabilitation program management."
    },
    "technology": {
        "subcategories": {
            "ai_agents": [
                "natural_language_booking_agent", "voice_enabled_concierge",
                "visual_recognition_service"
            ],
            "iot": [
                "smart_room_sensor_network", "occupancy_detection_system",
                "environmental_monitoring_hub"
            ],
            "data": [
                "unified_data_platform", "real_time_analytics_engine",
                "predictive_modeling_framework"
            ]
        },
        "total_features": 15_000_000,
        "description": "Core technology features including AI agents, IoT sensor networks, and unified data analytics platforms."
    },
    "sustainability": {
        "subcategories": {
            "environmental": [
                "carbon_footprint_tracker", "energy_optimization_ai",
                "waste_reduction_analyzer"
            ],
            "social": [
                "community_impact_assessor", "fair_labor_monitor",
                "cultural_preservation_tracker"
            ]
        },
        "total_features": 10_000_000,
        "description": "Sustainability features covering environmental impact tracking and social responsibility monitoring."
    },
    "security_compliance": {
        "subcategories": {
            "guest_safety": [
                "emergency_response_system", "crowd_safety_analytics",
                "access_control_intelligence"
            ],
            "data_privacy": [
                "gdpr_compliance_engine", "data_masking_system",
                "consent_management_platform"
            ]
        },
        "total_features": 10_000_000,
        "description": "Security and compliance features for guest safety, data privacy, and regulatory adherence."
    },
    "people_culture": {
        "subcategories": {
            "staff_management": [
                "workforce_scheduling_ai", "training_program_recommender",
                "employee_satisfaction_tracker"
            ],
            "guest_relations": [
                "guest_preference_memory", "complaint_resolution_ai",
                "vip_recognition_system"
            ]
        },
        "total_features": 5_000_000,
        "description": "People and culture features for workforce management, staff training, and guest relationship building."
    }
}


# =============================================================================
# FEATURE DIMENSIONS
# =============================================================================

FEATURE_DIMENSIONS = {
    "verticals": [
        "hotels_and_resorts", "short_term_rentals", "food_and_beverage",
        "events_and_entertainment", "transportation_and_travel",
        "tourism_and_attractions", "hospitality_technology",
        "luxury_and_premium", "family_and_children", "eco_and_sustainability",
        "medical_tourism", "hospital_hospitality", "wellness_and_spa",
        "long_term_care", "mental_health", "healthcare_facilities",
        "senior_living", "cruise_ship_hospitality", "airline_hospitality"
    ],
    "service_types": [
        "luxury", "premium", "business", "budget", "boutique",
        "all_inclusive", "extended_stay", "resort", "urban", "rural",
        "wellness", "medical", "cultural", "adventure"
    ],
    "guest_types": [
        "business_traveler", "leisure_traveler", "family", "couple",
        "solo_traveler", "group_traveler", "medical_tourist",
        "digital_nomad", "elderly", "wedding_party", "corporate_group",
        "vip_celebrity", "eco_conscious", "accessibility_needs",
        "first_time_visitor"
    ],
    "technologies": [
        "ai_ml", "iot", "blockchain", "ar_vr", "biometric",
        "voice_assistant", "robotics", "cloud_computing",
        "edge_computing", "5g_network", "digital_twin"
    ],
    "languages": [
        "english", "mandarin_chinese", "spanish", "arabic",
        "japanese", "korean", "french", "german", "portuguese", "hindi"
    ],
    "cultures": [
        "western_european", "east_asian", "south_asian", "middle_eastern",
        "north_american", "latin_american", "southeast_asian", "african"
    ],
    "medical_specialties": [
        "cardiology", "orthopedics", "dermatology", "ophthalmology",
        "neurology", "oncology", "fertility", "dental",
        "cosmetic_surgery", "psychiatry", "rehabilitation", "diagnostics"
    ]
}


# =============================================================================
# FEATURE MODIFIERS
# =============================================================================

FEATURE_MODIFIERS = {
    "intensity": [
        "light", "moderate", "standard", "enhanced", "enterprise"
    ],
    "automation": [
        "manual", "semi_automated", "fully_automated"
    ],
    "personalization": [
        "generic", "segment_based", "individual", "predictive_individual"
    ],
    "accessibility": [
        "visual_impairment", "hearing_impairment", "mobility_impaired",
        "cognitive_accessibility", "multilingual_interface"
    ],
    "integration": [
        "standalone", "api_connected", "deeply_integrated"
    ],
    "security": [
        "basic_encryption", "advanced_encryption", "quantum_resistant",
        "zero_trust"
    ],
    "sustainability": [
        "standard", "reduced_impact", "carbon_neutral", "regenerative"
    ]
}


# =============================================================================
# AGENT TYPES
# =============================================================================

AGENT_TYPES = [
    "booking", "concierge", "housekeeping", "maintenance",
    "revenue", "marketing", "wellness", "medical",
    "security", "compliance", "sustainability", "experience"
]


# =============================================================================
# COUNTRIES
# =============================================================================

COUNTRIES = [
    "US", "UK", "Singapore", "Japan", "Germany", "France",
    "UAE", "Australia", "Spain", "Italy", "Thailand",
    "Maldives", "Switzerland", "Canada", "Brazil",
    "India", "China", "South Korea", "Netherlands", "Portugal"
]


# =============================================================================
# COMPETITOR BRANDS
# =============================================================================

COMPETITOR_BRANDS = {
    "US": ["Marriott", "Hilton", "Hyatt", "IHG", "Four Seasons"],
    "UK": ["Premier Inn", "InterContinental", "Savoy", "Malmaison", "The Ritz"],
    "Singapore": ["Marina Bay Sands", "Raffles Hotels", "Shangri-La", "Capella"],
    "Japan": ["Aman", "Hoshinoya", "Ritz-Carlton Japan", "Mitsui Garden"],
    "Germany": ["Deutsche Hospitality", "Rocco Forte", "Brenners Park", "Adlon"],
    "France": ["Accor", "Club Med", "Belmond", "Bristol Paris", "Ritz Paris"],
    "UAE": ["Jumeirah", "Emirates Palace", "Atlantis", "One&Only", "Al Maha"],
    "Australia": ["QT Hotels", "Lancaster", "Southern Ocean Lodge", "COMO"],
    "Spain": ["Meliá", "Iberostar", "Barceló", "NH Hotels", "Marriott Spain"],
    "Italy": ["Belmond", "Bulgari", "Aman Venice", "JK Place"],
    "Thailand": ["Anantara", "Banyan Tree", "Mandarin Oriental", "Six Senses"],
    "Maldives": ["Soneva", "St Regis", "One&Only Reethi Rah", "Soneva Fushi"],
    "Switzerland": ["Badrutt's Palace", "Bürgenstock", "The Dolder Grand", "Claridge's"],
    "Canada": ["Fairmont", "Four Seasons Canada", "Rosewood", "Fogo Island Inn"],
    "Brazil": ["Fasano", "Hotel Unique", "Copacabana Palace", "Ponta Negra"],
    "India": ["Taj Hotels", "Oberoi", "ITC Hotels", "Leela Palaces", "Neemrana"],
    "China": ["Atelier", "NUO Hotel", "Amanyangyun", "Banyan Tree China"],
    "South Korea": ["Lotte Hotels", "Shilla Hotels", "Signiel", "Josun Palace"],
    "Netherlands": ["W Amsterdam", "Sofitel Legend", "Conservatorium", "Pulitzer"],
    "Portugal": ["Six Senses", "Pestana", "Pine Cliffs", "MEMMO"]
}


# =============================================================================
# GUEST JOURNEY STAGES
# =============================================================================

GUEST_JOURNEY_STAGES = [
    "discovery", "research", "booking", "pre_arrival",
    "arrival", "in_stay", "departure", "post_stay"
]


# =============================================================================
# INTEGRATION TYPES
# =============================================================================

INTEGRATION_TYPES = [
    "pms", "crm", "rms", "pos", "channel_manager",
    "booking_engine", "payment_gateway", "email_marketing",
    "social_media", "analytics", "iot_platform", "smart_room",
    "spa_management", "loyalty_platform", "review_platform"
]


# =============================================================================
# WELLNESS PROGRAMS
# =============================================================================

WELLNESS_PROGRAMS = {
    "detox_and_cleanse": {
        "name": "Complete Detox & Cleanse Program",
        "duration_hours": 168,
        "price_range": (3500, 8000),
        "benefits": [
            "toxin_elimination", "improved_digestion",
            "increased_energy", "mental_clarity", "weight_management"
        ],
        "suitable_for": ["stressed_professionals", "post_recovery", "health_conscious"]
    },
    "yoga_and_meditation_retreat": {
        "name": "Deep Yoga & Meditation Immersion",
        "duration_hours": 120,
        "price_range": (2800, 6500),
        "benefits": [
            "flexibility_improvement", "stress_reduction",
            "mindfulness", "spiritual_growth", "better_sleep"
        ],
        "suitable_for": ["beginners", "intermediate_practitioners", "advanced_yogis"]
    },
    "ayurveda_panchakarma": {
        "name": "Traditional Ayurveda Panchakarma",
        "duration_hours": 336,
        "price_range": (5000, 15000),
        "benefits": [
            "deep_body_purification", "dosha_balancing",
            "chronic_disease_management", "rejuvenation", "immune_boost"
        ],
        "suitable_for": ["ayurveda_enthusiasts", "chronic_illness", "holistic_seekers"]
    },
    "thermal_spa_experience": {
        "name": "Alpine Thermal Spa Experience",
        "duration_hours": 72,
        "price_range": (1500, 4000),
        "benefits": [
            "muscle_recovery", "pain_relief",
            "skin_rejuvenation", "relaxation", "improved_circulation"
        ],
        "suitable_for": ["pain_management", "athletes", "relaxation_seekers"]
    },
    "weight_management_retreat": {
        "name": "Luxury Weight Management Retreat",
        "duration_hours": 240,
        "price_range": (6000, 18000),
        "benefits": [
            "sustainable_weight_loss", "nutritional_education",
            "fitness_development", "behavioral_change", "long_term_health"
        ],
        "suitable_for": ["weight_loss_goal", "metabolic_health", "lifestyle_change"]
    },
    "sleep_optimization_program": {
        "name": "Sleep Science Optimization Program",
        "duration_hours": 96,
        "price_range": (2000, 5500),
        "benefits": [
            "improved_sleep_quality", "circadian_rhythm_reset",
            "reduced_insomnia", "better_cognitive_function", "stress_reduction"
        ],
        "suitable_for": ["insomnia_sufferers", "jet_lag_recovery", "shift_workers"]
    },
    "mindfulness_stress_reduction": {
        "name": "Mindfulness-Based Stress Reduction",
        "duration_hours": 48,
        "price_range": (1200, 3500),
        "benefits": [
            "anxiety_reduction", "improved_focus",
            "emotional_regulation", "resilience_building", "work_life_balance"
        ],
        "suitable_for": ["corporate_executives", "burnout_recovery", "anxiety_management"]
    },
    "sports_recovery_program": {
        "name": "Elite Sports Recovery Program",
        "duration_hours": 120,
        "price_range": (4000, 12000),
        "benefits": [
            "accelerated_muscle_recovery", "injury_rehabilitation",
            "performance_optimization", "flexibility_restoration", "mental_toughness"
        ],
        "suitable_for": ["professional_athletes", "post_race_recovery", "rehabilitation"]
    },
    "digital_detox_retreat": {
        "name": "Digital Detox Wilderness Retreat",
        "duration_hours": 168,
        "price_range": (2500, 7000),
        "benefits": [
            "screen_addiction_recovery", "nature_reconnection",
            "improved_relationships", "creativity_boost", "reduced_anxiety"
        ],
        "suitable_for": ["tech_workers", "social_media_addicts", "relationship_repair"]
    },
    "longevity_and_anti_aging": {
        "name": "Longevity & Anti-Aging Science Program",
        "duration_hours": 200,
        "price_range": (8000, 25000),
        "benefits": [
            "cellular_rejuvenation", "biomarker_optimization",
            "cognitive_enhancement", "hormonal_balance", "extended_healthspan"
        ],
        "suitable_for": ["biohackers", "aging_research_enthusiasts", "executives"]
    }
}


# =============================================================================
# MEDICAL TREATMENT PACKAGES
# =============================================================================

MEDICAL_TREATMENT_PACKAGES = {
    "dental_implants_thailand": {
        "name": "Premium Dental Implant Package",
        "country": "Thailand",
        "duration_days": 14,
        "price_range": (3500, 8000),
        "includes": [
            "dental_implants", "ct_scan", "bone_grafting_if_needed",
            "luxury_accommodation", "airport_transfers",
            "multilingual_patient_coordinator", "post_op_follow_up"
        ],
        "recovery_days": 90
    },
    "cosmetic_surgery_south_korea": {
        "name": "Advanced Cosmetic Surgery Package",
        "country": "South Korea",
        "duration_days": 21,
        "price_range": (5000, 20000),
        "includes": [
            "consultation", "surgery", "post_op_care",
            "luxury_recovery_suite", "translation_services",
            "rehabilitation_sessions", "follow_up_appointments"
        ],
        "recovery_days": 60
    },
    "orthopedic_replacement_singapore": {
        "name": "Joint Replacement Excellence Package",
        "country": "Singapore",
        "duration_days": 28,
        "price_range": (15000, 35000),
        "includes": [
            "pre_op_assessment", "joint_replacement_surgery",
            "physiotherapy_program", "private_recovery_room",
            "personal_nurse", "airport_transfers", "medication_management"
        ],
        "recovery_days": 120
    },
    "cardiac_screening_germany": {
        "name": "Comprehensive Cardiac Health Screening",
        "country": "Germany",
        "duration_days": 7,
        "price_range": (5000, 12000),
        "includes": [
            "full_cardiac_workup", "mri_cardiac", "stress_test",
            "consultation_with_cardiologist", "nutrition_plan",
            "luxury_hotel_accommodation", "ground_transportation"
        ],
        "recovery_days": 7
    },
    "fertility_treatment_india": {
        "name": "IVF Fertility Treatment Package",
        "country": "India",
        "duration_days": 30,
        "price_range": (3000, 8000),
        "includes": [
            "initial_consultation", "hormonal_treatment",
            "egg_retrieval", "embryo_transfer", "medications",
            "accommodation", "local_transportation", "follow_up_scans"
        ],
        "recovery_days": 45
    },
    "wellness_screening_malaysia": {
        "name": "Executive Wellness Screening Package",
        "country": "Malaysia",
        "duration_days": 5,
        "price_range": (1500, 4000),
        "includes": [
            "full_body_screening", "blood_work_panel", "cardiac_assessment",
            "cancer_markers", "liver_kidney_function", "luxury_accommodation",
            "health_consultation_report"
        ],
        "recovery_days": 2
    },
    "spine_surgery_costa_rica": {
        "name": "Minimally Invasive Spine Surgery",
        "country": "Brazil",
        "duration_days": 21,
        "price_range": (8000, 20000),
        "includes": [
            "mri_assessment", "surgery", "post_op_physiotherapy",
            "recovery_suite", "translation_services",
            "medications", "follow_up_imaging"
        ],
        "recovery_days": 90
    },
    "eye_lasik_japan": {
        "name": "Advanced LASIK Vision Correction",
        "country": "Japan",
        "duration_days": 7,
        "price_range": (3000, 6000),
        "includes": [
            "comprehensive_eye_exam", "lasik_surgery",
            "post_op_medications", "follow_up_visits",
            "hotel_accommodation", "airport_transfers"
        ],
        "recovery_days": 30
    },
    "stem_cell_therapy_uae": {
        "name": "Regenerative Stem Cell Therapy",
        "country": "UAE",
        "duration_days": 14,
        "price_range": (10000, 30000),
        "includes": [
            "initial_assessment", "stem_cell_treatment",
            "post_treatment_monitoring", "luxury_recovery_suite",
            "personal_medical_coordinator", "local_transportation"
        ],
        "recovery_days": 60
    },
    "weight_loss_surgery_turkey": {
        "name": "Gastric Sleeve Surgery Package",
        "country": "Portugal",
        "duration_days": 18,
        "price_range": (4000, 10000),
        "includes": [
            "pre_op_assessment", "gastric_sleeve_surgery",
            "post_op_care", "dietitian_consultation",
            "compression_garments", "accommodation",
            "airport_transfers", "follow_up_consultations"
        ],
        "recovery_days": 60
    }
}


# =============================================================================
# SUSTAINABILITY METRICS
# =============================================================================

SUSTAINABILITY_METRICS = {
    "carbon_footprint": {
        "name": "Total Carbon Emissions per Guest Night",
        "unit": "kg_CO2e",
        "target": 15.0,
        "description": "Total greenhouse gas emissions measured in CO2 equivalents per occupied guest night across all property operations."
    },
    "water_usage": {
        "name": "Water Consumption per Guest Night",
        "unit": "liters",
        "target": 300.0,
        "description": "Total fresh water consumption including rooms, F&B, laundry, and landscaping per occupied guest night."
    },
    "waste_diversion": {
        "name": "Waste Diversion Rate",
        "unit": "percentage",
        "target": 85.0,
        "description": "Percentage of total waste diverted from landfill through recycling, composting, and donation programs."
    },
    "energy_efficiency": {
        "name": "Energy Consumption Intensity",
        "unit": "kWh_per_sqm",
        "target": 120.0,
        "description": "Total energy consumption per square meter of gross floor area across all building systems."
    },
    "food_waste": {
        "name": "Food Waste per Cover Served",
        "unit": "grams",
        "target": 150.0,
        "description": "Average food waste generated per meal cover served in restaurants, banquets, and room service operations."
    },
    "renewable_energy": {
        "name": "Renewable Energy Percentage",
        "unit": "percentage",
        "target": 50.0,
        "description": "Percentage of total energy consumption sourced from on-site or contracted renewable energy installations."
    },
    "local_sourcing": {
        "name": "Local Sourcing Ratio",
        "unit": "percentage",
        "target": 70.0,
        "description": "Percentage of procurement spend directed to suppliers within 150km radius of the property."
    },
    "community_investment": {
        "name": "Community Investment per Revenue",
        "unit": "percentage_of_revenue",
        "target": 2.0,
        "description": "Percentage of gross revenue invested in local community development, education, and social programs."
    },
    "chemical_reduction": {
        "name": "Chemical Product Reduction",
        "unit": "percentage",
        "target": 60.0,
        "description": "Percentage reduction in harsh chemical product usage compared to conventional baseline through green product substitution."
    },
    "green_certification": {
        "name": "Green Certification Coverage",
        "unit": "percentage",
        "target": 100.0,
        "description": "Percentage of owned and managed properties holding recognized sustainability certifications (LEED, Green Globe, EarthCheck)."
    }
}


# =============================================================================
# EMERGENCY PROTOCOLS
# =============================================================================

EMERGENCY_PROTOCOLS = {
    "fire_emergency": {
        "response_time_seconds": 60,
        "escalation_levels": [
            "floor_marshall", "duty_manager", "fire_safety_officer",
            "emergency_services", "general_manager"
        ],
        "required_actions": [
            "activate_fire_alarm", "initiate_evacuation_procedure",
            "notify_fire_department", "account_for_all_guests",
            "secure_gas_and_electrical_systems", "establish_assembly_points"
        ]
    },
    "medical_emergency": {
        "response_time_seconds": 30,
        "escalation_levels": [
            "first_aid_responder", "on_site_medical_staff",
            "ambulance_dispatch", "hospital_liason", "crisis_manager"
        ],
        "required_actions": [
            "assess_patient_condition", "administer_first_aid",
            "call_emergency_services", "clear_access_for_ambulance",
            "retrieve_medical_records_if_available", "notify_family_members"
        ]
    },
    "natural_disaster": {
        "response_time_seconds": 120,
        "escalation_levels": [
            "floor_marshall", "duty_manager", "emergency_coordinator",
            "corporate_crisis_team", "government_authorities"
        ],
        "required_actions": [
            "activate_early_warning_systems", "move_guests_to_safe_zones",
            "secure_essential_utilities", "inventory_critical_supplies",
            "establish_communications_protocols", "coordinate_with_local_authorities"
        ]
    },
    "security_threat": {
        "response_time_seconds": 15,
        "escalation_levels": [
            "front_desk", "security_team_lead", "general_manager",
            "law_enforcement", "corporate_security"
        ],
        "required_actions": [
            "activate_lockdown_procedure", "notify_law_enforcement",
            "sweep_public_areas", "secure_guest_data_systems",
            "coordinate_evacuation_if_needed", "manage_media_inquiries"
        ]
    },
    "data_breach": {
        "response_time_seconds": 300,
        "escalation_levels": [
            "it_security_team", "chief_information_officer",
            "legal_counsel", "data_protection_authority", "ceo"
        ],
        "required_actions": [
            "isolate_affected_systems", "preserve_evidence",
            "assess_breach_scope", "notify_affected_individuals",
            "engage_forensic_investigators", "file_regulatory_notifications"
        ]
    },
    "pandemic_response": {
        "response_time_seconds": 3600,
        "escalation_levels": [
            "health_safety_officer", "duty_manager",
            "corporate_health_team", "public_health_authorities", "ceo"
        ],
        "required_actions": [
            "activate_infection_control_protocols", "implement_guest_screening",
            "enhance_sanitation_procedures", "manage_guest_isolation_areas",
            "coordinate_with_health_authorities", "communicate_with_staff_and_guests"
        ]
    },
    "food_safety_incident": {
        "response_time_seconds": 120,
        "escalation_levels": [
            "executive_chef", "food_safety_manager",
            "duty_manager", "health_department", "legal_counsel"
        ],
        "required_actions": [
            "isolate_contaminated_products", "notify_health_authorities",
            "trace_affected_menus_and_suppliers", "provide_medical_assistance",
            "document_incident_thoroughly", "issue_guest_communications"
        ]
    },
    "power_outage": {
        "response_time_seconds": 90,
        "escalation_levels": [
            "engineering_team", "duty_manager",
            "utility_provider", "emergency_generator_team", "general_manager"
        ],
        "required_actions": [
            "activate_backup_generators", "ensure_elevator_safety",
            "provide_guest_flashlight_kits", "maintain_hvac_minimum",
            "secure_perimeter_lighting", "communicate_restoration_timeline"
        ]
    }
}


# =============================================================================
# LOYALTY TIERS GLOBAL
# =============================================================================

LOYALTY_TIERS_GLOBAL = {
    "bronze": {
        "points_required": 0,
        "benefits": [
            "late_checkout_subject_to_availability",
            "complimentary_wifi",
            "members_only_rates",
            "birthday_bonus_points",
            "mobile_app_check_in"
        ],
        "discount_pct": 5.0,
        "upgrade_bonus_pct": 10.0
    },
    "silver": {
        "points_required": 25000,
        "benefits": [
            "guaranteed_late_checkout",
            "room_upgrade_subject_to_availability",
            "welcome_amenity",
            "priority_customer_service",
            "early_check_in_subject_to_availability",
            "bonus_points_on_stays"
        ],
        "discount_pct": 10.0,
        "upgrade_bonus_pct": 25.0
    },
    "gold": {
        "points_required": 75000,
        "benefits": [
            "guaranteed_room_upgrade",
            "executive_lounge_access",
            "complimentary_breakfast",
            "guaranteed_early_check_in",
            "dedicated_reservation_line",
            "elite_night_credits",
            "partner_airline_mileage_transfers"
        ],
        "discount_pct": 20.0,
        "upgrade_bonus_pct": 50.0
    },
    "platinum": {
        "points_required": 150000,
        "benefits": [
            "suite_upgrade_on_arrival",
            "personal_concierge",
            "complimentary_premium_wifi",
            "annual_gift_choice",
            "exclusive_event_invitations",
            "guaranteed_availability",
            "milestone_rewards",
            "global_lounge_access"
        ],
        "discount_pct": 30.0,
        "upgrade_bonus_pct": 75.0
    },
    "diamond": {
        "points_required": 300000,
        "benefits": [
            "presidential_suite_upgrade_priority",
            "private_check_in_lounge",
            "comprehensive_complimentary_services",
            "annual_partner_benefits",
            "vip_event_access_worldwide",
            "dedicated_diamond_support_team",
            "customized_experience_planning",
            "lifetime_status_protection",
            "exclusive_diamond_only_properties"
        ],
        "discount_pct": 40.0,
        "upgrade_bonus_pct": 100.0
    }
}


# =============================================================================
# CUISINE TYPES GLOBAL
# =============================================================================

CUISINE_TYPES_GLOBAL = [
    {"cuisine": "japanese", "region": "east_asia"},
    {"cuisine": "italian", "region": "western_europe"},
    {"cuisine": "french", "region": "western_europe"},
    {"cuisine": "chinese_cantonese", "region": "east_asia"},
    {"cuisine": "thai", "region": "southeast_asia"},
    {"cuisine": "indian_north", "region": "south_asia"},
    {"cuisine": "mexican", "region": "latin_america"},
    {"cuisine": "korean", "region": "east_asia"},
    {"cuisine": "turkish", "region": "middle_eastern"},
    {"cuisine": "greek", "region": "western_europe"},
    {"cuisine": "spanish_tapas", "region": "western_europe"},
    {"cuisine": "vietnamese", "region": "southeast_asia"},
    {"cuisine": "brazilian", "region": "latin_america"},
    {"cuisine": "middle_eastern_lebanese", "region": "middle_eastern"},
    {"cuisine": "ethiopian", "region": "african"},
    {"cuisine": "peruvian", "region": "latin_america"},
    {"cuisine": "moroccan", "region": "african"},
    {"cuisine": "caribbean", "region": "latin_america"},
    {"cuisine": "australian_modern", "region": "oceania"},
    {"cuisine": "american_southern", "region": "north_america"}
]


# =============================================================================
# ROOM TYPES GLOBAL
# =============================================================================

ROOM_TYPES_GLOBAL = {
    "standard_single": {
        "base_amenities": [
            "single_bed", "work_desk", "smart_tv", "mini_fridge",
            "coffee_maker", "free_wifi", "in_room_safe"
        ],
        "size_sqm": (15, 22),
        "price_multiplier": 1.0
    },
    "standard_double": {
        "base_amenities": [
            "queen_bed", "work_desk", "smart_tv", "mini_fridge",
            "coffee_maker", "free_wifi", "in_room_safe", "iron_ironing_board"
        ],
        "size_sqm": (20, 30),
        "price_multiplier": 1.3
    },
    "deluxe_room": {
        "base_amenities": [
            "king_bed", "sitting_area", "smart_tv", "minibar",
            "premium_coffee_machine", "free_wifi", "in_room_safe",
            "bathrobe_slippers", "rainfall_shower"
        ],
        "size_sqm": (28, 40),
        "price_multiplier": 1.8
    },
    "junior_suite": {
        "base_amenities": [
            "king_bed", "separate_sitting_area", "smart_tv", "full_minibar",
            "premium_coffee_machine", "free_wifi", "in_room_safe",
            "bathrobe_slippers", "deep_soaking_tub", "walk_in_closet"
        ],
        "size_sqm": (35, 50),
        "price_multiplier": 2.5
    },
    "executive_suite": {
        "base_amenities": [
            "king_bed", "separate_living_room", "dining_area", "smart_tv",
            "full_minibar", "premium_coffee_machine", "free_wifi",
            "in_room_safe", "marble_bathroom", "private_balcony",
            "work_station", "lounge_access"
        ],
        "size_sqm": (50, 75),
        "price_multiplier": 4.0
    },
    "presidential_suite": {
        "base_amenities": [
            "master_bedroom", "living_room", "dining_room", "kitchenette",
            "piano", "private_terrace", "smart_tv_system", "full_minibar",
            "premium_wine_collection", "butler_service_access",
            "private_elevator_access", "marble_bathroom_with_jacuzzi",
            "art_collection", "home_theater"
        ],
        "size_sqm": (100, 200),
        "price_multiplier": 8.0
    },
    "family_room": {
        "base_amenities": [
            "king_bed", "twin_beds", "connecting_door", "smart_tv",
            "mini_fridge", "coffee_maker", "free_wifi", "in_room_safe",
            "child_proofing_kit", "baby_crib_available"
        ],
        "size_sqm": (30, 45),
        "price_multiplier": 2.0
    },
    "accessible_room": {
        "base_amenities": [
            "queen_bed", "roll_in_shower", "grab_bars", "lowered_countertops",
            "smart_tv", "free_wifi", "in_room_safe", "emergency_call_system",
            "wheelchair_accessible_minibar", "visual_fire_alarm"
        ],
        "size_sqm": (22, 35),
        "price_multiplier": 1.3
    },
    "overwater_bungalow": {
        "base_amenities": [
            "king_bed", "glass_floor_panel", "private_deck",
            "outdoor_rainfall_shower", "plunge_pool", "smart_tv",
            "full_minibar", "premium_coffee_machine", "free_wifi",
            "snorkeling_gear", "sunset_view", "outdoor_hammock"
        ],
        "size_sqm": (45, 80),
        "price_multiplier": 6.0
    },
    "penthouse_suite": {
        "base_amenities": [
            "master_bedroom", "guest_bedroom", "grand_living_room",
            "private_rooftop_terrace", "panoramic_city_view", "smart_tv_system",
            "full_kitchen", "premium_bar", "private_pool",
            "butler_service", "private_garage", "art_collection",
            "wine_cellar", "home_office"
        ],
        "size_sqm": (150, 350),
        "price_multiplier": 12.0
    }
}


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def generate_feature_id(vertical: str, service: str, feature: str, modifier: str = "") -> str:
    key = f"{vertical}:{service}:{feature}:{modifier}"
    return hashlib.md5(key.encode()).hexdigest()[:12]


def get_total_category_features() -> dict:
    return {cat: data["total_features"] for cat, data in GLOBAL_FEATURE_CATEGORIES.items()}


def get_all_segments() -> dict:
    result = {}
    for v, data in HOSPITALITY_VERTICALS.items():
        result[v] = data["segments"]
    for v, data in HEALTHCARE_VERTICALS.items():
        result[v] = data["segments"]
    return result


def count_total_segments() -> int:
    total = 0
    for data in HOSPITALITY_VERTICALS.values():
        total += len(data["segments"])
    for data in HEALTHCARE_VERTICALS.values():
        total += len(data["segments"])
    return total


def count_total_base_features() -> int:
    total = 0
    for data in HOSPITALITY_VERTICALS.values():
        total += len(data["features"])
    for data in HEALTHCARE_VERTICALS.values():
        total += len(data["features"])
    return total
