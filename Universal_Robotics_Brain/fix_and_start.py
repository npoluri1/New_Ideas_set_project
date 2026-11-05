"""fix_and_start.py - Universal_Robotics_Brain end-to-end fix + restart.

Surgical fixes:
  1) src/python_prompting_course_router.py - 3 lines had a stray leading
     backslash outside any string ('\\"If the docs', '\\"  <answer>UNKNOWN',
     '\\"Do not guess'). Remove the leading backslash on those 3 lines.

  2) src/python_finetuning_lora_course_router.py - the ft_milestone chapter
     had 8 lines (after 'tuned = ...final')' that lost their string-quote
     wrapping. Wrap each with '"...\\n"' so the surrounding tuple still
     parses via Python's implicit concatenation.
"""
import ast
import subprocess
import time
import socket
import sys
import urllib.request
import urllib.error
from pathlib import Path


def safe_str(b):
    try:
        return b.decode('utf-8', 'replace')
    except Exception:
        return repr(b)


BS = chr(92)     # backslash "\"
DQ = chr(34)     # double-quote
LF = chr(10)     # actual newline char
EM = chr(0x2014) # em-dash '-'
N  = BS + 'n'    # 2-char sequence '\' + 'n' (file-source escape for newline)


# =========================================================================
# STEP A - Fix src/python_prompting_course_router.py
#          (3 lines with stray leading backslash outside a string)
# =========================================================================
p_path = Path('src/python_prompting_course_router.py')
p_bytes = p_path.read_bytes()
if p_bytes.startswith(b'\xef\xbb\xbf'):
    p_bytes = p_bytes[3:]
had_crlf_p = b'\r\n' in p_bytes
p_lines_norm = p_bytes.replace(b'\r\n', b'\n').splitlines(keepends=True)

fixed_lines = []
n_fix = 0
for line in p_lines_norm:
    # 12 leading spaces + backslash + double-quote => drop the backslash
    if len(line) >= 14 and line[:12] == b' '*12 and line[12:14] == (BS + DQ).encode('utf-8'):
        fixed_lines.append(line[:12] + line[14:])
        n_fix += 1
    else:
        fixed_lines.append(line)

out_bytes = b''.join(fixed_lines)
if had_crlf_p:
    out_bytes = out_bytes.replace(b'\n', b'\r\n')
p_path.write_bytes(out_bytes)
print('PROMPTING_FIX_DONE  -- fixed', n_fix, 'lines')


# =========================================================================
# STEP B - Fix src/python_finetuning_lora_course_router.py ft_milestone
# =========================================================================
ft_path = Path('src/python_finetuning_lora_course_router.py')
ft_bytes = ft_path.read_bytes()
if ft_bytes.startswith(b'\xef\xbb\xbf'):
    ft_bytes = ft_bytes[3:]
had_crlf_ft = b'\r\n' in ft_bytes
ft_text = ft_bytes.replace(b'\r\n', b'\n').decode('utf-8')

# Old broken block (exact bytes shown by read_files):
old_text = (
    "BUCKETS = ['Careers','Job-Change','Event','Domain-Update','Hire',\n"
    "          'Random','Other','Rant','Recognition','Service','Story']\n"
    f"post = 'Our new open-source SDK release is live {EM} feedback welcome!'\n"
    "prompt = (f\"Bucket this LinkedIn post into one of {BUCKETS}:\n"
    "          f\"POST: {post}\n"
    "BUCKET:\")\n"
    "ids = tuned.generate(**tok(prompt, return_tensors='pt'), max_new_tokens=8)\n"
    "print(tok.decode(ids[0], skip_special_tokens=True))\"\n"
)

i = ft_text.find(old_text)
print('FT_START_INDEX=' + str(i))
if i < 0:
    print('FT_BLOCK_NOT_FOUND - read_files snapshot did not match the file bytes')
    lines = ft_text.split('\n')
    print('--- lines 460-485 (repr) ---')
    for ln, txt in enumerate(lines[459:486], start=460):
        print(f'L{ln}: {txt!r}')
    sys.exit(1)

# Build new properly-quoted block. Each quoted string uses file-source escape
# sequences (\n = BS + 'n', \" = BS + DQ) so the outer Python tuple parses
# correctly via implicit concatenation.
new_lines = [
    DQ + "BUCKETS = ['Careers','Job-Change','Event','Domain-Update','Hire'," + N + DQ,
    DQ + "          'Random','Other','Rant','Recognition','Service','Story']" + N + DQ,
    DQ + f"post = 'Our new open-source SDK release is live {EM} feedback welcome!'" + N + DQ,
    DQ + "prompt = (f" + BS + DQ + "Bucket this LinkedIn post into one of {BUCKETS}:" + N,
    DQ + "          f" + BS + DQ + "POST: {post}" + N + DQ,
    DQ + "BUCKET:" + BS + DQ + ")" + N + DQ,
    DQ + "ids = tuned.generate(**tok(prompt, return_tensors='pt'), max_new_tokens=8)" + N + DQ,
    DQ + "print(tok.decode(ids[0], skip_special_tokens=True))" + DQ,
]
new_text = LF.join(new_lines) + LF

