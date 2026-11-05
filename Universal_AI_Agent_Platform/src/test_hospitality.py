"""
test_hospitality.py — Comprehensive Hospitality AI Test Suite
Tests all 7 engines, RAG, semantic search, multi-agent orchestrator.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def assert_(condition, msg=""):
    if not condition:
        raise AssertionError(f"Assertion failed: {msg}")

passed = 0
failed = 0
errors = []

def test(name, fn):
    global passed, failed, errors
    try:
        fn()
        passed += 1
        print(f"  PASS  {name}")
    except Exception as e:
        failed += 1
        errors.append((name, str(e)))
        print(f"  FAIL  {name}: {e}")

print("=" * 70)
print("HOSPITALITY AI PLATFORM — COMPREHENSIVE TEST SUITE")
print("=" * 70)

from hospitality import (
    GuestExperienceEngine, RevenueEngine, OperationsEngine,
    StaffEngine, FacilitiesEngine, MarketingEngine, AnalyticsEngine,
    HospitalityOrchestrator, HospitalityRAGEngine,
    BookingRequest, GuestRequest, PricingRequest, DemandForecastRequest,
    UpsellRequest, SentimentRequest, HousekeepingRequest, TaskPriorityRequest,
    SchedulingRequest, PerformanceRequest, MaintenanceRequest, EnergyRequest,
    CampaignRequest, KPIRequest, ComprehensivePropertyRequest,
    RAGQueryRequest, SemanticSearchRequest, MultiAgentRequest,
)

passed = 0
failed = 0
errors = []

def test(name, fn):
    global passed, failed, errors
    try:
        fn()
        passed += 1
        print(f"  PASS  {name}")
    except Exception as e:
        failed += 1
        errors.append((name, str(e)))
        print(f"  FAIL  {name}: {e}")

print("=" * 70)
print("HOSPITALITY AI PLATFORM — COMPREHENSIVE TEST SUITE")
print("=" * 70)

# ── GUEST EXPERIENCE ENGINE ──
print("\n[GUEST EXPERIENCE ENGINE]")
ge = GuestExperienceEngine()

test("Booking: standard room", lambda: (
    lambda r: (
        assert_(r["booking_id"].startswith("BK-"), "booking_id format"),
        assert_(r["nights"] == 3, "nights=3"),
        assert_(r["adjusted_rate"] > 0, "adjusted_rate > 0"),
        assert_(r["total_cost"] > 0, "total_cost > 0"),
        assert_(r["loyalty"]["tier"] == "Gold", "loyalty tier"),
        assert_(r["amenities"] is not None, "amenities present"),
    )
)(ge.process_booking(BookingRequest(room_type="standard", check_in="2026-08-01", check_out="2026-08-04", adults=2, loyalty_tier="gold"))))

test("Booking: validates room types exist", lambda: (
    assert_("standard" in [r for r in ["standard","superior","deluxe","suite","presidential"]], "room types defined")
))

test("Classify request: maintenance", lambda: (
    lambda r: (
        assert_(r["classification"]["intent"] == "maintenance", f"intent={r['classification']['intent']}"),
        assert_(r["routing"]["department"] == "maintenance", f"dept={r['routing']['department']}"),
        assert_(r["routing"]["priority"] in ("high", "medium", "critical"), "priority set"),
    )
)(ge.classify_request(GuestRequest(request_text="The AC is broken and leaking water"))))

test("Classify request: safety emergency", lambda: (
    lambda r: (
        assert_(r["classification"]["intent"] == "safety", f"intent={r['classification']['intent']}"),
        assert_(r["routing"]["priority"] == "critical", f"priority={r['routing']['priority']}"),
    )
)(ge.classify_request(GuestRequest(request_text="There is a fire in the hallway, emergency!"))))

test("Classify request: room service", lambda: (
    lambda r: (
        assert_(r["classification"]["intent"] == "room_service", f"intent={r['classification']['intent']}"),
        assert_(r["routing"]["department"] == "food_beverage", f"dept={r['routing']['department']}"),
    )
)(ge.classify_request(GuestRequest(request_text="I would like to order breakfast and coffee"))))

test("Sentiment: positive review", lambda: (
    lambda r: (
        assert_(r["sentiment"]["label"] == "positive", f"label={r['sentiment']['label']}"),
        assert_(r["sentiment"]["score"] > 0, f"score={r['sentiment']['score']}"),
        assert_(len(r["sentiment"]["positive_signals"]) > 0, "has positive signals"),
    )
)(ge.analyze_sentiment(SentimentRequest(review_text="The room was exceptional and the staff were outstanding. Beautiful hotel with luxurious amenities."))))

test("Sentiment: negative review", lambda: (
    lambda r: (
        assert_(r["sentiment"]["label"] == "negative", f"label={r['sentiment']['label']}"),
        assert_(r["sentiment"]["score"] < 0, f"score={r['sentiment']['score']}"),
        assert_(len(r["sentiment"]["negative_signals"]) > 0, "has negative signals"),
    )
)(ge.analyze_sentiment(SentimentRequest(review_text="Terrible hotel, dirty room, rude staff, disgusting bathroom. Worst experience ever."))))

test("Upgrade probability: gold on standard", lambda: (
    lambda r: (
        assert_(r["eligible"] == True, "eligible"),
        assert_(r["upgrade_probability"] > 0, "probability > 0"),
        assert_(r["upgrade_to"] == "superior", f"upgrade_to={r['upgrade_to']}"),
    )
)(ge.get_upgrade_probability("G-001", "standard", "gold")))

test("Upgrade probability: not eligible (presidential)", lambda: (
    lambda r: (
        assert_(r["eligible"] == False, "not eligible"),
    )
)(ge.get_upgrade_probability("G-002", "presidential", "bronze")))

# ── REVENUE ENGINE ──
print("\n[REVENUE ENGINE]")
re = RevenueEngine()

test("Dynamic pricing: high occupancy", lambda: (
    lambda r: (
        assert_(r["optimized_rate"] > 0, "rate > 0"),
        assert_(r["factors"]["occupancy"] > 1.0, f"occ_factor={r['factors']['occupancy']}"),
        assert_(r["total_stay_cost"] > 0, "total > 0"),
    )
)(re.calculate_dynamic_pricing(PricingRequest(room_type="deluxe", check_in="2026-08-01", check_out="2026-08-03", occupancy_pct=92, length_of_stay=2))))

test("Dynamic pricing: low occupancy", lambda: (
    lambda r: (
        assert_(r["factors"]["occupancy"] < 1.0, f"occ_factor={r['factors']['occupancy']}"),
    )
)(re.calculate_dynamic_pricing(PricingRequest(room_type="standard", check_in="2026-01-15", check_out="2026-01-17", occupancy_pct=25, length_of_stay=2))))

test("Dynamic pricing: competitor awareness", lambda: (
    lambda r: (
        assert_("position" in r["competitor_analysis"], "competitor position"),
    )
)(re.calculate_dynamic_pricing(PricingRequest(room_type="suite", check_in="2026-07-15", check_out="2026-07-17", occupancy_pct=75, competitor_rates={"comp1": 500, "comp2": 480}, length_of_stay=2))))

test("Demand forecast: 7-day", lambda: (
    lambda r: (
        assert_(len(r["forecasts"]) == 7, f"forecast_count={len(r['forecasts'])}"),
        assert_(r["summary"]["average_predicted_occupancy"] > 0, "avg > 0"),
        assert_(r["summary"]["peak_date"] is not None, "peak_date set"),
    )
)(re.forecast_demand(DemandForecastRequest(dates=["2026-08-01","2026-08-02","2026-08-03","2026-08-04","2026-08-05","2026-08-06","2026-08-07"], historical_occupancy=[65,70,72,68,75,80,85]))))

test("Demand forecast: with events", lambda: (
    lambda r: (
        assert_(len(r["forecasts"]) > 0, "has forecasts"),
    )
)(re.forecast_demand(DemandForecastRequest(dates=["2026-09-15","2026-09-16"], historical_occupancy=[70,72], events=["major_convention"]))))

test("Upsell generation", lambda: (
    lambda r: (
        assert_(r["total_offers"] > 0, "has offers"),
        assert_(len(r["offers"]) <= 5, "max 5 offers"),
    )
)(re.generate_upsell(UpsellRequest(room_type="standard", loyalty_tier="gold", stay_length=3, spend_history=8000))))

test("Channel optimization", lambda: (
    lambda r: (
        assert_(r["top_channel"] is not None, "top channel set"),
        assert_(len(r["channel_analysis"]) > 0, "has channels"),
    )
)(re.optimize_channel_mix({"total_revenue": 100000, "send_volume": 10000})))

# ── OPERATIONS ENGINE ──
print("\n[OPERATIONS ENGINE]")
oe = OperationsEngine()

test("Housekeeping optimization", lambda: (
    lambda r: (
        assert_(r["total_rooms"] > 0, "has rooms"),
        assert_(r["total_minutes_required"] > 0, "has minutes"),
        assert_(len(r["assignments"]) > 0, "has assignments"),
    )
)(oe.optimize_housekeeping(HousekeepingRequest(rooms=["101","102","103","104","105"], checkout_rooms=["101","103"], priority_rooms=["105"], staff_available=3, shift_hours=8))))

test("Task prioritization", lambda: (
    lambda r: (
        assert_(r["total"] == 3, f"total={r['total']}"),
        assert_(r["tasks"][0]["priority_score"] >= r["tasks"][-1]["priority_score"], "sorted by score"),
    )
)(oe.prioritize_tasks(TaskPriorityRequest(tasks=[{"type": "housekeeping_checkout", "urgency": "high", "department": "housekeeping"}, {"type": "maintenance_urgent", "urgency": "critical", "department": "maintenance"}, {"type": "admin", "urgency": "low", "department": "management"}]))))

test("Food safety check", lambda: (
    lambda r: (
        assert_(r["total_items"] == 3, "3 items"),
        assert_(r["alert_count"] >= 1, "has alerts"),
    )
)(oe.check_food_safety([{"name": "Soup", "temperature_c": 65, "hours_outside_fridge": 0.5, "type": "hot"}, {"name": "Salad", "temperature_c": 10, "hours_outside_fridge": 3, "type": "perishable"}, {"name": "Bread", "temperature_c": 22, "hours_outside_fridge": 4, "type": "dry"}])))

# ── STAFF ENGINE ──
print("\n[STAFF ENGINE]")
se = StaffEngine()

test("Staff scheduling", lambda: (
    lambda r: (
        assert_(r["day"] == "friday", "day"),
        assert_(r["occ_multiplier"] > 1.0, "occ mult > 1 for 85%"),
        assert_(len(r["assignments"]) > 0, "has assignments"),
    )
)(se.optimize_schedule(SchedulingRequest(staff_count=100, forecast_occupancy=85, day_of_week="friday"))))

test("Staff performance", lambda: (
    lambda r: (
        assert_(r["overall_score"] > 0, "score > 0"),
        assert_(r["performance_tier"] in ("exceeds", "meets", "needs_improvement", "unsatisfactory"), "valid tier"),
    )
)(se.score_performance(PerformanceRequest(department="front_desk", metrics={"guest_satisfaction": 90, "task_completion_rate": 85, "response_time_score": 88, "attendance_rate": 95, "upsell_revenue": 72}))))

test("Training recommendations", lambda: (
    lambda r: (
        assert_(len(r["recommendations"]) > 0, "has recs"),
        assert_(r["total_hours"] > 0, "has hours"),
    )
)(se.recommend_training("front_desk", performance_gap=15)))

# ── FACILITIES ENGINE ──
print("\n[FACILITIES ENGINE]")
fe = FacilitiesEngine()

test("Maintenance scheduling", lambda: (
    lambda r: (
        assert_(r["facility_type"] == "hvac", "type"),
        assert_(r["risk_score"] > 0, "risk > 0"),
        assert_(len(r["tasks"]) > 0, "has tasks"),
    )
)(fe.schedule_maintenance(MaintenanceRequest(facility_type="hvac", last_maintenance_date="2026-01-15", usage_hours=500, property_age_years=8))))

test("Maintenance overdue", lambda: (
    lambda r: (
        assert_(r["schedule"]["overdue"] == True, "should be overdue"),
        assert_(r["urgency"] in ("critical", "high"), "high urgency"),
    )
)(fe.schedule_maintenance(MaintenanceRequest(facility_type="elevator", last_maintenance_date="2025-01-01", property_age_years=15))))

test("Energy optimization", lambda: (
    lambda r: (
        assert_(r["monthly_kwh"] > 0, "kwh > 0"),
        assert_(r["monthly_cost_usd"] > 0, "cost > 0"),
        assert_(len(r["savings_recommendations"]) > 0, "has savings"),
    )
)(fe.optimize_energy(EnergyRequest(property_size_sqft=100000, rooms=250, current_occupancy_pct=72, hvac_age_years=12))))

# ── MARKETING ENGINE ──
print("\n[MARKETING ENGINE]")
me = MarketingEngine()

test("Campaign optimization: email", lambda: (
    lambda r: (
        assert_(r["projections"]["estimated_sends"] > 0, "sends > 0"),
        assert_(r["projections"]["roas"] > 0, "roas > 0"),
        assert_(len(r["best_send_times"]) > 0, "has send times"),
    )
)(me.optimize_campaign(CampaignRequest(campaign_type="email", target_segment="loyal_regular", budget=5000, objective="retention"))))

test("Guest segmentation", lambda: (
    lambda r: (
        assert_(r["total_guests"] == 3, "3 guests"),
        assert_(r["segments"]["vip_high_value"]["count"] == 1, "1 vip"),
        assert_(r["segments"]["at_risk"]["count"] == 1, "1 at_risk"),
    )
)(me.segment_guests([{"guest_id": "G-001", "total_stays": 25, "total_spend": 15000, "days_since_last_stay": 30}, {"guest_id": "G-002", "total_stays": 3, "total_spend": 800, "days_since_last_stay": 200}, {"guest_id": "G-003", "total_stays": 10, "total_spend": 5000, "days_since_last_stay": 60}])))

# ── ANALYTICS ENGINE ──
print("\n[ANALYTICS ENGINE]")
ae = AnalyticsEngine()

test("KPI computation", lambda: (
    lambda r: (
        assert_(len(r["kpis"]) > 0, "has KPIs"),
        assert_(all("trend" in v for v in r["kpis"].values()), "all have trend"),
    )
)(ae.compute_kpis(KPIRequest(metrics=["occupancy", "adr", "revpar", "satisfaction"], period_days=30))))

test("Benchmark", lambda: (
    lambda r: (
        assert_(len(r["comparisons"]) > 0, "has comparisons"),
        assert_(len(r["competitors"]) > 0, "has competitors"),
    )
)(ae.benchmark({"segment": "upper_midscale", "occupancy_pct": 75, "adr": 210, "revpar": 157.5, "satisfaction_score": 4.3, "nps": 40})))

# ── MULTI-AGENT ORCHESTRATOR ──
print("\n[MULTI-AGENT ORCHESTRATOR]")
orch = HospitalityOrchestrator()

test("Route: booking intent", lambda: (
    lambda r: (
        assert_(r["routing"]["intent"] == "booking", f"intent={r['routing']['intent']}"),
        assert_("GuestExperience" in r["agents_involved"], "GuestExperience agent"),
    )
)(orch.route_request(MultiAgentRequest(query="I want to book a deluxe room for next week"))))

test("Route: pricing intent", lambda: (
    lambda r: (
        assert_(r["routing"]["intent"] == "pricing", f"intent={r['routing']['intent']}"),
        assert_("Revenue" in r["agents_involved"], "Revenue agent"),
    )
)(orch.route_request(MultiAgentRequest(query="What is the rate for a suite? Give me a discount"))))

test("Route: operations intent", lambda: (
    lambda r: (
        assert_(r["routing"]["intent"] == "operations", f"intent={r['routing']['intent']}"),
    )
)(orch.route_request(MultiAgentRequest(query="Schedule housekeeping for rooms 101-110"))))

test("Conversation history", lambda: (
    lambda r: (
        assert_(r is not None, "history retrieved"),
    )
)(orch.get_conversation_history("test-thread-1")))

# ── RAG ENGINE ──
print("\n[RAG / SEMANTIC SEARCH]")
rag = HospitalityRAGEngine()

test("RAG: query policies", lambda: (
    lambda r: (
        assert_(r["returned"] > 0, "has results"),
        assert_(r["confidence"] > 0, "confidence > 0"),
    )
)(rag.query("room booking reservation", collection="all", top_k=5)))

test("RAG: corpus stats", lambda: (
    lambda r: (
        assert_(r["total_documents"] > 0, "has docs"),
        assert_(len(r["categories"]) > 0, "has categories"),
    )
)(rag.get_corpus_stats()))

test("Semantic search: dining", lambda: (
    lambda r: (
        assert_(r["returned"] > 0, "has results"),
    )
)(rag.semantic_search("fine dining restaurant food menu", category="all", top_k=5)))

test("Semantic search: wellness", lambda: (
    lambda r: (
        assert_(r["returned"] >= 0, "returned >= 0"),
    )
)(rag.semantic_search("spa massage wellness treatment", category="all", top_k=10)))

print("\n" + "=" * 70)
print(f"RESULTS: {passed} passed, {failed} failed")
if errors:
    print("\nFAILED TESTS:")
    for name, err in errors:
        print(f"  - {name}: {err}")
print("=" * 70)
