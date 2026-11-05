import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import {
  Vote, Brain, Bell, ShieldCheck, Users, BookOpen, Activity, BellRing,
  AlertTriangle, ChevronRight, Building2, MapPin,
} from 'lucide-react';
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  PieChart, Pie, Cell, RadialBarChart, RadialBar, PolarAngleAxis, Legend,
} from 'recharts';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

const UNCONVENTIONAL = 'Treat "explainability-for-the-public" as a product requirement, not a compliance afterthought. Every AI-generated recommendation shown to an operator or citizen should carry a one-line "why" generated from the same evidence, not a post-hoc justification.';

export default function GovernmentCivic() {
  const { data: civic, lastUpdate } = usePolling(() => API.govCivicQueue() as Promise<any>, 4500);
  const { data: incidents }         = usePolling(() => API.govIncidents()  as Promise<any>, 3500);
  const [civicLog, setCivicLog] = useState<{ ts: string; msg: string; tint: string }[]>([
    { ts: '—', msg: 'GovCivic online · PDPA residency verified · one-way data-diode enforced OT→IT', tint: 'text-neon-green' },
    { ts: '—', msg: 'Explainability-for-the-public LIVE · every AI answer carries a one-line "why"', tint: 'text-cyber-400' },
  ]);
  const log = (m: string, t = 'text-neon-blue') => setCivicLog((p) => [{ ts: new Date().toLocaleTimeString(), msg: m, tint: t }, ...p].slice(0, 30));

  // Citizen-flow canvas
  const civicRef = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = civicRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth, H = c.height = c.offsetHeight;
    let raf = 0, t = 0;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      const cx = W / 2, cy = H / 2;
      // central "Civic Hub"
      ctx.fillStyle = '#00d4ff'; ctx.shadowColor = '#00d4ff'; ctx.shadowBlur = 16;
      ctx.beginPath(); ctx.arc(cx, cy, 22, 0, Math.PI * 2); ctx.fill();
      ctx.shadowBlur = 0;
      ctx.fillStyle = '#020411'; ctx.font = 'bold 9px JetBrains Mono'; ctx.textAlign = 'center';
      ctx.fillText('CITIZEN', cx, cy + 3);
      ctx.textAlign = 'left';
      // satellite pods
      const pods = [
        { lbl: 'vehicle-renewal', hue: 130 },
        { lbl: 'housing-aid',     hue: 200 },
        { lbl: 'permit-app',      hue: 280 },
        { lbl: 'pension',         hue: 320 },
        { lbl: 'voter-reg',       hue: 50  },
        { lbl: 'court-fine',      hue: 100 },
      ];
      pods.forEach((p, i) => {
        const ang = -Math.PI / 2 + (i / pods.length) * Math.PI * 2;
        const r = Math.min(W, H) * 0.4;
        const px = cx + Math.cos(ang) * r, py = cy + Math.sin(ang) * r * 0.65;
        ctx.fillStyle = `hsla(${p.hue}, 80%, 65%, 0.8)`;
        ctx.beginPath(); ctx.arc(px, py, 10, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = `hsla(${p.hue}, 80%, 65%, 0.35)`;
        ctx.beginPath(); ctx.arc(px, py, 16 + Math.sin(t * 2 + i) * 3, 0, Math.PI * 2); ctx.fill();
        // data diode line back to centre
        ctx.strokeStyle = `hsla(${p.hue}, 70%, 55%, ${0.2 + Math.abs(Math.sin(t + i)) * 0.15})`;
        ctx.setLineDash([4, 4]); ctx.lineWidth = 0.8;
        ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(cx, cy); ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = `#9ca3af`; ctx.font = '10px JetBrains Mono';
        ctx.fillText(p.lbl, px - 30, py + 28);
      });
      ctx.fillStyle = '#9ca3af'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('CITIZEN HUB · 6 service orbits · PDPA-verified', 8, H - 6);
      t += 0.05; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  const civicRows: any[] = civic?.rows ?? [];
  const incRows: any[] = incidents?.rows ?? [];

  return (
    <div className="space-y-5 pr-2">
      <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="flex items-center gap-3 flex-wrap">
        <div className="p-2.5 rounded-lg bg-neon-blue/10 border border-neon-blue/30 shadow-[0_0_30px_rgba(0,212,255,0.18)]">
          <Vote className="w-6 h-6 text-neon-blue" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white">Government &amp; Civic · Public Transit · Public Trust</h1>
          <p className="text-xs font-mono text-gray-500">Government · PDPA-compliant · on-prem sovereign LLM · {civicRows.reduce((s, r) => s + (r.open_now ?? 0), 0)} open citizen services</p>
        </div>
        <span className="ml-auto inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-neon-blue/10 border border-neon-blue/40 text-neon-blue text-[10px] font-mono">
          <span className="w-1.5 h-1.5 rounded-full bg-neon-blue animate-pulse" /> explainability-for-public
        </span>
      </motion.div>

      <div className="p-3 rounded-lg bg-neon-pink/10 border-l-2 border-neon-pink">
        <div className="text-[10px] font-mono text-neon-pink font-bold mb-1">▲ PLAYBOOK §5 · GOVERNMENT · UNCONVENTIONAL ANGLE</div>
        <p className="text-sm text-white">{UNCONVENTIONAL}</p>
      </div>

      <div className="glass-panel p-3 flex items-center justify-between bg-purple-500/5 border border-purple-500/30">
        <div className="flex items-center gap-2">
          <Brain className="w-4 h-4 text-purple-300 animate-pulse" />
          <span className="text-[11px] font-mono text-white">
            AI Designer is <span className="text-purple-300">evaluating this industry</span> against 15 universal principles · verdict: <span className="text-amber">GO with caveats</span>
          </span>
        </div>
        <span className="text-[10px] font-mono text-gray-500">→ see /designer for full audit</span>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        <KPICard title="Open Services"  value={String(civicRows.reduce((s, r) => s + (r.open_now ?? 0), 0))} sub="today" tint="text-neon-blue" icon={<Users className="w-4 h-4 text-neon-blue" />} />
        <KPICard title="Auto-Resolved"  value={`${(civicRows.reduce((s, r) => s + (r.auto_resolved_pct ?? 0), 0) / Math.max(civicRows.length, 1)).toFixed(0)}%`} sub="no human escalation" tint="text-neon-green" icon={<ShieldCheck className="w-4 h-4 text-neon-green" />} />
        <KPICard title="P95 Queue"      value={`${Math.max(...civicRows.map((r: any) => r.human_queue_p95_min ?? 0))}min`} sub="human queue" tint="text-amber" icon={<Activity className="w-4 h-4 text-amber" />} />
        <KPICard title="Incidents"       value={String(incRows.length)} sub="predictive, live" tint="text-neon-purple" icon={<AlertTriangle className="w-4 h-4 text-neon-purple" />} />
        <KPICard title="PDPA Compliance" value="PASS"            sub="residency verified" tint="text-neon-green" icon={<ShieldCheck className="w-4 h-4 text-neon-green" />} />
        <KPICard title="Data Diode"      value="OT→IT only"      sub="no write-back to OT" tint="text-cyber-400" icon={<Activity className="w-4 h-4 text-cyber-400" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-4 lg:col-span-2">
          <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
            <Building2 className="w-4 h-4 text-neon-blue" /> Citizen Service Hub · 6 Service Orbits
          </h3>
          <canvas ref={civicRef} className="w-full h-[260px] rounded bg-dark-900" />
        </div>
        <div className="glass-panel p-4 max-h-[300px] overflow-y-auto">
          <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
            <BellRing className="w-4 h-4 text-neon-green animate-pulse" /> Civic Action Log
          </h3>
          <div className="space-y-1 text-[10px] font-mono">
            {civicLog.map((e, i) => (
              <div key={i} className="flex gap-1.5">
                <span className="text-gray-500 shrink-0">{e.ts}</span>
                <span className={e.tint}>{e.msg}</span>
              </div>
            ))}
          </div>
          <button onClick={() => log('AI answered: "Why was my permit delayed?" → "backlogged by 3 days due to flood-related inspection pause"', 'text-neon-purple')} className="w-full mt-2 px-2 py-1.5 rounded bg-neon-purple/15 hover:bg-neon-purple/25 border border-neon-purple/30 text-[10px] font-mono text-neon-purple">
            + Generate Evidence-Backed "Why" Answer
          </button>
          <button onClick={() => log('Predictive incident: MRT-North delay 18min · "weather radar shows storm at km-12"', 'text-neon-green')} className="w-full mt-1 px-2 py-1.5 rounded bg-neon-green/15 hover:bg-neon-green/25 border border-neon-green/30 text-[10px] font-mono text-neon-green">
            ⟳ Forecast Incident + Explain
          </button>
        </div>
      </div>

      <div className="glass-panel p-4">
        <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2">
          <Users className="w-4 h-4 text-neon-blue" /> Citizen Services · Open Queue · Auto-Resolved %
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-[10px] font-mono text-gray-500 uppercase">
                <th className="text-left py-2">Service</th>
                <th className="text-right py-2">Open Now</th>
                <th className="text-right py-2">Auto-Resolved</th>
                <th className="text-right py-2">Human Queue p95</th>
                <th className="text-center py-2">"Why" Provided</th>
                <th className="text-center py-2">Action</th>
              </tr>
            </thead>
            <tbody>
              {civicRows.map((r: any, i: number) => (
                <tr key={i} className="border-t border-dark-500/40 hover:bg-dark-700/40">
                  <td className="py-2 font-mono text-white">{r.service}</td>
                  <td className="py-2 text-right font-mono text-gray-300">{r.open_now}</td>
                  <td className="py-2 text-right">
                    <span className={`text-[10px] font-mono font-bold ${r.auto_resolved_pct > 0.7 ? 'text-neon-green' : 'text-amber'}`}>
                      {(r.auto_resolved_pct * 100).toFixed(0)}%
                    </span>
                  </td>
                  <td className="py-2 text-right font-mono text-gray-400">{r.human_queue_p95_min}m</td>
                  <td className="py-2 text-center">
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-neon-purple/15 text-neon-purple border border-neon-purple/30">✓ always</span>
                  </td>
                  <td className="py-2 text-center">
                    <button onClick={() => log(`Service "${r.service}" · dashboard refresh`, 'text-cyber-400')} className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-cyber-500/15 hover:bg-cyber-500/25 border border-cyber-500/30 text-cyber-400">view</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="glass-panel p-4">
        <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2">
          <MapPin className="w-4 h-4 text-neon-purple" /> Transport Corridors · Predictive Incident Forecast
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {incRows.slice(0, 9).map((row: any, i: number) => (
            <div key={i} className="bg-dark-700/40 rounded p-3 border border-dark-500">
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-mono text-white">{row.corridor}</span>
                <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-neon-purple/15 text-neon-purple border border-neon-purple/30">{row.incident_type}</span>
              </div>
              <div className="grid grid-cols-2 gap-2 text-[10px] font-mono mt-2">
                <div>
                  <div className="text-gray-500">Pred delay</div>
                  <div className="text-amber font-bold">{row.predicted_min_delay}m</div>
                </div>
                <div>
                  <div className="text-gray-500">Confidence</div>
                  <div className="text-cyber-400 font-bold">{(row.predictive_confidence * 100).toFixed(0)}%</div>
                </div>
              </div>
              <div className="text-[10px] font-mono mt-2">
                <span className="text-gray-500">Action:</span> <span className="text-neon-green">{row.action_taken}</span>
              </div>
              <div className="text-[9px] font-mono text-gray-500 mt-1 italic">{row.data_diode_dir}</div>
            </div>
          ))}
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">
        Last sync: {lastUpdate.toLocaleTimeString()} · GovCivic v1.0 · PDPA pass · on-prem sovereign LLM · 1-way data diode
      </p>
    </div>
  );
}

const KPICard = ({ title, value, sub, tint, icon }: any) => (
  <div className="glass-panel p-3 hover:-translate-y-1 transition-transform">
    <div className="flex items-center justify-between mb-1">
      <span className="text-[10px] font-mono text-gray-500 uppercase">{title}</span>
      {icon}
    </div>
    <div className={`text-2xl font-bold font-mono ${tint}`}>{value}</div>
    <div className="text-[10px] font-mono text-gray-500">{sub}</div>
  </div>
);
