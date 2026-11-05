"""
tools/recover_dupes.py (v6) — Restore content that v5 over-cut.

After v5, the docs lost:
  * COMPLETE_SYSTEM_DOCUMENTATION.md: §25..§35 + "162" footer (cut too aggressively)
  * SYSTEM_ARCHITECTURE.md: SYSTEM footer (stripped along with the v3 mirror's trailing separator)

v6 strategy:
  * COMPLETE: re-append §25..§35 from tools/sections/ + the "162" footer after §24
  * SYSTEM: re-append the SYSTEM footer at the end of the doc
  * Idempotent: detects whether the content is already present and skips if so

Run as:  python tools/recover_dupes.py
"""
# AUTO-DOCUMENTATION: logical comments: tools/recover_dupes.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECTIONS_DIR = ROOT / "tools" / "sections"
COMPLETE = ROOT / "COMPLETE_SYSTEM_DOCUMENTATION.md"
SYSTEM = ROOT / "SYSTEM_ARCHITECTURE.md"

COMPLETE_FOOTER_NEW = "*Verified: 2026-07-27 | Total technologies mapped: 162 (107 original + 55 expanded) | Lines verified: 67/67 spot-check passed*"
SYSTEM_FOOTER = "*Generated: 2026-07-27 | Version: 2.0.0*"

# Sections that v5 stripped (need to restore)
COMPLETE_RESTORE_SECTIONS = [
    "s25_ai_fundamentals.md",
    "s26_evolution.md",
    "s27_roadmap.md",
    "s28_aws.md",
    "s29_python_libs.md",
    "s30_llm_choices.md",
    "s31_production.md",
    "s32_universal_prompt.md",
    "s33_usecases.md",
    "s34_compliance.md",
    "s35_free.md",
]


# Purpose: Define the function `_write_with_backup` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _write_with_backup(path: Path, content: str) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    bak = path.with_suffix(path.suffix + f".bak.{ts}")
    shutil.copy2(path, bak)
    path.write_text(content, encoding="utf-8")
    print(f"  -> wrote {path.relative_to(ROOT)} ({len(content)} bytes); backup at {bak.relative_to(ROOT)}")
    return bak


# Purpose: Define the function `_read_section` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _read_section(fname: str) -> str:
    body = (SECTIONS_DIR / fname).read_text(encoding="utf-8")
    if not body.endswith("\n"):
        body += "\n"
    return body


# Purpose: Define the function `restore_complete` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def restore_complete() -> tuple[bool, int]:
    """Re-append §25..§35 + "162" footer to COMPLETE if missing."""
    src = COMPLETE.read_text(encoding="utf-8")
    # If §25 is already present, skip
    if "## 25. AI Fundamentals" in src:
        print(f"  -> COMPLETE: §25..§35 already present; skipping restore")
        return False, len(src)

    # Append after the existing content (the doc currently ends with §24)
    new_block_parts = ["\n\n---\n\n"]
    for fname in COMPLETE_RESTORE_SECTIONS:
        new_block_parts.append(_read_section(fname))
        new_block_parts.append("\n\n---\n\n")
    new_block_parts.append(COMPLETE_FOOTER_NEW)
    new_block_parts.append("\n")
    new_block = "".join(new_block_parts)

    out = src.rstrip() + "\n" + new_block
    _write_with_backup(COMPLETE, out)
    return True, len(out)


# Purpose: Define the function `restore_system` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def restore_system() -> tuple[bool, int]:
    """Re-append SYSTEM footer to SYSTEM if missing."""
    src = SYSTEM.read_text(encoding="utf-8")
    if SYSTEM_FOOTER in src:
        print(f"  -> SYSTEM: footer already present; skipping restore")
        return False, len(src)

    out = src.rstrip() + "\n\n---\n\n" + SYSTEM_FOOTER + "\n"
    _write_with_backup(SYSTEM, out)
    return True, len(out)


# Purpose: Define the function `validate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def validate(path: Path, expected: dict) -> dict:
    txt = path.read_text(encoding="utf-8")
    bt = txt.count("```")
    return {
        "path": str(path.relative_to(ROOT)),
        "size_bytes": len(txt),
        "backticks_total": bt,
        "backticks_even": bt % 2 == 0,
        "details_balanced": txt.count("<details>") == txt.count("</details>"),
        "summary_balanced": txt.count("<summary>") == txt.count("</summary>"),
        **{k: txt.count(v) for k, v in expected.items()},
    }


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main() -> None:
    print("=== RESTORE COMPLETE (§25..§35 + '162' footer) ===")
    c_changed, c_size = restore_complete()
    print(f"COMPLETE: changed={c_changed}, size={c_size} bytes")

    print()
    print("=== RESTORE SYSTEM (footer) ===")
    s_changed, s_size = restore_system()
    print(f"SYSTEM  : changed={s_changed}, size={s_size} bytes")

    print()
    print("=== VALIDATE ===")
    complete_expected = {
        "sec_25_count": "## 25. AI Fundamentals",
        "sec_26_count": "## 26. AI Evolution",
        "sec_35_count": "## 35. Free Models",
        "footer_162_count": "Total technologies mapped: 162",
        "footer_107_count": "Total technologies mapped: 107",
        "sec_2_13_count": "### 2.13 Expanded Tech Stack (2026 Edition)",
    }
    system_expected = {
        "sec_7_count": "## 7. Tech Layer Atlas",
        "sec_8_count": "## 8. AWS-Inspired End-to-End Flow",
        "system_footer_count": SYSTEM_FOOTER,
    }

    c_res = validate(COMPLETE, complete_expected)
    s_res = validate(SYSTEM, system_expected)

    # Validation criteria
    c_ok = (
        c_res["backticks_even"]
        and c_res["details_balanced"]
        and c_res["summary_balanced"]
        and c_res["sec_25_count"] == 1
        and c_res["sec_26_count"] == 1
        and c_res["sec_35_count"] == 1
        and c_res["footer_162_count"] == 1
        and c_res["footer_107_count"] == 0
        and c_res["sec_2_13_count"] == 1
    )
    # Placement: §2.13 must be before §3
    sec213 = c_res["path"] and COMPLETE.read_text(encoding="utf-8").find("### 2.13 Expanded Tech Stack")
    sec3 = COMPLETE.read_text(encoding="utf-8").find("## 3. End-to-End Request Walkthrough")
    c_ok = c_ok and 0 < sec213 < sec3

    s_ok = (
        s_res["backticks_even"]
        and s_res["details_balanced"]
        and s_res["summary_balanced"]
        and s_res["sec_7_count"] == 1
        and s_res["sec_8_count"] == 1
        and s_res["system_footer_count"] == 1
    )

    for label, ok, v in (("COMPLETE", c_ok, c_res), ("SYSTEM  ", s_ok, s_res)):
        flag = "PASS" if ok else "FAIL"
        print(f"[{flag}] {label}")
        for k, val in v.items():
            if k == "path":
                continue
            print(f"        {k}: {val}")

    print()
    print(f"COMPLETE: sec2.13 idx={sec213}, sec3 idx={sec3}, correct placement: {0 < sec213 < sec3}")

    if not (c_ok and s_ok):
        sys.exit(1)


if __name__ == "__main__":
    main()