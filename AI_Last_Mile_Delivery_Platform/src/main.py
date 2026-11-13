from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
import time
from core_tech import router as tech_router

app = FastAPI(title="AI Last Mile Delivery Platform", version="1.0.0")
app.include_router(tech_router)

class ScheduleRequest(BaseModel):
    customer_id: str
    delivery_address: dict
    package_details: dict
    preferred_window: Optional[dict] = None

class OptimizeRequest(BaseModel):
    driver_id: str
    deliveries: List[dict]
    start_location: dict
    end_location: Optional[dict] = None

class NotifyRequest(BaseModel):
    delivery_id: str
    notification_type: str
    channel: Optional[str] = "sms"

class RescheduleRequest(BaseModel):
    delivery_id: str
    new_window: dict
    reason: Optional[str] = None

class LockerRequest(BaseModel):
    customer_id: str
    package_id: str
    location_id: Optional[str] = None

deliveries = {}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-last-mile-delivery"}

@app.post("/api/v1/last-mile/schedule")
async def schedule_delivery(req: ScheduleRequest):
    delivery_id = str(uuid.uuid4())
    deliveries[delivery_id] = {"status": "scheduled"}
    return {
        "status": "success",
        "delivery_id": delivery_id,
        "estimated_window": {"start": "14:00", "end": "16:00"},
        "driver_assigned": "driver_01",
        "delivery_option": "doorstep",
        "tracking_url": f"/track/{delivery_id}"
    }

@app.post("/api/v1/last-mile/optimize")
async def optimize_route(req: OptimizeRequest):
    opt_id = str(uuid.uuid4())
    return {
        "status": "success",
        "optimization_id": opt_id,
        "route": [
            {"stop": 1, "address": "123 Main St", "eta": "14:15", "service_time_min": 3},
            {"stop": 2, "address": "456 Oak Ave", "eta": "14:35", "service_time_min": 5},
            {"stop": 3, "address": "789 Pine Rd", "eta": "15:00", "service_time_min": 3}
        ],
        "total_stops": len(req.deliveries),
        "total_distance_km": 18.5,
        "total_duration_min": 85,
        "fuel_estimate_l": 2.5
    }

@app.get("/api/v1/last-mile/track/{delivery_id}")
async def track_delivery(delivery_id: str):
    if delivery_id not in deliveries:
        raise HTTPException(status_code=404, detail="Delivery not found")
    return {
        "status": "success",
        "delivery_id": delivery_id,
        "status": "out_for_delivery",
        "driver_name": "John Driver",
        "driver_phone": "+1-555-0123",
        "vehicle": "van_03",
        "current_location": {"lat": 34.0522, "lng": -118.2437},
        "estimated_arrival": "14:35",
        "stops_remaining": 5,
        "live_tracking_url": f"/live-track/{delivery_id}"
    }

@app.post("/api/v1/last-mile/notify")
async def send_notification(req: NotifyRequest):
    return {
        "status": "success",
        "delivery_id": req.delivery_id,
        "notification_sent": True,
        "channel": req.channel,
        "message": "Your package is out for delivery! ETA: 14:35",
        "customer_opt_out": False
    }

@app.post("/api/v1/last-mile/reschedule")
async def reschedule_delivery(req: RescheduleRequest):
    return {
        "status": "success",
        "delivery_id": req.delivery_id,
        "previous_window": "14:00-16:00",
        "new_window": {"start": req.new_window.get("start", "10:00"), "end": req.new_window.get("end", "12:00")},
        "new_date": "2026-06-01",
        "confirmation_sent": True
    }

@app.post("/api/v1/last-mile/review")
async def submit_review():
    return {
        "status": "success",
        "review_id": str(uuid.uuid4()),
        "acknowledged": True,
        "customer_satisfaction_score": 4.5
    }

@app.get("/api/v1/last-mile/metrics")
async def get_metrics():
    return {
        "status": "success",
        "on_time_delivery_pct": 94.5,
        "first_attempt_success_pct": 92.0,
        "average_delivery_time_min": 8.5,
        "customer_satisfaction": 4.3,
        "deliveries_per_driver_per_day": 45,
        "cost_per_delivery_usd": 3.25,
        "failed_attempts_pct": 4.5
    }

@app.post("/api/v1/last-mile/locker")
async def assign_locker(req: LockerRequest):
    return {
        "status": "success",
        "locker_id": "LK-042",
        "location_name": "Main Street Locker",
        "access_code": "4521",
        "locker_size": "medium",
        "expiry_hours": 48,
        "instructions": "Enter code at locker station to retrieve package"
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8243)
