# ENGINE 4: STAFF

class StaffEngine:
    def optimize_schedule(self, request: SchedulingRequest) -> Dict[str, Any]:
        start = time.time()
        dept_dist = {"front_desk": 0.15, "housekeeping": 0.35, "food_beverage": 0.30, "maintenance": 0.10, "management": 0.10}
        occ_mult = 1.0 + (request.forecast_occupancy - 70) / 100
        dow_mult = {"monday": 0.9, "tuesday": 0.9, "wednesday": 0.95, "thursday": 1.0, "friday": 1.15, "saturday": 1.25, "sunday": 1.0}.get(request.day_of_week.lower(), 1.0)
        assignments = {}
        for dept in request.departments:
            pct = dept_dist.get(dept, 0.2)
            count = max(1, round(request.staff_count * pct * occ_mult * dow_mult))
            shifts = {"morning": max(1, round(count * 0.4)), "afternoon": max(1, round(count * 0.35)), "night": max(1, round(count * 0.25))}
            assignments[dept] = {"headcount": count, "shifts": shifts}
        ms = round((time.time() - start) * 1000, 2)
        return {"day": request.day_of_week, "forecast_occupancy": request.forecast_occupancy, "total_staff": request.staff_count, "occ_multiplier": round(occ_mult, 2), "dow_multiplier": dow_mult, "assignments": assignments, "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

    def score_performance(self, request: PerformanceRequest) -> Dict[str, Any]:
        start = time.time()
        m = request.metrics or {}
        scores = {}
        weights = {"guest_satisfaction": 0.3, "task_completion_rate": 0.25, "response_time_score": 0.2, "attendance_rate": 0.15, "upsell_revenue": 0.10}
        for metric, weight in weights.items():
            val = m.get(metric, random.uniform(60, 95))
            scores[metric] = {"value": round(val, 1), "weight": weight, "weighted": round(val * weight, 2)}
        overall = sum(s["weighted"] for s in scores.values())
        tier = "exceeds" if overall >= 85 else ("meets" if overall >= 70 else ("needs_improvement" if overall >= 50 else "unsatisfactory"))
        ms = round((time.time() - start) * 1000, 2)
        return {"staff_id": request.staff_id or f"ST-{uuid.uuid4().hex[:6].upper()}", "department": request.department, "period_days": request.period_days, "metrics": scores, "overall_score": round(overall, 1), "performance_tier": tier, "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

    def recommend_training(self, department: str, performance_gap: float = 0.0) -> Dict[str, Any]:
        start = time.time()
        recs = []
        for mk, mv in TRAINING_MODULES.items():
            if mv["department"] == "all" or mv["department"] == department:
                priority = "high" if performance_gap > 20 else ("medium" if performance_gap > 10 else "low")
                recs.append({"module_id": mk, "name": mv["name"], "duration_hours": mv["duration_hours"], "difficulty": mv["difficulty"], "certification": mv["certification"], "priority": priority})
        ms = round((time.time() - start) * 1000, 2)
        return {"department": department, "recommendations": recs, "total_hours": sum(r["duration_hours"] for r in recs), "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

# ENGINE 5: FACILITIES

class FacilitiesEngine:
    def schedule_maintenance(self, request: MaintenanceRequest) -> Dict[str, Any]:
        start = time.time()
        sched = MAINTENANCE_SCHEDULES.get(request.facility_type)
        if not sched:
            raise HTTPException(status_code=400, detail=f"Unknown facility type: {request.facility_type}")
        days_since = 0
        if request.last_maintenance_date:
            try:
                last = datetime.strptime(request.last_maintenance_date, "%Y-%m-%d")
                days_since = (datetime.now() - last).days
            except ValueError:
                days_since = sched["interval_days"]
        overdue = days_since >= sched["interval_days"]
        urgency = "critical" if overdue and sched["priority"] == "critical" else ("high" if overdue else ("medium" if days_since >= sched["interval_days"] * 0.8 else "low"))
        age_factor = 1.0 + request.property_age_years * 0.05
        usage_factor = 1.0 + (request.usage_hours or 0) / 1000 * 0.1
        issue_factor = 1.0 + len(request.reported_issues) * 0.15
        risk_score = min(100, round((days_since / max(sched["interval_days"], 1)) * 50 * age_factor * usage_factor * issue_factor, 1))
        next_due = datetime.now() + timedelta(days=max(0, sched["interval_days"] - days_since)) if days_since < sched["interval_days"] else datetime.now()
        ms = round((time.time() - start) * 1000, 2)
        return {"facility_type": request.facility_type, "name": sched["name"], "schedule": {"interval_days": sched["interval_days"], "days_since_last": days_since, "overdue": overdue, "next_due": next_due.strftime("%Y-%m-%d")}, "urgency": urgency, "risk_score": risk_score, "estimated_duration_hours": sched["estimated_duration_hours"], "estimated_cost": round(sched["cost_estimate"] * age_factor, 2), "vendor_required": sched["vendor_required"], "tasks": sched["tasks"], "reported_issues": request.reported_issues, "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

    def optimize_energy(self, request: EnergyRequest) -> Dict[str, Any]:
        start = time.time()
        base_kwh_per_sqft = 0.025
        total_kwh = request.property_size_sqft * base_kwh_per_sqft
        occ_factor = 0.6 + (request.current_occupancy_pct / 100) * 0.4
        month = request.month or datetime.now().strftime("%b").lower()
        seasonal_mult = {"jan": 1.15, "feb": 1.10, "mar": 1.0, "apr": 0.90, "may": 0.85, "jun": 0.95, "jul": 1.20, "aug": 1.25, "sep": 1.0, "oct": 0.90, "nov": 1.05, "dec": 1.10}.get(month, 1.0)
        hvac_factor = 1.0 + request.hvac_age_years * 0.03
        adjusted_kwh = total_kwh * occ_factor * seasonal_mult * hvac_factor
        cost_per_kwh = 0.12
        monthly_cost = adjusted_kwh * cost_per_kwh
        savings = []
        if request.hvac_age_years > 10:
            saving = monthly_cost * 0.25
            savings.append({"recommendation": "HVAC replacement", "annual_saving": round(saving * 12, 2)})
        if occ_factor < 0.7:
            saving = monthly_cost * 0.15
            savings.append({"recommendation": "Smart occupancy sensors", "annual_saving": round(saving * 12, 2)})
        saving = monthly_cost * 0.10
        savings.append({"recommendation": "LED lighting upgrade", "annual_saving": round(saving * 12, 2)})
        ms = round((time.time() - start) * 1000, 2)
        return {"property_size_sqft": request.property_size_sqft, "rooms": request.rooms, "monthly_kwh": round(adjusted_kwh, 1), "monthly_cost_usd": round(monthly_cost, 2), "factors": {"occupancy": round(occ_factor, 2), "seasonal": seasonal_mult, "hvac_age": hvac_factor}, "savings_recommendations": savings, "total_potential_annual_saving": round(sum(s["annual_saving"] for s in savings), 2), "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

# ENGINE 6: MARKETING

class MarketingEngine:
    def optimize_campaign(self, request: CampaignRequest) -> Dict[str, Any]:
        start = time.time()
        ch = MARKETING_CHANNELS.get(request.campaign_type)
        if not ch:
            raise HTTPException(status_code=400, detail=f"Unknown campaign type: {request.campaign_type}")
        base_ctr = ch.get("click_rate_pct", 5.0) / 100
        base_conv = ch.get("conversion_rate_pct", 1.0) / 100
        if request.historical_ctr:
            ctr_adj = request.historical_ctr / max(base_ctr, 0.001)
        else:
            ctr_adj = 1.0
        obj_mult = {"engagement": 1.0, "conversion": 1.3, "retention": 1.5, "acquisition": 0.8}.get(request.objective, 1.0)
        est_ctr = base_ctr * ctr_adj * obj_mult
        est_conv = base_conv * obj_mult
        sends = int(request.budget / ch.get("cost_per_send", 0.01))
        est_clicks = round(sends * est_ctr)
        est_conversions = round(est_clicks * est_conv)
        est_revenue = est_conversions * 150
        roas = est_revenue / request.budget if request.budget > 0 else 0
        ms = round((time.time() - start) * 1000, 2)
        return {"campaign_type": request.campaign_type, "channel": ch["name"], "budget": request.budget, "objective": request.objective, "target_segment": request.target_segment, "projections": {"estimated_sends": sends, "estimated_ctr_pct": round(est_ctr * 100, 2), "estimated_clicks": est_clicks, "estimated_conversions": est_conversions, "estimated_revenue": round(est_revenue, 2), "roas": round(roas, 2)}, "best_send_times": ch.get("best_send_times", []), "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

    def segment_guests(self, guest_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        start = time.time()
        segments = {"vip_high_value": [], "loyal_regular": [], "occasional": [], "at_risk": [], "new": []}
        for g in guest_data:
            stays = g.get("total_stays", 0)
            spend = g.get("total_spend", 0)
            last_stay_days = g.get("days_since_last_stay", 365)
            if stays >= 20 and spend >= 10000:
                segments["vip_high_value"].append(g.get("guest_id", "unknown"))
            elif stays >= 5 and last_stay_days < 90:
                segments["loyal_regular"].append(g.get("guest_id", "unknown"))
            elif stays <= 2:
                segments["new"].append(g.get("guest_id", "unknown"))
            elif last_stay_days > 180:
                segments["at_risk"].append(g.get("guest_id", "unknown"))
            else:
                segments["occasional"].append(g.get("guest_id", "unknown"))
        ms = round((time.time() - start) * 1000, 2)
        return {"segments": {k: {"count": len(v), "guest_ids": v[:10]} for k, v in segments.items()}, "total_guests": len(guest_data), "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

# ENGINE 7: ANALYTICS

class AnalyticsEngine:
    def compute_kpis(self, request: KPIRequest) -> Dict[str, Any]:
        start = time.time()
        current = {}
        previous = {}
        random.seed(42)
        for m in request.metrics:
            if m == "occupancy":
                current[m] = round(random.uniform(60, 90), 1)
                previous[m] = round(current[m] * random.uniform(0.9, 1.1), 1)
            elif m == "adr":
                current[m] = round(random.uniform(150, 400), 2)
                previous[m] = round(current[m] * random.uniform(0.92, 1.08), 2)
            elif m == "revpar":
                current[m] = round(current.get("occupancy", 75) / 100 * current.get("adr", 250), 2)
                previous[m] = round(previous.get("occupancy", 73) / 100 * previous.get("adr", 240), 2)
            elif m == "satisfaction":
                current[m] = round(random.uniform(3.5, 4.8), 2)
                previous[m] = round(current[m] * random.uniform(0.95, 1.05), 2)
            else:
                current[m] = round(random.uniform(50, 100), 1)
                previous[m] = round(current[m] * random.uniform(0.9, 1.1), 1)
        changes = {}
        for m in request.metrics:
            c, p = current.get(m, 0), previous.get(m, 0)
            changes[m] = {"current": c, "previous": p, "change_pct": round((c - p) / p * 100, 1) if p else 0, "trend": "up" if c > p else ("down" if c < p else "flat")}
        ms = round((time.time() - start) * 1000, 2)
        return {"period_days": request.period_days, "kpis": changes, "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

    def benchmark(self, property_data: Dict[str, Any]) -> Dict[str, Any]:
        start = time.time()
        segment = property_data.get("segment", "upper_midscale")
        benchmark = COMPETITOR_METRICS.get(segment, COMPETITOR_METRICS["market_average"])
        comparisons = {}
        for metric, bench_val in benchmark.items():
            prop_val = property_data.get(metric, 0)
            comparisons[metric] = {"property": prop_val, "benchmark": bench_val, "gap": round(prop_val - bench_val, 2), "vs_benchmark_pct": round((prop_val - bench_val) / bench_val * 100, 1) if bench_val else 0}
        ms = round((time.time() - start) * 1000, 2)
        return {"segment": segment, "comparisons": comparisons, "competitors": COMPETITOR_METRICS.get("local_competitors", [])[:5], "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

# MULTI-AGENT ORCHESTRATOR

class HospitalityOrchestrator:
    INTENT_KEYWORDS = {
        "booking": ["book", "reserve", "room", "stay", "reservation", "availability", "check-in"],
        "pricing": ["price", "rate", "cost", "discount", "deal", "cheap", "expensive"],
        "guest_request": ["request", "need", "want", "towel", "pillow", "food", "clean", "fix"],
        "sentiment": ["review", "feedback", "opinion", "experience", "rating"],
        "operations": ["housekeeping", "maintenance", "schedule", "task", "staff"],
        "revenue": ["revenue", "forecast", "demand", "upsell", "package"],
        "analytics": ["report", "kpi", "dashboard", "benchmark", "performance"],
        "marketing": ["campaign", "email", "promotion", "segment", "loyalty"],
    }

    def __init__(self):
        self.guest_engine = GuestExperienceEngine()
        self.revenue_engine = RevenueEngine()
        self.operations_engine = OperationsEngine()
        self.staff_engine = StaffEngine()
        self.facilities_engine = FacilitiesEngine()
        self.marketing_engine = MarketingEngine()
        self.analytics_engine = AnalyticsEngine()
        self.conversation_memory = {}

    def route_request(self, request: MultiAgentRequest) -> Dict[str, Any]:
        start = time.time()
        query = request.query.lower()
        scores = {}
        for intent, keywords in self.INTENT_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in query)
            if score > 0:
                scores[intent] = score
        primary_intent = max(scores, key=scores.get) if scores else "general"
        agents_involved = []
        response = {}
        if primary_intent == "booking":
            agents_involved.append("GuestExperience")
        elif primary_intent == "pricing":
            agents_involved.append("Revenue")
        elif primary_intent in ("guest_request", "sentiment"):
            agents_involved.append("GuestExperience")
        elif primary_intent in ("operations",):
            agents_involved.extend(["Operations", "Staff"])
        elif primary_intent == "revenue":
            agents_involved.append("Revenue")
        elif primary_intent == "analytics":
            agents_involved.append("Analytics")
        elif primary_intent == "marketing":
            agents_involved.append("Marketing")
        else:
            agents_involved.append("GuestExperience")
        thread_id = request.thread_id or f"thread-{uuid.uuid4().hex[:8]}"
        if thread_id not in self.conversation_memory:
            self.conversation_memory[thread_id] = []
        self.conversation_memory[thread_id].append({"role": "user", "content": request.query})
        ms = round((time.time() - start) * 1000, 2)
        response = {"routing": {"intent": primary_intent, "confidence": min(1.0, scores.get(primary_intent, 0) / 3.0) if scores else 0.3, "all_scores": dict(sorted(scores.items(), key=lambda x: -x[1]))}, "agents_involved": agents_involved, "thread_id": thread_id, "context": request.context, "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}
        self.conversation_memory[thread_id].append({"role": "assistant", "content": response})
        return response

    def get_conversation_history(self, thread_id: str) -> List[Dict[str, Any]]:
        return self.conversation_memory.get(thread_id, [])

# RAG-LIKE RETRIEVAL

class HospitalityRAGEngine:
    def __init__(self):
        self.corpus = self._build_corpus()

    def _build_corpus(self) -> List[Dict[str, Any]]:
        docs = []
        for cat_name, cat_data in GUEST_EXPERIENCE_CATEGORIES.items():
            docs.append({"id": f"ge_{cat_name}", "text": f"{cat_data['name']}: {cat_data['description']}. Features: {', '.join(cat_data['features'])}", "category": "guest_experience", "topic": cat_name})
        for cat_name, cat_data in OPERATIONS_CATEGORIES.items():
            docs.append({"id": f"ops_{cat_name}", "text": f"{cat_data['name']}: {cat_data['description']}. Features: {', '.join(cat_data['features'])}", "category": "operations", "topic": cat_name})
        for cat_name, cat_data in REVENUE_CATEGORIES.items():
            docs.append({"id": f"rev_{cat_name}", "text": f"{cat_data['name']}: {cat_data['description']}. Features: {', '.join(cat_data['features'])}", "category": "revenue", "topic": cat_name})
        for cat_name, cat_data in STAFF_CATEGORIES.items():
            docs.append({"id": f"staff_{cat_name}", "text": f"{cat_data['name']}: {cat_data['description']}. Features: {', '.join(cat_data['features'])}", "category": "staff", "topic": cat_name})
        for cat_name, cat_data in FACILITIES_CATEGORIES.items():
            docs.append({"id": f"fac_{cat_name}", "text": f"{cat_data['name']}: {cat_data['description']}. Features: {', '.join(cat_data['features'])}", "category": "facilities", "topic": cat_name})
        for cat_name, cat_data in ANALYTICS_CATEGORIES.items():
            docs.append({"id": f"an_{cat_name}", "text": f"{cat_data['name']}: {cat_data['description']}. Features: {', '.join(cat_data['features'])}", "category": "analytics", "topic": cat_name})
        for rk, rv in ROOM_TYPES.items():
            docs.append({"id": f"room_{rk}", "text": f"{rv['name']}: ${rv['base_rate']}/night, max {rv['max_occupancy']} guests, {rv['sqft']} sqft. Amenities: {', '.join(rv['amenities'])}", "category": "rooms", "topic": rk})
        for tk, tv in TRAINING_MODULES.items():
            docs.append({"id": f"train_{tk}", "text": f"{tv['name']}: {tv['duration_hours']}h, {tv['difficulty']}, dept: {tv['department']}. Topics: {', '.join(tv['topics'])}", "category": "training", "topic": tk})
        for mk, mv in MARKETING_CHANNELS.items():
            docs.append({"id": f"mkt_{mk}", "text": f"{mv['name']}: CTR {mv.get('click_rate_pct', 'N/A')}%, conversion {mv.get('conversion_rate_pct', 'N/A')}%", "category": "marketing", "topic": mk})
        for wk, wv in WELLNESS_SERVICES.items():
            docs.append({"id": f"well_{wk}", "text": f"{wv['name']}: {wv['duration_minutes']}min, ${wv['price']}, {wv['category']}, intensity: {wv['intensity']}", "category": "wellness", "topic": wk})
        for ak, av in PROPERTY_AMENITIES.items():
            docs.append({"id": f"amen_{ak}", "text": f"{av['name']}: {av['category']}, capacity {av['capacity']}, hours: {av['hours']}", "category": "amenities", "topic": ak})
        for ck, cv in CUISINE_TYPES.items():
            docs.append({"id": f"cui_{ck}", "text": f"{cv['name']}: avg ${cv['avg_check_pp']}/person, {cv['service_style']}, {cv['hours']}", "category": "dining", "topic": ck})
        for slk, slv in SERVICE_LEVEL_AGREEMENTS.items():
            docs.append({"id": f"sla_{slk}", "text": f"SLA {slk}: response {slv['response_minutes']}min, resolution {slv['resolution_minutes']}min, priority: {slv['priority']}", "category": "sla", "topic": slk})
        for ek, ev in EVENT_TYPES.items():
            docs.append({"id": f"evt_{ek}", "text": f"{ev['name']}: demand +{ev['demand_impact_pct']}%, ADR +{ev['adr_impact_pct']}%, {ev['duration_days']} days", "category": "events", "topic": ek})
        return docs

    def _tokenize(self, text: str) -> List[str]:
        return [w for w in re.findall(r'\b[a-z]+\b', text.lower()) if len(w) > 2]

    def _tf(self, tokens: List[str]) -> Dict[str, float]:
        counts = Counter(tokens)
        total = len(tokens)
        return {w: c / total for w, c in counts.items()}

    def _cosine_similarity(self, tf1: Dict[str, float], tf2: Dict[str, float]) -> float:
        all_words = set(tf1.keys()) | set(tf2.keys())
        dot = sum(tf1.get(w, 0) * tf2.get(w, 0) for w in all_words)
        mag1 = math.sqrt(sum(v ** 2 for v in tf1.values())) or 1
        mag2 = math.sqrt(sum(v ** 2 for v in tf2.values())) or 1
        return dot / (mag1 * mag2)

    def query(self, query_text: str, collection: str = "all", top_k: int = 5) -> Dict[str, Any]:
        start = time.time()
        query_tokens = self._tokenize(query_text)
        query_tf = self._tf(query_tokens)
        scored = []
        for doc in self.corpus:
            if collection != "all" and doc["category"] != collection:
                continue
            doc_tokens = self._tokenize(doc["text"])
            doc_tf = self._tf(doc_tokens)
            sim = self._cosine_similarity(query_tf, doc_tf)
            if sim > 0.01:
                scored.append({"id": doc["id"], "text": doc["text"], "category": doc["category"], "topic": doc["topic"], "score": round(sim, 4)})
        scored.sort(key=lambda x: x["score"], reverse=True)
        results = scored[:top_k]
        ms = round((time.time() - start) * 1000, 2)
        return {"query": query_text, "results": results, "total_matches": len(scored), "returned": len(results), "confidence": results[0]["score"] if results else 0, "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

    def semantic_search(self, query_text: str, category: str = "all", top_k: int = 10) -> Dict[str, Any]:
        return self.query(query_text, collection=category, top_k=top_k)

    def get_corpus_stats(self) -> Dict[str, Any]:
        cats = Counter(d["category"] for d in self.corpus)
        return {"total_documents": len(self.corpus), "categories": dict(cats)}
