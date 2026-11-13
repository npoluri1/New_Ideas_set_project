from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Financial Advisor Agent", version="1.0.0")
app.include_router(tech_router)

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    context: Optional[dict] = None

class PlanRequest(BaseModel):
    age: int
    income: float
    expenses: float
    savings: float
    goals: List[dict]
    risk_tolerance: str

class BudgetRequest(BaseModel):
    income: float
    categories: dict

class RetirementRequest(BaseModel):
    age: int
    retirement_age: int
    current_savings: float
    monthly_contribution: float
    expected_expenses: float

class DebtRequest(BaseModel):
    debts: List[dict]

conversations_db = {}

@app.post("/api/v1/advisor/chat")
async def advisor_chat(req: ChatRequest):
    session_id = req.session_id or f"SESS-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    if session_id not in conversations_db:
        conversations_db[session_id] = []
    conversations_db[session_id].append({"role": "user", "message": req.message, "timestamp": datetime.now().isoformat()})
    response = f"I understand you're asking about '{req.message}'. Based on your financial profile, I recommend reviewing your asset allocation and ensuring you have an emergency fund covering 6 months of expenses. Would you like me to create a detailed financial plan?"
    conversations_db[session_id].append({"role": "advisor", "message": response, "timestamp": datetime.now().isoformat()})
    return {"status": "success", "result": {"session_id": session_id, "response": response, "actions": [{"type": "plan", "label": "Create Financial Plan"}, {"type": "budget", "label": "Analyze Budget"}, {"type": "retirement", "label": "Check Retirement"}]}}

@app.post("/api/v1/advisor/plan")
async def financial_plan(req: PlanRequest):
    savings_rate = (req.income - req.expenses) / req.income if req.income > 0 else 0
    return {"status": "success", "result": {"plan_id": f"PLN-{datetime.now().strftime('%Y%m%d%H%M%S')}", "summary": f"Based on your profile, your current savings rate is {savings_rate:.1%}. Recommended to increase to 20%.", "recommendations": [{"category": "emergency_fund", "target": "$30,000", "status": "on_track"}, {"category": "retirement", "target": "$1.5M by 65", "status": "behind", "action": "Increase 401k to 15%"}, {"category": "investment", "allocation": "60% stocks / 30% bonds / 10% cash", "status": "moderate"}], "projections": {"optimistic": {"value_at_65": 2500000}, "moderate": {"value_at_65": 1800000}, "conservative": {"value_at_65": 1200000}}}}

@app.post("/api/v1/advisor/budget")
async def analyze_budget(req: BudgetRequest):
    total_expenses = sum(req.categories.values())
    savings = req.income - total_expenses
    savings_rate = savings / req.income if req.income > 0 else 0
    return {"status": "success", "result": {"income": req.income, "total_expenses": total_expenses, "savings": savings, "savings_rate": round(savings_rate, 2), "category_breakdown": [{"category": k, "amount": v, "pct": round(v / total_expenses * 100, 1) if total_expenses > 0 else 0} for k, v in req.categories.items()], "recommendations": ["Reduce dining out by 20%", "Review subscription services", "Increase automated savings"]}}

@app.post("/api/v1/advisor/retirement")
async def retirement_check(req: RetirementRequest):
    years_to_retirement = req.retirement_age - req.age
    projected_savings = req.current_savings + req.monthly_contribution * 12 * years_to_retirement * 1.07 ** (years_to_retirement / 2)
    replacement_ratio = req.expected_expenses / (req.expected_expenses * 0.8) if req.expected_expenses > 0 else 0
    on_track = projected_savings > req.expected_expenses * 25
    return {"status": "success", "result": {"retirement_age": req.retirement_age, "years_remaining": years_to_retirement, "current_savings": req.current_savings, "projected_savings": round(projected_savings, 2), "required_savings": round(req.expected_expenses * 25, 2), "replacement_ratio": round(replacement_ratio, 2), "on_track": on_track, "monthly_contribution_needed": round(req.expected_expenses * 0.015, 2) if not on_track else 0, "recommendations": ["Consider catch-up contributions", "Review social security benefits"]}}

@app.post("/api/v1/advisor/debt")
async def debt_strategy(req: DebtRequest):
    total_debt = sum(d["balance"] for d in req.debts)
    total_payment = sum(d["min_payment"] for d in req.debts)
    return {"status": "success", "result": {"total_debt": total_debt, "total_minimum_payment": total_payment, "strategies": {"avalanche": {"description": "Pay highest interest first", "total_interest_saved": round(total_debt * 0.15, 2), "payoff_months": 48}, "snowball": {"description": "Pay smallest balance first", "total_interest_saved": round(total_debt * 0.12, 2), "payoff_months": 52}}, "recommended_strategy": "avalanche", "debt_details": req.debts}}

@app.post("/api/v1/advisor/tax")
async def tax_optimization(financial_data: dict):
    return {"status": "success", "result": {"tax_year": 2025, "estimated_tax_liability": 45000, "potential_savings": 8500, "suggestions": [{"strategy": "Maximize 401k contribution", "savings": 3300, "limit": 23000}, {"strategy": "HSA contribution", "savings": 1200, "limit": 4150}, {"strategy": "Tax-loss harvesting", "savings": 2500}, {"strategy": "Roth IRA conversion", "savings": 1500}], "effective_tax_rate": 0.18, "marginal_tax_rate": 0.32}}

@app.get("/api/v1/advisor/goals")
async def track_goals(client_id: str = "default"):
    return {"status": "success", "result": {"goals": [{"name": "Emergency Fund", "target": 30000, "current": 25000, "progress": 0.83, "deadline": "2026-12"}, {"name": "Retirement", "target": 1500000, "current": 450000, "progress": 0.30, "deadline": "2045"}, {"name": "Home Down Payment", "target": 80000, "current": 55000, "progress": 0.69, "deadline": "2027-06"}], "overall_progress": 0.61}}

@app.post("/api/v1/advisor/profile")
async def update_profile(profile: dict):
    profile_id = f"PROF-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    return {"status": "success", "result": {"profile_id": profile_id, "updated": True, "fields_updated": list(profile.keys()), "next_review_date": "2026-07-15"}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8159)
