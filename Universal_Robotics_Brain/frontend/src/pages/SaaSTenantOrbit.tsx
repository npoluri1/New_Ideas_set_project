import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Server, Users, Globe, TrendingUp, BarChart3, Activity, Heart, ShieldCheck } from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, BarChart, Bar, Legend, LineChart, Line } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function SaaSTenantOrbit() {
  const orbitRef = useRef<HTMLCanvasElement>(null);
  const { data, lastUpdate } = usePolling(() => API.saasTenants({ tenant: 'all' }) as Promise<any>, 4500);
  const r = data?.result || {};
  const tenants: any[] = r.tenants || [];
  const cohorts: any[] = r.cohorts || [];

  useEffect(() => {
    const c = orbitRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    const cx = W / 2, cy = H / 2;
    let t = 0; let raf = 0;
    const colors: Record<string, string> = { starter: '#00d4ff', pro: '#00ff88', enterprise: '#ff8800' };
    const draw = () => {
      const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(W, H) * 0.5);
      grad.addColorStop(0, '#0a0e1a'); grad.addColorStop(1, '#06090f');
      ctx.fillStyle = grad; ctx.fillRect(0, 0, W, H);

      // central star (Hub HQ)
      const hubG = ctx.createRadialGradient(cx, cy, 0, cx, cy, 22);
      hubG.addColorStop(0, '#ff006e'); hubG.addColorStop(0.5, '#ff006e50'); hubG.addColorStop(1, 'transparent');
      ctx.fillStyle = hubG;
      ctx.beginPath(); ctx.arc(cx, cy, 22, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#fff'; ctx.font = 'bold 9px JetBrains Mono'; ctx.textAlign = 'center';
      ctx.fillText('URB HUB', cx, cy + 4);

      // 3 orbital rings
      const orbits = [110, 180, 250];
      orbits.forEach((r, i) => {
        ctx.strokeStyle = `rgba(41,139,255,${0.18 - i * 0.04})`; ctx.lineWidth = 1;
        ctx.setLineDash([4, 8]); ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
        ctx.setLineDash([]);
      });

      // tenant nodes — rings are sized by plan; position rotates with t
      tenants.slice(0, 22).forEach((tn: any, idx: number) => {
        const ring = tn.plan === 'enterprise' ? 2 : tn.plan === 'pro' ? 1 : 0;
        const orbitR = orbits[ring];
        const speed = ring === 0 ? 0.012 : ring === 1 ? 0.008 : 0.005;
        const startAngle = (idx / 22) * Math.PI * 2;
        const angle = startAngle + t * speed * (ring + 1);
        const inclination = ring * 0.18;
        const px = cx + Math.cos(angle) * orbitR * Math.cos(inclination);
        const py = cy + Math.sin(angle) * orbitR;
        const size = tn.plan === 'enterprise' ? 5 : tn.plan === 'pro' ? 3.5 : 2.5;
        // tail
        ctx.strokeStyle = colors[tn.plan] + '33';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(cx + Math.cos(startAngle) * orbitR * Math.cos(inclination), cy + Math.sin(startAngle) * orbitR);
        ctx.lineTo(px, py); ctx.stroke();

        ctx.fillStyle = colors[tn.plan]; ctx.beginPath(); ctx.arc(px, py, size, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = colors[tn.plan] + '88';
        ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(px, py, size + 5, 0, Math.PI * 2); ctx.stroke();
        if (idx % 5 === 0) {
          ctx.fillStyle = '#fff'; ctx.font = '8px JetBrains Mono'; ctx.textAlign = 'center';
          ctx.fillText(tn.name, px, py - size - 8);
        }
      });

      // region nodes
      ['us-east','eu-west','ap-southeast','us-west','sa-east'].forEach((rg, i) => {
        const a = -Math.PI / 2 + (i / 5) * Math.PI * 2;
        const rr = 290;
        const px = cx + Math.cos(a + Math.sin(t * 0.005) * 0.3) * rr;
        const py = cy + Math.sin(a + Math.cos(t * 0.005) * 0.3) * rr;
        ctx.fillStyle = '#a855f7';
        ctx.beginPath(); ctx.arc(px, py, 4, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = '#fff'; ctx.font = '8px JetBrains Mono'; ctx.textAlign = 'center';
        ctx.fillText(rg, px, py + 14);
      });

      t++; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [tenants]);

  const totalArr = r.global_arr_usd ?? 0;
  const totalMrr = r.global_mrr_usd ?? 0;
  const nrr = r.nrr_pct ?? 0;

  const planData = [
    { plan: 'starter', count: tenants.filter((t: any) => t.plan === 'starter').length, color: '#00d4ff' },
    { plan: 'pro', count: tenants.filter((t: any) => t.plan === 'pro').length, color: '#00ff88' },
    { plan: 'enterprise', count: tenants.filter((t: any) => t.plan === 'enterprise').length, color: '#ff8800' },
  ];

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-blue/10 rounded-lg border border-neon-blue/30">
            <Server className="w-6 h-6 text-neon-blue" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">SaaS Tenant Orbit</h1>
            <p className="text-xs font-mono text-gray-500">{tenants.length} active tenants · ${(totalArr/1000000).toFixed(1)}M ARR · NRR {nrr}%</p>
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge status="active" />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">{r.regions_active} regions</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="Active Tenants" value={tenants.length} subtitle={`${planData[2].count} enterprise`} icon={<Users className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="ARR" value={`$${(totalArr/1000000).toFixed(2)}M`} subtitle={`MRR $${(totalMrr/1000).toFixed(0)}k`} icon={<TrendingUp className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="NRR" value={`${nrr}%`} subtitle={`GRR ${r.grr_pct ?? 0}%`} icon={<Activity className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="Logo churn" value={`${r.logo_churn_pct_mom ?? 0}%`} subtitle="MoM" icon={<Heart className="w-5 h-5 text-neon-pink" />} />
        <MetricCard title="Trial → paid" value={`${r.trial_to_paid_pct ?? 0}%`} subtitle={`p95 ${r.p95_api_latency_ms ?? 0}ms`} icon={<BarChart3 className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="SLA uptime" value={`${r.uptime_sla_pct ?? 0}%`} subtitle="rolling 30d" icon={<ShieldCheck className="w-5 h-5 text-neon-orange" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 relative scanline lg:col-span-2">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Globe className="w-4 h-4 text-neon-blue" /> 3D Tenant Galaxy · Orbital Rotation</h3>
          <canvas ref={orbitRef} className="w-full h-[340px] rounded-lg" />
          <div className="flex gap-3 text-[10px] font-mono text-gray-500 mt-2 flex-wrap">
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-blue mr-1" />Starter ring</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-green mr-1" />Pro ring</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-orange mr-1" />Enterprise ring</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-pink mr-1" />HQ hub</span>
            <span>· 5 region boundaries</span>
          </div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Plan Mix &amp; Compliance</h3>
          <div className="space-y-2">
            {planData.map(p => (
              <div key={p.plan} className="p-3 rounded-lg bg-dark-700/40 border border-dark-500">
                <div className="flex justify-between text-xs">
                  <span className="font-mono text-white capitalize">{p.plan}</span>
                  <span className="text-gray-400 font-mono">{p.count} tenants</span>
                </div>
                <div className="h-1.5 bg-dark-600 rounded-full mt-1 overflow-hidden">
                  <div className="h-full" style={{ width: `${(p.count / tenants.length) * 100}%`, background: p.color }} />
                </div>
              </div>
            ))}
          </div>
          <h4 className="text-[11px] mt-3 font-mono text-gray-400 uppercase tracking-widest">Compliance Posture</h4>
          <div className="grid grid-cols-2 gap-2 mt-2 text-[10px] font-mono">
            {Object.entries(r.compliance_posture || {}).map(([k, v]: any) => (
              <div key={k} className="p-1.5 rounded bg-neon-green/5 border border-neon-green/20 text-center">
                <span className="text-neon-green">{v ? '✓' : '✗'} {k.toUpperCase()}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3">Cohort Retention &amp; NRR · 12 months</h3>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={cohorts}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="month" tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} domain={[60, 140]} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Legend wrapperStyle={{ fontSize: 10 }} />
              <Line type="monotone" dataKey="logo_retention_pct" stroke="#00d4ff" strokeWidth={2} dot={{ r: 3 }} name="Logo retention %" />
              <Line type="monotone" dataKey="nrr_pct" stroke="#00ff88" strokeWidth={2} dot={{ r: 3 }} name="NRR %" />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Top Tenants by MRR</h3>
          <div className="space-y-2 max-h-[220px] overflow-y-auto pr-2">
            {[...tenants].sort((a: any, b: any) => b.mrr_usd - a.mrr_usd).slice(0, 6).map((t: any) => (
              <div key={t.tenant_id} className="p-2 rounded bg-dark-700/40 border border-dark-500">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono text-white">{t.name}</span>
                  <span className={`text-[10px] font-mono uppercase px-1.5 py-0.5 rounded ${t.plan === 'enterprise' ? 'bg-neon-orange/15 text-neon-orange' : t.plan === 'pro' ? 'bg-neon-green/15 text-neon-green' : 'bg-cyber-500/15 text-cyber-400'}`}>{t.plan}</span>
                </div>
                <div className="flex justify-between mt-1 text-[10px] font-mono">
                  <span className="text-gray-500">{t.region}</span>
                  <span className={t.churn_risk > 0.4 ? 'text-neon-pink' : 'text-neon-green'}>${t.mrr_usd.toLocaleString()}/mo · churn {t.churn_risk.toFixed(2)}</span>
                </div>
                <div className="h-1 bg-dark-600 rounded-full overflow-hidden mt-1">
                  <div className="h-full bg-gradient-to-r from-cyber-500 to-neon-green" style={{ width: `${t.health_score * 100}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · URB SaaS.Orbit · SOC 2 · ISO 27001 · GDPR · HIPAA-eligible · {r.feature_flag_overrides ?? 0} active flag overrides</p>
    </div>
  );
}
