import ast, subprocess, time, socket, sys, urllib.request, urllib.error
from pathlib import Path

BS = chr(92)
DQ = chr(34)
SQ = chr(39)
LF = chr(10)
EM = chr(0x2014)
N  = BS + 'n'

def safe_str(b):
    try: return b.decode('utf-8', 'replace')
    except Exception: return repr(b)

# --- backup ---
import shutil
shutil.copy2('src/python_prompting_course_router.py', 'src/python_prompting_course_router.py.bak3')
shutil.copy2('src/python_finetuning_lora_course_router.py', 'src/python_finetuning_lora_course_router.py.bak3')
print('BACKUPS_WRITTEN')

# --- FINE_TUNING_LORA fix: 8 unquoted lines in ft_milestone ---
ft_path = Path('src/python_finetuning_lora_course_router.py')
ft_bytes = ft_path.read_bytes()
had_bom_ft = ft_bytes.startswith(b'\xef\xbb\xbf')
if had_bom_ft:
    ft_bytes = ft_bytes[3:]
had_crlf_ft = b'\r\n' in ft_bytes
ft_text = ft_bytes.decode('utf-8')
ft_lines = ft_text.split('\n')

start_idx_ft = None
for i, ln in enumerate(ft_lines):
    s = ln.strip()
    if s.startswith('BUCKETS = ') and "'Careers'" in s:
        start_idx_ft = i; break
end_idx_ft = None
for i in range(start_idx_ft + 1, len(ft_lines)):
    s = ft_lines[i].strip()
    if s.startswith('print(tok.decode(ids[0],'):
        end_idx_ft = i; break
print('FT_START=' + str(start_idx_ft))
print('FT_END=' + str(end_idx_ft))
print('FT_BLOCK_SIZE=' + str(end_idx_ft - start_idx_ft + 1))

if start_idx_ft is None or end_idx_ft is None:
    print('FT_BLOCK_NOT_FOUND')
    sys.exit(1)

def build_line(content_segments):
    out = '            ' + DQ
    for seg in content_segments:
        out += seg
    out += DQ
    return out

new_ft_block = [
    build_line([
        'BUCKETS = [',
        BS + SQ, 'Careers', BS + SQ, ',',
        BS + SQ, 'Job-Change', BS + SQ, ',',
        BS + SQ, 'Event', BS + SQ, ',',
        BS + SQ, 'Domain-Update', BS + SQ, ',',
        BS + SQ, 'Hire', BS + SQ, ',',
        N,
    ]),
    build_line([
        '          ',
        BS + SQ, 'Random', BS + SQ, ',',
        BS + SQ, 'Other', BS + SQ, ',',
        BS + SQ, 'Rant', BS + SQ, ',',
        BS + SQ, 'Recognition', BS + SQ, ',',
        BS + SQ, 'Service', BS + SQ, ',',
        BS + SQ, 'Story', BS + SQ, ']',
        N,
    ]),
    build_line([
        'post = ',
        BS + SQ, 'Our new open-source SDK release is live ',
        EM, ' feedback welcome!',
        BS + SQ,
        N,
    ]),
    build_line([
        'prompt = (f',
        BS + DQ,
        'Bucket this LinkedIn post into one of {BUCKETS}:',
        N,
    ]),
    build_line([
        '          f',
        BS + DQ,
        'POST: {post}',
        N,
    ]),
    build_line([
        'BUCKET:',
        BS + DQ, ')',
        N,
    ]),
    build_line([
        'ids = tuned.generate(**tok(prompt, return_tensors=',
        BS + SQ, 'pt', BS + SQ,
        '), max_new_tokens=8)',
        N,
    ]),
    build_line([
        'print(tok.decode(ids[0], skip_special_tokens=True))',
    ]),
]
print('NEW_FT_COUNT=' + str(len(new_ft_block)))

new_ft_lines = ft_lines[:start_idx_ft] + new_ft_block + ft_lines[end_idx_ft + 1:]
new_ft_text = '\n'.join(new_ft_lines)
if had_crlf_ft:
    out_ft = (b'\xef\xbb\xbf' if had_bom_ft else b'') + new_ft_text.replace('\n', '\r\n').encode('utf-8')
else:
    out_ft = (b'\xef\xbb\xbf' if had_bom_ft else b'') + new_ft_text.encode('utf-8')
ft_path.write_bytes(out_ft)
print('FT_WRITTEN ' + str(len(out_ft)) + ' bytes')

# --- PROMPTING_COURSE fix ---
p_path = Path('src/python_prompting_course_router.py')
p_bytes = p_path.read_bytes()
had_bom_p = p_bytes.startswith(b'\xef\xbb\xbf')
if had_bom_p:
    p_bytes = p_bytes[3:]
had_crlf_p = b'\r\n' in p_bytes
p_text = p_bytes.decode('utf-8')
p_lines = p_text.split('\n')

start_idx_p = None
for i, ln in enumerate(p_lines):
    if 'LONG_CTX_TEMPLATE = ' in ln:
        start_idx_p = i; break
