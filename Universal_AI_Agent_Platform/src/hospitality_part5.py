# API ROUTER

router = APIRouter(tags=["hospitality"])

guest_engine = GuestExperienceEngine()
revenue_engine = RevenueEngine()
operations_engine = OperationsEngine()
staff_engine = StaffEngine()
facilities_engine = FacilitiesEngine()
marketing_engine = MarketingEngine()
analytics_engine = AnalyticsEngine()
orchestrator = HospitalityOrchestrator()
rag_engine = HospitalityRAGEngine()

@router.get("/health")
async def hospitality_health():
    stats = rag_engine.get_corpus_stats()
    return {
        "status": "healthy",
        "service": "Hospitality AI Platform",
        "version": "3.0.0",
        "engines": [
            "GuestExperience (booking, sentiment, NLU request routing, personalization)",
            "Revenue (dynamic pricing, demand forecasting, upselling, channel optimization)",
            "Operations (housekeeping optimization, task prioritization, food safety)",
            "Staff (scheduling, performance scoring, training recommendations)",
            "Facilities (maintenance scheduling, energy optimization)",
            "Marketing (campaign optimization, guest segmentation)",
            "Analytics (KPI dashboards, benchmarking)",
            "Multi-Agent Orchestrator (intent routing, parallel execution)",
            "RAG-like Retrieval (TF-IDF knowledge retrieval)",
            "Semantic Search (cosine similarity over hospitality corpus)",
        ],
        "knowledge_base": {
            "total_documents": stats["total_documents"],
            "categories": stats["categories"],
        },
        "engines_count": 7,
        "endpoints_count": 27,
        "timestamp": datetime.now().isoformat(),
    }

@router.post("/booking")
async def process_booking(request: BookingRequest):
    result = guest_engine.process_booking(request)
    return {"status": "success", "service": "hospitality-booking", "booking": result}

@router.post("/guest-request")
async def classify_guest_request(request: GuestRequest):
    result = guest_engine.classify_request(request)
    return {"status": "success", "service": "hospitality-guest-request", "classification": result}

@router.post("/sentiment")
async def analyze_sentiment(request: SentimentRequest):
    result = guest_engine.analyze_sentiment(request)
    return {"status": "success", "service": "hospitality-sentiment", "analysis": result}

@router.get("/upgrade-probability")
async def upgrade_probability(guest_id: str = "GUEST-001", current_room: str = "standard", loyalty_tier: str = "bronze"):
    result = guest_engine.get_upgrade_probability(guest_id, current_room, loyalty_tier)
    return {"status": "success", "service": "hospitality-upgrade", "upgrade": result}

@router.post("/pricing")
async def dynamic_pricing(request: PricingRequest):
    result = revenue_engine.calculate_dynamic_pricing(request)
    return {"status": "success", "service": "hospitality-pricing", "pricing": result}

@router.post("/demand-forecast")
async def demand_forecast(request: DemandForecastRequest):
    result = revenue_engine.forecast_demand(request)
    return {"status": "success", "service": "hospitality-forecast", "forecast": result}

@router.post("/upsell")
async def generate_upsell(request: UpsellRequest):
    result = revenue_engine.generate_upsell(request)
    return {"status": "success", "service": "hospitality-upsell", "upsell": result}

@router.post("/channel-optimization")
async def channel_optimization(market_data: Dict[str, Any] = {"total_revenue": 100000, "send_volume": 10000}):
    result = revenue_engine.optimize_channel_mix(market_data)
    return {"status": "success", "service": "hospitality-channel", "optimization": result}

@router.post("/housekeeping")
async def optimize_housekeeping(request: HousekeepingRequest):
    result = operations_engine.optimize_housekeeping(request)
    return {"status": "success", "service": "hospitality-housekeeping", "schedule": result}

@router.post("/task-priority")
async def prioritize_tasks(request: TaskPriorityRequest):
    result = operations_engine.prioritize_tasks(request)
    return {"status": "success", "service": "hospitality-task-priority", "tasks": result}

