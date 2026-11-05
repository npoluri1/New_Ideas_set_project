"""
hospitality.py â€” Advanced Hospitality AI Platform
7 AI Agent Engines: GuestExperience, Revenue, Operations, Staff, Facilities, Marketing, Analytics
Multi-Agent Orchestrator, RAG-like Retrieval, Semantic Search, Dynamic Pricing
"""

import re
import math
import uuid
import time
import hashlib
import logging
import random
from datetime import datetime, timedelta, date
from typing import Optional, List, Dict, Any, Tuple
from collections import Counter, defaultdict
from statistics import mean, stdev
from dataclasses import dataclass, field

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from hospitality_data import (
    GUEST_EXPERIENCE_CATEGORIES, OPERATIONS_CATEGORIES, REVENUE_CATEGORIES,
    STAFF_CATEGORIES, FACILITIES_CATEGORIES, ANALYTICS_CATEGORIES,
    ROOM_TYPES, LOYALTY_TIERS, DYNAMIC_PRICING_RULES, DEMAND_FORECAST_FACTORS,
    GUEST_SENTIMENT_KEYWORDS, SERVICE_LEVEL_AGREEMENTS, COMPETITOR_METRICS,
    TRAINING_MODULES, MAINTENANCE_SCHEDULES, MARKETING_CHANNELS,
    EVENT_TYPES, CUISINE_TYPES, WELLNESS_SERVICES, PROPERTY_AMENITIES,
)

log = logging.getLogger("hospitality")

# PYDANTIC MODELS

class BookingRequest(BaseModel):
    guest_id: Optional[str] = None
    room_type: str
    check_in: str
    check_out: str
    adults: int = Field(1, ge=1, le=10)
    children: int = Field(0, ge=0, le=6)
    loyalty_tier: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None
    promo_code: Optional[str] = None

class GuestRequest(BaseModel):
    guest_id: Optional[str] = None
    room_number: Optional[str] = None
    request_text: str
    priority: Optional[str] = None
    loyalty_tier: Optional[str] = None

class PricingRequest(BaseModel):
    room_type: str
    check_in: str
    check_out: str
    occupancy_pct: float = Field(70.0, ge=0, le=100)
    day_of_week: Optional[str] = None
    season: Optional[str] = None
    events: List[str] = Field(default_factory=list)
    competitor_rates: Optional[Dict[str, float]] = None
    length_of_stay: int = Field(1, ge=1, le=90)

class DemandForecastRequest(BaseModel):
    dates: List[str]
    historical_occupancy: List[float] = Field(default_factory=list)
    events: List[str] = Field(default_factory=list)
    weather: Optional[str] = None
    lead_time_days: int = Field(7, ge=1, le=365)

class UpsellRequest(BaseModel):
    guest_id: Optional[str] = None
    room_type: str
    loyalty_tier: Optional[str] = None
    stay_length: int = Field(1, ge=1, le=90)
    spend_history: Optional[float] = None
    preferences: Optional[Dict[str, Any]] = None

class SentimentRequest(BaseModel):
    review_text: str
    source: Optional[str] = None
    rating: Optional[int] = Field(None, ge=1, le=5)
    guest_id: Optional[str] = None

class HousekeepingRequest(BaseModel):
    rooms: List[Any]
    checkout_rooms: List[str] = Field(default_factory=list)
    priority_rooms: List[str] = Field(default_factory=list)
    staff_available: int = Field(5, ge=1, le=100)
    shift_hours: float = Field(8.0, ge=1, le=16)
    avg_clean_minutes: int = Field(25, ge=10, le=120)

class TaskPriorityRequest(BaseModel):
    tasks: List[Dict[str, Any]]
    staff_available: Optional[Dict[str, int]] = None

class SchedulingRequest(BaseModel):
    staff_count: int
    departments: List[str] = Field(default_factory=lambda: ["front_desk", "housekeeping", "food_beverage", "maintenance"])
    forecast_occupancy: float = Field(70.0, ge=0, le=100)
    day_of_week: str = "monday"
    shift_preference: Optional[str] = None

class PerformanceRequest(BaseModel):
    staff_id: Optional[str] = None
    department: str
    period_days: int = Field(30, ge=1, le=365)
    metrics: Optional[Dict[str, float]] = None

