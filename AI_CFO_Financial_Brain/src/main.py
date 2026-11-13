from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
from datetime import datetime
import random
from core_tech import router as tech_router

app = FastAPI(title="AI CFO Financial Brain", version="1.0.0")
app.include_router(tech_router)

class BudgetRequest(BaseModel):
    department: str
    fiscal_year: int = 2026
    total_budget: Optional[float] = None

class ForecastRequest(BaseModel):
    metric: str = "revenue"
    months_ahead: int = 12
    historical_data: Optional[List[float]] = None

class CashflowRequest(BaseModel):
    period: str = "30d"
    transactions: Optional[List[dict]] = None

class FinancialStatementRequest(BaseModel):
    statement_type: str = "income_statement"
    period: str = "quarterly"

class ScenarioRequest(BaseModel):
    assumptions: dict
    horizon_months: int = 12

class VarianceRequest(BaseModel):
    budgeted: dict
    actual: dict

class UnitEconomicsRequest(BaseModel):
    revenue: float
    costs: dict
    customers: int = 1

class ValuationRequest(BaseModel):
    revenue: float
    growth_rate: float = 0.3
    margin: float = 0.2
    method: str = "comparable"

@app.post("/api/v1/cfo/budget")
async def cfo_budget(req: BudgetRequest):
    return {
        "status": "success",
        "result": {
            "department": req.department,
            "fiscal_year": req.fiscal_year,
            "total_budget": req.total_budget or 500000,
            "allocations": {
                "salaries": 300000,
                "tools": 50000,
                "operations": 80000,
                "projects": 70000
            },
            "budget_status": "on_track",
            "spent_to_date": 125000,
            "remaining": 375000
        }
    }

@app.post("/api/v1/cfo/forecast")
async def cfo_forecast(req: ForecastRequest):
    return {
        "status": "success",
        "result": {
            "metric": req.metric,
            "horizon_months": req.months_ahead,
            "forecast": [
                {"month": f"Month {i+1}", "projected": round(100000 * (1.05 ** (i+1)), 2), "lower_bound": round(90000 * (1.03 ** (i+1)), 2), "upper_bound": round(110000 * (1.07 ** (i+1)), 2)}
                for i in range(min(req.months_ahead, 12))
            ],
            "growth_rate": "5% MoM",
            "confidence": "medium"
        }
    }

@app.post("/api/v1/cfo/cashflow")
async def cfo_cashflow(req: CashflowRequest):
    return {
        "status": "success",
        "result": {
            "period": req.period,
            "opening_balance": 250000,
            "inflows": 180000,
            "outflows": 145000,
            "net_cashflow": 35000,
            "closing_balance": 285000,
            "burn_rate_daily": 4833,
            "runway_days": 59,
            "status": "healthy"
        }
    }

@app.post("/api/v1/cfo/financial-statement")
async def cfo_financial_statement(req: FinancialStatementRequest):
    return {
        "status": "success",
        "result": {
            "type": req.statement_type,
            "period": req.period,
            "data": {
                "revenue": 2500000,
                "cogs": 750000,
                "gross_profit": 1750000,
                "operating_expenses": 1200000,
                "ebitda": 550000,
                "net_income": 385000,
                "key_metrics": {"gross_margin": "70%", "ebitda_margin": "22%", "net_margin": "15.4%"}
            }
        }
    }

@app.post("/api/v1/cfo/scenario")
async def cfo_scenario(req: ScenarioRequest):
    return {
        "status": "success",
        "result": {
            "assumptions": req.assumptions,
            "horizon_months": req.horizon_months,
            "scenarios": {
                "base": {
                    "revenue": round(200000 * (1 + req.assumptions.get("growth_rate", 0.05)) ** 12, 2),
                    "profit": round(40000 * (1 + req.assumptions.get("profit_growth", 0.03)) ** 12, 2)
                },
                "optimistic": {"revenue": 420000, "profit": 120000},
                "pessimistic": {"revenue": 280000, "profit": 15000}
            },
            "recommendation": "Proceed with base case, monitor growth rate monthly"
        }
    }

@app.post("/api/v1/cfo/variance")
async def cfo_variance(req: VarianceRequest):
    variances = {}
    for k in req.budgeted:
        if k in req.actual:
            v = ((req.actual[k] - req.budgeted[k]) / req.budgeted[k]) * 100
            variances[k] = {"budgeted": req.budgeted[k], "actual": req.actual[k], "variance_pct": round(v, 1)}
    return {
        "status": "success",
        "result": {
            "variances": variances,
            "favorable": sum(1 for v in variances.values() if v["variance_pct"] < 5),
            "unfavorable": sum(1 for v in variances.values() if v["variance_pct"] >= 5)
        }
    }

@app.post("/api/v1/cfo/unit-economics")
async def cfo_unit_economics(req: UnitEconomicsRequest):
    total_cost = sum(req.costs.values()) if req.costs else req.revenue * 0.7
    return {
        "status": "success",
        "result": {
            "revenue_per_unit": round(req.revenue / req.customers, 2),
            "cost_per_unit": round(total_cost / req.customers, 2),
            "margin_per_unit": round((req.revenue - total_cost) / req.customers, 2),
            "ltv": round(req.revenue * 2.5 / req.customers, 2) if req.customers else 0,
            "recommended_cac_target": round(req.revenue * 0.15 / req.customers, 2) if req.customers else 0,
            "ltv_cac_ratio": 12.5
        }
    }

@app.post("/api/v1/cfo/valuation")
async def cfo_valuation(req: ValuationRequest):
    return {
        "status": "success",
        "result": {
            "method": req.method,
            "valuations": [
                {"method": "Revenue Multiple (10x)", "value": round(req.revenue * 10, 2)},
                {"method": "DCF (12% discount)", "value": round(req.revenue * 8.5, 2)},
                {"method": "Comparable Analysis", "value": round(req.revenue * 9.2, 2)}
            ],
            "estimated_valuation": round(req.revenue * 9.2, 2),
            "range": f"${round(req.revenue * 7, 2):,} - ${round(req.revenue * 12, 2):,}"
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8134)
