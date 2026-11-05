"""One-shot verify: build + restart + smoke-test new dashboard upgrade."""
import os, sys, subprocess, time, urllib.request, urllib.error, json
sys.stdout.reconfigure(encoding='utf-8')
os.chdir(r'D:/WorkSpace/Claude_Code/New_Ideas_set_project/Universal_Robotics_Brain')

def banner(s):
    print(f"\n=== {s} ===")

# 1) BUILD
banner('1) vite build')
# Windows requires shell=True (or 'npx.cmd') to find the npm launcher.
r = subprocess.run('npx vite build', cwd='frontend', shell=True,
                   capture_output=True, text=True, timeout=240)
print('exit:', r.returncode)
print('stdout (tail 1500):'); print(r.stdout[-1500:])
if r.returncode != 0:
    print('stderr (tail 2000):'); print(r.stderr[-2000:])
    sys.exit(1)

# 2) KILL :9221
banner('2) KILL :9221')
net = subprocess.run(['netstat', '-ano'], capture_output=True, text=True).stdout
for line in net.splitlines():
    parts = line.split()
    if len(parts) >= 5 and parts[1].endswith(':9221') and parts[-1] != '0':
        subprocess.run(['taskkill', '/F', '/PID', parts[-1]], capture_output=True)
time.sleep(4)

# 3) START backend
banner('3) START backend')
log = open('backend.log', 'wb')
proc = subprocess.Popen(['python', 'main.py'], cwd='src',
                        stdout=log, stderr=log, shell=False)
time.sleep(11)

# 4) SMOKE-TEST
banner('4) SMOKE-TEST endpoints')
def hit(method, path, body=None):
    url = f'http://localhost:9221{path}'
    data = json.dumps(body).encode() if body is not None else None
    headers = {'Content-Type': 'application/json'} if body is not None else {}
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        r = urllib.request.urlopen(req, timeout=10)
        raw = r.read()
        try:
            return r.status, json.loads(raw)
        except Exception:
            return r.status, raw.decode('utf-8', errors='replace')[:200]
    except urllib.error.HTTPError as e:
        return e.code, None

checks = [
    ('GET',  '/health',                                          None, 'status only'),
    ('GET',  '/',                                                None, 'SPA index.html'),
    ('GET',  '/api/v1/tech/oilgas/problems/stats',               None, 'oilgas stats'),
    ('POST', '/api/v1/tech/oilgas/problems/list',                {'category': None, 'status': None, 'page': 1, 'limit': 5}, 'oilgas list'),
    ('GET',  '/api/v1/tech/mining/problems/stats',               None, 'mining stats'),
    ('POST', '/api/v1/tech/mining/problems/list',                {'category': None, 'status': None, 'page': 1, 'limit': 5}, 'mining list'),
    ('GET',  '/api/v1/tech/mining/problems/simulate',            None, 'mining simulate'),
]
passed = failed = 0
for m, p, b, desc in checks:
    s, j = hit(m, p, b)
    extra = ''
    if s == 200 and isinstance(j, dict):
        res = j.get('result') or {}
        if 'total_problems' in res: extra = f"total={res['total_problems']}"
        elif 'problems' in res:    extra = f"items={len(res['problems'])}"
        else:                       extra = f"keys={list(res.keys())[:3]}"
    if s == 200:
        passed += 1
        print(f'  PASS {s} {m} {p} [{desc}] {extra}')
    else:
        failed += 1
        print(f'  FAIL {s} {m} {p} [{desc}]')

# 5) FILE SIZE / WIRING PROBES
banner('5) FILE PROBES')
def find_in(path, token):
    try:
        s = open(path, 'r', encoding='utf-8', errors='replace').read()
        return token in s, len(s)
    except FileNotFoundError:
        return False, -1

probes = [
    ('frontend/src/components/CommandDeck.tsx',          None, 'deck file'),
    ('frontend/src/pages/MiningProblemSolver.tsx',        None, 'mining page'),
    ('frontend/src/api/client.ts',                        'miningProblemsAction', 'miningProblemsAction'),
    ('frontend/src/api/client.ts',                        'miningProblemsSimulate', 'miningProblemsSimulate'),
    ('frontend/src/App.tsx',                              'MiningProblemSolver', 'App imports MiningProblemSolver'),
    ('frontend/src/App.tsx',                              '/mining-problems', '/mining-problems route'),
    ('frontend/src/components/Sidebar.tsx',               'Mining Solver', 'Mining Solver sidebar link'),
    ('frontend/src/pages/Dashboard.tsx',                  'from \'../components/CommandDeck\'', 'Dashboard uses CommandDeck'),
    ('frontend/src/components/CommandDeck.tsx',           'AnimatePresence', 'AnimatePresence wrapper fix'),
    ('frontend/src/components/CommandDeck.tsx',           'CommandDeckProps', 'OLD interface should be GONE'),
]
for fn, tok, desc in probes:
    if tok is None:
        sz = '-1' if not os.path.exists(fn) else str(os.path.getsize(fn))
        print(f'  {fn}: {sz} bytes ({desc})')
    else:
        # Some probes expect token to be ABSENT (negative assertions)
        NEG = tok == 'CommandDeckProps'
        ok, sz = find_in(fn, tok)
        status = 'PASS' if (ok ^ NEG) else 'FAIL'
        print(f'  {status}: {fn} {("does NOT contain" if NEG else "contains")} {tok!r} (file {sz} bytes)')

# 6) BACKEND LOG TAIL
banner('6) BACKEND LOG TAIL')
try:
    raw = open('backend.log', 'rb').read().decode('utf-8', errors='replace')
    for line in raw.splitlines()[-30:]:
        print('   ' + line)
except FileNotFoundError:
    print('   (backend.log missing)')

print(f"\n=== SUMMARY: passed={passed} / failed={failed} ===")