print('PROMPTING_START=' + str(start_idx_p))

if start_idx_p is None:
    print('PROMPTING_BLOCK_NOT_FOUND')
    sys.exit(1)

def qq(bs_dq_count, content_between, n_at_end=False):
    out = DQ
    for _ in range(bs_dq_count):
        out += BS + DQ
    out += content_between
    if n_at_end:
        out += N
    out += DQ
    return out

new_pp_lines = [
    qq(3, 'LONG_CTX_TEMPLATE = ', n_at_end=False)[:-1] + BS + BS + N + DQ,
    qq(0, '<task>', n_at_end=True),
    qq(0, '{TASK}', n_at_end=True),
    qq(0, '</task>', n_at_end=True),
    qq(0, '<documents>', n_at_end=True),
    qq(0, '{DOCS}', n_at_end=True),
    qq(0, '</documents>', n_at_end=True),
    qq(0, '<instructions>', n_at_end=True),
    qq(0, 'Find the documents most relevant to the TASK. Quote the exact passages ', n_at_end=False),
    qq(1, 'n  you used in <evidence>...</evidence> tags. ', n_at_end=False),
    qq(0, 'nIf the docs do not contain the answer, output exactly: ', n_at_end=False),
    qq(0, 'n  <answer>UNKNOWN</answer>', n_at_end=True),
    qq(0, 'nDo not guess.', n_at_end=True),
    qq(3, '</instructions>', n_at_end=False)[:-1] + N + N + DQ,
    qq(0, 'def parse(text: str) -> dict:', n_at_end=True),
    qq(0, '    import re', n_at_end=True),
    qq(0, "    if 'UNKNOWN' in text: return {'answer': None}", n_at_end=True),
    qq(0, '    return {', n_at_end=True),
    qq(0, "        'evidence': re.findall(r'<evidence>(.*?)</evidence>', text, re.S),", n_at_end=True),
    qq(0, "        'answer':   re.search(r'<answer>(.*?)</answer>', text, re.S)[1].strip(),", n_at_end=True),
    qq(0, '    }', n_at_end=False),
    '        ),'
]
print('NEW_PP_COUNT=' + str(len(new_pp_lines)))

end_idx_p = None
for i in range(start_idx_p + 1, len(p_lines)):
    if p_lines[i].strip() == '),':
        end_idx_p = i
        break
print('PROMPTING_END=' + str(end_idx_p))

if end_idx_p is None:
    print('PROMPTING_END_NOT_FOUND')
    sys.exit(1)

new_p_lines = p_lines[:start_idx_p] + new_pp_lines + p_lines[end_idx_p + 1:]
new_p_text = '\n'.join(new_p_lines)
if had_crlf_p:
    out_p = (b'\xef\xbb\xbf' if had_bom_p else b'') + new_p_text.replace('\n', '\r\n').encode('utf-8')
else:
    out_p = (b'\xef\xbb\xbf' if had_bom_p else b'') + new_p_text.encode('utf-8')
p_path.write_bytes(out_p)
print('PROMPTING_WRITTEN ' + str(len(out_p)) + ' bytes')

# --- ast.parse ALL files ---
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
print('=== AST PARSE ===')
ok_all = True
for f in files:
    try:
        ast.parse(Path(f).read_text(encoding='utf-8'))
        print('  OK   ', f)
    except SyntaxError as e:
        print('  FAIL ', f, 'line', e.lineno, ':', e.msg)
        ok_all = False
if not ok_all:
    print('STOP - broken')
    sys.exit(2)

# --- start server ---
print('=== START SERVER ===')
DETACHED = 0x00000008
NEW_PGRP = 0x00000200
logf = open('server.log', 'wb')
p = subprocess.Popen(['.venv/Scripts/python.exe', 'src/main.py'],
                     stdout=logf, stderr=subprocess.STDOUT,
                     creationflags=DETACHED | NEW_PGRP, close_fds=True)
print('  PID', p.pid)
deadline = time.time() + 60
bound = False
while time.time() < deadline:
    try:
        with socket.create_connection(('127.0.0.1', 9221), timeout=0.5):
            bound = True; break
    except OSError:
        time.sleep(0.7)
print('  bound=', bound)
if not bound:
    print('  tail:', Path('server.log').read_text(encoding='utf-8', errors='replace')[-1500:])
    sys.exit(3)
time.sleep(2)

# --- curl ---
print('=== GET /health ===')
try:
    r = urllib.request.urlopen('http://127.0.0.1:9221/health', timeout=10)
    print('  status:', r.status, ' body:', safe_str(r.read(500))[:300])
except Exception as e:
    print('  fail:', type(e).__name__, str(e))
for slug in ['flask-course', 'prompting-course', 'rag-vector-course', 'langgraph-agentic-course', 'mcp-course', 'fine-tuning-lora-course']:
    print('=== POST /' + slug + ' ===')
    try:
        req = urllib.request.Request(
