"""One-shot deploy script: dedent OILGAS_PROBLEMS + CATEGORY_META in core_tech.py,
verify import works, restart backend on :9221, and smoke-test 6 problem-solver endpoints."""
import sys, subprocess, os, time, urllib.request, urllib.error, re, json
sys.stdout.reconfigure(encoding='utf-8')
os.chdir('D:/WorkSpace/Claude_Code/New_Ideas_set_project/Universal_Robotics_Brain')

path = 'src/core_tech.py'
src = open(path, 'r', encoding='utf-8').read()
lines = src.split('\n')

def find_block_end(start_idx):
    depth, started = 0, False
    for i in range(start_idx, len(lines)):
        s = lines[i]
        for ch in s:
            if ch == '{':
                depth += 1
                started = True
            elif ch == '}':
                depth -= 1
                if started and depth == 0:
                    return i
    return -1

# Find dedent candidates
target_starts = []
for i, l in enumerate(lines):
    if re.match(r'^\s{2,}OILGAS_PROBLEMS[\s:=]', l) or re.match(r'^\s{2,}CATEGORY_META[\s:=]', l):
        target_starts.append((i, l))

moves = []
for i, l in target_starts:
    m = re.match(r'^(\s+)', l)
    ind = m.group(1) if m else ''
    if not ind:
        continue
    decl = l.strip()
    decl = re.sub(r'^\s*OILGAS_PROBLEMS\s*:\s*ClassVar\[Dict[^\]]*\]\s*=\s*', 'OILGAS_PROBLEMS: Dict[str, List[Dict]] = ', decl)
    decl = re.sub(r'^\s*CATEGORY_META\s*:\s*ClassVar\[Dict[^\]]*\]\s*=\s*', 'CATEGORY_META: Dict[str, Dict[str, Any]] = ', decl)
    end = find_block_end(i)
    if end < 0:
        continue
    moves.append((i, end, ind, decl))
    print('WILL MOVE: L{}..L{} (indent={!r})'.format(i + 1, end + 1, ind))

new_lines = list(lines)
for start, end, ind, decl in sorted(moves, key=lambda x: -x[0]):
    for j in range(start, end + 1):
        if j == start:
            new_lines[j] = decl
        else:
            stripped = lines[j]
            if stripped.startswith(ind):
                new_lines[j] = stripped[len(ind):]
            elif stripped.strip() == '' and j != end:
                new_lines[j] = ''
            else:
                new_lines[j] = stripped

open(path, 'w', encoding='utf-8').write('\n'.join(new_lines))
print('Wrote updated core_tech.py')

# Verify import works
print('\n=== VERIFY IMPORT ===')
verify = subprocess.run(
    ['python', '-c', 'import core_tech; print("IMPORT_OK"); print("OILGAS_PROBLEMS:", list(core_tech.OILGAS_PROBLEMS.keys())[:5]); print("CATEGORY_META:", list(core_tech.CATEGORY_META.keys())[:5])'],
    capture_output=True, text=True, timeout=30
)
print('exit:', verify.returncode)
print('stdout tail:', verify.stdout[-500:])
if verify.returncode != 0:
    print('stderr tail:', verify.stderr[-1500:])

# Kill any backend on 9221
print('\n=== RESTART BACKEND ===')
try:
    net = subprocess.run('netstat -ano', shell=True, capture_output=True, text=True).stdout
    killed = set()
    for line in net.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[1].endswith(':9221') and parts[-1] not in killed and parts[-1] != '0':
            subprocess.run('taskkill /F /PID {}'.format(parts[-1]), shell=True, capture_output=True)
            killed.add(parts[-1])
    print('Killed PIDs:', killed)
    time.sleep(4)
except Exception as e:
    print('kill err:', e)

log = open('backend.log', 'wb')
b = subprocess.Popen(['python', 'src/main.py'], stdout=log, stderr=subprocess.STDOUT, cwd='.')
time.sleep(11)
print('backend alive:', b.poll() is None)

# Smoke-test
def hit(method, path, body=None):
    url = 'http://localhost:9221' + path
    data = json.dumps(body).encode() if body is not None else None
    headers = {'Content-Type': 'application/json'} if body is not None else {}
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        r = urllib.request.urlopen(req, timeout=10)
        raw = r.read()
        try:
            return r.status, len(raw), json.loads(raw)
        except Exception:
            return r.status, len(raw), None
    except urllib.error.HTTPError as e:
        return e.code, 0, None
    except Exception:
        return -1, 0, None

print('\n=== SMOKE TESTS ===')
passes, total = 0, 0
checks = [
    ('/health',                 'GET',  '/health', None, lambda j: True),
    ('/ (SPA)',                 'GET',  '/',       None, lambda j: True),
    ('/problems/stats ==150',   'GET',  '/api/v1/tech/oilgas/problems/stats', None, lambda j: (j or {}).get('result', {}).get('total_problems') == 150),
    ('/problems/list >=10',     'POST', '/api/v1/tech/oilgas/problems/list', {'category': None, 'status': None, 'page': 1, 'limit': 10}, lambda j: len((j or {}).get('result', {}).get('problems', []) or []) >= 10),
    ('/problems/simulate rul',  'POST', '/api/v1/tech/oilgas/problems/simulate', {'problem_id': 'DR-001', 'fix_velocity': 0.5, 'cost_tolerance': 0.5, 'operational_impact': 0.5}, lambda j: 'rul_gain_pct' in (j or {}).get('result', {}).get('predicted', {})),
    ('/problems/action TRUE',   'POST', '/api/v1/tech/oilgas/problems/action', {'problem_id': 'DR-001', 'action': 'investigate', 'notes': 'smoke'}, lambda j: (j or {}).get('result', {}).get('success') is True),
]
for label, m, p, body, ok in checks:
    total += 1
    code, sz, j = hit(m, p, body)
    flag = code == 200 and ok(j)
    if flag:
        passes += 1
    status_word = 'PASS' if flag else 'FAIL'
    print('{:<44}: {} ({}B) {}'.format(label[:44], code, sz, status_word))

print('\n=== {} / {} ==='.format(passes, total))
