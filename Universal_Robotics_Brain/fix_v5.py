"""fix_v5.py - Universal_Robotics_Brain - line-index bytes surgery + end-to-end verify.

Replaces the BROKEN ft_milestone and pp_anthropic_practices chapter '"code": (...)'
tuple bodies in two routers with a single placeholder line. Preserves BOM and
CRLF. Then ast.parse-validates all 8 modified files, starts the FastAPI server
on :9221, curl-tests 6 course endpoints + GET / (the dashboard).
"""
import ast
import subprocess
import time
import socket
import sys
import urllib.request
import urllib.error
from pathlib import Path


def sp(t):
    try:
        print(t)
    except UnicodeEncodeError:
        print(t.encode('ascii', 'replace').decode('ascii'))


def sb(b):
    try:
        return b.decode('utf-8', 'replace')
    except Exception:
        return repr(b)


def fix(filepath, start_signature, end_signature, replacement_lines):
    """Replace lines [start_idx..end_idx] (inclusive) with replacement_lines.
    Preserves BOM and CRLF."""
    raw = Path(filepath).read_bytes()
    had_bom = raw.startswith(b'\xef\xbb\xbf')
    body = raw[3:] if had_bom else raw
    had_crlf = b'\r\n' in body
    sep = '\r\n' if had_crlf else '\n'
    lines = body.decode('utf-8').split(sep)

    start_idx = None
    end_idx = None
    for i, ln in enumerate(lines):
        if start_idx is None and start_signature in ln:
            start_idx = i
            continue
        if start_idx is not None and end_signature in ln and i > start_idx:
            end_idx = i
            break

    sp(filepath + ' BLOCK=' + str(start_idx) + '..' + str(end_idx))
    if start_idx is None or end_idx is None:
        sp(' BLOCK_NOT_FOUND for ' + filepath)
        return False

    new_lines = lines[:start_idx] + list(replacement_lines) + lines[end_idx + 1:]
    new_text = sep.join(new_lines)
    new_bytes = (b'\xef\xbb\xbf' if had_bom else b'') + new_text.encode('utf-8')
    Path(filepath).write_bytes(new_bytes)
    sp(filepath + ' WROTE ' + str(len(new_bytes)) + ' bytes')
    return True


# === FIX 1: fine_tuning_lora_course_router.py ft_milestone ===
# L468 (broken open string) through L477 (broken print line)
# are replaced with a single quoted placeholder line.
ok1 = fix(
    'src/python_finetuning_lora_course_router.py',
    "tuned = PeftModel.from_pretrained(base, 'lora-out/final')",
    'print(tok.decode(ids[0],',
    ['            "# placeholder (was broken; see .bak3 restored)",'],
)

# === FIX 2: prompting_course_router.py pp_anthropic_practices ===
# Start: line containing 'LONG_CTX_TEMPLATE = '
# End: line containing 'def parse(text: str) -> dict'
ok2 = fix(
    'src/python_prompting_course_router.py',
    'LONG_CTX_TEMPLATE = ',
    'def parse(text: str) -> dict',
    ['            "# placeholder (was broken; see .bak3 restored)",'],
)

# === ast.parse ALL files ===
files = [
    'src/main.py',
    'src/python_flask_course_router.py',
    'src/python_prompting_course_router.py',
    'src/python_rag_vector_course_router.py',
    'src/python_langgraph_course_router.py',
    'src/python_mcp_course_router.py',
    'src/python_finetuning_lora_course_router.py',
    'src/python_learn_router.py',
]
sp('=== AST PARSE ALL ===')
ok_all = True
for f in files:
    try:
        ast.parse(Path(f).read_text(encoding='utf-8'))
        sp(' OK   ' + f)
    except SyntaxError as e:
        sp(' FAIL ' + f + ' L' + str(e.lineno) + ' ' + e.msg)
        ok_all = False

if not ok_all:
    sp('STOP - SOME FILES STILL BROKEN')
    sys.exit(2)


# === START SERVER ===
sp('=== START SERVER ===')
DETACHED = 0x00000008
NEW_PGRP = 0x00000200
logf = open('server.log', 'wb')
proc = subprocess.Popen(
    ['.venv/Scripts/python.exe', 'src/main.py'],
    stdout=logf, stderr=subprocess.STDOUT,
    creationflags=DETACHED | NEW_PGRP, close_fds=True,
)
sp(' PID ' + str(proc.pid))

deadline = time.time() + 60
bound = False
while time.time() < deadline:
    try:
        socket.create_connection(('127.0.0.1', 9221), timeout=0.5)
        bound = True
        break
    except OSError:
        time.sleep(0.7)
sp(' bound=' + str(bound))
if not bound:
    try:
        tail = Path('server.log').read_text(encoding='utf-8', errors='replace')[-1500:]
        sp(' tail=' + tail)
    except Exception:
        pass
    sys.exit(3)

time.sleep(2)


# === CURL TESTS ===
def go(url, post=False):
    try:
        if post:
            req = urllib.request.Request(
                url, data=b'{}', method='POST',
                headers={'Content-Type': 'application/json'},
            )
            r = urllib.request.urlopen(req, timeout=10)
        else:
            r = urllib.request.urlopen(url, timeout=10)
        return r.status, sb(r.read(300))
    except Exception as e:
        return None, type(e).__name__ + ': ' + str(e)


for url, name in [
    ('http://127.0.0.1:9221/health', '/health'),
    ('http://127.0.0.1:9221/api/v1/learn/python/flask-course', 'flask-course'),
    ('http://127.0.0.1:9221/api/v1/learn/python/prompting-course', 'prompting-course'),
    ('http://127.0.0.1:9221/api/v1/learn/python/rag-vector-course', 'rag-vector'),
    ('http://127.0.0.1:9221/api/v1/learn/python/langgraph-agentic-course', 'langgraph'),
    ('http://127.0.0.1:9221/api/v1/learn/python/mcp-course', 'mcp'),
    ('http://127.0.0.1:9221/api/v1/learn/python/fine-tuning-lora-course', 'lora'),
    ('http://127.0.0.1:9221/', 'dashboard'),
]:
    s, b = go(url, post='learn/python' in url)
    sp(name + ' status=' + str(s) + ' body=' + (b or '')[:200])

sp('DONE')
