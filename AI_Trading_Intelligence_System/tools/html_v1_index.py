"""Extract a structured content index for all html_v1 module HTML files.

For each file we capture:
  - title, H1, all H2 headings (TOC)
  - table count, total rows, a sample of table column headers
  - opening paragraph (first 600 chars of body)
Output is written to html_v1_content_index.txt plus printed to stdout.
UTF-8 safe on Windows consoles (uses sys.stdout.reconfigure).
"""
# AUTO-DOCUMENTATION: logical comments: tools/html_v1_index.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import re
import os
import glob
import html
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

FILES = sorted(glob.glob("html_v1/*.html"))
FILES = [
    f for f in FILES
    if not os.path.basename(f).startswith("dashboard_")
    and "DASHBOARD" not in os.path.basename(f)
    and not os.path.basename(f).startswith("python_")
    and not os.path.basename(f).startswith("AI_TechStack_")
]

# Purpose: Define the function `strip_tags` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def strip_tags(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()

SECTIONS = []
for fp in FILES:
    name = os.path.basename(fp)
    raw = open(fp, encoding="utf-8", errors="ignore").read()
    mt = re.search(r"<title>(.*?)</title>", raw, re.I)
    title = html.unescape(mt.group(1)).strip() if mt else "(no title)"
    h1 = [strip_tags(m) for m in re.findall(r"<h1[^>]*>(.*?)</h1>", raw, re.S | re.I)]
    h2 = [strip_tags(m) for m in re.findall(r"<h2[^>]*>(.*?)</h2>", raw, re.S | re.I)]
    h3 = [strip_tags(m) for m in re.findall(r"<h3[^>]*>(.*?)</h3>", raw, re.S | re.I)]

    body = re.search(r"<body[^>]*>(.*?)</body>", raw, re.S | re.I)
    body_text = strip_tags(body.group(1)) if body else ""
    para_chunks = [c for c in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", body_text) if len(c) > 40]
    opening = " ".join(para_chunks[:3])[:600] if para_chunks else ""

    headers_seen = []
    for th in re.findall(r"<th[^>]*>(.*?)</th>", raw, re.S | re.I)[:80]:
        s = strip_tags(th)
        if s and len(s) < 80 and s not in headers_seen:
            headers_seen.append(s)
        if len(headers_seen) >= 16:
            break

    n_tables = len(re.findall(r"<table\b", raw, re.I))
    n_rows = len(re.findall(r"<tr\b", raw, re.I))
    sect = (
        f"=== {name} | {len(raw):,} bytes / {len(raw.splitlines())} lines ===\n"
        f"TITLE : {title}\n"
        f"H1    : {h1[0] if h1 else '-'}\n"
        f"H2 ({len(h2)})  : {' || '.join(h2) if h2 else '-'}\n"
        f"TABLES: {n_tables} tables / {n_rows} rows\n"
        f"HDR   : {' || '.join(headers_seen[:16]) if headers_seen else '-'}\n"
        f"H3 x{len(h3)} : {' || '.join(h3[:6]) if h3 else '-'}\n"
        f"OPEN  : {opening}"
    )
    SECTIONS.append(sect)

OUT_FILE = "html_v1_content_index.txt"
with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write("\n\n".join(SECTIONS))

total_b = sum(os.path.getsize(f) for f in FILES)
print(f"Processed {len(FILES)} files ({total_b:,} bytes total)", flush=True)
print(f"Index written to {OUT_FILE} ({os.path.getsize(OUT_FILE):,} bytes)", flush=True)
print("=" * 90, flush=True)
print("\n\n".join(SECTIONS[:6]), flush=True)  # show only first 6 in stdout to avoid truncation
print(f"\n... ({len(SECTIONS) - 6} more sections in {OUT_FILE}) ...", flush=True)
