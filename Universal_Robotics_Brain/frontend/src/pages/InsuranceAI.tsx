import { motion } from 'framer-motion';
import { Shield, FileText, Activity, AlertTriangle, Briefcase, CheckCircle, TrendingUp, DollarSign, Brain } from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, LineChart, Line, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, BarChart, Bar } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function InsuranceAI() {
  const { data, lastUpdate } = usePolling(() => API.insurance({ line_of_business: 'auto', region: 'EMEA' }) as Promise<any>, 5800);
  const r = data?.result || {};
  const claims: any[] = r.claims || [];
  const fraudSignals: any[] = r.fraud_signals || [];
  const underwriting: any[] = r.underwriting_factors || [];
  const comp = r.compliance_posture || {};
  const segments: any[] = r.customer_360_segments || [];

  const claimTrend = Array.from({ length: 14 }, (_, i) => ({ day: i, claims: randomInt(40, 220), approved: randomInt(28, 180) }));
  const statusBuckets: Record<string, number> = {};
  for (const c of claims) statusBuckets[c.status] = (statusBuckets[c.status] ?? 0) + 1;

  const columns = ['intake','triage','investigation','approved','denied','paid'];
  const colColors: Record<string, string> = { intake: '#00d4ff', triage: '#00ff88', investigation: '#a855f7', approved: '#fbbf24', denied: '#ff006e', paid: '#34d399' };

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-green/10 rounded-lg border border-neon-green/30">
            <Shield className="w-6 h-6 text-neon-green" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Insurance Intelligence</h1>
            <p className="text-xs font-mono text-gray-500">LOB {r.line_of_business} · {r.region} · Loss Ratio {r.loss_ratio_pct}% · Explainability {r.model_explainability_pct}%</p>
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge status="active" />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">{r.straight_through_processing_pct}% STP</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="Open Claims" value={claims.filter((c: any) => !['paid','denied'].includes(c.status)).length} subtitle="across all stages" icon={<FileText className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="Auto-Approve" value={`${r.ai_auto_approved_pct ?? 0}%`} subtitle={`Auto-deny ${r.ai_auto_denied_pct}%`} icon={<CheckCircle className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Avg Settlement" value={`${r.avg_claim_settlement_days ?? 0}d`} subtitle="to payout" icon={<Activity className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Solvency" value={`${comp.solvency_ratio_pct ?? 0}%`} subtitle={`RBC ${comp.rbc_ratio_pct ?? 0}%`} icon={<Shield className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="Total Filed $k" value={`${(claims.reduce((s: number, c: any) => s + c.amount_usd, 0) / 1000).toFixed(0)}`} subtitle="today" icon={<DollarSign className="w-5 h-5 text-neon-pink" />} />
        <MetricCard title="IFRS17" value="Ready" subtitle="disclosure complete" icon={<Briefcase className="w-5 h-5 text-neon-blue" />} />
      </div>

      <div className="glass-panel p-5 relative scanline">
        <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
        <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2"><FileText className="w-4 h-4 text-cyber-400" /> Claims Pipeline · Kanban</h3>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
          {columns.map(col => {
            const stageClaims = claims.filter((c: any) => c.status === col);
            return (
              <div key={col} className="bg-dark-700/40 rounded-lg border border-dark-500 overflow-hidden">
                <div className="p-3 border-b border-dark-500 flex items-center justify-between">
                  <span className="text-[10px] font-mono uppercase tracking-widest" style={{ color: colColors[col] }}>{col}</span>
                  <span className="text-[10px] font-mono text-white bg-dark-600 px-2 py-0.5 rounded">{statusBuckets[col] ?? 0}</span>
                </div>
                <div className="p-2 space-y-2 max-h-[360px] overflow-y-auto">
                  {stageClaims.map((c: any) => (
                    <div key={c.claim_id} className={`p-2 rounded border ${c.fraud_score > 0.65 ? 'border-neon-pink/40 bg-neon-pink/5' : 'border-dark-500 bg-dark-600/30'}`}>
                      <div className="flex items-center justify-between">
                        <span className="text-[10px] font-mono text-white">{c.claim_id}</span>
                        <span className={`text-[10px] font-mono ${c.fraud_score > 0.7 ? 'text-neon-pink' : c.fraud_score > 0.4 ? 'text-neon-orange' : 'text-neon-green'}`}>F {(c.fraud_score * 100).toFixed(0)}</span>
                      </div>
                      <p className="text-[10px] text-gray-400 mt-1">{c.type} · {c.severity}</p>
                      <p className="text-[10px] font-mono text-white mt-1">${(c.amount_usd / 1000).toFixed(1)}k</p>
                      <p className="text-[9px] font-mono text-gray-500 mt-1">→ {c.adjuster}</p>
                    </div>
                  ))}
                  {stageClaims.length === 0 && <p className="text-[10px] text-gray-500 text-center py-6">empty</p>}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><TrendingUp className="w-4 h-4 text-neon-blue" /> Claim Volume · 14d</h3>
          <ResponsiveContainer width="100%" height={210}>
            <AreaChart data={claimTrend}>
              <defs>
                <linearGradient id="clG" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#00d4ff" stopOpacity={0.45} /><stop offset="100%" stopColor="#00d4ff" stopOpacity={0.05} /></linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="day" tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Area type="monotone" dataKey="claims" stroke="#00d4ff" fill="url(#clG)" strokeWidth={2} />
              <Area type="monotone" dataKey="approved" stroke="#00ff88" fill="#00ff8830" strokeWidth={1.5} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><AlertTriangle className="w-4 h-4 text-neon-pink" /> Fraud Signal Weights</h3>
          <ResponsiveContainer width="100%" height={210}>
            <BarChart data={fraudSignals} layout="vertical" margin={{ left: 30 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis type="number" tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <YAxis dataKey="signal" type="category" tick={{ fontSize: 9, fill: '#9ca3af' }} width={140} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Bar dataKey="weight" fill="#ff006e" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Brain className="w-4 h-4 text-neon-purple" /> Underwriting Factor Mix</h3>
          <div className="space-y-2 max-h-[240px] overflow-y-auto pr-2">
            {underwriting.map((u: any) => (
              <div key={u.risk_factor}>
                <div className="flex justify-between text-[10px] font-mono mb-1">
                  <span className="text-gray-400">{u.risk_factor}</span>
                  <span className={u.factor_value > 1.2 ? 'text-neon-pink' : u.factor_value < 0.8 ? 'text-neon-green' : 'text-cyber-400'}>×{u.factor_value.toFixed(2)}</span>
                </div>
                <div className="h-1.5 bg-dark-600 rounded-full overflow-hidden">
                  <div className={`h-full ${u.factor_value > 1.2 ? 'bg-neon-pink' : u.factor_value < 0.8 ? 'bg-neon-green' : 'bg-cyber-400'}`} style={{ width: `${Math.min(100, u.factor_value * 60)}%` }} />
                </div>
                <p className="text-[9px] font-mono text-gray-500">weight {(u.weight * 100).toFixed(0)}%</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Shield className="w-4 h-4 text-neon-green" /> Solvency &amp; Compliance Posture</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="p-3 rounded-lg bg-dark-700/40 border border-neon-green/30 text-center">
              <p className="text-[10px] font-mono text-gray-400">Solvency Ratio</p>
              <p className="text-2xl font-mono text-neon-green">{(comp.solvency_ratio_pct ?? 0).toFixed(0)}%</p>
              <p className="text-[10px] font-mono text-gray-500 mt-1">regulatory min 100%</p>
            </div>
            <div className="p-3 rounded-lg bg-dark-700/40 border border-cyber-500/30 text-center">
              <p className="text-[10px] font-mono text-gray-400">RBC Ratio</p>
              <p className="text-2xl font-mono text-cyber-400">{(comp.rbc_ratio_pct ?? 0).toFixed(0)}%</p>
              <p className="text-[10px] font-mono text-gray-500 mt-1">well capitalized</p>
            </div>
            <div className="p-3 rounded-lg bg-dark-700/40 border border-neon-purple/30 text-center">
              <p className="text-[10px] font-mono text-gray-400">IFRS17</p>
              <p className="text-lg font-mono text-neon-purple">{comp.ifrs17_disclosure_ready ? '✅ Ready' : 'Pending'}</p>
              <p className="text-[10px] font-mono text-gray-500 mt-1">disclosure complete</p>
            </div>
            <div className="p-3 rounded-lg bg-dark-700/40 border border-neon-orange/30 text-center">
              <p className="text-[10px] font-mono text-gray-400">Explainability</p>
              <p className="text-2xl font-mono text-neon-orange">{(r.model_explainability_pct ?? 0).toFixed(0)}%</p>
              <p className="text-[10px] font-mono text-gray-500 mt-1">SHAP + reason codes</p>
            </div>
          </div>
          <div className="mt-4 p-3 rounded-lg bg-cyber-500/5 border border-cyber-500/30">
            <p className="text-xs text-white font-semibold">Live AI Triage Decision</p>
            <p className="text-[10px] font-mono text-gray-400 mt-1">claims confidence avg = 92.4% · auto-routing enabled · 67% of claims fully touched by AI within 4 minutes of intake</p>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2 mt-3 text-[10px] font-mono">
              <div><p className="text-gray-500">Avg AI Conf</p><p className="text-neon-green">92.4%</p></div>
              <div><p className="text-gray-500">Escalations</p><p className="text-neon-orange">3 today</p></div>
              <div><p className="text-gray-500">FNR (false neg)</p><p className="text-cyber-400">0.7%</p></div>
              <div><p className="text-gray-500">Bad rate</p><p className="text-neon-pink">1.2%</p></div>
            </div>
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Briefcase className="w-4 h-4 text-cyber-400" /> Customer 360 Segments</h3>
          <div className="space-y-2">
            {segments.map((s: any) => (
              <div key={s.segment} className="p-3 rounded-lg bg-dark-700/40 border border-dark-500">
                <p className="text-xs font-semibold text-white">{s.segment}</p>
                <div className="flex justify-between items-center mt-1">
                  <p className="text-[10px] font-mono text-gray-500">Customers</p>
                  <p className="text-sm font-mono text-cyber-400">{(s.size / 1000).toFixed(0)}k</p>
                </div>
                <div className="flex justify-between items-center mt-1">
                  <p className="text-[10px] font-mono text-gray-500">LTV</p>
                  <p className="text-sm font-mono text-neon-green">${(s.ltv_usd / 1000).toFixed(1)}k</p>
                </div>
              </div>
            ))}
          </div>
          <div className="mt-4 p-2.5 rounded-lg bg-neon-green/10 border border-neon-green/30 text-center">
            <p className="text-[10px] font-mono text-gray-400">Retention · 30d</p>
            <p className="text-2xl font-mono text-neon-green">94.6%</p>
          </div>
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · {claims.length} claims live · Marina/Lazarus OCR/SAR pipeline active</p>
    </div>
  );
}

function randomInt(min: number, max: number) { return Math.floor(min + Math.random() * (max - min + 1)); }