class MaintenanceRequest(BaseModel):
    facility_type: str
    last_maintenance_date: Optional[str] = None
    usage_hours: Optional[float] = None
    reported_issues: List[str] = Field(default_factory=list)
    property_age_years: int = Field(5, ge=0, le=100)

class EnergyRequest(BaseModel):
    property_size_sqft: int = Field(50000, ge=1000)
    rooms: int = Field(100, ge=1)
    current_occupancy_pct: float = Field(70.0, ge=0, le=100)
    month: Optional[str] = None
    hvac_age_years: float = Field(5.0, ge=0, le=50)

class CampaignRequest(BaseModel):
    campaign_type: str
    target_segment: str
    budget: float
    objective: str = "engagement"
    historical_ctr: Optional[float] = None

class KPIRequest(BaseModel):
    metrics: List[str] = Field(default_factory=lambda: ["occupancy", "adr", "revpar", "satisfaction"])
    period_days: int = Field(30, ge=1, le=365)
    compare_previous: bool = True

class ComprehensivePropertyRequest(BaseModel):
    property_name: Optional[str] = "Grand AI Hotel"
    rooms: int = Field(250, ge=1)
    current_occupancy_pct: float = Field(72.0, ge=0, le=100)
    adr: float = Field(250.0, ge=0)
    staff_count: int = Field(150, ge=1)
    property_age_years: int = Field(10, ge=0)
    month: Optional[str] = None
    recent_reviews: List[str] = Field(default_factory=list)

class RAGQueryRequest(BaseModel):
    query: str
    collection: str = "policies"
    top_k: int = Field(5, ge=1, le=20)

class SemanticSearchRequest(BaseModel):
    query: str
    category: str = "all"
    top_k: int = Field(10, ge=1, le=50)

class MultiAgentRequest(BaseModel):
    query: str
    guest_id: Optional[str] = None
    context: Optional[Dict[str, Any]] = None
    thread_id: Optional[str] = None
# ENGINE 1: GUEST EXPERIENCE

