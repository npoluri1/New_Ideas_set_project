"""End-to-end verification of Universal_Robotics_Brain after surgical fixes.

1) ast.parse-validate ALL router .py files
2) Probe whether :9221 is already bound
3) Start FastAPI server detached on :9221
4) Curl-test all critical endpoints (Python Hub + courses + dashboard health)
"""
from __future__ import annotations
import ast
import json
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SERVER_LOG = ROOT / "server.log"


def sp(t: str) -> None:
    """Print with ASCII fallback for Windows consoles."""
    try:
        print(t)
    except UnicodeEncodeError:
        print(t.encode("ascii", "replace").decode("ascii"))


# ─── STEP 1 — AST parse all router files ────────────────────────────────────
sp("=== STEP 1: ast.parse ALL router files ===")
FILES = [
    "src/python_ai_course_router.py",
    "src/python_behave_course_router.py",
    "src/python_biopython_course_router.py",
    "src/python_bokeh_course_router.py",
    "src/python_bs4_course_router.py",
    "src/python_concurrency_course_router.py",
    "src/python_cryptography_course_router.py",
    "src/python_fastapi_course_router.py",
    "src/python_jupyter_course_router.py",
    "src/python_jython_course_router.py",
    "src/python_learn_router.py",
    "src/python_matplotlib_course_router.py",
    "src/python_ml_course_router.py",
    "src/python_prompting_course_router.py",
    "src/python_finetuning_lora_course_router.py",
    "src/mining_geo_router.py",
    "src/socialcomms_router.py",
    "src/designer_router.py",
    "src/fallback_router.py",
]

passed = failed = 0
for f in FILES:
    p = ROOT / f
    if not p.exists():
        sp(f"  SKIP (missing): {f}")
        continue
    try:
        ast.parse(p.read_text(encoding="utf-8"))
        sp(f"  OK : {f}")
        passed += 1
    except SyntaxError as e:
        sp(f"  FAIL: {f}  L{e.lineno}: {e.msg}")
        failed += 1
    except Exception as e:
        sp(f"  FAIL: {f}  {type(e).__name__}: {e}")
        failed += 1

sp(f"PARSE RESULT: {passed} OK / {failed} FAIL")
if failed:
    sp("ABORT — broken Python files; fix before starting server.")
    sys.exit(2)

# Make the 19-tech routers importable from src/ inventory (extra sanity)
sp("--- Inventory parity ---")
src_files = sorted((ROOT / "src").glob("*.py"))
sp(f"  src/*.py = {len(src_files)} files")

# ─── STEP 2 — Port :9221 status ────────────────────────────────────────────
sp("=== STEP 2: Port :9221 status ===")
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.settimeout(1)
try:
    s.connect(("127.0.0.1", 9221))
    sp("  :9221 already bound (server already running)")
    s.close()
    PRIOR_RUNNING = True
except (socket.timeout, ConnectionRefusedError, OSError) as e:
    sp(f"  :9221 free ({type(e).__name__})")
    PRIOR_RUNNING = False

# ─── STEP 3 — Start FastAPI server detached on :9221 ───────────────────────
sp("=== STEP 3: Start FastAPI server detached on :9221 ===")
log_f = open(SERVER_LOG, "w", encoding="utf-8")
proc = subprocess.Popen(
    [str(ROOT / ".venv/Scripts/python.exe"), str(ROOT / "src/main.py")],
    cwd=str(ROOT),
    stdout=log_f,
    stderr=subprocess.STDOUT,
)
sp(f"  Started PID={proc.pid}; logs -> {SERVER_LOG}")

ready = False
for i in range(40):
    time.sleep(1)
    sk = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sk.settimeout(1)
    try:
        sk.connect(("127.0.0.1", 9221))
        sk.close()
        sp(f"  bound=True (after {i+1}s)")
        ready = True
        break
    except (socket.timeout, ConnectionRefusedError, OSError):
        pass

if not ready:
    sp("  bound=False after 40s — server failed to start")
    sp("---- last 60 lines of server.log ----")
    log_text = SERVER_LOG.read_text(encoding="utf-8", errors="replace")
    for line in log_text.splitlines()[-60:]:
        sp(f"  | {line}")
    sys.exit(3)

# ─── STEP 4 — HTTP probes ──────────────────────────────────────────────────
sp("=== STEP 4: HTTP probes ===")


def http_call(url: str, body: dict | None = None, method: str = "GET") -> tuple[int, str]:
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if data else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read().decode("utf-8", errors="replace")[:400]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")[:400]
    except Exception as e:
        return 0, f"{type(e).__name__}: {e}"


ENDPOINTS = [
    ("GET", "/"),
    ("GET", "/health"),
    ("GET", "/api/v1/tech/features/status"),
    ("POST", "/api/v1/learn/python/courses", {}),
    ("POST", "/api/v1/learn/python/prompting-course", {}),
    ("POST", "/api/v1/learn/python/prompting-course/chapter", {"id": "pp_anthropic_practices"}),
    ("POST", "/api/v1/learn/python/prompting-course/chapter", {"id": "pp_zero_shot"}),
    ("POST", "/api/v1/learn/python/fine-tuning-lora-course", {}),
    ("POST", "/api/v1/learn/python/fine-tuning-lora-course/chapter", {"id": "ft_milestone"}),
    ("POST", "/api/v1/learn/python/ai-course", {}),
    ("POST", "/api/v1/learn/python/fastapi-course", {}),
    ("POST", "/api/v1/learn/python/ml-course", {}),
]

ok_count = 0
for entry in ENDPOINTS:
    method = entry[0]
    path = entry[1]
    body = entry[2] if len(entry) > 2 else None
    url = f"http://127.0.0.1:9221{path}"
    if method == "POST":
        code, txt = http_call(url, body, "POST")
    else:
        code, txt = http_call(url, None, "GET")
    tag = "OK  " if code in (200, 307) else "FAIL"
    sp(f"  {method} {path}  -> {code}  [{tag}]")
    sp(f"      body: {txt[:160].replace(chr(10), '|')}")
    if code in (200, 307):
        ok_count += 1

sp(f"=== SUMMARY: parse={passed}/{passed+failed}  endpoints={ok_count}/{len(ENDPOINTS)} ===")
sp(f"FastAPI server PID={proc.pid} (still running)")
sp(f"TO STOP LATER:  taskkill /F /PID {proc.pid}")
sp(f"Logs:           {SERVER_LOG}")