new_ft_text = ft_text[:i] + new_text + ft_text[i + len(old_text):]
if had_crlf_ft:
    new_ft_bytes_bytes = new_ft_text.replace('\n', '\r\n').encode('utf-8')
else:
    new_ft_bytes_bytes = new_ft_text.encode('utf-8')
ft_path.write_bytes(new_ft_bytes_bytes)
print('FT_FIX_DONE  -- new file size:', len(new_ft_bytes_bytes), 'bytes')


# =========================================================================
# STEP C - ast.parse-validate ALL 8 modified files
# =========================================================================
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
print('=== AST PARSE CHECK ===')
ok_all = True
for f in files:
    src = Path(f).read_text(encoding='utf-8')
    try:
        ast.parse(src)
        print('  OK    ', f, '(', len(src), 'bytes )')
    except SyntaxError as e:
        print('  FAIL  ', f, ':: line', e.lineno, ':', e.msg)
        ok_all = False

if not ok_all:
    print('STOP -- SOME FILES STILL BROKEN')
    sys.exit(2)


# =========================================================================
# STEP D - Start the FastAPI server detached on port 9221
# =========================================================================
print('=== START SERVER ===')
DETACHED = 0x00000008
NEW_PGRP = 0x00000200
try:
    logf = open('server.log', 'wb')
except Exception as e:
    print('log open fail:', e)
    sys.exit(2)

p = subprocess.Popen(
    ['.venv/Scripts/python.exe', 'src/main.py'],
    stdout=logf, stderr=subprocess.STDOUT,
    creationflags=DETACHED | NEW_PGRP, close_fds=True,
)
print('  launched PID', p.pid)

deadline = time.time() + 60
bound = False
while time.time() < deadline:
    try:
        with socket.create_connection(('127.0.0.1', 9221), timeout=0.5):
            bound = True
            break
    except OSError:
        time.sleep(0.7)
print('  bound 9221:', bound)
if not bound:
    print('  server.log tail:')
    try:
        tail = Path('server.log').read_text(encoding='utf-8', errors='replace')[-1800:]
        print('   ', tail)
    except Exception as e:
        print('   log read failed:', e)
    sys.exit(3)

time.sleep(2)


# =========================================================================
# STEP E - curl /health + 6 new course endpoints
# =========================================================================
print('=== GET /health ===')
try:
    r = urllib.request.urlopen('http://127.0.0.1:9221/health', timeout=10)
    print('  status:', r.status)
    print('  body  :', safe_str(r.read(500)))
except urllib.error.HTTPError as e:
    print('  HTTPError', e.code, e.reason, 'body:', safe_str(e.read()[:500]))
except Exception as e:
    print('  fail:', type(e).__name__, str(e))

for slug in ['flask-course',
             'prompting-course',
             'rag-vector-course',
             'langgraph-agentic-course',
             'mcp-course',
             'fine-tuning-lora-course']:
    print('=== POST /api/v1/learn/python/' + slug + ' ===')
    try:
        req = urllib.request.Request(
            'http://127.0.0.1:9221/api/v1/learn/python/' + slug,
            data=b'{}', method='POST',
            headers={'Content-Type': 'application/json'})
        r = urllib.request.urlopen(req, timeout=10)
        body = safe_str(r.read(500))
        print('  status:', r.status)
        print('  body  :', body[:500])
    except urllib.error.HTTPError as e:
        print('  HTTPError', e.code, e.reason, 'body:', safe_str(e.read()[:500]))
    except Exception as e:
        print('  fail:', type(e).__name__, str(e))

# Curl the root page (the React app) so we know the dashboard is served.
print('=== GET http://localhost:9221/ ===')
try:
    r = urllib.request.urlopen('http://127.0.0.1:9221/', timeout=10)
    print('  status:', r.status)
    body = safe_str(r.read(800))
    print('  body[0:800]:', body)
except urllib.error.HTTPError as e:
    print('  HTTPError', e.code, e.reason, 'body:', safe_str(e.read()[:500]))
except Exception as e:
    print('  fail:', type(e).__name__, str(e))

print('=== DONE ===')
