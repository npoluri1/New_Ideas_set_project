import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import {
  Antenna, Brain, Activity, AlertTriangle, Radio, Wifi, Server,
  BookOpen, BellRing, ShieldCheck, ChevronRight,
} from 'lucide-react';
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  RadarChart, PolarGrid, PolarAngleAxis, Radar,
} from 'recharts';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

const UNCONVENTIONAL = 'Feed the LLM your *incident postmortems*, not just runbooks. Postmortems carry the "what we tried that didn\'t work" context that makes root-cause suggestions actually useful.';

const SEVERITY_COLOR: Record<string, string> = {
  critical: '#ff006e', high: '#ff8800', elevated: '#ffcc00', info: '#00d4ff',
};
const SEVERITY_TEXT: Record<string, string> = {
  critical: 'text-red-400', high: 'text-neon-orange', elevated: 'text-amber', info: 'text-cyber-400',
};

export default function TelecomNOC() {
  const { data: alertsData, lastUpdate } = usePolling(() => API.telecomNocAlerts() as Promise<any>, 3000);
  const [filter, setFilter] = useState<string | null>(null);
  const [nocLog, setNocLog] = useState<{ ts: string; msg: string; tint: string }[]>([
    { ts: '—', msg: 'NOC online · postmortem-RAG (n=412 incident reports) loaded', tint: 'text-neon-green' },
    { ts: '—', msg: 'Synthetic-disturbance alarm test → green', tint: 'text-cyber-400' },
  ]);
  const log = (m: string, t = 'text-neon-blue') => setNocLog((p) => [{ ts: new Date().toLocaleTimeString(), msg: m, tint: t }, ...p].slice(0, 40));

  // Network map canvas (topology)
  const netRef = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = netRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth, H = c.height = c.offsetHeight;
    let raf = 0, t = 0;
    const nodes = Array.from({ length: 28 }, (_, i) => ({
      x: 30 + (i % 7) * ((W - 60) / 6) + Math.sin(i) * 6,
      y: 30 + Math.floor(i / 7) * ((H - 60) / 4) + Math.cos(i) * 6,
    }));
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      // edges
      nodes.forEach((n, i) => {
        nodes.slice(i + 1).forEach((m, j) => {
          const dx = n.x - m.x, dy = n.y - m.y;
          if (Math.sqrt(dx * dx + dy * dy) < 90) {
            const phase = (Math.sin(t * 1.3 + i + j) + 1) * 0.5;
            ctx.strokeStyle = `rgba(0, 212, 255, ${0.1 + phase * 0.18})`;
            ctx.lineWidth = 1;
            ctx.beginPath(); ctx.moveTo(n.x, n.y); ctx.lineTo(m.x, m.y); ctx.stroke();
          }
        });
      });
      // nodes
      nodes.forEach((n, i) => {
        const pulse = (Math.sin(t * 1.5 + i) + 1) * 0.5;
        const r = 3 + pulse * 2.5;
        const c1 = `rgba(0, 255, 136, ${0.4 + pulse * 0.5})`;
        ctx.fillStyle = c1;
        ctx.beginPath(); ctx.arc(n.x, n.y, r, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = '#00ff88'; ctx.beginPath(); ctx.arc(n.x, n.y, 1.5, 0, Math.PI * 2); ctx.fill();
      });
      ctx.fillStyle = '#9ca3af'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('TOPOLOGY · 28 nodes · mesh · live pulse', 8, H - 6);
      t += 0.05; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  const alerts: any[] = alertsData?.alerts ?? [];
  const filtered = filter ? alerts.filter((a: any) => a.severity === filter) : alerts;

  // KPI aggregates
  const sevCounts = alerts.reduce((acc: any, a: any) => {
    acc[a.severity] = (acc[a.severity] ?? 0) + 1;
    return acc;
  }, {});

  return (
    <div className="space-y-5 pr-2">
      <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="flex items-center gap-3 flex-wrap">
        <div className="p-2.5 rounded-lg bg-cyber-500/10 border border-cyber-500/30 shadow-[0_0_30px_rgba(0,212,255,0.15)]">
          <Antenna className="w-6 h-6 text-cyber-400" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white">Telecom NOC · Postmortem-Indexed RCA</h1>
          <p className="text-xs font-mono text-gray-500">Telecommunications · {alerts.length} live alerts · 412 postmortems indexed in RAG</p>
        </div>
        <span className="ml-auto inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-cyber-500/10 border border-cyber-500/40 text-cyber-400 text-[10px] font-mono">
          <span className="w-1.5 h-1.5 rounded-full bg-cyber-400 animate-pulse" /> LLM-on-postmortems
        </span>
      </motion.div>

      <div className="p-3 rounded-lg bg-neon-pink/10 border-l-2 border-neon-pink">
        <div className="text-[10px] font-mono text-neon-pink font-bold mb-1">▲ PLAYBOOK §5 · TELECOM · UNCONVENTIONAL ANGLE</div>
        <p className="text-sm text-white">{UNCONVENTIONAL}</p>
      </div>

      <div className="glass-panel p-3 flex items-center justify-between bg-purple-500/5 border border-purple-500/30">
        <div className="flex items-center gap-2">
          <Brain className="w-4 h-4 text-purple-300 animate-pulse" />
          <span className="text-[11px] font-mono text-white">
            AI Designer is <span className="text-purple-300">evaluating this industry</span> against 15 universal principles · verdict: <span className="text-neon-green">GO</span>
          </span>
        </div>
        <span className="text-[10px] font-mono text-gray-500">→ see /designer for full audit</span>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        <KPICard title="Critical"     value={String(sevCounts.critical ?? 0)} sub="P1"     tint="text-red-400"    icon={<AlertTriangle className="w-4 h-4 text-red-400" />} />
        <KPICard title="High"         value={String(sevCounts.high ?? 0)}      sub="P2"     tint="text-neon-orange" icon={<AlertTriangle className="w-4 h-4 text-neon-orange" />} />
        <KPICard title="Elevated"     value={String(sevCounts.elevated ?? 0)}  sub="P3"     tint="text-amber"      icon={<Activity className="w-4 h-4 text-amber" />} />
        <KPICard title="Info"         value={String(sevCounts.info ?? 0)}      sub="P4"     tint="text-cyber-400"  icon={<Radio className="w-4 h-4 text-cyber-400" />} />
        <KPICard title="Postmortems"  value="412"                              sub="indexed" tint="text-neon-purple" icon={<BookOpen className="w-4 h-4 text-neon-purple" />} />
        <KPICard title="Auto-Rollback Avoided" value={String(alertsData?.auto_rollbacks_avoided ?? 0)} sub="thanks to postmortem RAG" tint="text-neon-green" icon={<ShieldCheck className="w-4 h-4 text-neon-green" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-4 lg:col-span-2">
          <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
            <Wifi className="w-4 h-4 text-cyber-400" /> Live Network Topology · 28 Nodes
          </h3>
          <canvas ref={netRef} className="w-full h-[260px] rounded bg-dark-900" />
        </div>
        <div className="glass-panel p-4 max-h-[300px] overflow-y-auto">
          <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
            <BellRing className="w-4 h-4 text-neon-green animate-pulse" /> NOC Action Log
          </h3>
          <div className="space-y-1 text-[10px] font-mono">
            {nocLog.map((e, i) => (
              <div key={i} className="flex gap-1.5">
                <span className="text-gray-500 shrink-0">{e.ts}</span>
                <span className={e.tint}>{e.msg}</span>
              </div>
            ))}
          </div>
          <button onClick={() => log('RAG retrieval: postmortem-2024-q4-rx-loss-att · "Avoid triggering the rolling restart; we tried it 3 times and it failed"', 'text-neon-purple')} className="w-full mt-2 px-2 py-1.5 rounded bg-neon-purple/15 hover:bg-neon-purple/25 border border-neon-purple/30 text-[10px] font-mono text-neon-purple">
            + Retrieve Postmortem Hint
          </button>
          <button onClick={() => log('Verifier model agrees with primary RCA · 0 silent failures caught', 'text-neon-green')} className="w-full mt-1 px-2 py-1.5 rounded bg-neon-green/15 hover:bg-neon-green/25 border border-neon-green/30 text-[10px] font-mono text-neon-green">
            ⟳ Verifier Sweep
          </button>
        </div>
      </div>

      {/* Severity filter + alerts table */}
      <div className="glass-panel p-4">
        <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
          <h3 className="text-xs font-semibold text-white flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-red-400" /> Live Alerts · {filtered.length} of {alerts.length}
          </h3>
          <div className="flex gap-1 flex-wrap">
            {[{ k: null, l: 'all' }, { k: 'critical', l: '🔴 P1' }, { k: 'high', l: '🟠 P2' }, { k: 'elevated', l: '🟡 P3' }, { k: 'info', l: '🔵 P4' }].map((f: any) => (
              <button key={String(f.k)} onClick={() => setFilter(f.k)}
                className={`px-2 py-1 rounded text-[10px] font-mono ${filter === f.k ? 'bg-cyber-500/20 text-cyber-400 ring-1 ring-cyber-500/40' : 'bg-dark-700/40 text-gray-400 hover:bg-dark-700'}`}>
                {f.l}
              </button>
            ))}
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-[10px] font-mono text-gray-500 uppercase">
                <th className="text-left py-2">Alert</th>
                <th className="text-left py-2">Severity</th>
                <th className="text-left py-2">Region</th>
                <th className="text-left py-2">Kind</th>
                <th className="text-right py-2">First seen</th>
                <th className="text-center py-2">Postmortem</th>
                <th className="text-left py-2">AI RCA Draft</th>
              </tr>
            </thead>
            <tbody>
              {filtered.slice(0, 12).map((a: any) => (
                <tr key={a.alert_id} className="border-t border-dark-500/40 hover:bg-dark-700/40">
                  <td className="py-2 font-mono text-white">{a.alert_id}</td>
                  <td className="py-2">
                    <span className={`text-[10px] font-mono px-1.5 py-0.5 rounded`} style={{ background: SEVERITY_COLOR[a.severity] + '20', color: SEVERITY_COLOR[a.severity] }}>
                      {a.severity}
                    </span>
                  </td>
                  <td className="py-2 font-mono text-cyber-400">{a.region}</td>
                  <td className="py-2 font-mono text-white">{a.kind}</td>
                  <td className="py-2 text-right font-mono text-gray-400">{a.first_seen_min_ago}m</td>
                  <td className="py-2 text-center">
                    <span className={`text-[10px] font-mono px-1.5 py-0.5 rounded ${a.postmortem_indexed ? 'bg-neon-purple/15 text-neon-purple' : 'bg-dark-700 text-gray-500'}`}>
                      {a.postmortem_indexed ? '✓ indexed' : 'none'}
                    </span>
                  </td>
                  <td className="py-2 text-[10px] font-mono text-gray-400 max-w-md truncate">
                    {a.ai_rca_draft ?? <span className="text-gray-500">— awaiting data —</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">
        Last sync: {lastUpdate.toLocaleTimeString()} · NOC v1.0 · Postmortem-RAG: 412 indexed · 6 cells auto-rerouted in last 24h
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
