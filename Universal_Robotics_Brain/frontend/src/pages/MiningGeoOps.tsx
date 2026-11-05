import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Mountain, Truck, Activity, Zap, Wind, AlertTriangle, Droplet, Leaf } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, AreaChart, Area, XAxis as RAxis, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, LineChart, Line, PieChart, Pie, Cell, Legend } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function MiningGeoOps() {
  const pitRef = useRef<HTMLCanvasElement>(null);
  const { data, lastUpdate } = usePolling(() => API.mining({ mine_id: 'mine-pilbara-3' }) as Promise<any>, 4500);
  const r = data?.result || {};
  const fleet: any[] = r.fleet || [];
  const minerals: any[] = r.minerals || [];
  const seismic: any[] = r.seismic || [];

  useEffect(() => {
    const c = pitRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    let t = 0; let raf = 0;
    const draw = () => {
      const grad = ctx.createLinearGradient(0, 0, 0, H);
      grad.addColorStop(0, '#04060c'); grad.addColorStop(0.5, '#1a3d1a'); grad.addColorStop(1, '#3a2a1a');
      ctx.fillStyle = grad; ctx.fillRect(0, 0, W, H);

      // isometric grid
      const cellW = 24; const cellH = 16;
      ctx.strokeStyle = 'rgba(180,150,80,0.12)';
      for (let y = 0; y < H + cellH; y += cellH) {
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
      }
      for (let x = 0; x < W + cellW; x += cellW) {
        const yy = ((x / cellW) % 2) * cellH / 2;
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x - W, H); ctx.stroke();
      }

      // Pit terraces (5 concentric terraces from outer to inner)
      const cx = W / 2; const cy = H * 0.6;
      const terraces = [
        { r1: 290, r2: 320, color: '#6a4a2a', label: 'Bench 0' },
        { r1: 240, r2: 290, color: '#7a5a3a', label: 'Bench 1' },
        { r1: 190, r2: 240, color: '#8a6a4a', label: 'Bench 2' },
        { r1: 130, r2: 190, color: '#a07a5a', label: 'Bench 3' },
        { r1: 70, r2: 130, color: '#b08a6a', label: 'Bench 4' },
      ];
      terraces.forEach((tr, idx) => {
        // rim band
        ctx.strokeStyle = tr.color;
        ctx.lineWidth = 6;
        ctx.beginPath(); ctx.arc(cx, cy, (tr.r1 + tr.r2) / 2, 0, Math.PI * 2); ctx.stroke();
        // dashed inner reference
        ctx.strokeStyle = tr.color + '40';
        ctx.lineWidth = 1; ctx.setLineDash([3, 4]);
        ctx.beginPath(); ctx.arc(cx, cy, tr.r1, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath(); ctx.arc(cx, cy, tr.r2, 0, Math.PI * 2); ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = tr.color; ctx.font = '8px JetBrains Mono'; ctx.textAlign = 'center';
        ctx.fillText(tr.label, cx + tr.r2 + 20, cy);
      });
      // pit center (deepest)
      ctx.fillStyle = '#0a0a0a';
      ctx.beginPath(); ctx.arc(cx, cy, 70, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#fbbf24'; ctx.font = 'bold 9px JetBrains Mono'; ctx.textAlign = 'center';
      ctx.fillText('PIT-BOTTOM', cx, cy + 3);
      ctx.fillStyle = '#9ca3af'; ctx.font = '8px JetBrains Mono';
      ctx.fillText(`${r.pit_dimensions_m?.depth_bench_count || 12} benches`, cx, cy + 16);

      // Fleet on pit
      fleet.slice(0, 14).forEach((v: any, idx: number) => {
        const baseR = 220 + (idx % 3) * 40 + Math.sin(idx) * 14;
        const angle = (idx / 14) * Math.PI * 2 + t * 0.008;
        const x = Math.cos(angle) * baseR + cx;
        const y = Math.sin(angle) * baseR * 0.55 + cy - (idx % 3) * 12 - 20;
        const typeColor = v.type === 'haul_truck' ? '#00d4ff' : v.type === 'dozer' ? '#00ff88' : v.type === 'drill' ? '#a855f7' : v.type === 'explosive_truck' ? '#ff006e' : v.type === 'survey_drone' ? '#fbbf24' : '#ff8800';
        // truck body w/ shadow
        ctx.fillStyle = 'rgba(0,0,0,0.4)';
        ctx.beginPath(); ctx.arc(x + 3, y + 3, 10, 0, Math.PI * 2); ctx.fill();
        if (v.autonomy_level === 'L4') {
          // pulsing aura
          ctx.strokeStyle = typeColor + '44';
          ctx.lineWidth = 1.5;
          const pulse = (Math.sin(t * 0.05 + idx) + 1) * 0.5;
          ctx.beginPath(); ctx.arc(x, y, 14 + pulse * 8, 0, Math.PI * 2); ctx.stroke();
        }
        ctx.fillStyle = typeColor;
        ctx.beginPath(); ctx.arc(x, y, v.type === 'explosive_truck' ? 12 : 9, 0, Math.PI * 2); ctx.fill();
        // ID label
        ctx.fillStyle = '#fff'; ctx.font = 'bold 8px JetBrains Mono'; ctx.textAlign = 'center';
        ctx.fillText(v.vehicle_id.split('-')[1], x, y + 3);
        // L4 marker if autonomous
        if (v.autonomy_level === 'L4') {
          ctx.fillStyle = '#00ff88'; ctx.font = '7px JetBrains Mono';
          ctx.fillText('◉ AUTO', x, y - 12);
        }
        // payload trail
        if (v.payload_tons > 100) {
          ctx.strokeStyle = typeColor + '60'; ctx.lineWidth = 1; ctx.setLineDash([3, 4]);
          ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(cx + Math.cos(angle * 1.3) * 320, cy - 20); ctx.stroke();
          ctx.setLineDash([]);
        }
      });

      // dust plume rising (animated)
      for (let i = 0; i < 18; i++) {
        const px = cx + (Math.random() - 0.5) * W * 0.4;
        const py = H - Math.sin(t + i) * 30 - 50 - (i % 5) * 14;
        const r = 3 + i * 0.3;
        ctx.fillStyle = `rgba(200,170,100,${0.25 - i * 0.012})`;
        ctx.beginPath(); ctx.arc(px, py, r, 0, Math.PI * 2); ctx.fill();
      }

      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [fleet]);

  const totalProd = r.production_today_t ?? 0;
  const util = r.fleet_utilization_pct ?? 0;
  const autShare = r.autonomous_share_pct ?? 0;

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-orange/10 rounded-lg border border-neon-orange/30">
            <Mountain className="w-6 h-6 text-neon-orange" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Mining Geo-Ops · Autonomous Fleet</h1>
            <p className="text-xs font-mono text-gray-500">{r.mine_id} · {(totalProd/1000).toFixed(0)}k tons/day · {fleet.length} vehicles · {autShare}% autonomous</p>
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge status={seismic.some((s: any) => s.warning) ? 'warning' : 'active'} />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">LTIFR {(r.safety_lagging_indicators?.ltifr ?? 0).toFixed(2)}</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="Production" value={`${(totalProd/1000).toFixed(1)}k t`} subtitle="today" icon={<Mountain className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Fleet Util" value={`${util}%`} subtitle={`MTTR ${r.mttr_min ?? 0}m`} icon={<Truck className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="Autonomy" value={`${autShare}%`} subtitle={`${fleet.filter((v: any) => v.autonomy_level === 'L4').length} L4 trucks`} icon={<Activity className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Downtime" value={`${r.downtime_min_today ?? 0}m`} subtitle="unscheduled" icon={<Zap className="w-5 h-5 text-neon-pink" />} />
        <MetricCard title="CO₂/t" value={`${r.carbon_intensity_kg_co2e_t ?? 0}kg`} subtitle={`Tailings ${r.tailings_storage_pct_full ?? 0}% full`} icon={<Leaf className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="Water recycled" value={`${r.water_recycled_pct ?? 0}%`} subtitle="circular use" icon={<Droplet className="w-5 h-5 text-neon-purple" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 relative scanline lg:col-span-2">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Truck className="w-4 h-4 text-neon-orange" /> 3D Pit Map · Terraced benches + live fleet</h3>
          <canvas ref={pitRef} className="w-full h-[400px] rounded-lg" />
          <div className="flex gap-3 text-[10px] font-mono text-gray-500 mt-2 flex-wrap">
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-blue mr-1" />haul truck</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-green mr-1" />dozer</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-purple mr-1" />drill</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-yellow-400 mr-1" />survey drone</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-pink mr-1" />explosive truck</span>
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Activity className="w-4 h-4 text-neon-orange" /> Minerial Yield · Daily Tons</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={minerals} layout="vertical" margin={{ left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis type="number" tick={{ fontSize: 9, fill: '#9ca3af' }} />
              <YAxis dataKey="name" type="category" tick={{ fontSize: 9, fill: '#9ca3af' }} width={70} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Bar dataKey="daily_tons" fill="#ff8800" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
          <div className="space-y-1.5 mt-2">
            {minerals.map((m: any) => (
              <div key={m.name} className="text-[10px] font-mono flex justify-between p-1.5 rounded bg-dark-700/40 border border-dark-500">
                <span className="text-white capitalize">{m.name}</span>
                <span className="text-neon-orange">purity {(m.purity_pct ?? 0).toFixed(2)}%</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><AlertTriangle className="w-4 h-4 text-neon-pink" /> Seismic Activity (Past 24h)</h3>
          <div className="space-y-2 max-h-[220px] overflow-y-auto pr-2">
            {seismic.map((s: any) => (
              <div key={s.station} className={`p-2 rounded border ${s.warning ? 'border-neon-pink/40 bg-neon-pink/5' : 'border-dark-500 bg-dark-700/40'}`}>
                <div className="flex justify-between">
                  <span className="text-xs font-mono text-white">{s.station}</span>
                  <span className={`text-[10px] font-mono ${s.richter_24h > 2 ? 'text-neon-pink' : s.richter_24h > 1.2 ? 'text-neon-orange' : 'text-neon-green'}`}>M {s.richter_24h}</span>
                </div>
                <p className="text-[9px] font-mono text-gray-500 mt-1">{s.warning ? '⚠ warning threshold exceeded' : 'within nominal range'}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3">Autonomous Fleet · Telemetry</h3>
          <div className="overflow-x-auto max-h-[280px] overflow-y-auto">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-dark-800">
                <tr className="text-[10px] font-mono text-gray-500 uppercase">
                  <th className="text-left pb-2">Vehicle</th>
                  <th className="text-left pb-2">Type</th>
                  <th className="text-center pb-2">Autonomy</th>
                  <th className="text-center pb-2">Status</th>
                  <th className="text-right pb-2">Tons today</th>
                  <th className="text-right pb-2">Payload t</th>
                  <th className="text-right pb-2">Fuel %</th>
                </tr>
              </thead>
              <tbody>
                {fleet.map((v: any) => (
                  <tr key={v.vehicle_id} className="border-t border-dark-500/40 hover:bg-dark-700/40">
                    <td className="py-2 font-mono text-cyber-400">{v.vehicle_id}</td>
                    <td className="py-2 text-white capitalize">{v.type.replace('_', ' ')}</td>
                    <td className="py-2 text-center">
                      <span className={`text-[10px] font-mono px-2 py-0.5 rounded ${v.autonomy_level === 'L4' ? 'bg-neon-green/15 text-neon-green' : v.autonomy_level === 'L3' ? 'bg-cyber-500/15 text-cyber-400' : 'bg-neon-orange/15 text-neon-orange'}`}>{v.autonomy_level}</span>
                    </td>
                    <td className="py-2 text-center"><span className="text-[10px] font-mono text-gray-400 capitalize">{v.status}</span></td>
                    <td className="py-2 text-right font-mono text-white">{v.tonnage_today_t.toLocaleString()}</td>
                    <td className="py-2 text-right font-mono text-neon-orange">{v.payload_tons}</td>
                    <td className={`py-2 text-right font-mono ${v.fuel_pct < 30 ? 'text-neon-pink' : v.fuel_pct < 60 ? 'text-neon-orange' : 'text-neon-green'}`}>{v.fuel_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · URB GeoOps.AI · LTIFR {(r.safety_lagging_indicators?.ltifr ?? 0).toFixed(2)} · Water reused {r.water_recycled_pct}% · {r.community_grievances_open} community grievances open</p>
    </div>
  );
}
