import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Car, Compass, Gauge, Radar, Eye, MapPin, Battery, CloudRain, Brain } from 'lucide-react';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function AutonomousMobility() {
  const voxelRef = useRef<HTMLCanvasElement>(null);
  const splineRef = useRef<HTMLCanvasElement>(null);

  const { data, lastUpdate } = usePolling(() => API.mobilityFSD({ vehicle_id: 'fleet-04', sensor_mode: 'all' }) as Promise<any>, 3500);
  const r = data?.result || {};
  const voxels: any[] = r.occupancy_voxels || [];
  const splines: any[] = r.trajectory_splines || [];
  const objects: any[] = r.tracked_objects || [];
  const sensors = r.sensors || {};
  const telemetry = r.telemetry || {};
  const decision = r.decision_primary || {};

  // Voxel occupancy grid
  useEffect(() => {
    const c = voxelRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
    // grid
    ctx.strokeStyle = 'rgba(41,139,255,0.08)'; ctx.lineWidth = 1;
    for (let i = 0; i <= 20; i++) { ctx.beginPath(); ctx.moveTo(i * W / 20, 0); ctx.lineTo(i * W / 20, H); ctx.stroke(); }
    for (let i = 0; i <= 12; i++) { ctx.beginPath(); ctx.moveTo(0, i * H / 12); ctx.lineTo(W, i * H / 12); ctx.stroke(); }
    // voxels
    const cw = W / 20, ch = H / 12;
    voxels.forEach((v: any) => {
      ctx.fillStyle = v.drivable ? 'rgba(0,255,136,0.18)' : `rgba(${Math.round(255 * v.occupancy)},${Math.round(80 * (1 - v.occupancy))},${Math.round(60 * (1 - v.occupancy))},0.65)`;
      ctx.fillRect(v.x * cw + 1, v.y * ch + 1, cw - 2, ch - 2);
    });
    // vehicle marker center
    ctx.fillStyle = '#00d4ff'; ctx.beginPath(); ctx.arc(W / 2, H / 2, 8, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = '#00d4ff'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(W / 2, H / 2, 14, 0, Math.PI * 2); ctx.stroke();
  }, [voxels]);

  // Trajectory splines
  useEffect(() => {
    const c = splineRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
    // horizon line
    ctx.strokeStyle = 'rgba(0,212,255,0.15)'; ctx.lineWidth = 1;
    ctx.setLineDash([4, 6]); ctx.beginPath(); ctx.moveTo(0, H / 2); ctx.lineTo(W, H / 2); ctx.stroke(); ctx.setLineDash([]);
    splines.forEach((s: any, idx: number) => {
      ctx.beginPath();
      s.control_points.forEach((p: any, i: number) => {
        const x = (p.x / 25) * W + W * 0.2;
        const y = H / 2 - p.y * (H / 8);
        if (i === 0) ctx.moveTo(x, y); else {
          const prev = s.control_points[i - 1];
          const px = (prev.x / 25) * W + W * 0.2; const py = H / 2 - prev.y * (H / 8);
          const cx = (px + x) / 2; const cy = (py + y) / 2 + (Math.random() - 0.5) * 4;
          ctx.quadraticCurveTo(cx, cy, x, y);
        }
      });
      const hue = idx * 60;
      ctx.strokeStyle = `hsla(${hue},90%,60%,${0.4 + s.probability * 0.6})`;
      ctx.lineWidth = 1.5 + s.probability * 2;
      ctx.stroke();
    });
  }, [splines]);

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-blue/10 rounded-lg border border-neon-blue/30">
            <Car className="w-6 h-6 text-neon-blue" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">FSD Vector Space</h1>
            <p className="text-xs font-mono text-gray-500">Vehicle {r.vehicle} · {r.location} · {r.autonomy_level} Autonomous</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge status="active" />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">{r.weather || 'clear'}</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="Velocity" value={`${telemetry.velocity_mps ?? 0} m/s`} subtitle="Cruise speed" icon={<Gauge className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Steering" value={`${telemetry.steering_angle_deg ?? 0}°`} subtitle="Front axle" icon={<Compass className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="LiDAR" value={`${(sensors.lidar_points_per_sec ?? 0) / 1e6 | 0}M`} subtitle="pts / sec" icon={<Radar className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="Cameras" value={`${sensors.camera_fps ?? 30} fps`} subtitle="Vision pipeline" icon={<Eye className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="V2X msgs" value={r.v2x_messages ?? 0} subtitle="V2X comms" icon={<Brain className="w-5 h-5 text-neon-pink" />} />
        <MetricCard title="GNSS" value={sensors.gnss_fix ?? '—'} subtitle="Positioning" icon={<MapPin className="w-5 h-5 text-cyber-400" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2 relative scanline">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-white">Occupancy Grid (5cm resolution)</h3>
            <span className="text-[10px] font-mono text-gray-500">{r.vector_space?.drivable_area_m2 ?? 0} m² drivable</span>
          </div>
          <canvas ref={voxelRef} className="w-full h-[400px] rounded-lg" />
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Tracked Objects</h3>
          <div className="space-y-2 max-h-[400px] overflow-y-auto pr-2">
            {objects.slice(0, 14).map((o: any) => (
              <div key={o.object_id} className="p-2 rounded-lg bg-dark-700/50 border border-dark-500">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono text-white">{o.object_id}</span>
                  <span className={`text-[10px] font-mono ${o.risk_score > 0.7 ? 'text-neon-pink' : o.risk_score > 0.4 ? 'text-neon-orange' : 'text-neon-green'}`}>R {o.risk_score}</span>
                </div>
                <p className="text-[10px] text-gray-400">{o.class} · {o.distance_m}m · {(o.velocity_mps * 3.6).toFixed(0)} km/h · hdg {o.heading_deg.toFixed(0)}°</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3">Trajectory Hypotheses</h3>
          <canvas ref={splineRef} className="w-full h-[260px] rounded-lg bg-dark-900" />
          <div className="mt-3 grid grid-cols-2 md:grid-cols-5 gap-2">
            {splines.map((s: any, idx: number) => (
              <div key={s.path_id} className="p-2 rounded-lg bg-dark-700/50 border border-dark-500">
                <p className="text-[10px] font-mono text-gray-400">Path {idx + 1} · {s.action}</p>
                <p className="text-sm font-mono" style={{ color: `hsl(${idx * 60},90%,60%)` }}>{(s.probability * 100).toFixed(0)}%</p>
                <p className="text-[10px] font-mono text-gray-500">eta {s.eta_seconds}s · c {(s.comfort_score * 100).toFixed(0)}</p>
              </div>
            ))}
          </div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Primary Decision</h3>
          <div className="p-4 rounded-lg bg-cyber-600/10 border border-cyber-500/30 mb-3">
            <p className="text-xs font-mono text-gray-400">Recommended action</p>
            <p className="text-2xl font-bold text-cyber-400 mt-1">{decision.action || '—'}</p>
            <p className="text-xs font-mono mt-1 text-white">confidence {((decision.probability ?? 0) * 100).toFixed(0)}%</p>
          </div>
          <div className="space-y-2">
            {[
              { label: 'Throttle', value: telemetry.throttle_pct ?? 0, max: 100, color: 'bg-neon-green' },
              { label: 'Brake', value: telemetry.brake_pct ?? 0, max: 100, color: 'bg-neon-pink' },
            ].map(b => (
              <div key={b.label}>
                <div className="flex justify-between text-[10px] font-mono mb-1"><span className="text-gray-400">{b.label}</span><span className="text-white">{b.value.toFixed(0)}%</span></div>
                <div className="h-1.5 bg-dark-600 rounded-full overflow-hidden"><div className={`h-full ${b.color}`} style={{ width: `${(b.value / b.max) * 100}%` }} /></div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · Conf {(r.vector_space?.confidence ?? 0).toFixed(2)} · {r.sensor_mode} sensor mode</p>
    </div>
  );
}
