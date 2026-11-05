# AUTO-DOCUMENTATION: logical comments: examples/05-fastapi/medium.py
# Purpose: A realistic product slice — a research-notes API with a router
#          registry, dependency-injected store, pydantic schemas, typed route
#          handlers, lifespan seeding, and structured error handling. Mirrors
#          how root main.py mounts multiple APIRouters under one prefix.
# Execution guide: imports/configuration load first, declarations define
#          reusable behavior, and the FastAPI `app` entry point is exposed.
# Run:       uvicorn medium:app --reload --port 8190
from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

# ── Schemas ──────────────────────────────────────────────────────────────────


# Purpose: Define the class `NoteCreate` and its public responsibility.
# Important: Input validation rules (min/max length) live on the schema so every
#            route that accepts a note gets the same checks for free.
class NoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    body: str = Field(..., min_length=1, max_length=5000)
    tags: List[str] = Field(default_factory=list)


# Purpose: Define the class `NoteOut` and its public responsibility.
class NoteOut(NoteCreate):
    id: str
    created_at: float

    class Config:
        # Purpose: Allow constructing NoteOut directly from the store dict.
        # Important: Pydantic v2 prefers `model_config`; `orm_mode` legacy name
        #            is kept to match the repo's pydantic 2.x baseline.
        from_attributes = True


# ── Store (dependency) ────────────────────────────────────────────────────────


# Purpose: Define the class `NoteStore` and its public responsibility.
# Important: In-memory dict store swapped for a database in production; the
#            interface is what the routes depend on, so the swap is localised.
class NoteStore:
    def __init__(self) -> None:
        self._notes: Dict[str, Dict[str, object]] = {}

    def create(self, note: NoteCreate) -> Dict[str, object]:
        record = {"id": uuid.uuid4().hex[:12], "created_at": time.time(), **note.model_dump()}
        self._notes[record["id"]] = record
        return record

    def get(self, note_id: str) -> Optional[Dict[str, object]]:
        return self._notes.get(note_id)

    def list(self) -> List[Dict[str, object]]:
        return list(self._notes.values())


_store: Optional[NoteStore] = None


# Purpose: Define the function `get_store` and its public responsibility.
# Important: Dependency providers are resolved lazily per request; this one
#            returns the lifespan-initialised singleton.
def get_store() -> NoteStore:
    if _store is None:
        raise RuntimeError("store not initialised")
    return _store


# Purpose: Define the async function `require_api_key` and its public responsibility.
# Important: Header-based authz guard usable as a dependency; 401 vs 403 keep
#            authentication (who) separate from authorisation (may).
async def require_api_key(x_api_key: str = Header(...)) -> str:
    if x_api_key != "demo-key":
        raise HTTPException(status_code=401, detail="invalid api key")
    return x_api_key


# ── Lifespan + app factory ────────────────────────────────────────────────────


# Purpose: Define the async generator `lifespan` and its public responsibility.
# Important: Startup runs BEFORE the first request is served; shutdown runs
#            after the last. This replaces the deprecated on_event("startup").
@asynccontextmanager
async def lifespan(app: FastAPI):
    global _store
    _store = NoteStore()
    _store.create(NoteCreate(title="seed", body="bootstrapped note", tags=["ops"]))
    yield
    _store = None


app = FastAPI(title="Research Notes API", version="1.0.0", lifespan=lifespan)

# ── Routers, assembled like root main.py does ────────────────────────────────

notes_router = APIRouter(prefix="/notes", tags=["notes"])


# Purpose: Define the route `create_note` and its public responsibility.
@notes_router.post("", response_model=NoteOut, status_code=201)
async def create_note(payload: NoteCreate, api_key: str = Depends(require_api_key), store: NoteStore = Depends(get_store)) -> Dict[str, object]:
    # Purpose: Create a note; returns 201 with the full record.
    return store.create(payload)


# Purpose: Define the route `get_note` and its public responsibility.
@notes_router.get("/{note_id}", response_model=NoteOut)
async def get_note(note_id: str, store: NoteStore = Depends(get_store)) -> Dict[str, object]:
    record = store.get(note_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"note {note_id} not found")
    return record


# Purpose: Define the route `list_notes` and its public responsibility.
@notes_router.get("", response_model=List[NoteOut])
async def list_notes(store: NoteStore = Depends(get_store)) -> List[Dict[str, object]]:
    return store.list()


health_router = APIRouter(tags=["ops"])


# Purpose: Define the route `liveness` and its public responsibility.
@health_router.get("/healthz")
async def liveness() -> Dict[str, str]:
    return {"status": "ok"}


# Purpose: Assemble the app exactly like main.py: prefixed routers mounted on
#          the root application so clients get a stable namespace.
# Important: Each `include_router` copies the routes into the app's routing
#            table; the prefix is prepended to every path at mount time.
app.include_router(notes_router, prefix="/api/v1")
app.include_router(health_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8190)
