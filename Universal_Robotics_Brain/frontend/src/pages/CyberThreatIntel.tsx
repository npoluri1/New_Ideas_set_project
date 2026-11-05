import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Shield, AlertTriangle, Globe, Activity, Bug, Zap, Eye, Lock } from 'lucide-react';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function CyberThreatIntel() {
  const globeRef = useRef<HTMLCanvasElement>(null);
  const treeRef = useRef<HTMLCanvasElement>(null);
  const heatRef = useRef<HTMLCanvasElement>(null);

  const { data, lastUpdate } = usePolling(() => API.cyberThreat({ sector: 'enterprise', scan_depth: 'deep' }) as Promise<any>, 7000);
  const r = data?.result || {};
  const threats: any[] = r.active_threats || [];
  const origins: any[] = r.attack_origins || [];
  const grid: any[] = r.vulnerability_grid || [];
  const metrics = r.metrics || {};

  // Globe attack arcs
  useEffect(() => {
    const c = globeRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    const cx = W / 2, cy = H / 2;
    let t = 0;
    let raf = 0;
    const draw = () => {
      ctx.fillStyle = 'rgba(10,14,26,0.35)'; ctx.fillRect(0, 0, W, H);
      // Grid circle
      ctx.strokeStyle = 'rgba(0,212,255,0.25)'; ctx.lineWidth = 1.2;
      for (let r = 40; r <= 180; r += 30) { ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke(); }
      for (let i = 0; i < 12; i++) {
        const a = (i / 12) * Math.PI * 2;
        ctx.beginPath(); ctx.moveTo(cx + Math.cos(a) * 40, cy + Math.sin(a) * 40);
        ctx.lineTo(cx + Math.cos(a) * 180, cy + Math.sin(a) * 180); ctx.stroke();
      }
      // Origins
      origins.forEach((o, idx) => {
        const ox = cx + Math.cos((o.lng + 180) / 360 * Math.PI * 2) * (40 + (90 - Math.abs(o.lat)) * 0.9);
        const oy = cy + Math.sin((o.lat + 90) / 180 * Math.PI) * (40 + (90 - Math.abs(o.lat)) * 0.9);
        const pulse = (Math.sin(t * 0.05 + idx) + 1) * 0.5;
        ctx.fillStyle = o.blocked ? `rgba(0,255,136,${0.6 + pulse * 0.4})` : `rgba(255,0,110,${0.7 + pulse * 0.3})`;
        ctx.beginPath(); ctx.arc(ox, oy, 2 + o.intensity / 30, 0, Math.PI * 2); ctx.fill();
        if (!o.blocked && Math.random() > 0.96) {
          ctx.strokeStyle = `rgba(255,0,110,${0.3 + pulse * 0.5})`; ctx.lineWidth = 1;
          ctx.beginPath(); ctx.arc(ox, oy, 12 + pulse * 18, 0, Math.PI * 2); ctx.stroke();
        }
      });
      // Director target
      ctx.strokeStyle = `rgba(0,212,255,${0.6 + Math.sin(t * 0.03) * 0.3})`; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(cx, cy, 8 + Math.sin(t * 0.06) * 3, 0, Math.PI * 2); ctx.stroke();
      ctx.strokeStyle = 'rgba(0,212,255,0.4)'; ctx.beginPath(); ctx.arc(cx, cy, 16, 0, Math.PI * 2); ctx.stroke();
      t++; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [origins]);

  // Process tree
  useEffect(() => {
    const c = treeRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
    const drawNode = (n: any, x: number, y: number, dx: number) => {
      const color = n.suspicious ? '#ff006e' : '#00ff88';
      ctx.fillStyle = color; ctx.beginPath(); ctx.arc(x, y, 6, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = color; ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(x, y, 10, 0, Math.PI * 2); ctx.stroke();
      ctx.fillStyle = '#9ca3af'; ctx.font = '10px JetBrains Mono'; ctx.fillText(n.name, x + 14, y + 4);
      if (n.score) ctx.fillStyle = '#ff006e'; ctx.fillText(`score ${n.score}`, x + 14, y + 16);
      if (n.children) n.children.forEach((child: any, i: number) => {
        const childX = x + dx; const childY = y + 60 + i * 50;
        ctx.strokeStyle = child.suspicious ? 'rgba(255,0,110,0.4)' : 'rgba(0,212,255,0.3)';
        ctx.beginPath(); ctx.moveTo(x, y + 6); ctx.lineTo(childX, childY - 6); ctx.stroke();
        drawNode(child, childX, childY, dx);
      });
    };
    const tree = r.process_tree;
    if (tree) drawNode(tree, 30, 30, 220);
  }, [r.process_tree]);

  // Vulnerability heat grid
  useEffect(() => {
    const c = heatRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
    const cellW = W / 8, cellH = H / 8;
    grid.forEach((v: any) => {
      const score = v.cve_score / 10;
      const r = Math.round(255 * score);
      const g = Math.round(80 * (1 - score));
      const b = Math.round(60 * (1 - score));
      ctx.fillStyle = `rgba(${r}, ${g}, ${b}, ${0.55 + score * 0.4})`;
      ctx.fillRect(v.x * cellW + 2, v.y * cellH + 2, cellW - 4, cellH - 4);
      if (v.exploitable) {
        ctx.strokeStyle = '#00d4ff'; ctx.lineWidth = 1.5;
        ctx.strokeRect(v.x * cellW + 1, v.y * cellH + 1, cellW - 2, cellH - 2);
      }
    });
  }, [grid]);

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-pink/10 rounded-lg border border-neon-pink/30">
            <Shield className="w-6 h-6 text-neon-pink" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Threat Intelligence Hub</h1>
            <p className="text-xs font-mono text-gray-500">Project Glasswing · URB CyberBERT v3.2</p>
          </div>
        </div>
        <StatusBadge status={r.alert_level || 'elevated'} size="lg" />
      </motion.div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        <MetricCard title="DEFCON" value={r.defcon_level ?? '—'} subtitle="Posture level" icon={<AlertTriangle className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Active Threats" value={threats.length} subtitle={`${metrics.zero_days_found ?? 0} zero-days`} icon={<Bug className="w-5 h-5 text-neon-pink" />} />
        <MetricCard title="Events/sec" value={(metrics.events_per_second ?? 0).toLocaleString()} subtitle="SOC ingest" icon={<Activity className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="Blocked today" value={(metrics.blocked_today ?? 0).toLocaleString()} subtitle="Auto-quarantine" icon={<Lock className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="MTTD" value={`${metrics.mean_time_to_detect_min ?? '—'} min`} subtitle="Mean-time-to-detect" icon={<Eye className="w-5 h-5 text-neon-purple" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 relative scanline">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2"><Globe className="w-4 h-4 text-neon-blue" /> Live Attack Surface</h3>
            <span className="text-[10px] font-mono text-gray-500">{origins.filter((o: any) => !o.blocked).length} unblocked</span>
          </div>
          <canvas ref={globeRef} className="w-full h-[320px] rounded-lg" />
        </div>

        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Bug className="w-4 h-4 text-neon-pink" /> Active Threats · Kill Chain</h3>
          <div className="space-y-2 max-h-[320px] overflow-y-auto pr-2">
            {threats.map((t: any) => (
              <div key={t.threat_id} className={`p-3 rounded-lg border ${t.severity === 'critical' ? 'border-neon-pink/40 bg-neon-pink/5' : t.severity === 'high' ? 'border-neon-orange/40 bg-neon-orange/5' : 'border-dark-500 bg-dark-700/30'}`}>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className={`w-2 h-2 rounded-full ${t.status === 'blocked' || t.status === 'quarantined' ? 'bg-neon-green' : 'bg-neon-orange animate-pulse'}`} />
                    <span className="text-xs font-mono text-white">{t.threat_id}</span>
                    <span className="text-[10px] px-2 py-0.5 rounded bg-dark-600 text-gray-400">{t.status}</span>
                  </div>
                  <span className={`text-[10px] font-mono ${t.severity === 'critical' ? 'text-neon-pink' : t.severity === 'high' ? 'text-neon-orange' : 'text-gray-400'}`}>CVSS {t.cvss_score}</span>
                </div>
                <p className="text-xs text-gray-400 mt-1">{t.apt_group} · <span className="font-mono text-cyber-400">{t.origin_country}</span> · <span className="font-mono text-gray-500">via {t.vector}</span></p>
              </div>
            ))}
            {threats.length === 0 && <p className="text-xs text-gray-500 text-center py-10">No active threats detected</p>}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Zap className="w-4 h-4 text-neon-purple" /> Process Tree (Lateral Movement)</h3>
          <canvas ref={treeRef} className="w-full h-[280px] rounded-lg bg-dark-900" />
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Activity className="w-4 h-4 text-neon-orange" /> Fleet Vulnerability Heatmap</h3>
          <canvas ref={heatRef} className="w-full h-[280px] rounded-lg bg-dark-900" />
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-3 text-[10px] font-mono text-gray-500">
            <span><span className="inline-block w-2 h-2 bg-neon-green mr-1" /> Low (0-3.9)</span>
            <span><span className="inline-block w-2 h-2 bg-yellow-400 mr-1" /> Medium (4-6.9)</span>
            <span><span className="inline-block w-2 h-2 bg-neon-orange mr-1" /> High (7-8.9)</span>
            <span><span className="inline-block w-2 h-2 bg-neon-pink mr-1" /> Critical (9-10)</span>
          </div>
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · {data?.service || 'URB ThreatHub'}</p>
    </div>
  );
}
