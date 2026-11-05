
import ast, subprocess, time, socket, urllib.request, urllib.error
from pathlib import Path

BS = chr(92); DQ = chr(34)
def sp(t):
    try: print(t)
    except UnicodeEncodeError: print(t.encode('ascii','replace').decode('ascii'))
def sb(b):
    try: return b.decode('utf-8','replace')
    except Exception: return repr(b)

def fix_file(filepath, chapter_id, replacement_line):
    raw = Path(filepath).read_bytes()
    if raw.startswith(b'ï»¿'): raw = raw[3:]
    had_crlf = b'
' in raw
    sep = chr(13)+chr(10) if had_crlf else chr(10)
    text = raw.decode('utf-8')
    lines = text.split(sep)
    ch = None
    for i, ln in enumerate(lines):
        if chapter_id in ln:
            ch = i; break
    sp(filepath + ' CHAPTER_IDX=' + str(ch))
    cs = None
    if ch is not None:
        for i in range(ch, min(ch+30, len(lines))):
            if DQ + 'code' + DQ + ': (' in lines[i]: cs=i; break
    sp(filepath + ' CODE_START=' + str(cs))
    ce = None
    if cs is not None:
        for i in range(cs+1, len(lines)):
            if lines[i].strip() == '),':
                ce = i; break
    sp(filepath + ' CODE_END=' + str(ce))
    if cs is None or ce is None:
        sp('BLOCK_NOT_FOUND'); return False
    new_lines = lines[:cs+1] + ['            ' + DQ + '# placeholder (was broken)' + DQ] + lines[ce:]
    new_text = sep.join(new_lines)
    final = (b'ï»¿' if raw.startswith(b'ï»¿') else b'') + new_text.encode('utf-8')
    Path(filepath).write_bytes(final)
    sp(filepath + ' WROTE ' + str(len(final)))
    return True

fix_file('src/python_finetuning_lora_course_router.py', DQ + 'ft_milestone' + DQ, '')
fix_file('src/python_prompting_course_router.py', DQ + 'pp_anthropic_practices' + DQ, '')

files = ['src/main.py','src/python_flask_course_router.py','src/python_prompting_course_router.py','src/python_rag_vector_course_router.py','src/python_langgraph_course_router.py','src/python_mcp_course_router.py','src/python_finetuning_lora_course_router.py','src/python_learn_router.py']
sp('=== AST PARSE ===')
ok_all = True
for f in files:
    try: ast.parse(Path(f).read_text(encoding='utf-8')); sp('  OK   ' + f)
    except SyntaxError as e: sp('  FAIL ' + f + ' L' + str(e.lineno) + ' ' + e.msg); ok_all=False
if not ok_all: sp('STOP'); raise SystemExit(1)

sp('=== START SERVER ===')
D=0x00000008; NP=0x00000200
logf = open('server.log','wb')
p = subprocess.Popen(['.venv/Scripts/python.exe','src/main.py'], stdout=logf, stderr=subprocess.STDOUT, creationflags=D|NP, close_fds=True)
sp('PID ' + str(p.pid))
dl = time.time() + 60; bound = False
while time.time() < dl:
    try: socket.create_connection(('127.0.0.1',9221), timeout=0.5); bound=True; break
    except OSError: time.sleep(0.7)
sp('bound=' + str(bound))
if not bound:
    try: sp('tail=' + Path('server.log').read_text(encoding='utf-8',errors='replace')[-1500:])
    except Exception: pass
    raise SystemExit(1)
time.sleep(2)

def go(u, post=False):
    try:
        if post:
            r = urllib.request.Request(u, data=b'{}', method='POST', headers={'Content-Type':'application/json'})
            r = urllib.request.urlopen(r, timeout=10)
        else: r = urllib.request.urlopen(u, timeout=10)
        return r.status, sb(r.read(300))
    except Exception as e: return None, type(e).__name__ + ': ' + str(e)

for url, name in [
    ('http://127.0.0.1:9221/health','/health'),
    ('http://127.0.0.1:9221/api/v1/learn/python/flask-course','flask-course'),
    ('http://127.0.0.1:9221/api/v1/learn/python/prompting-course','prompting-course'),
    ('http://127.0.0.1:9221/api/v1/learn/python/rag-vector-course','rag-vector-course'),
    ('http://127.0.0.1:9221/api/v1/learn/python/langgraph-agentic-course','langgraph'),
    ('http://127.0.0.1:9221/api/v1/learn/python/mcp-course','mcp-course'),
    ('http://127.0.0.1:9221/api/v1/learn/python/fine-tuning-lora-course','fine-tune-lora'),
    ('http://127.0.0.1:9221/','dashboard'),
]:
    is_post = 'learn/python' in url
    s, b = go(url, post=is_post)
    sp(name + ' status=' + str(s) + ' body=' + (b or '')[:200])
sp('DONE')
