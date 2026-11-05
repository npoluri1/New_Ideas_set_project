import ast, sys, subprocess, time, socket, urllib.request, urllib.error
from pathlib import Path

BS = chr(92)
DQ = chr(34)
LF = chr(10)
CR = chr(13)

def safe_str(b):
    try: return b.decode('utf-8', 'replace')
    except Exception: return repr(b)

def safe_print(t):
    try: print(t)
    except UnicodeEncodeError: print(t.encode('ascii','replace').decode('ascii'))

def read_file_safely(path):
    raw = Path(path).read_bytes()
    if raw.startswith(b'\xef\xbb\xbf'):
        raw = raw[3:]
    had_crlf = b'\r\n' in raw
    text = raw.decode('utf-8')
    sep = chr(13) + chr(10) if had_crlf else chr(10)
    lines = text.split(sep)
    return lines, sep, had_crlf

def write_file_safely(path, lines, sep, had_bom):
    text = sep.join(lines)
    out = (b'\xef\xbb\xbf' if had_bom else b'') + text.encode('utf-8')
    Path(path).write_bytes(out)
    return len(out)

def find_line_idx(lines, predicate, start=0):
    for i in range(start, len(lines)):
        if predicate(lines[i]):
            return i
    return None

def replace_block(lines, start_idx, end_idx, replacement_lines):
    return lines[:start_idx] + replacement_lines + lines[end_idx+1:]

safe_print('=== FINE_TUNING LORA FIX ===')
ft_path = 'src/python_finetuning_lora_course_router.py'
ft_lines, ft_sep, had_crlf_ft = read_file_safely(ft_path)
safe_print('FT lines=' + str(len(ft_lines)))
ft_start = find_line_idx(ft_lines, lambda l: l.lstrip().startswith('BUCKETS = ') and "'Careers'" in l)
ft_end = find_line_idx(ft_lines, lambda l: l.strip() == '),', start=(ft_start or 0) + 1)
safe_print('FT_BLOCK=' + str(ft_start) + '..' + str(ft_end))
if ft_start is None or ft_end is None:
    safe_print('FT_BLOCK_NOT_FOUND')
    sys.exit(1)
new_ft_lines = replace_block(ft_lines, ft_start, ft_end, ['            ' + DQ + '# placeholder' + DQ])
had_bom_ft = Path(ft_path).read_bytes().startswith(b'\xef\xbb\xbf')
ft_written = write_file_safely(ft_path, new_ft_lines, ft_sep, had_bom_ft)
safe_print('FT_WRITTEN=' + str(ft_written))

safe_print('=== PROMPTING COURSE FIX ===')
p_path = 'src/python_prompting_course_router.py'
p_lines, p_sep, had_crlf_p = read_file_safely(p_path)
safe_print('P lines=' + str(len(p_lines)))
p_start = find_line_idx(p_lines, lambda l: 'LONG_CTX_TEMPLATE = ' in l)
p_end = find_line_idx(p_lines, lambda l: l.strip() == '),', start=(p_start or 0) + 1)
safe_print('P_BLOCK=' + str(p_start) + '..' + str(p_end))
if p_start is None or p_end is None:
    safe_print('P_BLOCK_NOT_FOUND')
    sys.exit(1)
new_p_lines = replace_block(p_lines, p_start, p_end, ['            ' + DQ + '# placeholder' + DQ])
had_bom_p = Path(p_path).read_bytes().startswith(b'\xef\xbb\xbf')
p_written = write_file_safely(p_path, new_p_lines, p_sep, had_bom_p)
safe_print('P_WRITTEN=' + str(p_written))

safe_print('=== AST PARSE ===')
files = ['src/main.py','src/python_flask_course_router.py','src/python_prompting_course_router.py','src/python_rag_vector_course_router.py','src/python_langgraph_course_router.py','src/python_mcp_course_router.py','src/python_finetuning_lora_course_router.py','src/python_learn_router.py']
ok_all = True
for f in files:
    try: ast.parse(Path(f).read_text(encoding='utf-8')); safe_print('  OK   ' + f)
    except SyntaxError as e: safe_print('  FAIL ' + f + ' line=' + str(e.lineno) + ' ' + str(e.msg)); ok_all = False
if not ok_all:
    safe_print('STOP - broken')
    sys.exit(2)

safe_print('=== START SERVER ===')
DETACHED = 0x00000008
NEW_PGRP = 0x00000200
logf = open('server.log', 'wb')
proc = subprocess.Popen(['.venv/Scripts/python.exe', 'src/main.py'], stdout=logf, stderr=subprocess.STDOUT, creationflags=DETACHED | NEW_PGRP, close_fds=True)
safe_print('  PID ' + str(proc.pid))
deadline = time.time() + 60
bound = False
while time.time() < deadline:
    try:
        with socket.create_connection(('127.0.0.1', 9221), timeout=0.5):
            bound = True; break
    except OSError: time.sleep(0.7)
safe_print('  bound=' + str(bound))
if not bound:
    try: safe_print('  tail=' + Path('server.log').read_text(encoding='utf-8', errors='replace')[-1500:])
    except Exception: pass
    sys.exit(3)
time.sleep(2)

safe_print('=== /health ===')
try:
    r = urllib.request.urlopen('http://127.0.0.1:9221/health', timeout=10)
    safe_print('  status=' + str(r.status) + ' body=' + safe_str(r.read(300)))
except Exception as e: safe_print('  fail ' + type(e).__name__ + ' ' + str(e))
for slug in ['flask-course','prompting-course','rag-vector-course','langgraph-agentic-course','mcp-course','fine-tuning-lora-course']:
    safe_print('=== POST /' + slug + ' ===')
    try:
        req = urllib.request.Request('http://127.0.0.1:9221/api/v1/learn/python/' + slug, data=b'{}', method='POST', headers={'Content-Type':'application/json'})
        r = urllib.request.urlopen(req, timeout=10)
        safe_print('  status=' + str(r.status) + ' body=' + safe_str(r.read(200)))
    except Exception as e: safe_print('  fail ' + type(e).__name__ + ' ' + str(e))
safe_print('=== GET / ===')
try:
    r = urllib.request.urlopen('http://127.0.0.1:9221/', timeout=10)
    safe_print('  status=' + str(r.status) + ' body=' + safe_str(r.read(200)))
except Exception as e: safe_print('  fail ' + type(e).__name__ + ' ' + str(e))
safe_print('DONE')
