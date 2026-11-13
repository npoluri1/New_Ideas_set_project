from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
from datetime import datetime
import random
from core_tech import router as tech_router

app = FastAPI(title="AI Debugging Agent", version="1.0.0")
app.include_router(tech_router)

class DiagnoseRequest(BaseModel):
    description: str
    code: Optional[str] = None
    error_message: Optional[str] = None

class LocateRequest(BaseModel):
    bug_description: str
    code: str
    language: str = "python"

class FixRequest(BaseModel):
    bug_id: str
    code: str
    language: str = "python"

class AnalyzeStackRequest(BaseModel):
    stack_trace: str
    code_context: Optional[str] = None

class SimilarRequest(BaseModel):
    description: str
    max_results: int = 5

class RegressionCheckRequest(BaseModel):
    code: str
    fix: str
    test_suite: Optional[List[str]] = None

class ExplainRequest(BaseModel):
    code: str
    language: str = "python"

class StepThroughRequest(BaseModel):
    code: str
    line: int = 0

@app.post("/api/v1/debug/diagnose")
async def debug_diagnose(req: DiagnoseRequest):
    return {
        "status": "success",
        "result": {
            "bug_id": f"bug-{datetime.now().timestamp():.0f}",
            "root_cause": "Null pointer exception when user.email is not set during registration",
            "confidence": 0.93,
            "affected_file": "app/services/user_service.py:45",
            "symptoms": ["KeyError: 'email'", "Registration fails for OAuth users"]
        }
    }

@app.post("/api/v1/debug/locate")
async def debug_locate(req: LocateRequest):
    return {
        "status": "success",
        "result": {
            "bug_id": f"bug-{datetime.now().timestamp():.0f}",
            "location": "app/services/user_service.py:45",
            "issue_type": "KeyError",
            "code_context": "def create_user(data):\n    return User(email=data['email'], ...)  # Line 45 - email missing for OAuth",
            "confidence": 0.95
        }
    }

@app.post("/api/v1/debug/fix")
async def debug_fix(req: FixRequest):
    return {
        "status": "success",
        "result": {
            "bug_id": req.bug_id,
            "fix": "def create_user(data):\n    email = data.get('email') or generate_default_email(data)\n    return User(email=email, ...)",
            "change_type": "defensive_programming",
            "explanation": "Added fallback for missing email using data.get() with default",
            "testing_note": "Test with OAuth user data without email field"
        }
    }

@app.post("/api/v1/debug/analyze-stack")
async def debug_analyze_stack(req: AnalyzeStackRequest):
    return {
        "status": "success",
        "result": {
            "error_type": "ValueError",
            "message": "invalid literal for int() with base 10: 'abc'",
            "stack_frames": [
                {"file": "app/views.py", "line": 23, "function": "process_input"},
                {"file": "app/services.py", "line": 89, "function": "parse_id"}
            ],
            "root_cause": "Non-numeric string passed to int() conversion",
            "suggested_fix": "Validate input before conversion or use try/except"
        }
    }

@app.post("/api/v1/debug/similar")
async def debug_similar(req: SimilarRequest):
    return {
        "status": "success",
        "result": {
            "similar_bugs": [
                {"id": "bug-042", "description": "KeyError on missing email field", "fix": "Use .get() with default", "similarity": 0.91},
                {"id": "bug-107", "description": "AttributeError on None user object", "fix": "Add null check", "similarity": 0.72}
            ],
            "query": req.description
        }
    }

@app.post("/api/v1/debug/regression-check")
async def debug_regression_check(req: RegressionCheckRequest):
    return {
        "status": "success",
        "result": {
            "risk_score": 0.12,
            "regression_risk": "low",
            "affected_tests": ["test_user_creation", "test_oauth_registration"],
            "recommendation": "Safe to merge. Run full test suite to confirm."
        }
    }

@app.post("/api/v1/debug/explain")
async def debug_explain(req: ExplainRequest):
    return {
        "status": "success",
        "result": {
            "explanation": "This function queries the database for user records with pagination. It uses SQLAlchemy ORM to filter, order, and limit results. The function handles edge cases like empty results and invalid page numbers.",
            "complexity": "medium",
            "key_lines": [
                {"line": 5, "purpose": "Build base query"},
                {"line": 10, "purpose": "Apply pagination offset"}
            ]
        }
    }

@app.post("/api/v1/debug/step-through")
async def debug_step_through(req: StepThroughRequest):
    return {
        "status": "success",
        "result": {
            "state": {"variables": {"data": {"key": "value"}, "result": None}, "line": req.line},
            "next_steps": [
                {"line": req.line + 1, "action": "validate_input(data)"},
                {"line": req.line + 2, "action": "transform(validated)"}
            ],
            "current_line_content": "def process_request(data):"
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8124)
