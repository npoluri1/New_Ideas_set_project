from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Hospital Operating System", version="1.0.0")
app.include_router(tech_router)

class AdmitRequest(BaseModel):
    patient_name: str
    department: str
    admission_type: str
    diagnosis: str
    insurance_info: dict

class DischargeRequest(BaseModel):
    patient_id: str
    discharge_summary: str
    follow_up_instructions: Optional[str] = None

class OrderRequest(BaseModel):
    patient_id: str
    order_type: str
    order_details: dict
    ordering_physician: str

patients_db = {}

@app.post("/api/v1/hospital/admit")
async def admit_patient(req: AdmitRequest):
    patient_id = f"PT-{len(patients_db)+1:07d}"
    patients_db[patient_id] = {"status": "admitted", "department": req.department, "admitted_at": datetime.now().isoformat()}
    return {"status": "success", "result": {"patient_id": patient_id, "room": "301B", "bed": "B", "estimated_length_of_stay": "3 days", "admitting_physician": "Dr. AI On-Call", "status": "admitted"}}

@app.post("/api/v1/hospital/discharge")
async def discharge_patient(req: DischargeRequest):
    if req.patient_id not in patients_db:
        raise HTTPException(status_code=404, detail="Patient not found")
    patients_db[req.patient_id]["status"] = "discharged"
    return {"status": "success", "result": {"patient_id": req.patient_id, "discharge_time": datetime.now().isoformat(), "discharge_type": "home", "follow_up": "Primary care follow-up in 1 week", "medications": ["Amoxicillin 500mg TID x7d"], "summary": req.discharge_summary}}

@app.get("/api/v1/hospital/beds")
async def bed_availability():
    return {"status": "success", "result": {"total_beds": 500, "occupied": 412, "available": 88, "by_department": {"emergency": {"total": 50, "available": 8}, "icu": {"total": 30, "available": 4}, "surgery": {"total": 80, "available": 12}, "general": {"total": 340, "available": 64}}, "predicted_occupancy_24h": 0.88}}

@app.get("/api/v1/hospital/or-schedule")
async def or_schedule(date: str = "today"):
    return {"status": "success", "result": {"date": date, "total_or_rooms": 12, "scheduled_cases": 28, "utilization": 0.72, "cases": [{"room": "OR-1", "time": "07:00-09:00", "procedure": "Cholecystectomy", "surgeon": "Dr. Smith"}, {"room": "OR-2", "time": "08:00-10:30", "procedure": "Hip Replacement", "surgeon": "Dr. Jones"}], "delays": [], "available_slots": 4}}

@app.post("/api/v1/hospital/staff-schedule")
async def optimize_schedule(department: str, date_range: str):
    return {"status": "success", "result": {"department": department, "schedule": [{"role": "RN", "staff_needed": 12, "scheduled": 12, "overtime": 2}, {"role": "MD", "staff_needed": 4, "scheduled": 4, "overtime": 0}, {"role": "CNA", "staff_needed": 8, "scheduled": 7, "gap": 1}], "optimization_savings": 15000, "patient_to_nurse_ratio": 4.5, "certification_compliance": 1.0}}

@app.get("/api/v1/hospital/inventory")
async def inventory_levels(category: str = "all"):
    return {"status": "success", "result": {"items": [{"item": "PPE - N95 Masks", "stock": 5000, "reorder_point": 2000, "status": "adequate"}, {"item": "IV Fluids", "stock": 3000, "reorder_point": 1000, "status": "adequate"}, {"item": "Medication - Amoxicillin", "stock": 2500, "reorder_point": 500, "status": "adequate"}], "stockouts": [], "expiring_soon": [], "predicted_usage_next_30d": 0.85}}

@app.post("/api/v1/hospital/orders")
async def place_order(req: OrderRequest):
    return {"status": "success", "result": {"order_id": f"ORD-{datetime.now().strftime('%Y%m%d%H%M%S')}", "patient_id": req.patient_id, "order_type": req.order_type, "status": "active", "ordered_at": datetime.now().isoformat(), "estimated_completion": "1 hour", "department_routed_to": req.order_details.get("department", "pharmacy")}}

@app.get("/api/v1/hospital/analytics")
async def hospital_analytics():
    return {"status": "success", "result": {"occupancy_rate": 0.82, "avg_length_of_stay": 4.2, "readmission_rate_30d": 0.08, "er_wait_time_min": 25, "or_utilization": 0.72, "patient_satisfaction": 4.2, "mortality_rate": 0.018, "hospital_acquired_infections": 0.002, "discharges_today": 125, "admissions_today": 118}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8179)
