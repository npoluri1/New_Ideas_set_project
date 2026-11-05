import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Briefcase, TrendingUp, Users, Target, DollarSign, Sparkles, MapPin, Award, BarChart3 } from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, BarChart, Bar, RadialBarChart, RadialBar, Legend, FunnelChart, Funnel, LabelList } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function EnterpriseCRM() {
  const terRef = useRef<HTMLCanvasElement>(null);
  const { data, lastUpdate } = usePolling(() => API.crmSales({ region: 'global' }) as Promise<any>, 4500);
  const r = data?.result || {};
  const pipeline: any[] = r.pipeline || [];
  const accounts: any[] = r.accounts || [];
  const territories: any[] = r.territories || [];
  const k = r.kpis || {};

  useEffect(() => {
    const c = terRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    const cx = W / 2, cy = H / 2;
    let t = 0; let raf = 0;
    // 5 sales territories as 3D-projected heat zones
    const seedZones = [
      { name: 'NA-East', lat: 38, lng: -75, color: '#00d4ff', size: 70, attainment: 0.9 },
      { name: 'NA-West', lat: 38, lng: -118, color: '#00ff88', size: 78, attainment: 1.05 },
      { name: 'EMEA', lat: 50, lng: 8, color: '#a855f7', size: 88, attainment: 0.95 },
      { name: 'APAC', lat: 28, lng: 121, color: '#ff8800', size: 60, attainment: 0.7 },
      { name: 'LATAM', lat: -15, lng: -55, color: '#ff006e', size: 45, attainment: 0.6 },
    ];
    const draw = () => {
      const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, Math.max(W, H) * 0.6);
      grad.addColorStop(0, '#0a0e1a'); grad.addColorStop(1, '#04060c');
      ctx.fillStyle = grad; ctx.fillRect(0, 0, W, H);
      // grid
      ctx.strokeStyle = 'rgba(41,139,255,0.05)'; ctx.lineWidth = 0.5;
      for (let i = 0; i < 20; i++) {
        ctx.beginPath();
        ctx.ellipse(cx, cy, 30 + i * 12, 60 + i * 8, 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      // vertical longitude lines
      for (let i = 0; i < 12; i++) {
        const a = (i / 12) * Math.PI;
        ctx.beginPath();
        ctx.ellipse(cx, cy, 12 * 30 * Math.abs(Math.cos(a)), 60, 0, -Math.PI / 2, Math.PI / 2);
        ctx.stroke();
      }
      // continent silhouettes (simplified)
      ctx.fillStyle = 'rgba(20,40,80,0.45)';
      const continents = [[60,100,120,80],[-110,90,80,70],[10,90,90,100],[110,80,100,80],[-70,180,80,90]];
      continents.forEach(([lng, latTop, w, h]) => {
        const x = cx + (lng / 180) * W * 0.5;
        const yTop = cy + (latTop / 90) * H * 0.5 * -1;
        const rectW = (w / 180) * W * 0.5;
        ctx.fillRect(x - rectW/2, yTop - 30, rectW, h * 0.6);
      });
      // animated rotating globe meridians
      for (let i = 0; i < 18; i++) {
        const angle = (i / 18) * Math.PI + t * 0.006;
        ctx.strokeStyle = 'rgba(0,212,255,' + (0.18 + 0.06 * Math.sin(angle)) + ')';
        ctx.beginPath();
        ctx.ellipse(cx, cy, 30, 12 * 30 * Math.abs(Math.cos(t * 0.005 + i * 0.3)), 0, 0, Math.PI * 2);
        ctx.stroke();
      }
      // heat zones with pulsing rings
      seedZones.forEach((z, idx) => {
        const zx = cx + (z.lng / 180) * W * 0.5;
        const zy = cy + (z.lat / 90) * H * 0.5 * -1;
        const pulse = (Math.sin(t * 0.04 + idx) + 1) * 0.5;
        const innerR = z.size * 0.6;
        const outerR = z.size + pulse * 30;
        const halo = ctx.createRadialGradient(zx, zy, 0, zx, zy, outerR);
        halo.addColorStop(0, `${z.color}ee`);
        halo.addColorStop(0.4, `${z.color}55`);
        halo.addColorStop(1, 'transparent');
        ctx.fillStyle = halo;
        ctx.beginPath(); ctx.arc(zx, zy, outerR, 0, Math.PI * 2); ctx.fill();
        // attainment bar
        ctx.fillStyle = '#0a0e1a';
        ctx.fillRect(zx - 30, zy + innerR + 6, 60, 6);
        ctx.fillStyle = z.color;
        ctx.fillRect(zx - 30, zy + innerR + 6, 60 * z.attainment, 6);
        // territory name
        ctx.fillStyle = '#fff'; ctx.font = 'bold 10px JetBrains Mono'; ctx.textAlign = 'center';
        ctx.fillText(z.name, zx, zy + innerR + 25);
        ctx.fillStyle = z.color; ctx.font = '9px JetBrains Mono';
        ctx.fillText(`${(z.attainment * 100).toFixed(0)}% attain`, zx, zy + innerR + 38);
      });
      t++; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  const stageTotals = pipeline.reduce((acc: any, d: any) => { acc[d.stage] = (acc[d.stage] || 0) + d.value_usd; return acc; }, {});
  const funnelData = ['lead','qualified','demo','proposal','negotiation','closed_won'].map(s => ({ value: stageTotals[s] || 0, name: s.replace('_', ' ') })).reverse();

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-purple/10 rounded-lg border border-neon-purple/30">
            <Briefcase className="w-6 h-6 text-neon-purple" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Enterprise CRM · Sales Force</h1>
            <p className="text-xs font-mono text-gray-500">{r.region} · Quota attainment {(k.quota_attainment_pct ?? 0).toFixed(0)}% · AI assist {r.ai_assist_actions_today ?? 0}/24h</p>
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge status="active" />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">{(k.csat ?? 0).toFixed(2)} CSAT</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="Pipeline $" value={`$${(Object.values(stageTotals).reduce((s: number, v: any) => s + v, 0) / 1_000_000).toFixed(2)}M`} subtitle={`${pipeline.length} deals`} icon={<DollarSign className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Win Rate" value={`${k.win_rate_pct ?? 0}%`} subtitle={`avg deal $${((k.avg_deal_size_usd ?? 0)/1000).toFixed(0)}k`} icon={<Target className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="Sales Cycle" value={`${k.sales_cycle_days ?? 0}d`} subtitle="commit → close" icon={<TrendingUp className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Forecast Acc" value={`${k.forecast_accuracy_pct ?? 0}%`} subtitle="AI-assisted" icon={<BarChart3 className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="Accounts" value={accounts.length} subtitle="Customer 360" icon={<Users className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="Next-Best" value={r.next_best_actions_generated ?? 0} subtitle="AI actions" icon={<Sparkles className="w-5 h-5 text-neon-pink" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 relative scanline lg:col-span-2">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><MapPin className="w-4 h-4 text-neon-purple" /> 3D Sales Territory Heatmap · Live Rotation</h3>
          <canvas ref={terRef} className="w-full h-[340px] rounded-lg" />
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Pipeline Funnel · $</h3>
          <ResponsiveContainer width="100%" height={260}>
            <FunnelChart>
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Funnel dataKey="value" data={funnelData} isAnimationActive>
                <LabelList position="right" fill="#fff" stroke="none" dataKey="name" fontSize={10} />
                <LabelList position="left" fill="#9ca3af" stroke="none" dataKey="value" fontSize={9} formatter={(v: any) => `$${((v as number)/1000).toFixed(0)}k`} />
              </Funnel>
            </FunnelChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3">Hot Deals · Top 10 by Probability × Value</h3>
          <div className="overflow-x-auto max-h-[300px] overflow-y-auto">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-dark-800">
                <tr className="text-[10px] font-mono text-gray-500 uppercase">
                  <th className="text-left pb-2">Deal</th>
                  <th className="text-left pb-2">Account</th>
                  <th className="text-center pb-2">Stage</th>
                  <th className="text-right pb-2">Value</th>
                  <th className="text-right pb-2">Confidence</th>
                  <th className="text-center pb-2">Health</th>
                  <th className="text-left pb-2">Owner</th>
                </tr>
              </thead>
              <tbody>
                {[...pipeline].sort((a: any, b: any) => b.close_probability * b.value_usd - a.close_probability * a.value_usd).slice(0, 10).map((d: any) => (
                  <tr key={d.deal_id} className="border-t border-dark-500/40 hover:bg-dark-700/40">
                    <td className="py-2 font-mono text-cyber-400">{d.deal_id}</td>
                    <td className="py-2 text-white">{d.account}</td>
                    <td className="py-2 text-center"><span className={`text-[10px] font-mono px-2 py-0.5 rounded ${d.stage === 'closed_won' ? 'bg-neon-green/15 text-neon-green' : d.stage === 'negotiation' ? 'bg-neon-orange/15 text-neon-orange' : 'bg-cyber-500/15 text-cyber-400'}`}>{d.stage.replace('_', ' ')}</span></td>
                    <td className="py-2 text-right font-mono text-neon-green">${(d.value_usd / 1000).toFixed(0)}k</td>
                    <td className="py-2 text-right font-mono text-cyber-400">{(d.close_probability * 100).toFixed(0)}%</td>
                    <td className="py-2 text-center">
                      <div className="w-12 h-1.5 bg-dark-600 rounded-full mx-auto overflow-hidden">
                        <div className={`h-full ${d.health_score > 0.7 ? 'bg-neon-green' : d.health_score > 0.4 ? 'bg-cyber-400' : 'bg-neon-pink'}`} style={{ width: `${d.health_score * 100}%` }} />
                      </div>
                    </td>
                    <td className="py-2 text-gray-400">{d.owner}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Territory Performance</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={territories} layout="vertical" margin={{ left: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis type="number" domain={[0, 130]} tick={{ fontSize: 9, fill: '#9ca3af' }} />
              <YAxis dataKey="region" type="category" tick={{ fontSize: 9, fill: '#9ca3af' }} width={75} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Bar dataKey="attained_pct" fill="#00d4ff" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
          <div className="space-y-2 mt-2">
            {territories.slice(0, 3).map((t: any) => (
              <div key={t.region} className="p-2 rounded bg-dark-700/40 border border-dark-500">
                <div className="flex justify-between text-[10px] font-mono">
                  <span className="text-white">{t.region}</span>
                  <span className="text-cyber-400">${t.quota_usd_m}M · {t.rep_count} reps</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Award className="w-4 h-4 text-neon-orange" /> Customer 360 · Top Accounts (Renewal Coming)</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
          {[...accounts].sort((a: any, b: any) => new Date(a.renewal_date).getTime() - new Date(b.renewal_date).getTime()).slice(0, 8).map((a: any) => (
            <div key={a.account_id} className="p-3 rounded-lg bg-dark-700/40 border border-dark-500">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono text-cyber-400 truncate max-w-[160px]">{a.name}</span>
                <span className="text-[10px] font-mono text-gray-500">{a.industry}</span>
              </div>
              <p className="text-xl font-mono text-neon-green mt-2">${(a.arr_usd / 1000).toFixed(0)}k ARR</p>
              <div className="grid grid-cols-2 gap-2 mt-1 text-[10px] font-mono">
                <div><p className="text-gray-500">Employees</p><p className="text-white">{a.employees >= 1000 ? `${(a.employees/1000).toFixed(0)}k` : a.employees}</p></div>
                <div><p className="text-gray-500">NPS</p><p className={a.nps >= 30 ? 'text-neon-green' : a.nps >= 0 ? 'text-cyber-400' : 'text-neon-pink'}>{a.nps}</p></div>
              </div>
              <p className="text-[9px] font-mono text-gray-500 mt-1">renewal: {a.renewal_date.slice(0, 10)}</p>
            </div>
          ))}
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · URB CRM.Sales · Forecast accuracy {(k.forecast_accuracy_pct ?? 0).toFixed(0)}% · {r.next_best_actions_generated ?? 0} NBA</p>
    </div>
  );
}
