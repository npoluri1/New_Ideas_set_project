import { motion } from 'framer-motion';
import { Database, TrendingUp, Package, Users, Briefcase, Network, AlertTriangle, ShoppingCart, Receipt, Banknote, Globe } from 'lucide-react';
import { ResponsiveContainer, ComposedChart, Bar, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, FunnelChart, Funnel, LabelList } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function ERPDashboard() {
  const { data, lastUpdate } = usePolling(() => API.erpDashboard({ company_id: 'urb-corp-001', module: 'all' }) as Promise<any>, 6000);
  const r = data?.result || {};
  const modules: any[] = r.modules || [];
  const kpi = r.kpi_highlights || {};
  const revenue: any[] = r.revenue_trend_monthly || [];
  const inventory: any[] = r.inventory_snapshot || [];
  const funnel: any[] = (r.sales_pipeline_funnel || []).slice().reverse();
  const insights: any[] = r.ai_insights || [];

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-cyber-500/10 rounded-lg border border-cyber-500/30">
            <Database className="w-6 h-6 text-cyber-400" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Enterprise Command Center</h1>
            <p className="text-xs font-mono text-gray-500">SAP/Oracle/Dynamics bridge · {r.company_id} · Org health {(r.org_health * 100).toFixed(1)}%</p>
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge status="active" />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">{modules.length} modules</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="Rev (90d)" value={`$${kpi.monthly_revenue_m ?? 0}M`} subtitle="across 3 months" icon={<Banknote className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Profit (90d)" value={`$${kpi.monthly_profit_m ?? 0}M`} subtitle={`margin ${kpi.gross_margin_pct ?? 0}%`} icon={<TrendingUp className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="Headcount" value={kpi.headcount ?? 0} subtitle={`NPS ${kpi.nps ?? 0}`} icon={<Users className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="Open POs" value={r.open_pos ?? 0} subtitle={`$${r.po_total_value_m ?? 0}M`} icon={<Receipt className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Attrition" value={`${kpi.attrition_pct ?? 0}%`} subtitle="rolling 12mo" icon={<AlertTriangle className="w-5 h-5 text-neon-pink" />} />
        <MetricCard title="CSAT" value={kpi.csat ?? '—'} subtitle="out of 5" icon={<Globe className="w-5 h-5 text-neon-blue" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 relative scanline">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><TrendingUp className="w-4 h-4 text-neon-green" /> 12-Month P&amp;L Trend</h3>
          <ResponsiveContainer width="100%" height={260}>
            <ComposedChart data={revenue}>
              <defs>
                <linearGradient id="revG" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#00ff88" stopOpacity={0.45} /><stop offset="100%" stopColor="#00ff88" stopOpacity={0.05} /></linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="month" tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Legend wrapperStyle={{ fontSize: 10 }} />
              <Bar dataKey="revenue_m" fill="url(#revG)" name="Revenue" />
              <Bar dataKey="cost_m" fill="#ff006e" name="Cost" opacity={0.55} />
              <Line type="monotone" dataKey="profit_m" stroke="#00d4ff" strokeWidth={2.5} dot={{ fill: '#00d4ff', r: 3 }} name="Profit" />
            </ComposedChart>
          </ResponsiveContainer>
        </div>

        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Briefcase className="w-4 h-4 text-cyber-400" /> Module Health · Live Transactions</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2 max-h-[260px] overflow-y-auto pr-2">
            {modules.map((m: any) => (
              <div key={m.module} className="p-3 rounded-lg bg-dark-700/50 border border-dark-500 hover:border-cyber-500/40 transition-all">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className={`w-2 h-2 rounded-full ${m.health === 'healthy' ? 'bg-neon-green' : m.health === 'degraded' ? 'bg-neon-orange' : 'bg-neon-pink'}`} />
                    <span className="text-xs font-mono text-white uppercase tracking-wider">{m.module}</span>
                  </div>
                  <StatusBadge status={m.health === 'healthy' ? 'active' : m.health === 'degraded' ? 'idle' : 'error'} size="sm" />
                </div>
                <div className="grid grid-cols-3 gap-2 mt-2 text-[10px] font-mono">
                  <div><p className="text-gray-500">Users</p><p className="text-white">{m.active_users}</p></div>
                  <div><p className="text-gray-500">Txns</p><p className="text-white">{m.transactions_today.toLocaleString()}</p></div>
                  <div><p className="text-gray-500">Latency</p><p className="text-white">{m.integration_latency_ms}ms</p></div>
                </div>
                <div className="mt-2 h-1 bg-dark-600 rounded-full overflow-hidden">
                  <div className={`h-full ${m.compliance_score > 0.9 ? 'bg-neon-green' : m.compliance_score > 0.75 ? 'bg-neon-orange' : 'bg-neon-pink'}`} style={{ width: `${m.compliance_score * 100}%` }} />
                </div>
                <p className="text-[9px] font-mono text-gray-500 mt-1">Compliance {(m.compliance_score * 100).toFixed(1)}%</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><ShoppingCart className="w-4 h-4 text-neon-orange" /> Inventory Hot Spots</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-[10px] font-mono text-gray-500 uppercase">
                  <th className="text-left pb-2">SKU</th>
                  <th className="text-left pb-2">Name</th>
                  <th className="text-left pb-2">Warehouse</th>
                  <th className="text-right pb-2">On Hand</th>
                  <th className="text-right pb-2">ROP</th>
                  <th className="text-right pb-2">Stockout</th>
                  <th className="text-center pb-2">ABC</th>
                </tr>
              </thead>
              <tbody>
                {inventory.map((i: any) => (
                  <tr key={i.sku} className="border-t border-dark-500/40 hover:bg-dark-700/40 transition">
                    <td className="py-2 font-mono text-cyber-400">{i.sku}</td>
                    <td className="py-2 text-white">{i.name}</td>
                    <td className="py-2 text-gray-400">{i.warehouse}</td>
                    <td className={`py-2 text-right font-mono ${i.on_hand < i.reorder_point ? 'text-neon-pink' : 'text-white'}`}>{i.on_hand.toLocaleString()}</td>
                    <td className="py-2 text-right font-mono text-gray-400">{i.reorder_point}</td>
                    <td className="py-2 text-right">
                      <span className={`font-mono px-2 py-0.5 rounded text-[10px] ${i.stockout_risk > 0.6 ? 'bg-neon-pink/20 text-neon-pink' : i.stockout_risk > 0.35 ? 'bg-neon-orange/20 text-neon-orange' : 'bg-neon-green/15 text-neon-green'}`}>
                        {(i.stockout_risk * 100).toFixed(0)}%
                      </span>
                    </td>
                    <td className="py-2 text-center">
                      <span className={`font-mono w-6 h-6 inline-flex items-center justify-center rounded-full text-[10px] ${i.abc_class === 'A' ? 'bg-neon-green/20 text-neon-green' : i.abc_class === 'B' ? 'bg-cyber-500/20 text-cyber-400' : 'bg-dark-600 text-gray-400'}`}>{i.abc_class}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Network className="w-4 h-4 text-neon-purple" /> Sales Funnel · Pipeline Value</h3>
          <div className="space-y-2">
            {(r.sales_pipeline_funnel || []).map((s: any, idx: number) => (
              <div key={s.stage} className="p-3 rounded-lg bg-dark-700/40 border border-dark-500" style={{ marginLeft: `${idx * 8}px` }}>
                <div className="flex justify-between items-center">
                  <span className="text-xs font-mono text-white">{s.stage}</span>
                  <span className="text-[10px] font-mono text-neon-blue">${s.value_m}M</span>
                </div>
                <div className="flex items-center gap-3 mt-1">
                  <p className="text-[10px] text-gray-500">{s.count} deals</p>
                  <div className="flex-1 h-1 bg-dark-600 rounded-full overflow-hidden">
                    <div className="h-full bg-gradient-to-r from-cyber-500 to-neon-blue" style={{ width: `${Math.min(100, (s.value_m / 12) * 100)}%` }} />
                  </div>
                </div>
              </div>
            ))}
          </div>
          <div className="mt-4 p-3 rounded-lg bg-cyber-500/10 border border-cyber-500/30 text-center">
            <p className="text-[10px] font-mono text-gray-400">Conversion to Won</p>
            <p className="text-2xl font-mono text-cyber-400">{(((r.sales_pipeline_funnel?.[4]?.count ?? 1) / (r.sales_pipeline_funnel?.[0]?.count ?? 1)) * 100).toFixed(1)}%</p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Package className="w-4 h-4 text-neon-pink" /> AI Insights &amp; Recommendations</h3>
          <div className="space-y-2">
            {insights.map((ins: any, idx: number) => (
              <div key={idx} className={`p-3 rounded-lg border ${ins.priority === 'high' ? 'border-neon-pink/40 bg-neon-pink/5' : ins.priority === 'medium' ? 'border-neon-orange/40 bg-neon-orange/5' : 'border-cyber-500/30 bg-cyber-500/5'}`}>
                <div className="flex items-center justify-between mb-1">
                  <span className={`text-[10px] font-mono uppercase tracking-widest ${ins.priority === 'high' ? 'text-neon-pink' : ins.priority === 'medium' ? 'text-neon-orange' : 'text-cyber-400'}`}>{ins.priority} · {ins.module}</span>
                </div>
                <p className="text-xs text-white">{ins.text}</p>
              </div>
            ))}
          </div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Receipt className="w-4 h-4 text-neon-green" /> AR/AP Aging · Liquidity</h3>
          <div className="space-y-3">
            <Liquidity label="AR under 30d" value={kpi.ar_aging_under_30_pct ?? 0} target={85} color="#00ff88" />
            <Liquidity label="AP under 30d" value={kpi.ap_aging_under_30_pct ?? 0} target={90} color="#00d4ff" />
            <div className="grid grid-cols-2 gap-3 pt-2">
              {(r.cross_module_links || []).map((l: any) => (
                <div key={l.from + l.to} className="p-2.5 rounded-lg bg-dark-700/40 border border-dark-500">
                  <p className="text-[10px] font-mono text-gray-400">{l.from} → {l.to}</p>
                  <p className="text-sm font-mono text-white">{l.events_24h.toLocaleString()} <span className="text-[10px] text-gray-500">events/24h</span></p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · Real-time cross-module event bus active</p>
    </div>
  );
}

function Liquidity({ label, value, target, color }: { label: string; value: number; target: number; color: string }) {
  const pct = Math.min(100, value);
  return (
    <div>
      <div className="flex justify-between text-xs font-mono mb-1">
        <span className="text-gray-400">{label}</span>
        <span className="text-white">{value?.toFixed?.(1) ?? value}% <span className="text-[10px] text-gray-500">/ target {target}%</span></span>
      </div>
      <div className="h-1.5 bg-dark-600 rounded-full overflow-hidden relative">
        <div className="h-full rounded-full" style={{ width: `${pct}%`, background: color }} />
        <div className="absolute top-0 h-full w-px bg-dark-700" style={{ left: `${target}%` }} />
      </div>
    </div>
  );
}
