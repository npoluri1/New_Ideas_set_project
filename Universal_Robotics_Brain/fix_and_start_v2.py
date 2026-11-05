"""fix_and_start_v2.py - Universal_Robotics_Brain - line-index surgical repair.

Two targeted repairs on the chapter code-blocks:
  1) src/python_prompting_course_router.py pp_anthropic_practices chapter -
     the LONG_CTX_TEMPLATE triple-quoted block has been mangled (stray
     line-continuation backslashes + a merged 4-line multi-line block).
     Replace the block by signature.

  2) src/python_finetuning_lora_course_router.py ft_milestone chapter -
     8 lines after `'tuned = ...final')' lost their string-quote wrappers.
     Wrap each inline.
"""
import ast
import shutil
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


# ===========================================================================
# STEP 1 - backup BOTH files (so we can roll back if anything explodes)
# ===========================================================================
shutil.copy2('src/python_prompting_course_router.py',
            'src/python_prompting_course_router.py.bak')
shutil.copy2('src/python_finetuning_lora_course_router.py',
            'src/python_finetuning_lora_course_router.py.bak')
print('BACKUPS_WRITTEN')


# ===========================================================================
# STEP 2 - fix src/python_prompting_course_router.py
#          replace the pp_anthropic_practices "code" block
# ===========================================================================
p_path = Path('src/python_prompting_course_router.py')
p_bytes = p_path.read_bytes()
had_bom_p = p_bytes.startswith(b'\xef\xbb\xbf')
if had_bom_p:
    p_bytes = p_bytes[3:]
had_crlf_p = b'\r\n' in p_bytes
p_text = p_bytes.decode('utf-8')
p_lines = p_text.split('\n')

# Find the start line: a line that begins with `"LONG_CTX_TEMPLATE = \"\"\"\\`
# (i.e. escape-quote escape-quote escape-quote backslash newline).
# We use the substring `LONG_CTX_TEMPLATE = \\"\\\"\\` for matching.
start_idx_p = None
for i, ln in enumerate(p_lines):
    if 'LONG_CTX_TEMPLATE = \\"\\\"\\' in ln:
        start_idx_p = i
        break
print(f'PROMPTING_START_IDX={start_idx_p}')

# Find the end of the wrapping block: py-tautology-safe signature is the
# sequence `"    }"` followed by `        ),`. But the inner string contents
# contain braces etc. Easier match: find `        ),` AFTER the start line
# whose preceding line is `"    }"`.
end_idx_p = None
for i in range(start_idx_p + 1, len(p_lines)):
    if i + 1 < len(p_lines):
        if p_lines[i].strip() == '"    }"' and p_lines[i + 1].strip() == '),':
            end_idx_p = i + 1
            break
print(f'PROMPTING_END_IDX={end_idx_p}')

if start_idx_p is None or end_idx_p is None:
    print('PROMPTING_BLOCK_NOT_FOUND')
    sys.exit(1)

# Build the corrected content of pp_anthropic_practices "code" block.
# This content matches the OTHER chapters in the file (consistent style).
# 12-space indent for inner lines, plus the 8-space indent for the outer tuple.
correct_pp_code_lines = [
    '            ' + '"LONG_CTX_TEMPLATE = \\"\\\"\\' + '\\' + 'n"\n',
    '            ' + '"<task>\\' + 'n"\n',
    '            ' + '"{TASK}\\' + 'n"\n',
    '            ' + '"</task>\\' + 'n\\' + 'n"\n',
    '            ' + '"<documents>\\' + 'n"\n',
    '            ' + '"{DOCS}\\' + 'n"\n',
    '            ' + '"</documents>\\' + 'n\\' + 'n"\n',
    '            ' + '"<instructions>\\' + 'n"\n',
    '            ' + '"Find the documents most relevant to the TASK. Quote the exact passages \\' + '\\' + '"\n',
    '            ' + '"you used in <evidence>...</evidence> tags. \\' + '\\' + 'n"\n',
    '            ' + '"If the docs do not contain the answer, output exactly: \\' + 'n"\n',
    '            ' + '"  <answer>UNKNOWN</answer>\\' + 'n"\n',
    '            ' + '"Do not guess.\\' + 'n"\n',
    '            ' + '"</instructions>\\"\\"\\' + 'n\\' + 'n"\n',
    '            ' + '"def parse(text: str) -> dict:\\' + 'n"\n',
    '            ' + '"    import re\\' + 'n"\n',
    '            ' + '"    if \'UNKNOWN\' in text: return {\'answer\': None}\\' + 'n"\n',
    '            ' + '"    return {\\' + 'n"\n',
    '            ' + '"        \'evidence\': re.findall(r\'<evidence>(.*?)</evidence>\', text, re.S),\\' + 'n"\n',
    '            ' + '"        \'answer\':   re.search(r\'<answer>(.*?)</answer>\', text, re.S)[1].strip(),\\' + 'n"\n',
    '            ' + '"    }"',
    '        ' + '),',
]
print('NEW_PP_LINES_COUNT=' + str(len(correct_pp_code_lines)))

# Replace lines [start_idx_p..end_idx_p] inclusive with the corrected block.
new_p_lines = p_lines[:start_idx_p] + correct_pp_code_lines + p_lines[end_idx_p + 1:]
new_p_text = '\n'.join(new_p_lines)

if had_crlf_p:
    new_p_bytes = (b'\xef\xbb\xbf' if had_bom_p else b'') + new_p_text.replace('\n', '\r\n').encode('utf-8')
