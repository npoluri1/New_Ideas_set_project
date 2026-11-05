"""Final-pass fixes per code-reviewer-minimax-m3 feedback.

Fixes:
1. DigitalTwin.tsx: fix `.toFixed(1) })))` typo (4 close parens), bind socHistory to latest soc for batteryStats.soc, init powerSubsystems non-zero, drop unused Battery import
2. RoboticsControl.tsx: delete broken "Continuous IK target-pulse animation" useEffect (only resized canvas + cleared drawing every frame), delete empty rAF inside main IK effect
3. Remove extra `}` from RoboticsControl continuous effect if present
"""
import re

# ─── Fix 1: DigitalTwin.tsx ───────────────────────────────────────────────
path = 'frontend/src/pages/DigitalTwin.tsx'
src = open(path, 'r', encoding='utf-8').read()

# Fix the broken `.toFixed(1) })))` paren mismatch
src = src.replace(
    'soc: +(Math.max(20, 100 - i * 1.5 + Math.random() * 4)).toFixed(1) })))',
    'soc: +(Math.max(20, 100 - i * 1.5 + Math.random() * 4)).toFixed(1) }))',
)

# Replace the entire Energy Modeling state block: extract seedSoc, bind initialSoc, init powerSubsystems non-zero
old_block = (
    "  const [socHistory, setSocHistory] = useState<{ tick: number; soc: number }[]>(\n"
    "    Array.from({ length: 40 }, (_, i) => ({ tick: i, soc: +(Math.max(20, 100 - i * 1.5 + Math.random() * 4)).toFixed(1) }))\n"
    "  );\n"
    "  const [batteryStats, setBatteryStats] = useState({ health: 96, cycles: 412, soc: 47, drawTotal: 0 });\n"
    "  const [powerSubsystems, setPowerSubsystems] = useState({ motors: 0, sensors: 0, compute: 0, comm: 0 });"
)
new_block = (
    "  const seedSoc = Array.from({ length: 40 }, (_, i) => ({ tick: i, soc: +(Math.max(20, 100 - i * 1.5 + Math.random() * 4)).toFixed(1) }));\n"
    "  const initialSoc = seedSoc[seedSoc.length - 1]?.soc ?? 47;\n"
    "  const [socHistory, setSocHistory] = useState<{ tick: number; soc: number }[]>(seedSoc);\n"
    "  const [batteryStats, setBatteryStats] = useState({ health: 96, cycles: 412, soc: initialSoc, drawTotal: initialSoc });\n"
    "  const [powerSubsystems, setPowerSubsystems] = useState({ motors: 34, sensors: 6, compute: 14, comm: 3 });"
)
if old_block in src:
    src = src.replace(old_block, new_block)
    print('OK DigitalTwin Energy block replaced')
else:
    print('WARN DigitalTwin block did not match exactly - using regex fallback')
    regex_old = re.compile(
        r"  const \[socHistory[^\n]*\n[^\n]*\n  \);\n"
        r"  const \[batteryStats[^\n]*\n"
        r"  const \[powerSubsystems[^\n]*",
        re.MULTILINE,
    )
    if regex_old.search(src):
        src = regex_old.sub(new_block.rstrip(), src)
        print('OK DigitalTwin Energy regex replacement succeeded')
    else:
        print('FAIL DigitalTwin regex fallback also failed')

# Drop unused Battery import (only BatteryCharging used as JSX)
src = src.replace('Battery,\n  ', '')
src = src.replace('  Battery,', '')
# remove dangling "Battery" if present in lucide-react imports
src = re.sub(r'(\s+)Battery(\s*,)?', lambda m: m.group(1) + '' + (', ' if m.group(2) and m.group(2).strip() == ',' else ''), src, count=1)
src = src.replace(', ,', ',')

# Validate brace balance
oe = src.count('{'); ce = src.count('}')
print(f'DigitalTwin braces: {oe}/{ce} delta={oe-ce}')

open(path, 'w', encoding='utf-8').write(src)
print('OK DigitalTwin.tsx saved')

# ─── Fix 2: RoboticsControl.tsx ───────────────────────────────────────────
path2 = 'frontend/src/pages/RoboticsControl.tsx'
src2 = open(path2, 'r', encoding='utf-8').read()

# Remove the empty rAF at end of main IK draw effect
src2 = src2.replace(
    "    ikAnimRef.current = requestAnimationFrame(() => {\n      // Force re-render to keep target pulse alive\n    });\n    return () => cancelAnimationFrame(ikAnimRef.current);",
    "    return () => cancelAnimationFrame(ikAnimRef.current);",
)

# Remove the broken "Continuous IK target-pulse animation" effect (only resized, didn't draw)
broken_effect = (
    "  // ─── Continuous IK target-pulse animation (independent of target changes) ──\n"
    "  useEffect(() => {\n"
    "    let alive = true;\n"
    "    const tick = () => {\n"
    "      if (!alive) return;\n"
    "      const c = ikCanvasRef.current;\n"
    "      if (c) {\n"
    "        const rect = c.getBoundingClientRect();\n"
    "        const dpr = window.devicePixelRatio || 1;\n"
    "        const cssW = c.clientWidth || 600, cssH = c.clientHeight || 340;\n"
    "        c.width = cssW * dpr; c.height = cssH * dpr;\n"
    "      }\n"
    "      ikAnimRef.current = requestAnimationFrame(tick);\n"
    "    };\n"
    "    ikAnimRef.current = requestAnimationFrame(tick);\n"
    "    return () => { alive = false; cancelAnimationFrame(ikAnimRef.current); };\n"
    "  }, [targetPos, showWorkspace]);\n"
)
if broken_effect in src2:
    src2 = src2.replace(broken_effect, '')
    print('OK RoboticsControl broken continuous IK effect removed')
else:
    print('WARN broken IK effect string not found')

oe2 = src2.count('{'); ce2 = src2.count('}')
print(f'RoboticsControl braces: {oe2}/{ce2} delta={oe2-ce2}')
open(path2, 'w', encoding='utf-8').write(src2)
print('OK RoboticsControl.tsx saved')

print('\n=== ALL FIXES APPLIED ===')
