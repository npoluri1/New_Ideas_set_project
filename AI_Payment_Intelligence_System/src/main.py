from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Payment Intelligence System", version="1.0.0")
app.include_router(tech_router)

class PaymentRequest(BaseModel):
    amount: float
    currency: str
    sender_id: str
    recipient_id: str
    payment_method: str
    description: Optional[str] = None

class RouteRequest(BaseModel):
    amount: float
    currency: str
    target_currency: str
    payment_method: str

class FXRequest(BaseModel):
    source_currency: str
    target_currency: str
    amount: float

class RefundRequest(BaseModel):
    transaction_id: str
    amount: Optional[float] = None
    reason: str

@app.post("/api/v1/payments/process")
async def process_payment(req: PaymentRequest):
    txn_id = f"TXN-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    fee = round(req.amount * 0.025, 2)
    return {"status": "success", "result": {"transaction_id": txn_id, "amount": req.amount, "currency": req.currency, "fee": fee, "net_amount": round(req.amount - fee, 2), "status": "completed", "processing_time_ms": 145, "payment_method": req.payment_method, "routing_info": {"channel": "visa_direct", "processor": "stripe", "settlement_time": "T+1"}}}

@app.post("/api/v1/payments/route")
async def optimal_route(req: RouteRequest):
    return {"status": "success", "result": {"recommended_routes": [{"channel": "ach", "cost": round(req.amount * 0.008, 2), "speed": "T+2", "reliability": 0.99}, {"channel": "wire", "cost": round(req.amount * 0.015, 2), "speed": "Same day", "reliability": 0.995}, {"channel": "card", "cost": round(req.amount * 0.025, 2), "speed": "Instant", "reliability": 0.98}], "recommended": "ach", "savings_vs_current": round(req.amount * 0.012, 2)}}

@app.get("/api/v1/payments/fees")
async def analyze_fees(period: str = "monthly"):
    return {"status": "success", "result": {"period": period, "total_fees": 125000, "fee_breakdown": {"interchange": 62500, "processor": 37500, "assessment": 18750, "other": 6250}, "effective_rate": 0.021, "fee_by_method": {"credit_card": 0.028, "debit_card": 0.015, "ach": 0.008, "wire": 0.025}, "optimization_potential": 35000, "recommendations": ["Increase ACH usage for high-value transactions", "Negotiate interchange rates for volume > $10M"]}}

@app.post("/api/v1/payments/fx")
async def fx_optimization(req: FXRequest):
    return {"status": "success", "result": {"source": req.source_currency, "target": req.target_currency, "amount": req.amount, "converted_amount": round(req.amount * 1.085, 2), "rate": 1.0850, "mid_market_rate": 1.0820, "markup": 0.0030, "best_timing": "Now - rate expected to move unfavorably", "alternatives": [{"provider": "wise", "rate": 1.0835, "fee": round(req.amount * 0.005, 2)}, {"provider": "revolut", "rate": 1.0840, "fee": round(req.amount * 0.004, 2)}], "savings_available": round(req.amount * 0.002, 2)}}

@app.post("/api/v1/payments/reconciliation")
async def reconcile_payments(batch_id: str = None):
    return {"status": "success", "result": {"batch_id": batch_id or "BATCH-20260530", "total_transactions": 12500, "matched": 12375, "unmatched": 125, "match_rate": 0.99, "discrepancies": [{"transaction_id": "TXN-0001", "expected": 150.00, "actual": 149.85, "difference": 0.15, "reason": "fee_variance"}], "summary": {"total_volume": 2500000, "total_fees": 50000, "total_settled": 2450000}}}

@app.get("/api/v1/payments/analytics")
async def payment_analytics():
    return {"status": "success", "result": {"total_volume": 50000000, "total_transactions": 250000, "avg_transaction": 200, "success_rate": 0.98, "avg_processing_time": 0.035, "payment_method_distribution": {"credit_card": 0.45, "debit_card": 0.30, "ach": 0.15, "wire": 0.05, "digital_wallet": 0.05}, "hourly_volume_peak": "14:00-15:00", "top_merchants": [{"merchant": "Amazon", "volume": 5000000}, {"merchant": "Walmart", "volume": 3500000}]}}

@app.get("/api/v1/payments/methods")
async def list_methods():
    return {"status": "success", "result": {"payment_methods": [{"method": "credit_card", "providers": ["visa", "mastercard", "amex"], "avg_cost": 0.025, "success_rate": 0.97}, {"method": "debit_card", "providers": ["visa", "mastercard"], "avg_cost": 0.015, "success_rate": 0.98}, {"method": "ach", "providers": ["nacha"], "avg_cost": 0.008, "success_rate": 0.99}, {"method": "digital_wallet", "providers": ["paypal", "apple_pay", "google_pay"], "avg_cost": 0.030, "success_rate": 0.96}]}}

@app.post("/api/v1/payments/refund")
async def process_refund(req: RefundRequest):
    refund_id = f"REF-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    return {"status": "success", "result": {"refund_id": refund_id, "original_transaction": req.transaction_id, "amount": req.amount, "reason": req.reason, "status": "processed", "estimated_arrival": "T+3", "fee_reversal": 0}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8165)