else:
    new_p_bytes = (b'\xef\xbb\xbf' if had_bom_p else b'') + new_p_text.encode('utf-8')
p_path.write_bytes(new_p_bytes)
print(f'PROMPTING_WRITTEN  -- new size={len(new_p_bytes)}')


# ===========================================================================
# STEP 3 - fix src/python_finetuning_lora_course_router.py
#          replace ft_milestone 8-line block (line-index surgery)
# ===========================================================================
ft_path = Path('src/python_finetuning_lora_course_router.py')
ft_bytes = ft_path.read_bytes()
had_bom_ft = ft_bytes.startswith(b'\xef\xbb\xbf')
if had_bom_ft:
    ft_bytes = ft_bytes[3:]
had_crlf_ft = b'\r\n' in ft_bytes
ft_text = ft_bytes.decode('utf-8')
ft_lines = ft_text.split('\n')

# Block start: line that begins with `BUCKETS = ['Careers',`
start_idx_ft = None
for i, ln in enumerate(ft_lines):
    s = ln.strip()
    if s.startswith('BUCKETS = ') and "'Careers'" in s:
        start_idx_ft = i
        break
print(f'FINE_TUNING_START_IDX={start_idx_ft}')

# Block end: line that starts with `print(tok.decode(ids[0],`
end_idx_ft = None
for i in range(start_idx_ft + 1, len(ft_lines)):
    s = ft_lines[i].strip()
    if s.startswith('print(tok.decode(ids[0],'):
        end_idx_ft = i
        break
print(f'FINE_TUNING_END_IDX={end_idx_ft}')

if start_idx_ft is None or end_idx_ft is None:
    print('FINE_TUNING_BLOCK_NOT_FOUND')
    print('--- ft_lines 460-490 (repr) ---')
    for i, ln in enumerate(ft_lines[459:496], start=460):
        print(f'L{i}: {ln!r}')
    sys.exit(1)

# Each new line is wrapped with " ..." with file-source escapes (\\n, \\\")
BS = chr(92)
DQ = chr(34)
LF = chr(10)
EM = chr(0x2014)  # em-dash (actual file uses this)
N = BS + 'n'
print(f'FINE_TUNING_BLOCK_SIZE={end_idx_ft - start_idx_ft + 1}')

new_ft_lines_block = [
    '            ' + DQ + 'BUCKETS = [\\'Careers\\',\\'Job-Change\\',\\'Event\\',\\'Domain-Update\\',\\'Hire\\',' + N + DQ,
    '            ' + DQ + '          \\'Random\\',\\'Other\\',\\'Rant\\',\\'Recognition\\',\\'Service\\',\\'Story\\']' + N + DQ,
    '            ' + DQ + 'post = \\'Our new open-source SDK release is live ' + EM + ' feedback welcome!\\'' + N + DQ,
    '            ' + DQ + 'prompt = (f' + BS + DQ + 'Bucket this LinkedIn post into one of {BUCKETS}:' + N,
    '            ' + DQ + '          f' + BS + DQ + 'POST: {post}' + N + DQ,
    '            ' + DQ + 'BUCKET:' + BS + DQ + ')' + N + DQ,
    '            ' + DQ + 'ids = tuned.generate(**tok(prompt, return_tensors=\\'pt\\'), max_new_tokens=8)' + N + DQ,
    '            ' + DQ + 'print(tok.decode(ids[0], skip_special_tokens=True))' + DQ,
]
print('NEW_FT_LINES_COUNT=' + str(len(new_ft_lines_block)))

new_ft_lines = ft_lines[:start_idx_ft] + new_ft_lines_block + ft_lines[end_idx_ft + 1:]
new_ft_text = '\n'.join(new_ft_lines)

if had_crlf_ft:
    new_ft_bytes = (b'\xef\xbb\xbf' if had_bom_ft else b'') + new_ft_text.replace('\n', '\r\n').encode('utf-8')
else:
    new_ft_bytes = (b'\xef\xbb\xbf' if had_bom_ft else b'') + new_ft_text.encode('utf-8')
ft_path.write_bytes(new_ft_bytes)
print(f'FINE_TUNING_WRITTEN  -- new size={len(new_ft_bytes)}')


# ===========================================================================
# STEP 4 - ast.parse-validate ALL 8 modified files
# ===========================================================================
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
        # If we hit a SyntaxError, dump some lines around it
        try:
            ctx = src.split('\n')
            lo = max(0, e.lineno - 5)
            hi = min(len(ctx), e.lineno + 2)
            for i in range(lo, hi):
                marker = '>>>' if i + 1 == e.lineno else '   '
                print(f'      {marker} L{i + 1}: {ctx[i][:200]!r}')
        except Exception:
            pass
        ok_all = False

if not ok_all:
    print('STOP -- SOME FILES STILL BROKEN')
    sys.exit(2)


# ===========================================================================
# STEP 5 - Start the FastAPI server detached on port 9221
# ===========================================================================
print('=== START SERVER ===')
DETACHED = 0x00000008
NEW_PGRP = 0x00000200
try:
    logf = open('server.log', 'wb')
except Exception as e:
    print('log open fail:', e)
    sys.exit(2)

# attempt kill any pre-existing python listening on 9221
try:
    subprocess.run(['taskkill', '/F', '/IM', 'python.exe', '/FI', 'WINDOWTITLE eq *Urban*'],
                   timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
except Exception:
    pass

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


# ===========================================================================
# STEP 6 - curl /health + 6 new course endpoints + GET / (the React dashboard)
# ===========================================================================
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

# Dashboard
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
