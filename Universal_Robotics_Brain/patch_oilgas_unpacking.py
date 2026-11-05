"""Patch the OILGAS handler unpacking bug — replace 5-tuple unpacking against
a 12-field dict with proper key access in the three OILGAS_PROBLEMS handlers."""
import os, sys, re
sys.stdout.reconfigure(encoding='utf-8')
os.chdir(r'D:/WorkSpace/Claude_Code/New_Ideas_set_project/Universal_Robotics_Brain')

path = 'src/core_tech.py'
src = open(path, 'r', encoding='utf-8').read()
n_before = len(src)

# ─── Patch 1: oilgas_problems_stats (stats handler) ─────────────────────
old1 = '\n'.join([
    '        for pid, _name, _fix, _loc, sev in items:',
    '            # Deterministic fluctuation on severity',
])
new1 = '\n'.join([
    '        for p in items:',
    '            pid   = p["id"]',
    '            _name = p["name"]',
    '            _fix  = p.get("recommended_action", "")',
    '            _loc  = p.get("location", "")',
    '            sev   = p["severity"]',
    '            # Deterministic fluctuation on severity',
])
assert src.count(old1) == 1, f'patch1 old pattern occurrence: {src.count(old1)}'
src = src.replace(old1, new1)
print('PATCH 1 stats: replaced 5-tuple unpacking with dict-key access.')

# ─── Patch 2: oilgas_problems_list (list handler) ───────────────────────
old2 = '\n'.join([
    '        for pid, name, fix, loc, sev in items:',
    '            real_severity = max(0.05, min(0.99, sev + (hash(pid + str(datetime.now().minute)) % 7 - 3) * 0.012))',
])
new2 = '\n'.join([
    '        for p in items:',
    '            pid  = p["id"]',
    '            name = p["name"]',
    '            fix  = p.get("recommended_action", "")',
    '            loc  = p.get("location", "")',
    '            sev  = p["severity"]',
    '            real_severity = max(0.05, min(0.99, sev + (hash(pid + str(datetime.now().minute)) % 7 - 3) * 0.012))',
])
assert src.count(old2) == 1, f'patch2 old pattern occurrence: {src.count(old2)}'
src = src.replace(old2, new2)
print('PATCH 2 list: replaced 5-tuple unpacking with dict-key access.')

# ─── Patch 3: oilgas_problems_simulate (find loop) ─────────────────────
old3 = '\n'.join([
    '    for cat, items in OILGAS_PROBLEMS.items():',
    '        for tup in items:',
    '            if tup[0] == pid:',
    '                found = (cat, *tup)',
    '                break',
    '        if found:',
    '            break',
    '    if not found:',
    '        raise HTTPException(status_code=404, detail=f"Problem {pid} not found")',
    '    cat, _id, _name, _fix, _loc, sev = found',
])
new3 = '\n'.join([
    '    for cat, items in OILGAS_PROBLEMS.items():',
    '        for p in items:',
    '            if p.get("id") == pid:',
    '                found = (cat, p)',
    '                break',
    '        if found:',
    '            break',
    '    if not found:',
    '        raise HTTPException(status_code=404, detail=f"Problem {pid} not found")',
    '    cat, problem = found',
    '    sev          = problem.get("severity", 0.7)',
])
assert src.count(old3) == 1, f'patch3 old pattern occurrence: {src.count(old3)}'
src = src.replace(old3, new3)
print('PATCH 3 simulate: replaced tup[0] + cat, *tup with dict-key access.')

# ─── Sanity sweep: ensure no remaining 5-tuple unpacking against OILGAS ─
remaining = re.findall(r'for\s+\w+\s*,\s*\w+\s*,\s*\w+\s*,\s*\w+\s*,\s*\w+\s+in\s+items', src)
if remaining:
    print('WARN remaining 5-tuple unpacking of items:', remaining)
else:
    print('OK no remaining 5-tuple unpacking of items.')

open(path, 'w', encoding='utf-8').write(src)
print(f'\nFile size {n_before} → {len(src)} chars (+{len(src) - n_before})')
print('Patched.', path)
