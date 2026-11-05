import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { Satellite, Globe, Activity, AlertOctagon, Brain, Radio, Cpu, Database } from 'lucide-react';
import { Sankey, Tooltip as RTooltip, ResponsiveContainer, Rectangle, Layer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function MissionCommand() {
  const orbitRef = useRef<HTMLCanvasElement>(null);
  const [now, setNow] = useState(new Date());

  const { data, lastUpdate } = usePolling(() => API.missionTelemetry({ operation_id: 'OP-ALPHA-2026-05', domains: ['space', 'terrestrial', 'cyber', 'subsea'] }) as Promise<any>, 5000);
  const r = data?.result || {};
  const satellites: any[] = r.orbital_assets || [];
  const feed: any[] = r.live_event_feed || [];
  const missionMetrics = r.mission_metrics || {};
  const decisions: any[] = r.decision_log || [];
  const throughput = r.global_throughput || {};
  const sankey = r.sankey_flow || { nodes: [], links: [] };

  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  // Orbital rings + assets
  useEffect(() => {
    const c = orbitRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    const cx = W / 2, cy = H / 2;
    let frame = 0;
    let raf = 0;
    const draw = () => {
      ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
      // Concentric orbit rings
      const orbits = [
        { r: 90, color: 'rgba(168,85,247,0.18)', label: 'LEO 450-2000km' },
        { r: 140, color: 'rgba(0,212,255,0.15)', label: 'MEO 2000-35k' },
        { r: 180, color: 'rgba(255,136,0,0.12)', label: 'GEO 35,786km' },
      ];
      orbits.forEach(o => {
        ctx.strokeStyle = o.color; ctx.lineWidth = 1;
        ctx.beginPath(); ctx.arc(cx, cy, o.r, 0, Math.PI * 2); ctx.stroke();
        ctx.fillStyle = 'rgba(255,255,255,0.2)'; ctx.font = '9px JetBrains Mono';
        ctx.fillText(o.label, cx + o.r + 4, cy + 4);
      });
      // Earth
      const gradE = ctx.createRadialGradient(cx - 15, cy - 15, 5, cx, cy, 35);
      gradE.addColorStop(0, '#298bff'); gradE.addColorStop(1, '#0f54e1');
      ctx.fillStyle = gradE;
      ctx.beginPath(); ctx.arc(cx, cy, 35, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = 'rgba(0,212,255,0.5)'; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(cx, cy, 38, 0, Math.PI * 2); ctx.stroke();
      // Satellites
      satellites.forEach((s: any, idx: number) => {
        const target = s.orbit_class === 'LEO' ? orbits[0].r : s.orbit_class === 'MEO' ? orbits[1].r : orbits[2].r;
        const wobble = (frame * 0.012 + idx * 0.7) % (Math.PI * 2);
        const inclination = (s.inclination_deg / 90) * 0.6;
        const x = cx + Math.cos(wobble) * target * Math.cos(inclination);
        const y = cy + Math.sin(wobble) * target * (inclination < 0.6 ? 1 : 0.6);
        const statusCol = s.status === 'nominal' ? '#00ff88' : s.status === 'degraded' ? '#fbbf24' : '#ff006e';
        ctx.fillStyle = statusCol; ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = statusCol + '66'; ctx.lineWidth = 1;
        ctx.beginPath(); ctx.arc(x, y, 8, 0, Math.PI * 2); ctx.stroke();
        if ((frame + idx * 7) % 60 < 3) { ctx.strokeStyle = statusCol + '55'; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(cx + Math.cos(wobble) * 30, cy + Math.sin(wobble) * 30); ctx.stroke(); }
      });
      frame++; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [satellites]);

  const assets = r.global_assets || {};
  const criticalEvents = r.critical_events || [];

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-cyber-500/10 rounded-lg border border-cyber-500/30">
            <Radio className="w-6 h-6 text-cyber-400" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Mission Command Center</h1>
            <p className="text-xs font-mono text-gray-500">OP {r.operation_id} · DEFCON {r.defcon_level} · UTC {now.toUTCString().slice(17, 25)}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge status="active" size="lg" />
          <span className="text-[10px] font-mono px-2 py-1 rounded border border-dark-500 text-gray-400">Domains: {(r.domains_engaged || []).length}</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="Space" value={assets.space ?? satellites.length} subtitle="Orbital assets" icon={<Satellite className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="Personnel" value={(assets.personnel ?? 0).toLocaleString()} subtitle={(assets.terrestrial ?? []).length + ' sites'} icon={<Globe className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Vehicles" value={assets.vehicles ?? 0} subtitle="Ground fleet" icon={<Activity className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="Edge Devices" value={(assets.edge_devices ?? 0).toLocaleString()} subtitle="IoT mesh" icon={<Cpu className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="Bandwidth" value={`${throughput.bandwidth_tbps ?? 0} Tbps`} subtitle={`${(throughput.messages_per_sec ?? 0).toLocaleString()} msg/s`} icon={<Database className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Autonomy" value={`${missionMetrics.autonomously_resolved_pct ?? 0}%`} subtitle={`SLA breaches ${missionMetrics.sla_breaches_today ?? 0}`} icon={<Brain className="w-5 h-5 text-neon-pink" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2 relative scanline">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Satellite className="w-4 h-4 text-cyber-400" /> Orbital Asset Tracker</h3>
          <canvas ref={orbitRef} className="w-full h-[380px] rounded-lg" />
          <div className="mt-3 flex gap-3 text-[10px] font-mono text-gray-500">
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-green mr-1" />nominal</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-yellow-400 mr-1" />degraded</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-pink mr-1" />safe-hold</span>
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Activity className="w-4 h-4 text-neon-pink" /> Live Event Feed</h3>
          <div className="space-y-1.5 max-h-[380px] overflow-y-auto pr-2 font-mono text-[11px]">
            {feed.slice(0, 18).map((e: any, i: number) => (
              <div key={i} className={`px-2 py-1.5 rounded border-l-2 ${e.level === 'critical' ? 'border-neon-pink bg-neon-pink/5' : e.level === 'warn' ? 'border-yellow-500 bg-yellow-500/5' : 'border-dark-500 bg-dark-700/30'}`}>
                <div className="flex items-center justify-between text-gray-500 text-[9px]">
                  <span>{new Date(e.ts).toUTCString().slice(17, 25)}Z</span>
                  <span className={`uppercase ${e.level === 'critical' ? 'text-neon-pink' : 'text-gray-500'}`}>{e.level}</span>
                </div>
                <p className="text-gray-300 mt-0.5">{e.msg}</p>
                <p className="text-[9px] text-cyber-400 mt-0.5">· {e.source}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3">Resource Flow · Asteroid → Consumer (Stage Volumes)</h3>
          {sankey?.links?.length ? (
            <div className="space-y-2 max-h-[260px] overflow-y-auto pr-2">
              {(sankey?.links || []).map((l: any, i: number) => {
                const maxV = Math.max(...(sankey.links || []).map((x: any) => x.value || 0), 1);
                const pct = ((l.value || 0) / maxV) * 100;
                return (
                  <div key={i} className="p-2.5 rounded-lg bg-dark-700/40 border border-cyber-500/30">
                    <div className="flex justify-between mb-1">
                      <span className="text-[11px] font-mono text-gray-300">{l.source} → <span className="text-cyber-400">{l.target}</span></span>
                      <span className="text-[10px] font-mono text-neon-blue">{l.value ?? 0}</span>
                    </div>
                    <div className="h-2 bg-dark-600 rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-cyber-500 via-neon-blue to-neon-purple" style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
          ) : <p className="text-xs text-gray-500 italic py-10 text-center">Awaiting tank data…</p>}
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><AlertOctagon className="w-4 h-4 text-neon-orange" /> Critical Events</h3>
          {criticalEvents.length === 0 ? (
            <p className="text-xs text-gray-500 italic">No critical events in window</p>
          ) : (
            <div className="space-y-2">
              {criticalEvents.map((e: any, i: number) => (
                <div key={i} className="p-3 rounded-lg border border-neon-pink/40 bg-neon-pink/5">
                  <p className="text-xs text-neon-pink font-mono">{e.msg}</p>
                  <p className="text-[10px] font-mono text-gray-500 mt-1">· {e.source} · {new Date(e.ts).toUTCString().slice(17, 25)}Z</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Brain className="w-4 h-4 text-neon-purple" /> AI Decision Log</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {decisions.map((d: any, i: number) => (
            <div key={i} className="p-3 rounded-lg bg-dark-700/50 border border-dark-500">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-mono text-gray-500">{new Date(d.ts).toUTCString().slice(17, 25)}Z</span>
                <span className="text-[10px] font-mono text-cyber-400">{(d.confidence * 100).toFixed(0)}% conf</span>
              </div>
              <p className="text-xs text-gray-200 mt-1.5">{d.decision}</p>
              <p className="text-[10px] font-mono text-gray-500 mt-1">agent · {d.agent}</p>
            </div>
          ))}
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · Uptime {(missionMetrics.uptime_pct ?? 0).toFixed(3)}% · {data?.service || 'URB MissionCommand'}</p>
    </div>
  );
}