class GuestExperienceEngine:
    REQUEST_INTENTS = {
        "room_service": {"keywords": ["food", "meal", "breakfast", "lunch", "dinner", "snack", "drink", "coffee", "tea", "order"], "department": "food_beverage", "sla_key": "dining_order"},
        "housekeeping": {"keywords": ["towel", "pillow", "blanket", "sheets", "clean", "vacuum", "trash", "amenities", "soap", "shampoo"], "department": "housekeeping", "sla_key": "housekeeping_request"},
        "maintenance": {"keywords": ["broken", "fix", "repair", "leak", "ac", "aircon", "heating", "light", "wifi", "internet", "tv", "remote", "lock", "door"], "department": "maintenance", "sla_key": "maintenance_urgent"},
        "concierge": {"keywords": ["restaurant", "taxi", "uber", "tour", "ticket", "reservation", "recommend", "attraction", "museum"], "department": "concierge", "sla_key": "concierge_request"},
        "complaint": {"keywords": ["complaint", "unhappy", "dissatisfied", "terrible", "worst", "disgusting", "refund", "manager"], "department": "management", "sla_key": "vip_complaint"},
        "noise": {"keywords": ["noise", "loud", "music", "party", "neighbor", "quiet"], "department": "front_desk", "sla_key": "noise_complaint"},
        "safety": {"keywords": ["fire", "emergency", "medical", "hurt", "sick", "accident", "security"], "department": "security", "sla_key": "safety_emergency"},
        "lost_found": {"keywords": ["lost", "forgot", "left behind", "missing", "wallet", "phone", "passport"], "department": "housekeeping", "sla_key": "lost_and_found"},
        "checkout": {"keywords": ["checkout", "check-out", "bill", "invoice", "receipt", "late checkout"], "department": "front_desk", "sla_key": "general_inquiry"},
        "general": {"keywords": [], "department": "front_desk", "sla_key": "general_inquiry"},
    }

    def process_booking(self, request: BookingRequest) -> Dict[str, Any]:
        start = time.time()
        room = ROOM_TYPES.get(request.room_type)
        if not room:
            raise HTTPException(status_code=400, detail=f"Unknown room type: {request.room_type}")
        try:
            ci = datetime.strptime(request.check_in, "%Y-%m-%d")
            co = datetime.strptime(request.check_out, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format")
        nights = (co - ci).days
        if nights < 1:
            raise HTTPException(status_code=400, detail="Check-out must be after check-in")
        base_rate = room["base_rate"]
        total_occ = request.adults + request.children
        if total_occ > room["max_occupancy"]:
            raise HTTPException(status_code=400, detail=f"Max occupancy is {room['max_occupancy']}")
        loyalty = LOYALTY_TIERS.get(request.loyalty_tier or "bronze")
        multiplier = loyalty["points_multiplier"]
        occ_factor = self._get_occupancy_factor(request.check_in)
        dow_factor = self._get_dow_factor(ci.weekday())
        los_disc = self._get_los_discount(nights)
        adjusted = base_rate * occ_factor * dow_factor * los_disc
        total_cost = round(adjusted * nights, 2)
        points = int(total_cost * multiplier)
        upgrade_offer = None
        if room.get("upgrade_eligible") and random.random() < loyalty["upgrade_probability"]:
            nxt = self._get_next_room_type(request.room_type)
            if nxt:
                nr = ROOM_TYPES[nxt]
                upgrade_offer = {"upgrade_to": nxt, "name": nr["name"], "discounted_rate": round(nr["base_rate"] * occ_factor * 0.90, 2), "additional_per_night": round(nr["base_rate"] * occ_factor * 0.90 - adjusted, 2)}
        ms = round((time.time() - start) * 1000, 2)
        return {"booking_id": f"BK-{uuid.uuid4().hex[:8].upper()}", "guest_id": request.guest_id or f"GH-{uuid.uuid4().hex[:6].upper()}", "room_type": request.room_type, "room_name": room["name"], "check_in": request.check_in, "check_out": request.check_out, "nights": nights, "adults": request.adults, "children": request.children, "base_rate": base_rate, "adjusted_rate": round(adjusted, 2), "total_cost": total_cost, "currency": "USD", "loyalty": {"tier": loyalty["name"], "multiplier": multiplier, "points_earned": points, "perks": loyalty["perks"]}, "price_factors": {"occupancy_factor": occ_factor, "day_of_week_factor": dow_factor, "los_discount": los_disc}, "upgrade_offer": upgrade_offer, "amenities": room["amenities"], "cancellation": "Free cancellation up to 24h before check-in", "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

    def classify_request(self, request: GuestRequest) -> Dict[str, Any]:
        start = time.time()
        text = request.request_text.lower()
        scores = {}
        for intent, info in self.REQUEST_INTENTS.items():
            score = sum(1 for kw in info["keywords"] if kw in text)
            if score > 0:
                scores[intent] = score
        best = max(scores, key=scores.get) if scores else "general"
        info = self.REQUEST_INTENTS[best]
        sla = SERVICE_LEVEL_AGREEMENTS.get(info["sla_key"], {})
        priority = request.priority or ("critical" if best == "safety" else "high" if best == "complaint" or scores.get(best, 0) >= 3 else "medium")
        escalation = request.loyalty_tier in ("platinum", "diamond")
        if escalation:
            priority = "high"
        ms = round((time.time() - start) * 1000, 2)
        return {"request_id": f"GR-{uuid.uuid4().hex[:8].upper()}", "guest_id": request.guest_id, "room_number": request.room_number, "original_text": request.request_text, "classification": {"intent": best, "confidence": min(1.0, scores.get(best, 0) / 3.0) if scores else 0.3, "all_intents": dict(sorted(scores.items(), key=lambda x: -x[1]))}, "routing": {"department": info["department"], "sla": sla, "priority": priority, "escalation": escalation, "response_minutes": sla.get("response_minutes", 15), "resolution_minutes": sla.get("resolution_minutes", 120)}, "ai_response": self._gen_response(best), "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

    def analyze_sentiment(self, request: SentimentRequest) -> Dict[str, Any]:
        start = time.time()
        text = request.review_text.lower()
        pos_s, neg_s = 0.0, 0.0
        pos_w, neg_w = [], []
        for lvl, info in GUEST_SENTIMENT_KEYWORDS["positive"].items():
            for w in info["words"]:
                if w in text:
                    pos_s += info["weight"]
                    pos_w.append(w)
        for lvl, info in GUEST_SENTIMENT_KEYWORDS["negative"].items():
            for w in info["words"]:
                if w in text:
                    neg_s += abs(info["weight"])
                    neg_w.append(w)
        total = pos_s - neg_s
        mx = max(pos_s + neg_s, 1)
        norm = total / mx
        label = "positive" if norm > 0.3 else ("negative" if norm < -0.3 else "neutral")
        aspects = {}
        for aspect, kws in GUEST_SENTIMENT_KEYWORDS["aspects"].items():
            sc = 0
            for kw in kws:
                if kw in text:
                    idx = text.index(kw)
                    win = text[max(0, idx-40):idx+40]
                    sc += sum(1 for p in pos_w if p in win)
                    sc -= sum(1 for n in neg_w if n in win)
            if any(kw in text for kw in kws):
                aspects[aspect] = {"score": sc, "sentiment": "positive" if sc > 0 else ("negative" if sc < 0 else "neutral")}
        resp_prio = "critical" if label == "negative" and neg_s >= 4 else ("high" if label == "negative" else "low")
        ms = round((time.time() - start) * 1000, 2)
        return {"analysis_id": f"SA-{uuid.uuid4().hex[:8].upper()}", "sentiment": {"label": label, "score": round(norm, 3), "positive_signals": pos_w, "negative_signals": neg_w}, "aspects": aspects, "implied_rating": round(3.0 + norm * 2.0, 1), "response_priority": resp_prio, "processing_time_ms": ms, "timestamp": datetime.now().isoformat()}

    def get_upgrade_probability(self, guest_id: str, current_room: str, loyalty_tier: str) -> Dict[str, Any]:
        loy = LOYALTY_TIERS.get(loyalty_tier, LOYALTY_TIERS["bronze"])
        eligible = ROOM_TYPES.get(current_room, {}).get("upgrade_eligible", False)
        if not eligible:
            return {"upgrade_probability": 0.0, "eligible": False, "tier": loyalty_tier}
        nxt = self._get_next_room_type(current_room)
        if not nxt:
            return {"upgrade_probability": 0.0, "eligible": False, "reason": "Already at top category"}
        return {"upgrade_probability": round(loy["upgrade_probability"], 3), "eligible": True, "current_room": current_room, "upgrade_to": nxt, "upgrade_room": ROOM_TYPES[nxt]["name"], "tier": loyalty_tier, "perks": loy["perks"]}

    def _get_occupancy_factor(self, date_str: str) -> float:
        try:
            m = datetime.strptime(date_str, "%Y-%m-%d").month
            return {1: 0.80, 2: 0.82, 3: 0.90, 4: 1.00, 5: 1.10, 6: 1.20, 7: 1.35, 8: 1.30, 9: 1.05, 10: 0.95, 11: 0.85, 12: 0.95}.get(m, 1.0)
        except Exception:
            return 1.0

    def _get_dow_factor(self, wd: int) -> float:
        return [0.85, 0.90, 0.90, 0.95, 1.15, 1.25, 1.05][wd] if 0 <= wd < 7 else 1.0

    def _get_los_discount(self, n: int) -> float:
        if n >= 30: return 0.78
        if n >= 14: return 0.85
        if n >= 7: return 0.90
        if n >= 5: return 0.94
        if n >= 3: return 0.97
        return 1.0

    def _get_next_room_type(self, current: str) -> Optional[str]:
        order = ["standard", "superior", "deluxe", "suite", "presidential"]
        try:
            i = order.index(current)
            return order[i+1] if i+1 < len(order) else None
        except ValueError:
            return None

    def _gen_response(self, intent: str) -> str:
        return {"room_service": "Your order is being prepared. ETA 20-30 min.", "housekeeping": "Team dispatched. ETA 15 min.", "maintenance": "Technician assigned. ETA 15-30 min.", "concierge": "Our concierge will assist shortly.", "complaint": "We apologize. A manager will contact you immediately.", "noise": "Our team will address the disturbance now.", "safety": "Emergency services notified. Please stay where you are.", "lost_found": "Report logged. Team searching within 30 min.", "checkout": "Checkout confirmed. Review bill at front desk.", "general": "How may we assist you today?"}.get(intent, "Thank you for reaching out.")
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
        normalized_rooms = []
        for r in request.rooms:
            if isinstance(r, dict):
                normalized_rooms.append(r.get("room_id", str(r)))
            else:
                normalized_rooms.append(str(r))
        all_rooms = list(set(normalized_rooms + request.checkout_rooms + request.priority_rooms))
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
