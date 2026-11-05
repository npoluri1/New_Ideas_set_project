"""Universal_Robotics_Brain - entry-point shim.

Re-exports ``src.main.app`` so ``python main.py`` boots the canonical
FastAPI app on :9221 (the one the React dashboard talks to).
See ``src/main.py`` for the real application.
"""
import sys
from pathlib import Path

# src/main.py does `from core_tech import …` (core_tech.py is INSIDE src/)
# AND the shim does `from src.main import app` (needs the src package
# discoverable), so BOTH paths must be on sys.path before any import.
for _p in (Path(__file__).resolve().parent,
          Path(__file__).resolve().parent / "src"):
    _s = str(_p)
    if _s not in sys.path:
        sys.path.insert(0, _s)  # noqa: intentional one-shot path augmentation

from src.main import app  # noqa: F401  (re-exported for uvicorn)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9221)
