"""Fix OilGasRig bugs:
1. Backend: well_names + statuses only have 6 entries but range(9) iterates 9. Extend both arrays.
2. Frontend: Nodal Analysis tile uses invalid Recharts <Line data={arr} /> — fix to put data on LineChart.
"""
import re

# ─── BACKEND FIX ───────────────────────────────────────────────────────────
path = 'src/core_tech.py'
src = open(path, 'r', encoding='utf-8').read()

# Find: well_names = [f"W-{i:03d}" for i in range(1, 7)]
old = 'well_names = [f"W-{i:03d}" for i in range(1, 7)]'
new = 'well_names = [f"W-{i:03d}" for i in range(1, 10)]'
if old in src:
    src = src.replace(old, new)
    print('OK backend well_names extended to 9 entries')

# Find: statuses = ["drilling", "production", ...] (6 entries)
old = 'statuses = ["drilling", "production", "drilling", "production", "production", "drilling"]'
new = 'statuses = ["drilling", "production", "drilling", "production", "production", "drilling", "production", "drilling", "production"]'
if old in src:
    src = src.replace(old, new)
    print('OK backend statuses extended to 9 entries')
else:
    print('WARN status string not matched, applying simpler fix')
    # try shorter match
    alt = re.search(r'statuses = (\[[^\]]+\])', src)
    if alt:
        before = src[:alt.start()] + 'statuses = ' + src[alt.start():alt.end()]
        # actually replace with extended
        src = re.sub(r'(\s+)statuses = (\[[^\]]+\])', r'\1statuses = ["drilling", "production", "drilling", "production", "production", "drilling", "production", "drilling", "production"]', src, count=1)
        print('OK backend statuses extended via regex')

open(path, 'w', encoding='utf-8').write(src)

# Validate syntax
import ast
ast.parse(src)
print('OK backend syntax valid')

# ─── FRONTEND FIX (Nodal Analysis Tile) ────────────────────────────────────
path2 = 'frontend/src/pages/OilGasRig.tsx'
src2 = open(path2, 'r', encoding='utf-8').read()

# Find the broken Nodal Analysis block:
old_nodal = """      <FeatureTile title=\"Nodal Analysis · IPR/OPR Curves\">
        <ResponsiveContainer width=\"100%\" height={130}>
          <LineChart>
            <CartesianGrid strokeDasharray=\"2 2\" stroke=\"#1c2640\" />
            <XAxis type=\"number\" dataKey=\"rate_bopd\" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis type=\"number\" dataKey=\"pwf_psi\" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Line data={prd.nodal_analysis?.inflow_curve || []} type=\"monotone\" dataKey=\"pwf_psi\" stroke=\"#00d4ff\" strokeWidth={2} name=\"IPR\" />
            <Line data={prd.nodal_analysis?.outflow_curve || []} type=\"monotone\" dataKey=\"pwf_psi\" stroke=\"#ff006e\" strokeWidth={2} name=\"OPR\" />
            <ReferenceLine x={prd.nodal_analysis?.operating_point_bopd ?? 3200} stroke=\"#00ff88\" strokeDasharray=\"3 3\" />
          </LineChart>
        </ResponsiveContainer>
      </FeatureTile>"""

new_nodal = """      <FeatureTile title=\"Nodal Analysis · IPR/OPR Curves\">
        {(() => {
          const nodal = prd.nodal_analysis || { inflow_curve: [], outflow_curve: [], operating_point_bopd: 0 };
          const merged = (nodal.inflow_curve || []).map((d: any, i: number) => ({
            rate_bopd: d.rate_bopd, pwf_psi: d.pwf_psi,
            op_pwf: (nodal.outflow_curve || [])[i]?.pwf_psi ?? null,
          }));
          return (
            <ResponsiveContainer width=\"100%\" height={130}>
              <LineChart data={merged}>
                <CartesianGrid strokeDasharray=\"2 2\" stroke=\"#1c2640\" />
                <XAxis dataKey=\"rate_bopd\" tick={{ fontSize: 9, fill: '#9ca3af' }} />
                <YAxis dataKey=\"pwf_psi\" tick={{ fontSize: 9, fill: '#9ca3af' }} />
                <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
                <Line type=\"monotone\" dataKey=\"pwf_psi\" stroke=\"#00d4ff\" strokeWidth={2} name=\"IPR\" dot={false} />
                <Line type=\"monotone\" dataKey=\"op_pwf\" stroke=\"#ff006e\" strokeWidth={2} name=\"OPR\" dot={false} />
                <ReferenceLine x={nodal.operating_point_bopd ?? 0} stroke=\"#00ff88\" strokeDasharray=\"3 3\" label={{ value: `OP ${nodal.operating_point_bopd ?? 0} bopd`, fill: '#00ff88', fontSize: 9 }} />
              </LineChart>
            </ResponsiveContainer>
          );
        })()}
      </FeatureTile>"""

if old_nodal in src2:
    src2 = src2.replace(old_nodal, new_nodal)
    print('OK Nodal Analysis tile fixed')
else:
    print('WARN Nodal block not matched, applying regex fallback')
    # Try a more lenient regex
    pattern = re.compile(
        r'<FeatureTile title="Nodal Analysis[^>]*>.*?</FeatureTile>',
        re.DOTALL,
    )
    if pattern.search(src2):
        src2 = pattern.sub(new_nodal, src2, count=1)
        print('OK Nodal Analysis fixed via regex')
    else:
        print('FAIL Nodal block regex fallback also failed')

open(path2, 'w', encoding='utf-8').write(src2)
print('Frontend saved')
