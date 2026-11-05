import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Factory, Gauge, Settings, AlertOctagon, Truck, ZapOff, Boxes, Activity } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function OmniFactory() {
  const supplyRef = useRef<HTMLCanvasElement>(null);

  const { data, lastUpdate } = usePolling(() => API.factory({ factory_id: 'gigafactory-berlin', oee_target: 92 }) as Promise<any>, 6500);
  const r = data?.result || {};
  const machines: any[] = r.machines || [];
  const oee = r.oee_metrics || {};
  const alerts: any[] = r.predictive_alerts || [];
  const supply: any[] = r.supply_chain?.nodes || [];
  const schedule: any[] = r.production_schedule || [];
  const energy = r.energy || {};

  const totalCostAvoided = alerts.reduce((sum, a) => sum + (a.cost_avoided_usd || 0), 0);

  // Supply chain force visualization
  useEffect(() => {
    const c = supplyRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
    const cx = W / 2, cy = H / 2;
    const nodes = supply.map((n: any, i: number) => {
      const angle = (i / supply.length) * Math.PI * 2;
      const radius = 120 + (i % 4) * 32;
      return { ...n, x: cx + Math.cos(angle) * radius, y: cy + Math.sin(angle) * radius };
    });
    // edges
    nodes.forEach((n: any, i: number) => {
      for (let j = i + 1; j < nodes.length; j++) {
        const dx = nodes[j].x - n.x; const dy = nodes[j].y - n.y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < 110) {
          ctx.strokeStyle = `rgba(0,212,255,${0.18 + (1 - dist / 110) * 0.25})`;
          ctx.lineWidth = 0.6;
          ctx.beginPath(); ctx.moveTo(n.x, n.y); ctx.lineTo(nodes[j].x, nodes[j].y); ctx.stroke();
        }
      }
    });
    // center hub
    ctx.fillStyle = '#00d4ff'; ctx.beginPath(); ctx.arc(cx, cy, 10, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = '#00d4ff'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(cx, cy, 22, 0, Math.PI * 2); ctx.stroke();
    ctx.fillStyle = '#9ca3af'; ctx.font = '10px JetBrains Mono'; ctx.fillText('FACTORY', cx - 22, cy + 36);
    // nodes
    nodes.forEach((n: any) => {
      const statusColors: any = { delivered: '#00ff88', in_transit: '#00d4ff', delayed: '#ff8800', critical: '#ff006e' };
      ctx.fillStyle = statusColors[n.status] || '#9ca3af';
      ctx.beginPath(); ctx.arc(n.x, n.y, 5 + n.risk_score * 6, 0, Math.PI * 2); ctx.fill();
      if (n.risk_score > 0.6) {
        ctx.strokeStyle = 'rgba(255,0,110,0.5)'; ctx.lineWidth = 1;
        ctx.beginPath(); ctx.arc(n.x, n.y, 12 + n.risk_score * 5, 0, Math.PI * 2); ctx.stroke();
      }
    });
  }, [supply]);

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-orange/10 rounded-lg border border-neon-orange/30">
            <Factory className="w-6 h-6 text-neon-orange" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Omniverse Smart Factory</h1>
            <p className="text-xs font-mono text-gray-500">Factory: {r.factory_id} · OEE target: {r.oee_target}%</p>
          </div>
        </div>
        <span className="text-[10px] font-mono px-3 py-1.5 rounded-lg border border-cyber-500/30 bg-cyber-600/10 text-cyber-400">NVIDIA OMNIVERSE · SIEMENS XCELERATOR</span>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="Overall OEE" value={`${(oee.overall_oee ?? 0).toFixed(1)}%`} subtitle={`Target ${r.oee_target}%`} icon={<Gauge className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Availability" value={`${(oee.availability ?? 0).toFixed(1)}%`} icon={<Activity className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Performance" value={`${(oee.performance ?? 0).toFixed(1)}%`} icon={<Settings className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="Quality" value={`${(oee.quality ?? 0).toFixed(2)}%`} icon={<Boxes className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="Good Units" value={(oee.good_units_today ?? 0).toLocaleString()} subtitle="Today" icon={<Truck className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="Defect Rate" value={`${oee.defect_rate_ppm ?? 0} ppm`} subtitle="Six Sigma" icon={<AlertOctagon className="w-5 h-5 text-neon-pink" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Machine Status ({machines.length})</h3>
          <div className="space-y-2 max-h-[400px] overflow-y-auto pr-2">
            {machines.map((m: any) => (
              <div key={m.machine_id} className="p-3 rounded-lg bg-dark-700/50 border border-dark-500 hover:border-cyber-500/30 transition-all">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono text-white">{m.machine_id}</span>
                  <StatusBadge status={m.status === 'running' ? 'active' : m.status === 'idle' ? 'idle' : 'warning'} size="sm" />
                </div>
                <div className="grid grid-cols-3 mt-2 gap-2 text-[10px] font-mono">
                  <span className="text-gray-400">OEE <span className="text-cyber-400">{m.oee.toFixed(1)}%</span></span>
                  <span className="text-gray-400">T <span className="text-neon-orange">{m.temperature_c}°C</span></span>
                  <span className="text-gray-400">Vib <span className={m.vibration_mm_s > 5 ? 'text-neon-pink' : 'text-white'}>{m.vibration_mm_s}mm/s</span></span>
                </div>
                <div className="mt-2 h-1 bg-dark-600 rounded-full overflow-hidden">
                  <div className="h-full bg-gradient-to-r from-neon-green to-neon-blue" style={{ width: `${(m.cycles_today / 2400) * 100}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Predictive Maintenance</h3>
          <div className="space-y-2 max-h-[400px] overflow-y-auto pr-2">
            {alerts.map((a: any, i: number) => (
              <div key={i} className={`p-3 rounded-lg border ${a.severity === 'high' ? 'border-neon-pink/40 bg-neon-pink/5' : 'border-neon-orange/40 bg-neon-orange/5'}`}>
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-mono text-white">{a.machine}</span>
                  <span className={`text-[10px] font-mono ${a.severity === 'high' ? 'text-neon-pink' : 'text-neon-orange'}`}>{a.severity.toUpperCase()}</span>
                </div>
                <p className="text-[11px] text-gray-400 mb-1">Fail in <span className="text-cyber-400 font-mono">{a.predicted_failure_in_hrs}h</span> · part: <span className="text-white">{a.part}</span></p>
                <p className="text-[10px] text-gray-500">{a.recommendation}</p>
                <p className="text-[10px] text-neon-green mt-1 font-mono">💰 Saves ~${(a.cost_avoided_usd / 1000).toFixed(0)}k</p>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><ZapOff className="w-4 h-4 text-neon-green" /> Shift Performance</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={schedule} barCategoryGap={20}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="shift" tick={{ fontSize: 11, fill: '#9ca3af' }} />
              <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Bar dataKey="planned_units" fill="#243050" name="Planned" radius={[4, 4, 0, 0]} />
              <Bar dataKey="actual_units" fill="#00ff88" name="Actual" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
          <div className="mt-3 grid grid-cols-2 gap-2 text-[10px] font-mono">
            <div className="p-2 rounded bg-dark-700">
              <p className="text-gray-400">Energy today</p>
              <p className="text-sm text-white">{(energy.consumption_kwh_today ?? 0).toLocaleString()} kWh</p>
            </div>
            <div className="p-2 rounded bg-dark-700">
              <p className="text-gray-400">Renewable</p>
              <p className="text-sm text-neon-green">{energy.renewable_pct ?? 0}%</p>
            </div>
          </div>
        </div>
      </div>

      <div className="glass-panel p-5 relative scanline">
        <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2"><Truck className="w-4 h-4 text-neon-blue" /> Supply Chain Force Graph</h3>
          <div className="flex gap-3 text-[10px] font-mono text-gray-500">
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-green mr-1" />delivered</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-blue mr-1" />in transit</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-orange mr-1" />delayed</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-pink mr-1" />critical</span>
          </div>
        </div>
        <canvas ref={supplyRef} className="w-full h-[380px] rounded-lg" />
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · Throughput {r.throughput_units_hr} units/hr · Cost avoided: ${(totalCostAvoided / 1000).toFixed(0)}k (today)</p>
    </div>
  );
}
