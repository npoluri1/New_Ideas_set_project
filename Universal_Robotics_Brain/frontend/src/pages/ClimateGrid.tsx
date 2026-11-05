import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Cloud, Wind, Leaf, Zap, Sun, Activity, Droplet, AlertTriangle, Globe } from 'lucide-react';
import { AreaChart, Area, LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import MetricCard from '../components/MetricCard';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function ClimateGrid() {
  const isoRef = useRef<HTMLCanvasElement>(null);
  const { data, lastUpdate } = usePolling(() => API.climateCarbon({ region: 'North_America', timeframe_hrs: 24 }) as Promise<any>, 8000);
  const r = data?.result || {};
  const mix = r.grid_mix || {};
  const demand: any[] = r.grid_demand_forecast || [];
  const isolines: any[] = r.carbon_isolines || [];
  const esg = r.esg_compliance || {};
  const grid = r.grid_status || {};
  const alerts: any[] = r.alerts || [];
  const targets = r.renewable_targets_progress || {};

  // World isoline map
  useEffect(() => {
    const c = isoRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
    // grid
    ctx.strokeStyle = 'rgba(41,139,255,0.06)';
    for (let x = 0; x < W; x += 30) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = 0; y < H; y += 30) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    // Equator
    ctx.strokeStyle = 'rgba(0,212,255,0.2)'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(0, H / 2); ctx.lineTo(W, H / 2); ctx.stroke();
    // isolines
    isolines.forEach((p: any) => {
      const x = ((p.lng + 180) / 360) * W;
      const y = ((90 - p.lat) / 180) * H;
      const intensity = (p.co2_ppm - 380) / 100;
      const hue = 90 - intensity * 60;
      const r0 = 8 + intensity * 14;
      const grad = ctx.createRadialGradient(x, y, 0, x, y, r0);
      grad.addColorStop(0, `hsla(${hue},85%,55%,0.65)`);
      grad.addColorStop(1, `hsla(${hue},85%,55%,0)`);
      ctx.fillStyle = grad;
      ctx.beginPath(); ctx.arc(x, y, r0, 0, Math.PI * 2); ctx.fill();
      if (p.temperature_anomaly_c > 2) {
        ctx.strokeStyle = 'rgba(255,0,110,0.6)'; ctx.lineWidth = 1.2;
        ctx.beginPath(); ctx.arc(x, y, r0 + 3, 0, Math.PI * 2); ctx.stroke();
      }
    });
  }, [isolines]);

  const demandChart = demand.slice(0, 24).map((d: any) => ({ hr: d.hour, load: Math.round(d.load_mw / 1000), solar: Math.round(d.solar_mw / 1000), wind: Math.round(d.wind_mw / 1000) }));

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-green/10 rounded-lg border border-neon-green/30">
            <Leaf className="w-6 h-6 text-neon-green" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Climate · Carbon Grid Analytics</h1>
            <p className="text-xs font-mono text-gray-500">Region: {r.region} · Horizon: {r.timeframe_hrs}h · Weather: <span className="text-cyber-400">{r.weather_impact || '—'}</span></p>
          </div>
        </div>
        <span className="text-[10px] font-mono px-3 py-1.5 rounded-lg border border-neon-green/30 bg-neon-green/5 text-neon-green">ESG SCORE · {esg.esg_score ?? '—'} / 100</span>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
        <MetricCard title="Load" value={`${(grid.load_mw ?? 0).toLocaleString()} MW`} subtitle={`Gen ${(grid.generation_mw ?? 0).toLocaleString()} MW`} icon={<Zap className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Renewables" value={`${grid.renewables_pct ?? 0}%`} subtitle="Generation mix" icon={<Leaf className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Frequency" value={`${grid.frequency_hz ?? 60} Hz`} subtitle={`Stress ${((grid.grid_stress_score ?? 0) * 100).toFixed(0)}%`} icon={<Activity className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="Reliability" value={((grid.reliability_index ?? 0) * 100).toFixed(3) + '%'} subtitle="SAIDI/SAIFI proxy" icon={<Cloud className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="YTD offset" value={`${((r.carbon_offset?.ytd_tons_saved ?? 0) / 1000).toFixed(0)}k tons`} subtitle={`Target 1.5M t/yr`} icon={<Globe className="w-5 h-5 text-cyan-400" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2 relative scanline">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Globe className="w-4 h-4 text-cyan-400" /> Global CO₂ & Anomaly Isolines</h3>
          <canvas ref={isoRef} className="w-full h-[320px] rounded-lg" />
          <div className="grid grid-cols-3 gap-2 mt-3 text-[10px] font-mono">
            <div className="p-2 rounded bg-dark-700"><p className="text-gray-400">Atm CO₂ range</p><p className="text-white text-sm">380-480 ppm</p></div>
            <div className="p-2 rounded bg-dark-700"><p className="text-gray-400">Anomalies &gt; +2°C</p><p className="text-neon-pink text-sm">{isolines.filter((p: any) => p.temperature_anomaly_c > 2).length}</p></div>
            <div className="p-2 rounded bg-dark-700"><p className="text-gray-400">2030 target</p><p className="text-neon-green text-sm">{(targets.goal_2030_pct ?? 0)}% (we are at {(targets.current_pct ?? '—')}%)</p></div>
          </div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Zap className="w-4 h-4 text-neon-orange" /> Generation Mix (MW)</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={[
              { name: 'Solar', val: mix.solar_mw, color: '#fbbf24' },
              { name: 'Wind', val: mix.wind_mw, color: '#00d4ff' },
              { name: 'Hydro', val: mix.hydro_mw, color: '#a855f7' },
              { name: 'Nuclear', val: mix.nuclear_mw, color: '#00ff88' },
              { name: 'Gas', val: mix.gas_mw, color: '#ff8800' },
              { name: 'Coal', val: mix.coal_mw, color: '#ff006e' },
              { name: 'Battery', val: mix.battery_discharge_mw, color: '#298bff' },
            ]} layout="vertical" margin={{ left: 10, right: 30 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis type="number" tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <YAxis type="category" dataKey="name" tick={{ fontSize: 10, fill: '#9ca3af' }} width={60} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Sun className="w-4 h-4 text-yellow-400" /> 24h Grid Demand Forecast (GW)</h3>
          <ResponsiveContainer width="100%" height={240}>
            <AreaChart data={demandChart}>
              <defs>
                <linearGradient id="solarG" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#fbbf24" stopOpacity={0.6} /><stop offset="95%" stopColor="#fbbf24" stopOpacity={0} /></linearGradient>
                <linearGradient id="windG" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#00d4ff" stopOpacity={0.6} /><stop offset="95%" stopColor="#00d4ff" stopOpacity={0} /></linearGradient>
                <linearGradient id="loadG" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#ff006e" stopOpacity={0.5} /><stop offset="95%" stopColor="#ff006e" stopOpacity={0} /></linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="hr" tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Legend wrapperStyle={{ fontSize: 10 }} />
              <Area type="monotone" dataKey="load" stroke="#ff006e" fill="url(#loadG)" strokeWidth={2} name="Load" />
              <Area type="monotone" dataKey="solar" stroke="#fbbf24" fill="url(#solarG)" strokeWidth={2} name="Solar" />
              <Area type="monotone" dataKey="wind" stroke="#00d4ff" fill="url(#windG)" strokeWidth={2} name="Wind" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Droplet className="w-4 h-4 text-neon-green" /> ESG · Emissions Breakdown</h3>
          <div className="space-y-3">
            {[
              { label: 'Scope 1 (direct)', val: esg.scope_1_tons_co2e, color: '#ff006e', note: 'Combustion · fleet' },
              { label: 'Scope 2 (energy)', val: esg.scope_2_tons_co2e, color: '#ff8800', note: 'Purchased electricity' },
              { label: 'Scope 3 (value chain)', val: esg.scope_3_tons_co2e, color: '#a855f7', note: 'Supply chain · product' },
            ].map((s: any) => (
              <div key={s.label} className="p-3 rounded-lg bg-dark-700/50 border border-dark-500">
                <p className="text-xs font-mono text-gray-400">{s.label}</p>
                <p className="text-lg font-mono" style={{ color: s.color }}>{(s.val ?? 0).toLocaleString()} <span className="text-xs text-gray-500">tCO₂e</span></p>
                <p className="text-[10px] font-mono text-gray-500">{s.note}</p>
              </div>
            ))}
          </div>
          <div className="mt-3 p-3 rounded-lg bg-neon-green/5 border border-neon-green/20 text-center">
            <p className="text-[10px] font-mono text-gray-400">Credits retired</p>
            <p className="text-xl font-mono text-neon-green">{(esg.carbon_credits_retired_tons ?? 0).toLocaleString()}</p>
          </div>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><AlertTriangle className="w-4 h-4 text-neon-orange" /> Grid Alerts</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {alerts.map((a: any, i: number) => (
            <div key={i} className={`p-3 rounded-lg border ${a.level === 'yellow' ? 'border-yellow-500/40 bg-yellow-500/5' : 'border-neon-green/30 bg-neon-green/5'}`}>
              <div className="flex items-center justify-between mb-1">
                <span className="text-[10px] font-mono uppercase tracking-wider" style={{ color: a.level === 'yellow' ? '#fbbf24' : '#00ff88' }}>{a.level}</span>
                <span className="text-[10px] font-mono text-gray-500">{a.type}</span>
              </div>
              <p className="text-xs text-gray-300">{a.message}</p>
              {a.recommended_action && <p className="text-[10px] font-mono text-cyber-400 mt-1">→ {a.recommended_action}</p>}
            </div>
          ))}
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · {data?.service || 'URB ClimateGrid'}</p>
    </div>
  );
}
