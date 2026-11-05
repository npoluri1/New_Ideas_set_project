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
