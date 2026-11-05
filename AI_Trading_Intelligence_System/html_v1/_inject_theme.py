"""
One-shot CSS injector: append the Python-backend dark theme token block
to AI_TechStack_Styles.css so EVERY existing html_v1/*.html file (and the
new LANDING / DOCS / TRADING / OBSERVABILITY pages) inherits the same
deep-navy / glass-morphism palette without any per-file edits.

Run once:  python html_v1/_inject_theme.py
Re-runnable: idempotent — injects only when the marker is absent.
"""
# AUTO-DOCUMENTATION: logical comments: html_v1/_inject_theme.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CSS = ROOT / "AI_TechStack_Styles.css"
MARKER = "/* PYTHON_BACKEND_THEME_INJECTION_MARKER */"

block = """
/* PYTHON_BACKEND_THEME_INJECTION_MARKER --------
   Shared by every html_v1 page so the on-disk HTML files all match
   the backend Python dark palette. Override at higher specificity
   if a single page needs its own tweaks.
--------------------------------------------------- */
:root.python-theme,
.python-themed {
  --py-bg-0: #04041a;
  --py-bg-1: #0a0a2a;
  --py-bg-2: #12123a;
  --py-bg-3: #1a1a3e;
  --py-card: rgba(18, 18, 42, 0.85);
  --py-glass: rgba(255, 255, 255, 0.04);
  --py-border: rgba(79, 195, 247, 0.22);
  --py-border-strong: rgba(79, 195, 247, 0.45);
  --py-text: #e8eaf6;
  --py-muted: #9aa0c0;
  --py-accent: #4fc3f7;
  --py-accent-2: #00e5ff;
  --py-purple: #b388ff;
  --py-pink: #ff80ab;
  --py-green: #69f0ae;
  --py-orange: #ffab40;
  --py-red: #ff5252;
  --py-yellow: #ffd740;
  --py-shadow-1: 0 4px 24px rgba(0, 0, 0, .35);
  --py-shadow-2: 0 0 40px rgba(79, 195, 247, .25);
  --py-gradient-hero:
    radial-gradient(ellipse at 20% 30%, rgba(79,195,247,.18) 0%, transparent 55%),
    radial-gradient(ellipse at 80% 70%, rgba(179,136,255,.16) 0%, transparent 55%),
    radial-gradient(ellipse at 50% 100%, rgba(255,128,171,.10) 0%, transparent 60%);
  --py-gradient-bg: linear-gradient(135deg, #04041a 0%, #0a0a2a 50%, #120e30 100%);
}

body.python-themed,
body.python-theme {
  background: var(--py-gradient-bg) !important;
  color: var(--py-text) !important;
  background-attachment: fixed !important;
}
body.python-themed::before {
  content: "";
  position: fixed; inset: 0;
  background: var(--py-gradient-hero);
  pointer-events: none;
  z-index: 0;
  animation: pyThemeShift 18s ease-in-out infinite;
}
@keyframes pyThemeShift {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.75; }
}

.python-themed h1, .python-themed h2, .python-themed h3, .python-themed h4 {
  background: linear-gradient(135deg, var(--py-accent), var(--py-purple), var(--py-pink));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
.python-themed section,
.python-themed header,
.python-themed footer,
.python-themed .card-3d,
.python-themed table,
.python-themed .arch-diagram {
  background: var(--py-card);
  backdrop-filter: blur(12px);
  border: 1px solid var(--py-border) !important;
  border-radius: 14px;
  box-shadow: var(--py-shadow-1);
  position: relative;
  z-index: 1;
}
.python-themed .tech-tag { background: rgba(79, 195, 247, .10); color: var(--py-accent); }
.python-themed code,
.python-themed pre { background: #0d1117 !important; color: #c9d1d9 !important; }
.python-themed .gradient-border { box-shadow: var(--py-shadow-2) !important; }
/* --------- end Python-theme injection --------- */
"""

text = CSS.read_text(encoding="utf-8")
if MARKER in text:
    print(f"  THEME_ALREADY_INJECTED in {CSS.name}")
else:
    CSS.write_text(text.rstrip() + "\n\n" + block, encoding="utf-8")
    print(f"  +INJECTED Python theme into {CSS.name}  (now {len(text) + len(block)} bytes)")
