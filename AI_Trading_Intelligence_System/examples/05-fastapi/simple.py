# AUTO-DOCUMENTATION: logical comments: examples/05-fastapi/simple.py
# Purpose: Minimal but complete FastAPI application that exposes the request
#          lifecycle end-to-end: routing, pydantic validation, typed responses,
#          query parameters, and dependency injection via a shared counter.
# Execution guide: imports/configuration load first, declarations define
#          reusable behavior, and the app entry point is exposed for uvicorn.
# Run:       pip install fastapi "uvicorn[standard]"
#            uvicorn simple:app --reload --port 8189
# Test:      http://127.0.0.1:8189/docs  |  GET /health  |  POST /echo
from __future__ import annotations

from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

# AUTO-DOCUMENTATION note: this module follows the repo convention of a thin
# application layer over declarative models (compare root main.py).

app = FastAPI(
    title="FastAPI Simple — Request Lifecycle Demo",
    description="Shows routing, validation, dependencies, and error handling.",
    version="1.0.0",
)


# Purpose: Define the class `EchoRequest` and its public responsibility.
# Important: Pydantic validates payloads BEFORE the handler runs; a malformed
#            body produces a 422 with a machine-readable errors list.
class EchoRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=200)
    tags: List[str] = Field(default_factory=list)


# Purpose: Define the class `RequestCounter` and its public responsibility.
# Important: FastAPI instantiates it ONCE (default scope) and reuses it across
#            requests — the canonical way to share state with Depends().
class RequestCounter:
    def __init__(self) -> None:
        self.count = 0

    def bump(self) -> int:
        self.count += 1
        return self.count


_counter = RequestCounter()


# Purpose: Define the function `get_counter` and its public responsibility.
# Important: This dependency is injected below with `Depends(get_counter)`;
#            tests can override it without touching the routes.
def get_counter() -> RequestCounter:
    return _counter


# Purpose: Define the route `health` and its public responsibility.
@app.get("/health")
async def health() -> Dict[str, str]:
    # Purpose: Liveness probe consumed by orchestrators (see repo /health).
    return {"status": "ok"}


# Purpose: Define the route `echo` and its public responsibility.
@app.post("/echo")
async def echo(payload: EchoRequest, counter: RequestCounter = Depends(get_counter)) -> Dict[str, object]:
    # Purpose: Round-trip the validated payload plus server-side metadata.
    # Important: Dependencies are resolved right-to-left; the pydantic body is
    #            parsed first, then `Depends` providers run in declaration order.
    return {
        "echo": payload.message,
        "tag_count": len(payload.tags),
        "request_no": counter.bump(),
    }


# Purpose: Define the route `items` and its public responsibility.
@app.get("/items")
async def items(
    limit: int = Query(10, ge=1, le=100),
    prefix: Optional[str] = None,
) -> Dict[str, object]:
    # Purpose: Demonstrate query-parameter parsing with validation constraints.
    result = [f"item-{i}" for i in range(limit)]
    if prefix:
        result = [r for r in result if r.startswith(prefix)]
    if not result:
        raise HTTPException(status_code=404, detail="no items matched")
    return {"count": len(result), "items": result}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8189)
