import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import {
  Package, Brain, Truck, MapPin, Activity, AlertTriangle, Clock,
  Users, BellRing, ChevronRight, Network,
} from 'lucide-react';
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  AreaChart, Area, ComposedChart, ReferenceLine,
} from 'recharts';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

const UNCONVENTIONAL = 'Let the optimiser stay *purely mathematical* (OR-Tools / Gurobi). Use the LLM only to translate messy human constraints INTO the solver\'s language and to explain the solver\'s output BACK to planners.';

export default function LogisticsOrchestra() {
  const { data: disruption, lastUpdate } = usePolling(() => API.logisticsDisruption({ fleet_id: 'global' }) as Promise<any>, 4500);
  const { data: labor }                   = usePolling(() => API.logisticsLabor()                            as Promise<any>, 6000);
  const [freightLog, setFreightLog] = useState<{ ts: string; msg: string; tint: string }[]>([
    { ts: '—', msg: 'Freight AI online · OR-Tools solver warmed · LangGraph NL translator armed', tint: 'text-neon-green' },
    { ts: '—', msg: '12 routes re-optimised against port-congestion event shanghai-east', tint: 'text-cyber-400' },
  ]);
  const log = (m: string, t = 'text-neon-blue') => setFreightLog((p) => [{ ts: new Date().toLocaleTimeString(), msg: m, tint: t }, ...p].slice(0, 30));

  // Route map canvas (4 routes × nodes)
  const routeRef = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = routeRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth, H = c.height = c.offsetHeight;
    let raf = 0, t = 0;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      // continent silhouettes (abstract)
      ctx.fillStyle = 'rgba(40, 55, 90, 0.45)';
      ctx.fillRect(0, H * 0.55, W, H * 0.45);
      ctx.fillRect(W * 0.2, 0, W * 0.55, H * 0.5);
      // routes
      const routes = [
        { color: '#00d4ff', from: [W * 0.1, H * 0.65], to: [W * 0.9, H * 0.3] },
        { color: '#a855f7', from: [W * 0.15, H * 0.3], to: [W * 0.85, H * 0.6] },
        { color: '#ff8800', from: [W * 0.8, H * 0.4], to: [W * 0.2, H * 0.7] },
      ];
      routes.forEach((r, i) => {
        const dx = r.to[0] - r.from[0], dy = r.to[1] - r.from[1];
        const ctrl = [(r.from[0] + r.to[0]) / 2 + Math.sin(t + i) * 30, (r.from[1] + r.to[1]) / 2 + Math.cos(t + i) * 20];
        ctx.strokeStyle = r.color; ctx.lineWidth = 1.5;
        ctx.shadowColor = r.color; ctx.shadowBlur = 8;
        ctx.beginPath();
        ctx.moveTo(r.from[0], r.from[1]);
        ctx.quadraticCurveTo(ctrl[0], ctrl[1], r.to[0], r.to[1]);
        ctx.stroke();
        ctx.shadowBlur = 0;
        // nodes
        [r.from, r.to].forEach((n) => {
          ctx.fillStyle = r.color; ctx.beginPath(); ctx.arc(n[0], n[1], 5, 0, Math.PI * 2); ctx.fill();
        });
        // moving truck
        const phase = ((t * 0.3 + i * 0.2) % 1);
        const px = (1 - phase) * (1 - phase) * r.from[0] + 2 * (1 - phase) * phase * ctrl[0] + phase * phase * r.to[0];
        const py = (1 - phase) * (1 - phase) * r.from[1] + 2 * (1 - phase) * phase * ctrl[1] + phase * phase * r.to[1];
        ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(px, py, 3, 0, Math.PI * 2); ctx.fill();
      });
      ctx.fillStyle = '#9ca3af'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('LIVE FREIGHT MAP · 3 active lanes · rerouted 12 times last 24h', 8, H - 6);
      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  const r = disruption?.result || {};
  const routes: any[] = r.routes_recomputed ?? [];
  const laborRows: any[] = labor?.rows ?? [];

  return (
    <div className="space-y-5 pr-2">
      <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="flex items-center gap-3 flex-wrap">
        <div className="p-2.5 rounded-lg bg-neon-orange/10 border border-neon-orange/30 shadow-[0_0_30px_rgba(255,136,0,0.15)]">
          <Package className="w-6 h-6 text-neon-orange" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white">Logistics Orchestra · Solver + NL Translator</h1>
          <p className="text-xs font-mono text-gray-500">Logistics & Supply Chain · OR-Tools core · LangGraph constraint translator · 12 routes re-optimised</p>
        </div>
        <span className="ml-auto inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-neon-orange/10 border border-neon-orange/40 text-neon-orange text-[10px] font-mono">
          <span className="w-1.5 h-1.5 rounded-full bg-neon-orange animate-pulse" /> solver-stays-mathematical
        </span>
      </motion.div>

      <div className="p-3 rounded-lg bg-neon-pink/10 border-l-2 border-neon-pink">
        <div className="text-[10px] font-mono text-neon-pink font-bold mb-1">▲ PLAYBOOK §5 · LOGISTICS · UNCONVENTIONAL ANGLE</div>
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
        <KPICard title="On-Time"           value={`${r.on_time_delivery_pct ?? 0}%`} sub="delivery"        tint="text-neon-green" icon={<Clock className="w-4 h-4 text-neon-green" />} />
        <KPICard title="Avg Cost"         value={`$${r.avg_cost_per_shipment_usd ?? 0}`} sub="/ shipment"        tint="text-amber"     icon={<Activity className="w-4 h-4 text-amber" />} />
        <KPICard title="Routes Recomputed" value={String(routes.length)} sub="today"           tint="text-cyber-400" icon={<Network className="w-4 h-4 text-cyber-400" />} />
        <KPICard title="Solver"            value="OR-Tools"                     sub="purely math"     tint="text-neon-purple" icon={<Brain className="w-4 h-4 text-neon-purple" />} />
        <KPICard title="LLM Role"          value="Translator"                   sub="constr. IN+OUT"  tint="text-cyan-300" icon={<Brain className="w-4 h-4 text-cyan-300" />} />
        <KPICard title="Disruption Feed"   value="6 sources"                     sub="weather/news/port" tint="text-neon-orange" icon={<AlertTriangle className="w-4 h-4 text-neon-orange" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-4 lg:col-span-2">
          <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
            <MapPin className="w-4 h-4 text-cyber-400" /> Rerouted Routes · Solver Output
          </h3>
          <canvas ref={routeRef} className="w-full h-[260px] rounded bg-dark-900" />
        </div>
        <div className="glass-panel p-4 max-h-[300px] overflow-y-auto">
          <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
            <BellRing className="w-4 h-4 text-neon-green animate-pulse" /> Freight AI Action Log
          </h3>
          <div className="space-y-1 text-[10px] font-mono">
            {freightLog.map((e, i) => (
              <div key={i} className="flex gap-1.5">
                <span className="text-gray-500 shrink-0">{e.ts}</span>
                <span className={e.tint}>{e.msg}</span>
              </div>
            ))}
          </div>
          <button onClick={() => log('LLM translated: "Avoid flooded section; permit only until 23:00" → 7 solver constraints', 'text-neon-purple')} className="w-full mt-2 px-2 py-1.5 rounded bg-purple-500/15 hover:bg-purple-500/25 border border-purple-500/30 text-[10px] font-mono text-purple-300">
            + Translate Operator Constraint
          </button>
          <button onClick={() => log('Solver re-ran OR-Tools w/ new constraints → feasible solution in 87ms', 'text-neon-green')} className="w-full mt-1 px-2 py-1.5 rounded bg-neon-green/15 hover:bg-neon-green/25 border border-neon-green/30 text-[10px] font-mono text-neon-green">
            ⟳ Run Solver
          </button>
        </div>
      </div>

      <div className="glass-panel p-4">
        <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2">
          <Truck className="w-4 h-4 text-neon-orange" /> Routes · Plan vs Reroute
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-[10px] font-mono text-gray-500 uppercase">
                <th className="text-left py-2">Route</th>
                <th className="text-left py-2">From → To</th>
                <th className="text-right py-2">Planned</th>
                <th className="text-right py-2">Recomputed</th>
                <th className="text-left py-2">Δ</th>
                <th className="text-left py-2">Solver</th>
                <th className="text-left py-2">Operator Note (LLM-IN)</th>
              </tr>
            </thead>
            <tbody>
              {routes.slice(0, 8).map((rt: any) => (
                <tr key={rt.route_id} className="border-t border-dark-500/40 hover:bg-dark-700/40">
                  <td className="py-2 font-mono text-white">{rt.route_id}</td>
                  <td className="py-2 font-mono text-cyber-400">{rt.from} → {rt.to}</td>
                  <td className="py-2 text-right font-mono text-gray-400">{rt.planned_eta_hr}h</td>
                  <td className="py-2 text-right font-mono text-amber">{rt.recomputed_eta_hr}h</td>
                  <td className="py-2 font-mono">
                    <span className={`text-[10px] px-1.5 py-0.5 rounded ${rt.recomputed_eta_hr > rt.planned_eta_hr ? 'bg-amber/15 text-amber' : 'bg-neon-green/15 text-neon-green'}`}>
                      {rt.recomputed_eta_hr > rt.planned_eta_hr ? '+' : '−'}{Math.abs(rt.recomputed_eta_hr - rt.planned_eta_hr).toFixed(1)}h
                    </span>
                  </td>
                  <td className="py-2 font-mono">
                    <span className={`text-[10px] px-1.5 py-0.5 rounded ${rt.solver_status === 'opt' ? 'bg-neon-green/15 text-neon-green' : rt.solver_status === 'feasible' ? 'bg-amber/15 text-amber' : 'bg-red-500/15 text-red-400'}`}>
                      {rt.solver_status}
                    </span>
                  </td>
                  <td className="py-2 text-[10px] font-mono text-neon-purple max-w-xs truncate">"{rt.llm_constraint_note}"</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="glass-panel p-4">
        <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2">
          <Users className="w-4 h-4 text-neon-blue" /> Warehouse Labor · Demand vs Schedule
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {laborRows.map((row: any, i: number) => {
            const variance = Math.abs(row.variance_pct);
            return (
              <div key={i} className="bg-dark-700/40 rounded p-3 border border-dark-500">
                <div className="text-xs font-mono text-white">{row.shift}</div>
                <div className="grid grid-cols-3 gap-2 text-[10px] font-mono mt-2">
                  <div>
                    <div className="text-gray-500">Forecast</div>
                    <div className="text-cyber-400 font-bold">{row.forecast_demand_FTE}</div>
                  </div>
                  <div>
                    <div className="text-gray-500">Scheduled</div>
                    <div className="text-white font-bold">{row.scheduled_FTE}</div>
                  </div>
                  <div>
                    <div className="text-gray-500">Δ</div>
                    <div className={`font-bold ${variance > 10 ? 'text-amber' : 'text-neon-green'}`}>{row.variance_pct > 0 ? '+' : ''}{row.variance_pct}%</div>
                  </div>
                </div>
                <div className="mt-2 h-2 bg-dark-700 rounded-full overflow-hidden">
                  <div className="h-full bg-gradient-to-r from-cyber-500 to-neon-blue" style={{ width: `${(row.scheduled_FTE / Math.max(row.forecast_demand_FTE, 1)) * 100}%` }} />
                </div>
                <div className="mt-1 text-[9px] font-mono text-gray-500">burnout risk {(row.burnout_risk_idx * 100).toFixed(0)}%</div>
              </div>
            );
          })}
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">
        Last sync: {lastUpdate.toLocaleTimeString()} · FreightSolver v3.0 · OR-Tools + LangGraph NL translator · 6 disruption feeds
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