@router.post("/food-safety")
async def check_food_safety(items: List[Dict[str, Any]] = [{"name": "Grilled Salmon", "temperature_c": 62, "hours_outside_fridge": 1, "type": "perishable"}, {"name": "Ice Cream", "temperature_c": -20, "type": "frozen"}]):
    result = operations_engine.check_food_safety(items)
    return {"status": "success", "service": "hospitality-food-safety", "safety": result}

@router.post("/staff-schedule")
async def optimize_staff_schedule(request: SchedulingRequest):
    result = staff_engine.optimize_schedule(request)
    return {"status": "success", "service": "hospitality-staff-schedule", "schedule": result}

@router.post("/staff-performance")
async def staff_performance(request: PerformanceRequest):
    result = staff_engine.score_performance(request)
    return {"status": "success", "service": "hospitality-staff-performance", "performance": result}

@router.post("/staff-training")
async def staff_training(department: str = "front_desk", performance_gap: float = 15.0):
    result = staff_engine.recommend_training(department, performance_gap)
    return {"status": "success", "service": "hospitality-staff-training", "training": result}

@router.post("/maintenance")
async def schedule_maintenance(request: MaintenanceRequest):
    result = facilities_engine.schedule_maintenance(request)
    return {"status": "success", "service": "hospitality-maintenance", "maintenance": result}

@router.post("/energy")
async def optimize_energy(request: EnergyRequest):
    result = facilities_engine.optimize_energy(request)
    return {"status": "success", "service": "hospitality-energy", "energy": result}

@router.post("/campaign")
async def optimize_campaign(request: CampaignRequest):
    result = marketing_engine.optimize_campaign(request)
    return {"status": "success", "service": "hospitality-campaign", "campaign": result}

@router.post("/guest-segmentation")
async def segment_guests(guest_data: List[Dict[str, Any]] = [{"guest_id": "G-001", "total_stays": 25, "total_spend": 15000, "days_since_last_stay": 30}, {"guest_id": "G-002", "total_stays": 3, "total_spend": 800, "days_since_last_stay": 200}, {"guest_id": "G-003", "total_stays": 10, "total_spend": 5000, "days_since_last_stay": 60}]):
    result = marketing_engine.segment_guests(guest_data)
    return {"status": "success", "service": "hospitality-segmentation", "segmentation": result}

@router.post("/kpis")
async def compute_kpis(request: KPIRequest):
    result = analytics_engine.compute_kpis(request)
    return {"status": "success", "service": "hospitality-kpis", "kpis": result}

@router.post("/benchmark")
async def benchmark_property(property_data: Dict[str, Any] = {"segment": "upper_midscale", "occupancy_pct": 75, "adr": 210, "revpar": 157.5, "satisfaction_score": 4.3, "nps": 40}):
    result = analytics_engine.benchmark(property_data)
    return {"status": "success", "service": "hospitality-benchmark", "benchmark": result}

@router.post("/agent/route")
async def agent_route(request: MultiAgentRequest):
    result = orchestrator.route_request(request)
    return {"status": "success", "service": "hospitality-multi-agent", "routing": result}

@router.get("/agent/history")
async def agent_history(thread_id: str):
    history = orchestrator.get_conversation_history(thread_id)
    return {"status": "success", "service": "hospitality-agent-history", "thread_id": thread_id, "history": history, "message_count": len(history)}

@router.post("/rag/query")
async def rag_query(request: RAGQueryRequest):
    result = rag_engine.query(request.query, request.collection, request.top_k)
    return {"status": "success", "service": "hospitality-rag", "rag": result}

@router.post("/semantic-search")
async def semantic_search(request: SemanticSearchRequest):
    result = rag_engine.semantic_search(request.query, request.category, request.top_k)
    return {"status": "success", "service": "hospitality-semantic", "search": result}

