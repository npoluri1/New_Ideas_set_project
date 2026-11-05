import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Truck, MapPin, Battery, Zap, Route as RouteIcon, AlertTriangle, Activity, Navigation, BarChart3 } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, AreaChart, Area, PieChart, Pie, Cell, Legend } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function SmartTransport() {
  const mapRef = useRef<HTMLCanvasElement>(null);
  const { data, lastUpdate } = usePolling(() => API.transport({ fleet_id: 'urb-fleet-001', time_horizon_min: 60 }) as Promise<any>, 4500);
  const r = data?.result || {};
  const vehicles: any[] = r.vehicles || [];
  const routes: any[] = r.routes || [];
  const chargers: any[] = r.ev_charging_network?.stations || [];
  const traffic: any[] = r.traffic_pulse || [];

  const onTime = r.on_time_delivery_pct ?? 0;
  const util = r.utilization_pct ?? 0;
  const evShare = r.sustainability?.ev_share_pct ?? 0;
  const co2 = r.sustainability?.co2_today_kg ?? 0;

  // Fleet on map (animated)
  useEffect(() => {
    const c = mapRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    let t = 0;
    let raf = 0;
    const draw = () => {
      ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
      // Roads (grid + diagonals)
      ctx.strokeStyle = 'rgba(41,139,255,0.12)'; ctx.lineWidth = 1;
      for (let x = 0; x < W; x += 40) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
      for (let y = 0; y < H; y += 40) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
      ctx.strokeStyle = 'rgba(168,85,247,0.10)'; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(0, H * 0.3); ctx.bezierCurveTo(W * 0.3, H * 0.1, W * 0.7, H * 0.6, W, H * 0.5); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, H * 0.7); ctx.lineTo(W, H * 0.4); ctx.stroke();

      // Charging stations
      chargers.forEach((chg: any, idx: number) => {
        const x = 40 + (idx % 4) * (W * 0.22);
        const y = 40 + Math.floor(idx / 4) * (H * 0.42);
        ctx.fillStyle = chg.in_use ? '#fbbf24' : '#00ff88';
        ctx.beginPath(); ctx.arc(x, y, 4, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = 'rgba(255,255,255,0.2)'; ctx.beginPath(); ctx.arc(x, y, 10, 0, Math.PI * 2); ctx.stroke();
      });

      // Vehicles moving along routes (simulated)
      vehicles.forEach((v: any, idx: number) => {
        const baseX = (idx / vehicles.length) * W;
        const baseY = H * 0.3 + Math.sin(t + idx) * 40 - 20;
        const x = baseX + Math.sin(t + idx * 0.5) * 24;
        const y = baseY;
        const isEV = v.type.startsWith('ev') || v.battery_pct > 50;
        ctx.fillStyle = isEV ? '#00ff88' : v.type === 'diesel_truck' ? '#ff8800' : '#00d4ff';
        ctx.beginPath(); ctx.arc(x, y, 4, 0, Math.PI * 2); ctx.fill();
        ctx.font = '8px JetBrains Mono'; ctx.fillStyle = '#9ca3af';
        ctx.fillText(v.vehicle_id, x - 12, y - 8);
      });
      t += 0.02;
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [vehicles.length, chargers.length]);

  const fleetTypeData = [
    { name: 'EV', value: vehicles.filter((v: any) => v.type.startsWith('ev')).length, color: '#00ff88' },
    { name: 'Hybrid', value: vehicles.filter((v: any) => v.type === 'hybrid_pickup').length, color: '#00d4ff' },
    { name: 'Diesel', value: vehicles.filter((v: any) => v.type === 'diesel_truck').length, color: '#ff8800' },
    { name: 'Drone', value: vehicles.filter((v: any) => v.type === 'autonomous_drone').length, color: '#a855f7' },
    { name: 'Cargo Bike', value: vehicles.filter((v: any) => v.type === 'cargo_bike').length, color: '#ff006e' },
  ];

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-cyber-500/10 rounded-lg border border-cyber-500/30">
            <Truck className="w-6 h-6 text-cyber-400" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Smart Transport &amp; Logistics</h1>
            <p className="text-xs font-mono text-gray-500">Fleet {r.fleet_id} · Horizon {r.time_horizon_min}min · {vehicles.length} vehicles</p>
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge status="active" />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">{(r.ev_charging_network?.coverage_pct ?? 0)}% EV coverage</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="On-time Delivery" value={`${onTime}%`} subtitle={`Utilization ${util}%`} icon={<Navigation className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="EV Share" value={`${evShare}%`} subtitle="of fleet" icon={<Battery className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="CO₂ today" value={`${co2.toFixed(0)}kg`} subtitle="fleet emissions" icon={<Zap className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Active Routes" value={routes.length} subtitle="live dispatch" icon={<RouteIcon className="w-5 h-4 text-neon-purple" />} />
        <MetricCard title="Chargers" value={chargers.length} subtitle={`${chargers.filter((c: any) => c.in_use).length} in use`} icon={<Battery className="w-5 h-5 text-neon-pink" />} />
        <MetricCard title="Drivers" value={new Set(vehicles.map((v: any) => v.driver)).size} subtitle="human + AI" icon={<Activity className="w-5 h-5 text-cyber-400" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 relative scanline lg:col-span-2">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><MapPin className="w-4 h-4 text-neon-blue" /> Live Fleet Map</h3>
          <canvas ref={mapRef} className="w-full h-[280px] rounded-lg" />
          <div className="flex gap-3 mt-3 text-[10px] font-mono flex-wrap">
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-green mr-1" />EV</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-cyber-400 mr-1" />Hybrid</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-orange mr-1" />Diesel</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-yellow-400 mr-1" />Charger (busy)</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-green mr-1" />Charger (idle)</span>
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><BarChart3 className="w-4 h-4 text-neon-purple" /> Fleet Composition</h3>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={fleetTypeData} dataKey="value" nameKey="name" outerRadius={75} innerRadius={38}>
                {fleetTypeData.map((d, i) => <Cell key={i} fill={d.color} />)}
              </Pie>
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Legend wrapperStyle={{ fontSize: 10 }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Navigation className="w-4 h-4 text-neon-orange" /> Active Routes</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-[10px] font-mono text-gray-500 uppercase">
                  <th className="text-left pb-2">Route</th>
                  <th className="text-left pb-2">Origin</th>
                  <th className="text-left pb-2">Destination</th>
                  <th className="text-right pb-2">Distance km</th>
                  <th className="text-right pb-2">Δ ETA</th>
                  <th className="text-right pb-2">Stops</th>
                  <th className="text-right pb-2">AI Δ</th>
                </tr>
              </thead>
              <tbody>
                {routes.map((rt: any) => {
                  const delta = rt.actual_min - rt.planned_min;
                  return (
                    <tr key={rt.route_id} className="border-t border-dark-500/40 hover:bg-dark-700/40">
                      <td className="py-2 font-mono text-cyber-400">{rt.route_id}</td>
                      <td className="py-2 text-white">{rt.origin}</td>
                      <td className="py-2 text-gray-300">{rt.destination}</td>
                      <td className="py-2 text-right font-mono text-white">{rt.distance_km}</td>
                      <td className={`py-2 text-right font-mono ${delta > 0 ? 'text-neon-orange' : 'text-neon-green'}`}>{delta > 0 ? '+' : ''}{delta}min</td>
                      <td className="py-2 text-right font-mono text-gray-300">{rt.stops}</td>
                      <td className="py-2 text-right font-mono text-neon-green">-{rt.ai_optimization_gain_pct.toFixed(1)}%</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Battery className="w-4 h-4 text-neon-green" /> EV Charging Network</h3>
          <div className="space-y-2 max-h-[280px] overflow-y-auto pr-2">
            {chargers.map((chg: any) => (
              <div key={chg.station_id} className={`p-2.5 rounded-lg border ${chg.in_use ? 'border-yellow-500/40 bg-yellow-500/5' : 'border-neon-green/30 bg-neon-green/5'}`}>
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-mono text-white">{chg.station_id}</span>
                  <span className={`text-[10px] font-mono px-2 py-0.5 rounded ${chg.in_use ? 'bg-yellow-500/20 text-yellow-400' : 'bg-neon-green/20 text-neon-green'}`}>{chg.in_use ? `BUSY · q${chg.queue_length}` : 'IDLE'}</span>
                </div>
                <div className="grid grid-cols-3 gap-2 mt-1 text-[10px] font-mono">
                  <div><p className="text-gray-500">{chg.connector}</p><p className="text-neon-blue">{chg.kw_max}kW</p></div>
                  <div><p className="text-gray-500">Today</p><p className="text-white">{chg.today_sessions}</p></div>
                  <div><p className="text-gray-500">kWh</p><p className="text-cyber-400">{chg.kwh_delivered_today}</p></div>
                </div>
                <div className="mt-1 flex items-center justify-between">
                  <span className="text-[9px] font-mono text-gray-500">Uptime {chg.uptime_pct}%</span>
                  {chg.v2g_active && <span className="text-[9px] font-mono text-neon-purple">V2G</span>}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><AlertTriangle className="w-4 h-4 text-neon-pink" /> Traffic Pulse · Top Congestion</h3>
          <div className="space-y-2">
            {[...traffic].sort((a, b) => b.congestion_pct - a.congestion_pct).slice(0, 5).map((t: any) => (
              <div key={t.segment_id} className="p-2.5 rounded-lg bg-dark-700/40 border border-dark-500">
                <div className="flex justify-between text-[11px] font-mono">
                  <span className="text-white">{t.segment_id}</span>
                  <span className={t.congestion_pct > 70 ? 'text-neon-pink' : t.congestion_pct > 40 ? 'text-neon-orange' : 'text-neon-green'}>{(t.congestion_pct ?? 0).toFixed(0)}%</span>
                </div>
                <div className="h-1 bg-dark-600 rounded-full overflow-hidden mt-1">
                  <div className="h-full" style={{ width: `${t.congestion_pct}%`, background: t.congestion_pct > 70 ? '#ff006e' : t.congestion_pct > 40 ? '#ff8800' : '#00ff88' }} />
                </div>
                <p className="text-[9px] font-mono text-gray-500 mt-1">avg {t.avg_speed_kmh}km/h · {t.incidents_reported} incidents</p>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Activity className="w-4 h-4 text-neon-blue" /> Fleet Telemetry Snapshot</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-[10px] font-mono text-gray-500 uppercase">
                  <th className="text-left pb-2">Vehicle</th>
                  <th className="text-left pb-2">Type</th>
                  <th className="text-center pb-2">Status</th>
                  <th className="text-right pb-2">Battery%</th>
                  <th className="text-right pb-2">Load kg</th>
                  <th className="text-right pb-2">Speed</th>
                  <th className="text-right pb-2">CO₂/km</th>
                  <th className="text-left pb-2">Driver</th>
                </tr>
              </thead>
              <tbody>
                {vehicles.slice(0, 12).map((v: any) => (
                  <tr key={v.vehicle_id} className="border-t border-dark-500/40 hover:bg-dark-700/40">
                    <td className="py-2 font-mono text-cyber-400">{v.vehicle_id}</td>
                    <td className="py-2 text-white">{v.type.replace(/_/g, ' ')}</td>
                    <td className="py-2 text-center">
                      <span className={`text-[10px] font-mono px-2 py-0.5 rounded ${v.status === 'en_route' ? 'bg-neon-green/15 text-neon-green' : v.status === 'charging' ? 'bg-yellow-500/15 text-yellow-400' : v.status === 'maintenance' ? 'bg-neon-pink/15 text-neon-pink' : 'bg-cyber-500/15 text-cyber-400'}`}>{v.status.replace(/_/g, ' ')}</span>
                    </td>
                    <td className={`py-2 text-right font-mono ${v.battery_pct < 25 ? 'text-neon-pink' : v.battery_pct < 60 ? 'text-neon-orange' : 'text-neon-green'}`}>{v.battery_pct}%</td>
                    <td className="py-2 text-right font-mono text-white">{v.current_load_kg.toLocaleString()}</td>
                    <td className="py-2 text-right font-mono text-gray-300">{v.telemetry.speed_kmh.toFixed(0)}km/h</td>
                    <td className={`py-2 text-right font-mono ${v.co2_per_km_g < 80 ? 'text-neon-green' : v.co2_per_km_g < 200 ? 'text-neon-orange' : 'text-neon-pink'}`}>{v.co2_per_km_g}g</td>
                    <td className="py-2 text-gray-400">{v.driver}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · {(r.ev_charging_network?.stalls_total ?? 0)} charging stalls · V2G ready: {chargers.filter((c: any) => c.v2g_active).length}</p>
    </div>
  );
}
