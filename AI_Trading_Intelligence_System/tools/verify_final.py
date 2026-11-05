"""Verify both documentation files are in correct final state after recovery."""
# AUTO-DOCUMENTATION: logical comments: tools/verify_final.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import re, sys

# Purpose: Define the function `check` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def check(path):
    print(f"\n{'='*60}")
    print(f"  {path}")
    print(f"{'='*60}")
    try:
        with open(path, encoding='utf-8') as f:
            s = f.read()
    except FileNotFoundError:
        print("  FILE NOT FOUND")
        return {"ok": False}
    
    result = {"ok": True, "issues": []}
    
    # Basic stats
    lines = s.count('\n')
    print(f"  Size: {len(s)} bytes, {lines} lines")
    
    # Section headings
    headings = re.findall(r'^## (\d+)\. ', s, re.M)
    if headings:
        print(f"  Sections: {', '.join(headings)}")
    
    # Check expected markers
    if "COMPLETE" in path:
        markers = {
            '### 2.13 Expanded Tech Stack (2026 Edition)': (1, 'master map §2.13'),
            '## 25. AI Fundamentals': (1, 'section 25'),
            '## 35. Free Models': (1, 'section 35'),
            'Total technologies mapped: 107': (0, 'old 107 footer'),
            'Total technologies mapped: 162': (1, 'new 162 footer'),
        }
    else:
        markers = {
            '## 7. Tech Layer Atlas': (1, 'section 7'),
            '## 8. AWS-Inspired End-to-End Flow': (1, 'section 8'),
            '*Generated: 2026-07-27 | Version: 2.0.0*': (1, 'footer'),
        }
    
    for marker, (expected, label) in markers.items():
        c = s.count(marker)
        if c != expected:
            status = f"ISSUE (expected {expected}, got {c})"
            result["issues"].append(f"{label}: expected {expected}, got {c}")
            result["ok"] = False
        else:
            status = "OK"
        print(f"  [{status:>6}] {label}: count={c}")
    
    # Fence balance
    fences = s.count('```')
    if fences % 2 != 0:
        result["issues"].append(f"Unbalanced fences: {fences}")
        result["ok"] = False
    print(f"  [{'OK' if fences % 2 == 0 else 'ISSUE':>6}] Fence pairs: {fences // 2} (total {fences})")
    
    # Details/summary balance
    details_open = s.count('<details>')
    details_close = s.count('</details>')
    if details_open != details_close:
        result["issues"].append(f"Unbalanced <details>: open={details_open} close={details_close}")
        result["ok"] = False
    print(f"  [{'OK' if details_open == details_close else 'ISSUE':>6}] <details>: open={details_open}, close={details_close}")
    
    # Placement check (COMPLETE only)
    if "COMPLETE" in path:
        m213 = s.find('### 2.13 Expanded Tech Stack')
        m3 = s.find('## 3. End-to-End Request Walkthrough')
        if 0 < m213 < m3:
            print(f"  [    OK] §2.13 placement: BEFORE §3 (idx {m213} < {m3})")
        else:
            result["issues"].append(f"§2.13 placement WRONG: idx {m213} vs §3 idx {m3}")
            result["ok"] = False
    
    # Last lines
    print(f"  Last 3 lines:")
    for line in s.splitlines()[-3:]:
        print(f"    {line}")
    
    return result

print("="*60)
print("  FINAL STATE VERIFICATION — Recovery v6")
print("="*60)
r1 = check("COMPLETE_SYSTEM_DOCUMENTATION.md")
r2 = check("SYSTEM_ARCHITECTURE.md")

print(f"\n{'='*60}")
if r1["ok"] and r2["ok"]:
    print("  ✅ BOTH DOCS IN CORRECT STATE — All checks pass")
else:
    print("  ❌ ISSUES FOUND:")
    for r, name in [(r1, "COMPLETE"), (r2, "SYSTEM")]:
        if not r["ok"]:
            for issue in r["issues"]:
                print(f"    - [{name}] {issue}")
print(f"{'='*60}")