@router.get("/categories")
async def list_categories():
    return {
        "status": "success",
        "categories": {
            "guest_experience": len(GUEST_EXPERIENCE_CATEGORIES),
            "operations": len(OPERATIONS_CATEGORIES),
            "revenue": len(REVENUE_CATEGORIES),
            "staff": len(STAFF_CATEGORIES),
            "facilities": len(FACILITIES_CATEGORIES),
            "analytics": len(ANALYTICS_CATEGORIES),
            "room_types": len(ROOM_TYPES),
            "loyalty_tiers": len(LOYALTY_TIERS),
            "training_modules": len(TRAINING_MODULES),
            "maintenance_schedules": len(MAINTENANCE_SCHEDULES),
            "marketing_channels": len(MARKETING_CHANNELS),
            "event_types": len(EVENT_TYPES),
            "cuisine_types": len(CUISINE_TYPES),
            "wellness_services": len(WELLNESS_SERVICES),
            "property_amenities": len(PROPERTY_AMENITIES),
            "sla_definitions": len(SERVICE_LEVEL_AGREEMENTS),
            "competitor_metrics": len(COMPETITOR_METRICS),
        },
        "total": len(GUEST_EXPERIENCE_CATEGORIES) + len(OPERATIONS_CATEGORIES) + len(REVENUE_CATEGORIES) + len(STAFF_CATEGORIES) + len(FACILITIES_CATEGORIES) + len(ANALYTICS_CATEGORIES) + len(ROOM_TYPES) + len(LOYALTY_TIERS) + len(TRAINING_MODULES) + len(MAINTENANCE_SCHEDULES) + len(MARKETING_CHANNELS) + len(EVENT_TYPES) + len(CUISINE_TYPES) + len(WELLNESS_SERVICES) + len(PROPERTY_AMENITIES) + len(SERVICE_LEVEL_AGREEMENTS) + len(COMPETITOR_METRICS),
        "rag_documents": rag_engine.get_corpus_stats()["total_documents"],
        "timestamp": datetime.now().isoformat(),
    }

@router.post("/comprehensive-property-analysis")
async def comprehensive_property_analysis(request: ComprehensivePropertyRequest):
    start = time.time()
    pricing_result = revenue_engine.calculate_dynamic_pricing(PricingRequest(room_type="deluxe", check_in="2026-08-01", check_out="2026-08-03", occupancy_pct=request.current_occupancy_pct, length_of_stay=2))
    forecast_result = revenue_engine.forecast_demand(DemandForecastRequest(dates=["2026-08-01", "2026-08-02", "2026-08-03"], historical_occupancy=[request.current_occupancy_pct]))
    kpi_result = analytics_engine.compute_kpis(KPIRequest(period_days=30))
    bench_result = analytics_engine.benchmark({"segment": "upper_midscale", "occupancy_pct": request.current_occupancy_pct, "adr": request.adr, "revpar": round(request.current_occupancy_pct / 100 * request.adr, 2), "satisfaction_score": 4.2, "nps": 35})
    energy_result = facilities_engine.optimize_energy(EnergyRequest(property_size_sqft=request.rooms * 400, rooms=request.rooms, current_occupancy_pct=request.current_occupancy_pct, month=request.month))
    schedule_result = staff_engine.optimize_schedule(SchedulingRequest(staff_count=request.staff_count, forecast_occupancy=request.current_occupancy_pct))
    sentiment_result = None
    if request.recent_reviews:
        pos = 0
        neg = 0
        for review in request.recent_reviews:
            sr = guest_engine.analyze_sentiment(SentimentRequest(review_text=review))
            if sr["sentiment"]["label"] == "positive":
                pos += 1
            elif sr["sentiment"]["label"] == "negative":
                neg += 1
        sentiment_result = {"reviews_analyzed": len(request.recent_reviews), "positive": pos, "negative": neg, "neutral": len(request.recent_reviews) - pos - neg}
    ms = round((time.time() - start) * 1000, 2)
    return {
        "status": "success",
        "service": "hospitality-comprehensive-analysis",
        "property_name": request.property_name,
        "analysis": {
            "pricing": pricing_result,
            "demand_forecast": forecast_result,
            "kpis": kpi_result,
            "benchmark": bench_result,
            "energy": energy_result,
            "staff_schedule": schedule_result,
            "sentiment_summary": sentiment_result,
        },
        "processing_time_ms": ms,
        "timestamp": datetime.now().isoformat(),
    }
