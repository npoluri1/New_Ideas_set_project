"""Patch ./main.py to add src/ to sys.path before importing src.main,
because src/main.py does bare relative imports like ``from core_tech import router``
which require src/ on sys.path.
"""
from pathlib import Path

ROOT_MAIN = Path("main.py")
# We keep the docstring + import line, but switching to a path-aware shim
# because `from src.main import app` triggers src/main.py's bare
# `from core_tech import router` which only resolves when `src/` is on
# sys.path (the layout intended when src/main.py was authored).
NEW = '''"""Universal_Robotics_Brain - entry-point shim.

The project historically had two competing FastAPI entry points:

* ``./main.py``     A short stub created during initial scaffolding that only
                    registered ``domain_router`` on port 8253.
* ``./src/main.py`` The canonical FastAPI app that registers every router
                    (tech, designer, mining, social-comms, python_learn, all
                    seven python_<x>_course routers + python_hub + fallback)
                    and serves the built React dashboard on port 9221.

Running ``python main.py`` from the project root used to silently bind the
nearly-empty stub on 8253 instead of the canonical app on 9221, which is why
every new router addition appeared "missing" in the live dashboard.

The fix: this shim puts ``src/`` on sys.path so src/main.py's bare relative
imports (``from core_tech import ...``, ``from designer_router import ...``,
etc.) resolve, then re-exports ``app`` so uvicorn boots the canonical app
on port 9221 — regardless of whether the user runs ``python main.py`` from
the project root or ``python src/main.py`` from anywhere.
"""
import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from src.main import app, lifespan  # noqa: F401  (re-exported for uvicorn)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9221)
'''

if not ROOT_MAIN.exists():
    raise SystemExit(f"missing {ROOT_MAIN}")
ROOT_MAIN.write_text(NEW, encoding="utf-8")
print(f"rewrote {ROOT_MAIN}  ({len(NEW)} bytes)")
print()
print("===== new ./main.py =====")
for ln in NEW.splitlines():
    print("  | " + ln)
