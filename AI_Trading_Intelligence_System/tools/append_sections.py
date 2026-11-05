"""
tools/append_sections.py (v2) — Undo the v1 bad splice, then redo correctly.

v1 bugs the reviewer flagged and v2 fixes:
  (1) §2.13 was inserted at the doc end instead of inside §2 → split splice: §2.13
      goes immediately before the existing "## 3. End-to-End Request Walkthrough"
      anchor; §25..§35 go before the verified footer anchor.
  (2) Duplicate footer (original "…107…" line still present after new "…162…").
      v2 REPLACES the original footer in place rather than prepending a second.
  (3) No BAK backup / no uniqueness assertion on the anchor string. v2 writes a
      timestamped .bak before any write AND asserts each anchor appears exactly once.

Run as:  python tools/append_sections.py
"""
# AUTO-DOCUMENTATION: logical comments: tools/append_sections.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import sys
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECTIONS_DIR = ROOT / "tools" / "sections"
COMPLETE = ROOT / "COMPLETE_SYSTEM_DOCUMENTATION.md"
SYSTEM = ROOT / "SYSTEM_ARCHITECTURE.md"

# Bad-append start markers — used for the UNDO step
COMPLETE_BAD_START = "### 2.13 Expanded Tech Stack (2026 Edition)"
SYSTEM_BAD_START = "## 7. Tech Layer Atlas (2026 Edition)"

# Anchor strings — verified footer / heading that we splice around
COMPLETE_FOOTER = "*Verified: 2026-07-27 | Total technologies mapped: 107 | Lines verified: 67/67 spot-check passed*"
COMPLETE_FOOTER_NEW = "*Verified: 2026-07-27 | Total technologies mapped: 162 (107 original + 55 expanded) | Lines verified: 67/67 spot-check passed*"
COMPLETE_SECTION_3 = "## 3. End-to-End Request Walkthrough"

SYSTEM_FOOTER = "*Generated: 2026-07-27 | Version: 2.0.0*"

