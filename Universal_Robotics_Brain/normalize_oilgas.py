"""Normalize OILGAS_PROBLEMS so every item is a 12-field dict.
Original items were 5-tuples (id, name, recommended_action, location, severity).
Appended items are already dicts. After this script, both shapes become dicts
so handlers iterating `for p in items: p["id"]` work uniformly.
"""
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
os.chdir(r'D:/WorkSpace/Claude_Code/New_Ideas_set_project/Universal_Robotics_Brain')

# ─── Step 1: Diagnose ────────────────────────────────────────────────────
import importlib.util
spec = importlib.util.spec_from_file_location('core_tech', 'src/core_tech.py')
# Just exec the module in a controlled namespace to inspect OILGAS_PROBLEMS safely.
ns = {'__file__': 'src/core_tech.py'}
with open('src/core_tech.py', 'r', encoding='utf-8') as f:
    src = f.read()

# Carve out just the OILGAS_PROBLEMS + CATEGORY_META definitions and surrounding imports/types
# to avoid loading the whole 180k-character module. We do this via re-exec in a controlled ns.
import re, json, random
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

# A simpler approach: find the OILGAS_PROBLEMS literal in the source text and patch it.
# But OILGAS_PROBLEMS may be huge. So instead we patch the module to NORMALIZE itself
# at load time, by inserting a small normalize block right before the fastapi handlers
# that use OILGAS_PROBLEMS.iteration.

# Find the line that says `OILGAS_PROBLEMS: Dict[str, List[Dict]] = {` (or similar)
# and inject a normalize helper right BEFORE the @router.get(...problems/stats) decoration.

# Locate the first @router line that mentions /problems/stats so we can place the
# normalize call above all OILGAS handlers.
m = re.search(r'@router\.(get|post)\("/api/v1/tech/oilgas/problems/stats"\)', src)
if not m:
    print('ERROR could not find oilgas problems/stats @router decorator')
    sys.exit(1)

# Find OILGAS_PROBLEMS dict-closing brace via brace-walk from start
start_match = re.search(r'^OILGAS_PROBLEMS', src, re.MULTILINE)
if not start_match:
    print('ERROR could not find OILGAS_PROBLEMS top-level assignment')
    sys.exit(1)

# Locate MINING_PROBLEMS or any later top-level identifier to bound our search
end_anchor = re.search(r'^MINING_PROBLEMS', src, re.MULTILINE) or \
              re.search(r'^(_[A-Z_]+\s*=)', src[start_match.end():], re.MULTILINE)
if end_anchor:
    end_at = start_match.end() + (end_anchor.start() if end_anchor.start() else 0)
else:
    end_at = len(src)

# Brace-walk to find OILGAS_PROBLEMS dict close
depth = 0; opened = False; close_offset = -1
for i, ch in enumerate(src[start_match.end():end_at]):
    if ch == '{': depth += 1; opened = True
    elif ch == '}':
        depth -= 1
        if opened and depth == 0:
            close_offset = start_match.end() + i + 1   # right after the closing }
            break

if close_offset < 0:
    print('ERROR could not find OILGAS_PROBLEMS closing brace')
    sys.exit(1)

