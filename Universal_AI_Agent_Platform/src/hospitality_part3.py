# ENGINE 2: REVENUE

class RevenueEngine:
    def calculate_dynamic_pricing(self, request: PricingRequest) -> Dict[str, Any]:
        start = time.time()
        rules = DYNAMIC_PRICING_RULES
        room = ROOM_TYPES.get(request.room_type)
        if not room:
            raise HTTPException(status_code=400, detail=f"Unknown room type: {request.room_type}")
        base = room["base_rate"]
        factors = rules["base_factors"]
        occ = request.occupancy_pct
        occ_bins = [("below_30", 0, 30), ("30_to_50", 30, 50), ("50_to_70", 50, 70), ("70_to_85", 70, 85), ("85_to_95", 85, 95), ("above_95", 95, 200)]
        occ_factor = 1.0
        for key, lo, hi in occ_bins:
            if lo <= occ < hi:
                occ_factor = factors["occupancy_factors"][key]
                break
        try:
            dow_name = datetime.strptime(request.check_in, "%Y-%m-%d").strftime("%A").lower()
        except ValueError:
            dow_name = request.day_of_week or "monday"
        dow_factor = factors["day_of_week_factors"].get(dow_name, 1.0)
        season_factor = factors["season_factors"].get(request.season or "shoulder_spring", 1.0)
        los_disc = 1.0
        for key, disc in factors["length_of_stay_discounts"].items():
            thresh = int(key.split("_")[0])
            if request.length_of_stay >= thresh:
                los_disc = min(los_disc, disc)
        evt_factor = 1.0
        evt_details = []
        for ek in request.events:
            evt = EVENT_TYPES.get(ek)
            if evt:
                evt_factor *= (1 + evt["adr_impact_pct"] / 100)
                evt_details.append({"event": evt["name"], "impact_pct": evt["adr_impact_pct"]})
        comp_factor = 1.0
        comp_info = {}
        if request.competitor_rates:
            avg_c = mean(request.competitor_rates.values())
            if avg_c > 0:
                ratio = base / avg_c
                if ratio < 0.85:
                    comp_factor = 1.08
                    comp_info["position"] = "underpriced"
                elif ratio > 1.15:
                    comp_factor = 0.95
                    comp_info["position"] = "overpriced"
                else:
                    comp_info["position"] = "competitive"
                comp_info["avg_competitor"] = round(avg_c, 2)
        composite = occ_factor * 0.35 + dow_factor * 0.15 + season_factor * 0.15 + evt_factor * 0.15 + comp_factor * rules["competitor_weight"] + 0.20
        composite = max(0.6, min(2.0, composite))
        optimized = base * composite * los_disc
        c = rules["constraints"]
        min_r = base * (c["min_rate_floor_pct"] / 100)
        max_r = min(base * (1 + c["max_increase_pct"] / 100), c["max_rate_per_night"])
        optimized = max(min_r, min(max_r, optimized))
        ms = round((time.time() - start) * 1000, 2)
        return {"room_type": request.room_type, "base_rate": base, "optimized_rate": round(optimized, 2), "total_stay_cost": round(optimized * request.length_of_stay, 2), "vs_base_pct": round((optimized - base) / base * 100, 1), "factors": {"occupancy": occ_factor, "day_of_week": dow_factor, "season": season_factor, "events": evt_factor, "competitor": comp_factor, "los_discount": los_disc}, "events_applied": evt_details, "competitor_analysis": comp_info, "constraints_applied": {"min_rate": round(min_r, 2), "max_rate": round(max_r, 2)}, "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

    def forecast_demand(self, request: DemandForecastRequest) -> Dict[str, Any]:
        start = time.time()
        factors = DEMAND_FORECAST_FACTORS
        weights = factors["weights"]
        seasonal = factors["seasonal_index"]
        events = factors["event_impacts"]
        weather_imp = factors["weather_impacts"]
        forecasts = []
        hist = request.historical_occupancy
        for i, dt_str in enumerate(request.dates):
            try:
                dt = datetime.strptime(dt_str, "%Y-%m-%d")
                month_key = dt.strftime("%b").lower()
                dow = dt.strftime("%A").lower()
            except ValueError:
                month_key = "jan"
                dow = "monday"
            seasonal_idx = seasonal.get(month_key, 1.0)
            evt_mult = 1.0
            active_events = []
            for ek in request.events:
                if ek in events:
                    evt_mult *= events[ek]
                    active_events.append(ek)
            weather_mult = weather_imp.get(request.weather or "sunny", 1.0)
            historical_avg = mean(hist[-5:]) if hist else 70.0
            trend = 0
            if len(hist) >= 2:
                trend = (hist[-1] - hist[-2]) * factors["trend_sensitivity"]
            wma = 0
            recent = hist[-5:] if len(hist) >= 5 else hist
            if recent:
                w_vals = list(weights.values())[:len(recent)]
                total_w = sum(w_vals)
                wma = sum(h * w for h, w in zip(reversed(recent), w_vals)) / total_w
            else:
                wma = historical_avg
            predicted = (wma * 0.4 + historical_avg * 0.3 + trend + seasonal_idx * 10 + (evt_mult - 1) * 15 + (weather_mult - 1) * 5)
            predicted = max(0, min(100, predicted))
            ci_margin = predicted * factors["confidence_interval_pct"] / 100
            forecasts.append({"date": dt_str, "predicted_occupancy_pct": round(predicted, 1), "confidence_interval": {"low": round(max(0, predicted - ci_margin), 1), "high": round(min(100, predicted + ci_margin), 1)}, "seasonal_index": seasonal_idx, "events_active": active_events, "weather_factor": weather_mult, "dow": dow})
        avg_pred = mean([f["predicted_occupancy_pct"] for f in forecasts]) if forecasts else 0
        ms = round((time.time() - start) * 1000, 2)
        return {"forecasts": forecasts, "summary": {"average_predicted_occupancy": round(avg_pred, 1), "total_dates": len(forecasts), "peak_date": max(forecasts, key=lambda x: x["predicted_occupancy_pct"])["date"] if forecasts else None, "low_date": min(forecasts, key=lambda x: x["predicted_occupancy_pct"])["date"] if forecasts else None}, "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

    def generate_upsell(self, request: UpsellRequest) -> Dict[str, Any]:
        start = time.time()
        loy = LOYALTY_TIERS.get(request.loyalty_tier or "bronze")
        base_room = ROOM_TYPES.get(request.room_type, {})
        offers = []
        if base_room.get("upgrade_eligible"):
            nxt = None
            order = ["standard", "superior", "deluxe", "suite"]
            try:
                i = order.index(request.room_type)
                nxt = order[i+1] if i+1 < len(order) else None
            except ValueError:
                pass
            if nxt:
                nr = ROOM_TYPES[nxt]
                prob = loy["upgrade_probability"] * 1.2
                offers.append({"type": "room_upgrade", "from": request.room_type, "to": nxt, "name": nr["name"], "additional_per_night": round(nr["base_rate"] - base_room.get("base_rate", 0), 2), "probability": round(min(prob, 0.95), 2), "amenities_added": [a for a in nr["amenities"] if a not in base_room.get("amenities", [])]})
        for ck, cv in CUISINE_TYPES.items():
            if ck != "coffee_shop" and request.stay_length >= 1:
                prob = 0.3 if request.spend_history and request.spend_history > 5000 else 0.15
                offers.append({"type": "dining", "name": cv["name"], "avg_check_pp": cv["avg_check_pp"], "probability": round(prob, 2)})
                break
        for wk, wv in WELLNESS_SERVICES.items():
            if "massage" in wk:
                offers.append({"type": "spa", "name": wv["name"], "price": wv["price"], "probability": round(0.2 * loy["points_multiplier"], 2)})
                break
        for ak, av in PROPERTY_AMENITIES.items():
            if av["category"] == "business" and request.preferences and request.preferences.get("business"):
                offers.append({"type": "amenity", "name": av["name"], "probability": 0.6})
        offers.sort(key=lambda x: x["probability"], reverse=True)
        ms = round((time.time() - start) * 1000, 2)
        return {"guest_id": request.guest_id, "loyalty_tier": request.loyalty_tier, "total_offers": len(offers), "offers": offers[:5], "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

    def optimize_channel_mix(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        start = time.time()
        channels = {}
        total_rev = market_data.get("total_revenue", 100000)
        for ck, cv in MARKETING_CHANNELS.items():
            cost = cv.get("cost_per_send", 0.01) * market_data.get("send_volume", 10000)
            conv = cv.get("conversion_rate_pct", 1.0) / 100
            rev = total_rev * (conv * 0.3)
            roi = (rev - cost) / cost if cost > 0 else 0
            channels[ck] = {"name": cv["name"], "estimated_revenue": round(rev, 2), "estimated_cost": round(cost, 2), "roi": round(roi, 2), "conversion_rate": cv.get("conversion_rate_pct", 0)}
        ranked = sorted(channels.items(), key=lambda x: x[1]["roi"], reverse=True)
        ms = round((time.time() - start) * 1000, 2)
        return {"channel_analysis": dict(ranked), "top_channel": ranked[0][0] if ranked else None, "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

# ENGINE 3: OPERATIONS

class OperationsEngine:
    def optimize_housekeeping(self, request: HousekeepingRequest) -> Dict[str, Any]:
        start = time.time()
        all_rooms = list(set(request.rooms + request.checkout_rooms + request.priority_rooms))
        tasks = []
        for r in all_rooms:
            is_co = r in request.checkout_rooms
            is_pri = r in request.priority_rooms
            clean_min = request.avg_clean_minutes * (1.4 if is_co else 1.0) * (0.8 if not is_co and not is_pri else 1.0)
            priority = "critical" if is_pri else ("high" if is_co else "medium")
            tasks.append({"room": r, "type": "checkout" if is_co else ("priority" if is_pri else "stayover"), "estimated_minutes": round(clean_min), "priority": priority})
        tasks.sort(key=lambda x: {"critical": 0, "high": 1, "medium": 2}.get(x["priority"], 3))
        total_min = sum(t["estimated_minutes"] for t in tasks)
        shift_min = request.shift_hours * 60
        staff_needed = math.ceil(total_min / shift_min) if shift_min > 0 else 0
        assignments = []
        remaining = list(tasks)
        for s in range(1, request.staff_available + 1):
            if not remaining:
                break
            staff_tasks = []
            staff_time = 0
            while remaining and staff_time + remaining[0]["estimated_minutes"] <= shift_min:
                t = remaining.pop(0)
                staff_tasks.append(t["room"])
                staff_time += t["estimated_minutes"]
            assignments.append({"staff_id": f"HK-{s:03d}", "rooms": staff_tasks, "total_minutes": staff_time, "utilization_pct": round(staff_time / shift_min * 100, 1) if shift_min > 0 else 0})
        ms = round((time.time() - start) * 1000, 2)
        return {"total_rooms": len(tasks), "tasks": tasks, "total_minutes_required": total_min, "staff_needed": staff_needed, "staff_available": request.staff_available, "assignments": assignments, "summary": {"avg_utilization": round(mean([a["utilization_pct"] for a in assignments]) if assignments else 0, 1), "completion_estimate": f"{math.ceil(total_min / 60)}h"}, "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

    def prioritize_tasks(self, request: TaskPriorityRequest) -> Dict[str, Any]:
        start = time.time()
        priority_scores = {"safety_emergency": 100, "guest_complaint": 90, "vip_request": 85, "maintenance_urgent": 80, "housekeeping_checkout": 70, "housekeeping_priority": 60, "housekeeping_standard": 40, "maintenance_preventive": 30, "admin": 20}
        scored = []
        for task in request.tasks:
            task_type = task.get("type", "admin")
            urgency = task.get("urgency", "medium")
            urg_mult = {"critical": 1.5, "high": 1.2, "medium": 1.0, "low": 0.7}.get(urgency, 1.0)
            score = priority_scores.get(task_type, 20) * urg_mult
            dept = task.get("department", "general")
            sla = SERVICE_LEVEL_AGREEMENTS.get(task.get("sla_key", "general_inquiry"), {})
            scored.append({**task, "priority_score": round(score, 1), "sla": sla, "estimated_minutes": sla.get("resolution_minutes", 60)})
        scored.sort(key=lambda x: x["priority_score"], reverse=True)
        ms = round((time.time() - start) * 1000, 2)
        return {"tasks": scored, "total": len(scored), "critical_count": sum(1 for t in scored if t["priority_score"] >= 80), "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

    def check_food_safety(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        start = time.time()
        alerts = []
        safe = []
        for item in items:
            name = item.get("name", "Unknown")
            temp = item.get("temperature_c", 20)
            hours_out = item.get("hours_outside_fridge", 0)
            status = "safe"
            if temp > 60:
                status = "danger"
                alerts.append({"item": name, "level": "critical", "message": f"Temperature {temp}C exceeds safe hot holding (60C)"})
            elif temp > 5 and hours_out > 2:
                status = "warning"
                alerts.append({"item": name, "level": "warning", "message": f"Perishable at {temp}C for {hours_out}h (max 2h)"})
            elif temp < 0 and item.get("type") == "frozen":
                if temp > -15:
                    alerts.append({"item": name, "level": "warning", "message": f"Frozen item at {temp}C (should be below -18C)"})
            safe.append({"item": name, "status": status})
        ms = round((time.time() - start) * 1000, 2)
        return {"total_items": len(items), "safe_count": sum(1 for s in safe if s["status"] == "safe"), "alert_count": len(alerts), "alerts": alerts, "items": safe, "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}