# Master Map extension FIRST, then sections 25..35
NEW_SECTIONS_COMPLETE = [
    "s2_master_map_extension.md",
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
NEW_SECTIONS_SYSTEM = [
    "sa_system_arch_mirror.md",
]


# ─── Safety helpers ─────────────────────────────────────────────────────────


# Purpose: Define the function `_assert_unique` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _assert_unique(src: str, needle: str, label: str) -> int:
    """Anchor must appear exactly once. Returns its index."""
    n = src.count(needle)
    if n != 1:
        raise RuntimeError(
            f"anchor '{label}' appears {n} times (expected 1). Refusing to splice "
            "to avoid corruption. Remove duplicates or update the anchor."
        )
    return src.find(needle)


# Purpose: Define the function `_write_with_backup` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _write_with_backup(path: Path, content: str) -> None:
    """Write a file, but only after copying its current state to a timestamped .bak."""
    if path.exists():
        ts = datetime.now().strftime("%Y%m%dT%H%M%S")
        bak = path.with_suffix(path.suffix + f".bak.{ts}")
        shutil.copy2(path, bak)
        print(f"  -> backup written: {bak.relative_to(ROOT)}")
    path.write_text(content, encoding="utf-8")


# ─── UNDO step: roll back the v1 bad splice if it's still in the docs ──────


# Purpose: Define the function `_undo_bad_append` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _undo_bad_append(path: Path, bad_start_marker: str, already_done_marker: str) -> bool:
    """Strip the v1 bad append from `path` if present AND v2 hasn't already spliced.

    Idempotency: if `already_done_marker` is already in the doc, v2 has run successfully
    before, so there's nothing to undo. Returns True only if an undo actually happened.
    """
    src = path.read_text(encoding="utf-8")
    if already_done_marker in src:
        print(f"  -> {path.name}: already spliced (v2 marker present), skipping undo")
        return False
    if bad_start_marker not in src:
        return False
    bad_idx = src.index(bad_start_marker)
    cut_start = src.rfind("\n\n", 0, bad_idx) + 2  # include leading blank lines
    if cut_start < 0:
        cut_start = bad_idx
    pruned = src[:cut_start].rstrip() + "\n"
    _write_with_backup(path, pruned)
    print(f"  -> UNDONE v1 bad append from {path.name}: removed {len(src) - len(pruned)} chars")
    return True


# ─── Read section file ──────────────────────────────────────────────────────


# Purpose: Define the function `_read_section` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _read_section(fname: str) -> str:
    p = SECTIONS_DIR / fname
    body = p.read_text(encoding="utf-8")
    if not body.endswith("\n"):
        body += "\n"
    return body


# ─── COMPLETE doc splice (split: §2.13 → before §3; §25..§35 → before footer) ─


# Purpose: Define the function `splice_complete` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def splice_complete() -> tuple[int, int]:
    src = COMPLETE.read_text(encoding="utf-8")

    # Anchor #1: original footer (we'll REPLACE it)
    foot_idx = _assert_unique(src, COMPLETE_FOOTER, "COMPLETE_FOOTER")
    # Anchor #2: §3 heading (we insert §2.13 BEFORE it, inside §2)
    sec3_idx = _assert_unique(src, COMPLETE_SECTION_3, "COMPLETE_SECTION_3")

    master_ext = _read_section("s2_master_map_extension.md")
    tail_sections = "".join(_read_section(f) for f in NEW_SECTIONS_COMPLETE[1:])

    # First splice: master_ext goes immediately before COMPLETE_SECTION_3
    after_master = src[:sec3_idx] + master_ext + "\n\n---\n\n" + src[sec3_idx:]
    # Re-locate the footer in the new string (it shifted by len(master_ext)+extra)
    new_foot_idx = _assert_unique(after_master, COMPLETE_FOOTER, "COMPLETE_FOOTER (after master splice)")
    # Second splice: tail_sections + new footer REPLACE the original footer (no duplicate)
    final = (
        after_master[:new_foot_idx]
        + tail_sections
        + "\n---\n\n"
        + COMPLETE_FOOTER_NEW
        + "\n"
        + after_master[new_foot_idx + len(COMPLETE_FOOTER):]
    )

    _write_with_backup(COMPLETE, final)
    return len(src), len(final)


# ─── SYSTEM doc splice (mirror → before footer) ─────────────────────────────


# Purpose: Define the function `splice_system` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def splice_system() -> tuple[int, int]:
    src = SYSTEM.read_text(encoding="utf-8")
    foot_idx = _assert_unique(src, SYSTEM_FOOTER, "SYSTEM_FOOTER")
    mirror = "".join(_read_section(f) for f in NEW_SECTIONS_SYSTEM)
    out = src[:foot_idx] + mirror + "\n---\n\n" + src[foot_idx:]
    _write_with_backup(SYSTEM, out)
    return len(src), len(out)


# ─── Validation ─────────────────────────────────────────────────────────────


# Purpose: Define the function `validate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def validate(path: Path) -> dict:
    txt = path.read_text(encoding="utf-8")
    bt = txt.count("```")
    return {
        "path": str(path.relative_to(ROOT)),
        "size_bytes": len(txt),
        "lines": txt.count("\n") + 1,
        "backticks_total": bt,
        "backticks_even": bt % 2 == 0,
        "details_open": txt.count("<details>"),
        "details_close": txt.count("</details>"),
        "summary_open": txt.count("<summary>"),
        "summary_close": txt.count("</summary>"),
        "master_map_section_2_13_placed": "### 2.13 Expanded Tech Stack" in txt
            and txt.index("### 2.13 Expanded Tech Stack") < txt.index("## 3. End-to-End Request Walkthrough"),
        "footer_count_107": txt.count(COMPLETE_FOOTER),
        "footer_count_162": txt.count(COMPLETE_FOOTER_NEW),
    }


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main() -> None:
    print("=== UNDO any v1 bad append ===")
    undo_c = _undo_bad_append(COMPLETE, COMPLETE_BAD_START, COMPLETE_FOOTER_NEW)
    undo_s = _undo_bad_append(SYSTEM, SYSTEM_BAD_START, SYSTEM_FOOTER)
    if not undo_c and not undo_s:
        print("  (nothing to undo — first run)")
    print()

    print("=== SPLICE (v2) ===")
    cb_before, cb_after = splice_complete()
    print(f"COMPLETE: {cb_before} -> {cb_after} bytes  ({cb_after - cb_before:+d})")
    sb_before, sb_after = splice_system()
    print(f"SYSTEM  : {sb_before} -> {sb_after} bytes  ({sb_after - sb_before:+d})")
    print()

    print("=== VALIDATE ===")
    results = [validate(COMPLETE), validate(SYSTEM)]
    for v in results:
        ok = (
            v["backticks_even"]
            and v["details_open"] == v["details_close"]
            and v["summary_open"] == v["summary_close"]
            and v["footer_count_107"] == 0
            and v["footer_count_162"] == 1
        )
        flag = "PASS" if ok else "FAIL"
        print(f"[{flag}] {v['path']}")
        for k, val in v.items():
            if k == "path":
                continue
            print(f"        {k}: {val}")
        if not ok:
            sys.exit(1)


if __name__ == "__main__":
    main()