# Insert a normalize block AFTER the closing } of OILGAS_PROBLEMS dict
NORMALIZE = '''

# ─── Normalize OILGAS_PROBLEMS so every list item is a 12-field dict ───
# Original items are 5-tuples (id, name, recommended_action, location, severity).
# Appended items are already dicts. Both shapes must be uniform so handlers iterate cleanly.
if OILGAS_PROBLEMS and isinstance(OILGAS_PROBLEMS, dict):
    _norm = {}
    for _cat, _items in OILGAS_PROBLEMS.items():
        _new = []
        for _it in _items:
            try:
                if isinstance(_it, dict):
                    # Ensure all 12 keys present (fill defaults)
                    _new.append({
                        "id": _it.get("id", f"{_cat}-??"),
                        "name": _it.get("name", "Unknown issue"),
                        "severity": float(_it.get("severity", 0.6)),
                        "ai_confidence": float(_it.get("ai_confidence", 0.85)),
                        "status": _it.get("status", "open"),
                        "recommended_action": _it.get("recommended_action", "Investigate"),
                        "location": _it.get("location", "Unknown asset"),
                        "fix_velocity": float(_it.get("fix_velocity", 0.5)),
                        "cost_tolerance": float(_it.get("cost_tolerance", 0.5)),
                        "operational_impact": float(_it.get("operational_impact", 0.5)),
                        "estimated_usd_at_stake": int(_it.get("estimated_usd_at_stake", 250000)),
                        "category_name": _it.get("category_name", _cat + " · " + _cat),
                    })
                elif isinstance(_it, (tuple, list)):
                    if len(_it) >= 5:
                        _id, _name, _fix, _loc, _sev = _it[0], _it[1], _it[2], _it[3], _it[4]
                        _new.append({
                            "id": str(_id),
                            "name": str(_name),
                            "severity": float(_sev) if _sev is not None else 0.6,
                            "ai_confidence": 0.85,
                            "status": "open",
                            "recommended_action": str(_fix),
                            "location": str(_loc),
                            "fix_velocity": 0.5,
                            "cost_tolerance": 0.5,
                            "operational_impact": 0.5,
                            "estimated_usd_at_stake": 250000,
                            "category_name": _cat + " · " + _cat,
                        })
                    else:
                        _new.append({
                            "id": str(_it[0]) if _it else "?",
                            "name": "Short tuple",
                            "severity": 0.6, "ai_confidence": 0.85, "status": "open",
                            "recommended_action": "Inspect",
                            "location": "Unknown", "fix_velocity": 0.5, "cost_tolerance": 0.5,
                            "operational_impact": 0.5, "estimated_usd_at_stake": 250000,
                            "category_name": _cat + " · " + _cat,
                        })
                else:
                    _new.append({"id": str(_it), "name": "Non-typed entry", "severity": 0.5,
                                 "ai_confidence": 0.7, "status": "open",
                                 "recommended_action": "Investigate", "location": "?",
                                 "fix_velocity": 0.5, "cost_tolerance": 0.5,
                                 "operational_impact": 0.5, "estimated_usd_at_stake": 100000,
                                 "category_name": _cat + " · " + _cat})
            except Exception as _e:
                print(f"[normalize] skip item in {_cat}: {_e!r}")
                continue
        _norm[_cat] = _new
    OILGAS_PROBLEMS = _norm
'''

new_src = src[:close_offset] + NORMALIZE + src[close_offset:]
open('src/core_tech.py', 'w', encoding='utf-8').write(new_src)
print(f'Inserted normalize block at offset {close_offset}; new file size {len(new_src)} chars (+{len(new_src)-len(src)})')

# ─── Step 2: Verify import works ──────────────────────────────────────────
print('\n=== Verifying import of core_tech ===')
ns_exec = {'__name__': 'core_tech', '__file__': 'src/core_tech.py'}
try:
    exec(compile(new_src, 'src/core_tech.py', 'exec'), ns_exec)
    op = ns_exec.get('OILGAS_PROBLEMS')
    if not op:
        print('ERROR: OILGAS_PROBLEMS missing after normalize')
        sys.exit(1)
    total = 0
    for cat, items in op.items():
        if items and isinstance(items[0], dict):
            total += len(items)
        else:
            print(f'WARN {cat}: item[0]={type(items[0]).__name__ if items else "(empty)"}')
            total += len(items)
    print(f'  OILGAS_PROBLEMS total items: {total}')
    print(f'  Categories: {list(op.keys())}')
    sample = next(iter(op.values()))[0] if any(op.values()) else None
    if sample:
        print(f'  Sample item keys: {list(sample.keys())}')
        print(f'  Sample status: {sample.get("status")}, severity={sample.get("severity")}, '
              f'ai_conf={sample.get("ai_confidence"):.2f}, name={sample.get("name")[:60] if sample.get("name") else ""!r}...')
    print('  IMPORT_OK')
except Exception as e:
    import traceback; traceback.print_exc()
    print(f'ERROR during import: {e!r}')
    sys.exit(1)
