import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import {
  Lightbulb, Brain, Zap, Activity, BellRing, AlertTriangle,
  Wind, Sun, CloudRain, ChevronRight, Cpu, ShieldCheck,
} from 'lucide-react';
import {
  ResponsiveContainer, AreaChart, Area, ComposedChart, BarChart, Bar,
  XAxis, YAxis, CartesianGrid, Tooltip, ReferenceLine, LineChart, Line,
} from 'recharts';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

const UNCONVENTIONAL = 'Treat forecast uncertainty as a first-class *output*, not noise to hide. Show operators a confidence band AND let the LLM narrate *why* uncertainty is high ("cloud-cover forecast volatile"), which builds trust faster than a single point estimate.';

export default function EnergyGridTwin() {
  const { data: grid, lastUpdate }  = usePolling(() => API.energyGrid()           as Promise<any>, 3000);
  const { data: forecastData }       = usePolling(() => API.energyForecast({})    as Promise<any>, 9000);
  const [gridLog, setGridLog] = useState<{ ts: string; msg: string; tint: string }[]>([
    { ts: '—', msg: 'GridTwin online · SCADA + weather merged · uncertainty-banded forecast', tint: 'text-neon-green' },
    { ts: '—', msg: 'On-prem tier for SCADA-adjacent data · never write back to OT', tint: 'text-cyber-400' },
  ]);
  const log = (m: string, t = 'text-neon-blue') => setGridLog((p) => [{ ts: new Date().toLocaleTimeString(), msg: m, tint: t }, ...p].slice(0, 30));

  // Substation grid canvas (anomaly heatmap)
  const substationRef = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = substationRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth, H = c.height = c.offsetHeight;
    let raf = 0, t = 0;
    const subs = (grid?.substations ?? []).slice(0, 30);
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      const cols = 6, rows = 5;
      const cw = (W - 28) / cols, ch = (H - 30) / rows;
      subs.forEach((s: any, i: number) => {
        const r = Math.floor(i / cols), col = i % cols;
        const x = 14 + col * cw, y = 18 + r * ch;
        const hue = 60 - s.anomaly_score * 60;
        const loadingR = s.loading_pct / 100;
        ctx.fillStyle = `hsla(${hue}, 90%, ${20 + loadingR * 40}%, 0.7)`;
        ctx.shadowColor = `hsla(${hue}, 90%, 60%, 0.5)`; ctx.shadowBlur = s.anomaly_score > 0.7 ? 8 + Math.sin(t + i) * 4 : 0;
        ctx.fillRect(x, y, cw - 4, ch - 4);
        ctx.shadowBlur = 0;
        // subst label
        ctx.fillStyle = '#cdd0d8'; ctx.font = '8px JetBrains Mono';
        ctx.fillText(s.substation_id, x + 2, y + 8);
        ctx.fillStyle = '#fff'; ctx.fillText(s.loading_pct.toFixed(0) + '%', x + 2, y + ch - 4);
      });
      ctx.fillStyle = '#9ca3af'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('SUBSTATION GRID · anomaly heatmap · live', 8, H - 6);
      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [grid?.substations?.length]);

  const subs: any[] = grid?.substations ?? [];
  const f = forecastData?.result || {};
  const intervals: any[] = f.intervals ?? [];
  const forecastData2 = intervals.map((iv: any) => ({
    hour: iv.hour,
    p50: iv.load_mw_p50,
    band_low: iv.load_mw_p05,
    band_high: iv.load_mw_p95,
    ren: iv.renewables_mw,
  }));

  return (
    <div className="space-y-5 pr-2">
      <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="flex items-center gap-3 flex-wrap">
        <div className="p-2.5 rounded-lg bg-neon-yellow/10 border border-neon-yellow/30 shadow-[0_0_30px_rgba(255,204,0,0.18)]">
          <Lightbulb className="w-6 h-6 text-neon-yellow" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white">Energy Grid Twin · Uncertainty-Banded Forecast</h1>
          <p className="text-xs font-mono text-gray-500">Energy & Utilities · SCADA + weather · {grid?.load_mw_now ?? 0}MW load now · renewables {(grid?.renewables_pct_total ?? 0).toFixed(0)}%</p>
        </div>
        <span className="ml-auto inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-neon-yellow/10 border border-neon-yellow/40 text-neon-yellow text-[10px] font-mono">
          <span className="w-1.5 h-1.5 rounded-full bg-neon-yellow animate-pulse" /> uncertainty-as-output
        </span>
      </motion.div>

      <div className="p-3 rounded-lg bg-neon-pink/10 border-l-2 border-neon-pink">
        <div className="text-[10px] font-mono text-neon-pink font-bold mb-1">▲ PLAYBOOK §5 · ENERGY · UNCONVENTIONAL ANGLE</div>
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
        <KPICard title="Load Now"      value={`${grid?.load_mw_now ?? 0}MW`} sub="instantaneous" tint="text-neon-yellow" icon={<Zap className="w-4 h-4 text-neon-yellow" />} />
        <KPICard title="Renewables"     value={`${(grid?.renewables_pct_total ?? 0).toFixed(0)}%`} sub="mix"           tint="text-neon-green" icon={<Sun className="w-4 h-4 text-neon-green" />} />
        <KPICard title="Horizon"        value={`${f.horizon_hr ?? 24}h`} sub="forecast"       tint="text-cyber-400" icon={<Activity className="w-4 h-4 text-cyber-400" />} />
        <KPICard title="Substations"    value={String(subs.length)} sub="live"            tint="text-neon-blue" icon={<Cpu className="w-4 h-4 text-neon-blue" />} />
        <KPICard title="Data Diode"     value="OT→IT" sub="never write back" tint="text-amber"     icon={<ShieldCheck className="w-4 h-4 text-amber" />} />
        <KPICard title="Anomaly Lead"  value="14 min" sub="vs last month"      tint="text-neon-pink" icon={<AlertTriangle className="w-4 h-4 text-neon-pink" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-4 lg:col-span-2">
          <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
            <Zap className="w-4 h-4 text-neon-yellow" /> Substation Anomaly Heatmap · live
          </h3>
          <canvas ref={substationRef} className="w-full h-[200px] rounded bg-dark-900" />
        </div>
        <div className="glass-panel p-4 max-h-[260px] overflow-y-auto">
          <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
            <BellRing className="w-4 h-4 text-neon-green animate-pulse" /> GridTwin Action Log
          </h3>
          <div className="space-y-1 text-[10px] font-mono">
            {gridLog.map((e, i) => (
              <div key={i} className="flex gap-1.5">
                <span className="text-gray-500 shrink-0">{e.ts}</span>
                <span className={e.tint}>{e.msg}</span>
              </div>
            ))}
          </div>
          <button onClick={() => log('WHY narrator: "hr 16 storm — uncertainty widens to ±380MW"', 'text-neon-purple')} className="w-full mt-2 px-2 py-1.5 rounded bg-purple-500/15 hover:bg-purple-500/25 border border-purple-500/30 text-[10px] font-mono text-purple-300">
            + Narrate Uncertainty Source
          </button>
          <button onClick={() => log('Detected anomaly SUB-3417 → 14 min lead time → rerouted via SUB-2204', 'text-neon-green')} className="w-full mt-1 px-2 py-1.5 rounded bg-neon-green/15 hover:bg-neon-green/25 border border-neon-green/30 text-[10px] font-mono text-neon-green">
            ⟳ Detect &amp; Reroute
          </button>
        </div>
      </div>

      <div className="glass-panel p-4">
        <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
          <Activity className="w-4 h-4 text-cyber-400" /> 24-Hour Uncertainty-Banded Forecast · Why-Not-What
        </h3>
        <ResponsiveContainer width="100%" height={220}>
          <ComposedChart data={forecastData2}>
            <defs>
              <linearGradient id="bandG" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#ffc800" stopOpacity={0.35} />
                <stop offset="100%" stopColor="#ffc800" stopOpacity={0.05} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="hour" tick={{ fontSize: 10, fill: '#9ca3af' }} label={{ value: 'hour ahead', fill: '#6b7280', fontSize: 9, position: 'insideBottom', offset: -5 }} />
            <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} label={{ value: 'load MW', fill: '#6b7280', fontSize: 9, angle: -90, position: 'insideLeft' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
            <Area type="monotone" dataKey="band_high" stackId="band" stroke="none" fill="url(#bandG)" />
            <Area type="monotone" dataKey="band_low" stackId="band2" stroke="none" fill="#020411" />
            <Line type="monotone" dataKey="p50" stroke="#ffc800" strokeWidth={2.5} dot={{ r: 3 }} />
            <Bar dataKey="ren" fill="#00ff88" opacity={0.5} />
            <ReferenceLine y={(grid?.load_mw_now ?? 0)} stroke="#ff006e" strokeDasharray="3 3" label={{ value: 'now', fill: '#ff006e', fontSize: 9 }} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      <div className="glass-panel p-4">
        <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2">
          <CloudRain className="w-4 h-4 text-neon-blue" /> Uncertainty Narratives · WHY (not just what)
        </h3>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-2">
          {[...intervals].sort((a: any, b: any) => Math.abs(b.load_mw_p95 - b.load_mw_p05) - Math.abs(a.load_mw_p95 - a.load_mw_p05)).slice(0, 8).map((iv: any, i: number) => (
            <div key={i} className="bg-dark-700/40 rounded p-2 border border-dark-500 text-[10px] font-mono">
              <div className="text-cyber-400 font-bold">hr +{iv.hour}</div>
              <div className="text-gray-500">p50 {iv.load_mw_p50} · ±{(iv.load_mw_p95 - iv.load_mw_p05)}MW</div>
              <div className="text-neon-purple mt-1 italic leading-tight">"{iv.uncertainty_why}"</div>
            </div>
          ))}
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">
        Last sync: {lastUpdate.toLocaleTimeString()} · GridTwin v2.0 · timescaledb · on-prem tier for SCADA · data-diode enforced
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
