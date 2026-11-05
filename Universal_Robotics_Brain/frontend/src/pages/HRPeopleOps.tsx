import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Users, Briefcase, Heart, TrendingUp, BookOpen, Shield, Sparkles, Target, Award } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, AreaChart, Area, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, LineChart, Line, Legend } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function HRPeopleOps() {
  const orgRef = useRef<HTMLCanvasElement>(null);
  const { data, lastUpdate } = usePolling(() => API.hr({ company: 'URB Corp' }) as Promise<any>, 4500);
  const r = data?.result || {};
  const headcount: any[] = r.headcount_by_dept || [];
  const employees: any[] = r.employees || [];
  const skills: any[] = r.skills_heatmap || [];

  useEffect(() => {
    const c = orgRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    let t = 0; let raf = 0;
    const draw = () => {
      const grad = ctx.createLinearGradient(0, 0, 0, H);
      grad.addColorStop(0, '#0a0e1a'); grad.addColorStop(1, '#04060c');
      ctx.fillStyle = grad; ctx.fillRect(0, 0, W, H);

      // Org chart (CEO at top, depts as branches)
      const cx = W / 2, cy = H * 0.08;
      ctx.fillStyle = '#ff006e';
      ctx.beginPath(); ctx.arc(cx, cy, 20, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#fff'; ctx.font = 'bold 10px JetBrains Mono'; ctx.textAlign = 'center';
      ctx.fillText('CEO', cx, cy + 4);

      // 8 department nodes
      const deptColors = ['#00d4ff', '#00ff88', '#a855f7', '#ff8800', '#ff006e', '#fbbf24', '#34d399', '#60a5fa'];
      headcount.forEach((d: any, i: number) => {
        const slot = (i / (headcount.length - 1)) * 0.85 + 0.075;
        const dx = W * slot;
        const dy = cy + 80;
        const size = 14 + (d.headcount / 680) * 24;

        // branch line with animated particle
        ctx.strokeStyle = deptColors[i];
        ctx.lineWidth = 1.5;
        ctx.beginPath(); ctx.moveTo(cx, cy + 20); ctx.lineTo(dx, dy - size); ctx.stroke();
        const particle = ((t * 40 + i * 60) % (cx + 20 + dx));
        const lp = particle / (cx + 20 + dx);
        ctx.fillStyle = deptColors[i] + 'ff';
        const lpx = cx + (dx - cx) * lp;
        const lpy = (cy + 20) + (dy - size - cy - 20) * lp;
        ctx.beginPath(); ctx.arc(lpx, lpy, 2.5, 0, Math.PI * 2); ctx.fill();

        // node bubble w/ pulsing halo
        const pulse = (Math.sin(t * 0.04 + i) + 1) * 0.4;
        const halo = ctx.createRadialGradient(dx, dy, size, dx, dy, size + pulse * 18);
        halo.addColorStop(0, deptColors[i] + '66');
        halo.addColorStop(1, 'transparent');
        ctx.fillStyle = halo;
        ctx.beginPath(); ctx.arc(dx, dy, size + pulse * 18, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = deptColors[i];
        ctx.beginPath(); ctx.arc(dx, dy, size, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = '#fff'; ctx.textAlign = 'center';
        ctx.font = 'bold 9px JetBrains Mono';
        ctx.fillText(d.dept, dx, dy - 1);
        ctx.font = '8px JetBrains Mono';
        ctx.fillStyle = deptColors[i];
        ctx.fillText(`${d.headcount} HC`, dx, dy + 12);
        // attrition bar
        ctx.fillStyle = '#0a0e1a';
        ctx.fillRect(dx - 18, dy + size + 5, 36, 4);
        ctx.fillStyle = d.attrition_ytd_pct > 10 ? '#ff006e' : d.attrition_ytd_pct > 6 ? '#ff8800' : '#00ff88';
        ctx.fillRect(dx - 18, dy + size + 5, Math.min(36, 36 * (d.attrition_ytd_pct / 18)), 4);
        ctx.fillStyle = '#9ca3af'; ctx.font = '7px JetBrains Mono';
        ctx.fillText(`${d.attrition_ytd_pct}% loss`, dx, dy + size + 16);

        // sub-employees under each dept (cluster of dots)
        const subN = Math.min(8, Math.floor(d.headcount / 80));
        for (let s = 0; s < subN; s++) {
          const angle = (s / subN) * Math.PI * 2 + t * 0.01;
          const rad = size + 28 + (s % 2) * 6;
          const sx = dx + Math.cos(angle) * rad;
          const sy = dy + size + 32 + Math.sin(angle) * rad * 0.4 + 6;
          ctx.fillStyle = deptColors[i] + 'cc';
          ctx.beginPath(); ctx.arc(sx, sy, 3, 0, Math.PI * 2); ctx.fill();
        }
      });

      t += 0.06; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [headcount]);

  const radarData = skills.slice(0, 8).map(s => ({ skill: s.skill.slice(0, 8), current: s.current, target: s.future_target }));
  const totalHc = r.global_headcount ?? 0;

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-pink/10 rounded-lg border border-neon-pink/30">
            <Users className="w-6 h-6 text-neon-pink" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">People Ops · HR Meta Workplace</h1>
            <p className="text-xs font-mono text-gray-500">{r.company} · {totalHc >= 1000 ? `${(totalHc/1000).toFixed(1)}k` : totalHc} employees · eNPS {r.pulse_enps ?? 0}</p>
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge status={r.attrition_pct_ytd < 10 ? 'active' : 'idle'} />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">{r.compliance_training_pct}% trained</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="Headcount" value={totalHc.toLocaleString()} subtitle={`${r.open_roles_total ?? 0} open roles`} icon={<Users className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="Attrition YTD" value={`${r.attrition_pct_ytd ?? 0}%`} subtitle={`avg tenure ${r.avg_tenure_yrs ?? 0}y`} icon={<TrendingUp className="w-5 h-5 text-neon-pink" />} />
        <MetricCard title="Engagement" value={`${r.engagement_pct ?? 0}%`} subtitle={`Wellbeing ${(r.wellbeing_score ?? 0).toFixed(1)}/5`} icon={<Heart className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="OKR Alignment" value={`${r.okr_alignment_pct ?? 0}%`} subtitle="company-wide" icon={<Target className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="Diversity" value={`${r.diversity_pct_underrep ?? 0}%`} subtitle="underrep voices" icon={<Sparkles className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="Learning 30d" value={r.learning_completions_30d ?? 0} subtitle="course completes" icon={<BookOpen className="w-5 h-5 text-neon-orange" />} />
      </div>

      <div className="grid grid-cols-1 lg:col-span-3 gap-4">
        <div className="glass-panel p-5 relative scanline">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Briefcase className="w-4 h-4 text-neon-pink" /> 3D Org Chart · Live (particle flow CEO → Depts)</h3>
          <canvas ref={orgRef} className="w-full h-[400px] w-full rounded-lg" />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Headcount by Department · Δ Attrition</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={headcount} layout="vertical" margin={{ left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis type="number" tick={{ fontSize: 9, fill: '#9ca3af' }} />
              <YAxis dataKey="dept" type="category" tick={{ fontSize: 9, fill: '#9ca3af' }} width={110} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Bar dataKey="headcount" fill="#00d4ff" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Skills Gap · Current vs Future</h3>
          <ResponsiveContainer width="100%" height={220}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="#243050" />
              <PolarAngleAxis dataKey="skill" tick={{ fontSize: 8, fill: '#9ca3af' }} />
              <PolarRadiusAxis tick={{ fontSize: 8, fill: '#9ca3af' }} domain={[0, 100]} />
              <Radar name="Current" dataKey="current" stroke="#00d4ff" fill="#00d4ff" fillOpacity={0.4} />
              <Radar name="Target" dataKey="target" stroke="#00ff88" fill="#00ff88" fillOpacity={0.2} />
              <Legend wrapperStyle={{ fontSize: 10 }} />
            </RadarChart>
          </ResponsiveContainer>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Award className="w-4 h-4 text-neon-orange" /> Attrition Watch · High Flight-Risk</h3>
          <div className="space-y-2 max-h-[220px] overflow-y-auto pr-2">
            {[...employees].sort((a: any, b: any) => b.flight_risk - a.flight_risk).slice(0, 5).map((e: any) => {
              const danger = e.flight_risk > 0.5;
              return (
                <div key={e.employee_id} className={`p-2.5 rounded-lg border ${danger ? 'border-neon-pink/40 bg-neon-pink/5' : 'border-dark-500 bg-dark-700/40'}`}>
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-mono text-white">{e.name}</span>
                    <span className="text-[10px] font-mono text-gray-500">{e.title}</span>
                  </div>
                  <div className="grid grid-cols-3 gap-2 mt-1 text-[10px] font-mono">
                    <div><p className="text-gray-500">Dept</p><p className={danger ? 'text-neon-pink' : 'text-cyber-400'}>{e.dept}</p></div>
                    <div><p className="text-gray-500">Tenure</p><p className="text-white">{e.tenure_yrs}y</p></div>
                    <div><p className="text-gray-500">OKR</p><p className="text-neon-green">{e.okr_progress_pct}%</p></div>
                  </div>
                  <div className="flex justify-between text-[9px] font-mono text-gray-500 mt-1">
                    <span>Flight risk {e.flight_risk.toFixed(2)}</span>
                    <span>Skills gap ×{e.skills_gap_count}</span>
                  </div>
                  <div className="h-1 bg-dark-600 rounded-full overflow-hidden mt-1">
                    <div className="h-full" style={{ width: `${e.flight_risk * 100}%`, background: danger ? '#ff006e' : e.flight_risk > 0.3 ? '#ff8800' : '#00ff88' }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3">Employee 360 Sample</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-[10px] font-mono text-gray-500 uppercase">
                  <th className="text-left pb-2">Name</th>
                  <th className="text-left pb-2">Dept</th>
                  <th className="text-left pb-2">Title</th>
                  <th className="text-right pb-2">Tenure</th>
                  <th className="text-center pb-2">Performance</th>
                  <th className="text-right pb-2">OKR %</th>
                  <th className="text-center pb-2">Mode</th>
                </tr>
              </thead>
              <tbody>
                {employees.map((e: any) => (
                  <tr key={e.employee_id} className="border-t border-dark-500/40 hover:bg-dark-700/40">
                    <td className="py-2 font-mono text-white">{e.name}</td>
                    <td className="py-2 text-[11px] font-mono text-cyber-400">{e.dept}</td>
                    <td className="py-2 text-gray-300">{e.title}</td>
                    <td className="py-2 text-right font-mono text-white">{e.tenure_yrs}y</td>
                    <td className="py-2 text-center"><span className={`text-[10px] font-mono px-2 py-0.5 rounded ${e.performance === 'top_tier' ? 'bg-neon-green/15 text-neon-green' : e.performance === 'exceeds' ? 'bg-neon-blue/15 text-cyber-400' : e.performance === 'needs_improvement' ? 'bg-neon-pink/15 text-neon-pink' : 'bg-dark-600 text-gray-400'}`}>{e.performance.replace('_',' ')}</span></td>
                    <td className="py-2 text-right font-mono text-neon-blue">{e.okr_progress_pct}%</td>
                    <td className="py-2 text-center text-[10px] font-mono">
                      <span className={`px-2 py-0.5 rounded ${e.remote_status === 'remote' ? 'bg-neon-purple/15 text-neon-purple' : e.remote_status === 'hybrid' ? 'bg-cyber-500/15 text-cyber-400' : 'bg-neon-green/15 text-neon-green'}`}>{e.remote_status}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Shield className="w-4 h-4 text-neon-green" /> Skills Heatmap</h3>
          <div className="space-y-1.5 max-h-[260px] overflow-y-auto pr-2">
            {skills.map((s: any) => (
              <div key={s.skill}>
                <div className="flex justify-between text-[10px] font-mono mb-0.5">
                  <span className="text-gray-400">{s.skill}</span>
                  <span className={s.gap_pct > 30 ? 'text-neon-pink' : s.gap_pct > 15 ? 'text-neon-orange' : 'text-neon-green'}>{s.current}/{s.future_target} ({s.gap_pct}% gap)</span>
                </div>
                <div className="h-1.5 bg-dark-600 rounded-full overflow-hidden">
                  <div className="h-full" style={{ width: `${(s.current / s.future_target) * 100}%`, background: s.gap_pct > 30 ? '#ff006e' : s.gap_pct > 15 ? '#ff8800' : '#00ff88' }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · URB PeopleHub.AI · {(r.learning_completions_30d ?? 0)} completions · {r.compliance_training_pct}% trained</p>
    </div>
  );
}
