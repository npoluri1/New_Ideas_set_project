import { motion } from 'framer-motion';
import { Landmark, Shield, TrendingUp, AlertTriangle, Globe, BarChart3, Users, DollarSign, Activity, CheckCircle } from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function BankingAI() {
  const { data, lastUpdate } = usePolling(() => API.banking({ customer_segment: 'high_net_worth', desk: 'fx_options' }) as Promise<any>, 5500);
  const r = data?.result || {};
  const customers: any[] = r.customers || [];
  const amlAlerts: any[] = r.aml_alerts || [];
  const fxOrders: any[] = r.fx_orderbook_snapshot || [];
  const reg = r.regulatory_posture || {};
  const trading = r.trading_floor_today || {};

  const riskDistribution = [
    { bucket: '0-20%', count: customers.filter((c: any) => c.risk_score < 0.2).length, fill: '#00ff88' },
    { bucket: '20-40%', count: customers.filter((c: any) => c.risk_score >= 0.2 && c.risk_score < 0.4).length, fill: '#00d4ff' },
    { bucket: '40-60%', count: customers.filter((c: any) => c.risk_score >= 0.4 && c.risk_score < 0.6).length, fill: '#a855f7' },
    { bucket: '60-80%', count: customers.filter((c: any) => c.risk_score >= 0.6 && c.risk_score < 0.8).length, fill: '#ff8800' },
    { bucket: '80-100%', count: customers.filter((c: any) => c.risk_score >= 0.8).length, fill: '#ff006e' },
  ];

  const regRadar = [
    { metric: 'FATF', value: reg.fatf_score ?? 0 },
    { metric: 'CET1', value: Math.min(100, ((reg.basel_iii_cet1_ratio ?? 0) / 18) * 100) },
    { metric: 'LCR', value: Math.min(100, ((reg.lcr_ratio ?? 0) / 200) * 100) },
    { metric: 'NSFR', value: Math.min(100, ((reg.nsfr_ratio ?? 0) / 200) * 100) },
    { metric: 'OFAC', value: 100 },
    { metric: 'MiFID II', value: 100 },
  ];

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-blue/10 rounded-lg border border-neon-blue/30">
            <Landmark className="w-6 h-6 text-neon-blue" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Banking &amp; Trading Risk Hub</h1>
            <p className="text-xs font-mono text-gray-500">Desk {r.desk} · Segment {r.segment} · KYC {r.kyc_completion_pct}%</p>
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge status="active" />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">{amlAlerts.length} AML alerts</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="P&amp;L Today" value={`$${(trading.pnl_usd_m ?? 0).toFixed(2)}M`} subtitle={`${(trading.pnl_usd_m ?? 0) >= 0 ? '↑' : '↓'} vs plan`} icon={<DollarSign className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Risk Util" value={`${trading.risk_utilization_pct ?? 0}%`} subtitle="of limits" icon={<Shield className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Tickets Filled" value={(trading.tickets_filled ?? 0).toLocaleString()} subtitle={`${trading.avg_latency_ms ?? 0}ms p95`} icon={<Activity className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="Customers" value={customers.length} subtitle="live KYC view" icon={<Users className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="SANCTIONS" value={customers.filter((c: any) => c.sanctions_hit).length} subtitle="hits today" icon={<AlertTriangle className="w-5 h-5 text-neon-pink" />} />
        <MetricCard title="PEP" value={customers.filter((c: any) => c.pep).length} subtitle="politically exposed" icon={<Globe className="w-5 h-5 text-neon-blue" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 relative scanline">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><BarChart3 className="w-4 h-4 text-neon-blue" /> Customer Risk Distribution</h3>
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={riskDistribution} layout="vertical" margin={{ left: 8, right: 16, top: 4, bottom: 4 }}>
              <defs>
                <linearGradient id="riskG" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stopColor="#ff006e" stopOpacity={0.5} /><stop offset="100%" stopColor="#00ff88" stopOpacity={0.5} /></linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis type="number" tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <YAxis dataKey="bucket" type="category" tick={{ fontSize: 10, fill: '#9ca3af' }} width={70} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Area type="monotone" dataKey="count" stroke="#00d4ff" fill="url(#riskG)" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
          <div className="mt-2 text-center">
            <p className="text-[10px] font-mono text-gray-500">High-risk (≥60%) = <span className="text-neon-pink">{riskDistribution[3].count + riskDistribution[4].count}</span></p>
          </div>
        </div>

        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><AlertTriangle className="w-4 h-4 text-neon-pink" /> AML Alerts · Live</h3>
          <div className="space-y-2 max-h-[300px] overflow-y-auto pr-2">
            {amlAlerts.map((a: any) => (
              <div key={a.alert_id} className={`p-3 rounded-lg border ${a.severity === 'critical' ? 'border-neon-pink/50 bg-neon-pink/5' : a.severity === 'high' ? 'border-neon-orange/50 bg-neon-orange/5' : 'border-dark-500 bg-dark-700/40'}`}>
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-mono text-white">{a.alert_id}</span>
                  <span className={`text-[10px] font-mono px-2 py-0.5 rounded ${a.severity === 'critical' ? 'bg-neon-pink/20 text-neon-pink' : a.severity === 'high' ? 'bg-neon-orange/20 text-neon-orange' : 'bg-cyber-500/15 text-cyber-400'}`}>{a.severity}</span>
                </div>
                <p className="text-[11px] text-gray-300">Pattern: <span className="font-mono text-cyber-400">{a.pattern}</span></p>
                <div className="grid grid-cols-3 gap-2 mt-2 text-[10px] font-mono">
                  <div><p className="text-gray-500">Amount</p><p className="text-white">${(a.amount_usd / 1000).toFixed(0)}k</p></div>
                  <div><p className="text-gray-500">Conf</p><p className="text-neon-green">{(a.confidence * 100).toFixed(1)}%</p></div>
                  <div><p className="text-gray-500">Action</p><p className="text-neon-orange">{a.auto_action}</p></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Shield className="w-4 h-4 text-neon-green" /> Regulatory Posture Radar</h3>
          <ResponsiveContainer width="100%" height={240}>
            <RadarChart data={regRadar}>
              <PolarGrid stroke="#243050" />
              <PolarAngleAxis dataKey="metric" tick={{ fontSize: 9, fill: '#9ca3af' }} />
              <PolarRadiusAxis tick={{ fontSize: 9, fill: '#9ca3af' }} domain={[0, 100]} />
              <Radar name="Compliance" dataKey="value" stroke="#00ff88" fill="#00ff88" fillOpacity={0.32} />
            </RadarChart>
          </ResponsiveContainer>
          <div className="grid grid-cols-2 gap-2 mt-2">
            <div className="p-2 rounded bg-dark-700/40 border border-dark-500">
              <p className="text-[10px] text-gray-500">CET1 Ratio</p>
              <p className="text-sm font-mono text-neon-green">{(reg.basel_iii_cet1_ratio ?? 0).toFixed(2)}%</p>
            </div>
            <div className="p-2 rounded bg-dark-700/40 border border-dark-500">
              <p className="text-[10px] text-gray-500">Liquidity (LCR)</p>
              <p className="text-sm font-mono text-cyber-400">{(reg.lcr_ratio ?? 0).toFixed(1)}%</p>
            </div>
          </div>
        </div>

        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><TrendingUp className="w-4 h-4 text-neon-orange" /> FX Orderbook Snapshot</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-[10px] font-mono text-gray-500 uppercase">
                  <th className="text-left pb-2">Pair</th>
                  <th className="text-center pb-2">Side</th>
                  <th className="text-right pb-2">Notional</th>
                  <th className="text-right pb-2">Spread</th>
                  <th className="text-right pb-2">Slip</th>
                  <th className="text-center pb-2">Venue</th>
                  <th className="text-center pb-2">Status</th>
                </tr>
              </thead>
              <tbody>
                {fxOrders.map((o: any, idx: number) => (
                  <tr key={o.order_id} className="border-t border-dark-500/40 hover:bg-dark-700/40">
                    <td className="py-2 font-mono text-cyber-400">{o.pair}</td>
                    <td className="py-2 text-center"><span className={`text-[10px] font-mono px-2 py-0.5 rounded ${o.side === 'buy' ? 'bg-neon-green/15 text-neon-green' : 'bg-neon-pink/15 text-neon-pink'}`}>{o.side.toUpperCase()}</span></td>
                    <td className="py-2 text-right font-mono text-white">${o.notional_m}M</td>
                    <td className="py-2 text-right font-mono text-gray-300">{o.spread_bps.toFixed(2)}bps</td>
                    <td className={`py-2 text-right font-mono ${o.slippage_bps > 3 ? 'text-neon-orange' : 'text-neon-green'}`}>{o.slippage_bps.toFixed(2)}bps</td>
                    <td className="py-2 text-center font-mono text-gray-300">{o.venue}</td>
                    <td className="py-2 text-center"><span className={`text-[10px] font-mono ${o.status === 'filled' ? 'text-neon-green' : o.status === 'partial' ? 'text-neon-orange' : o.status === 'working' ? 'text-cyber-400' : 'text-neon-pink'}`}>{o.status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><CheckCircle className="w-4 h-4 text-cyber-400" /> KYC Customer Watchlist</h3>
        <div className="space-y-2 max-h-[280px] overflow-y-auto pr-2">
          {customers.slice(0, 8).map((c: any) => (
            <div key={c.customer_id} className={`p-3 rounded-lg border ${c.kyc_status === 'flagged' ? 'border-neon-pink/50 bg-neon-pink/5' : c.kyc_status === 'enhanced_due_diligence' ? 'border-neon-orange/50 bg-neon-orange/5' : 'border-dark-500 bg-dark-700/30'}`}>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <span className="text-xs font-mono text-white">{c.customer_id}</span>
                  <span className="text-[10px] px-2 py-0.5 bg-dark-600 text-gray-400 rounded">{c.country}</span>
                  {c.pep && <span className="text-[10px] px-2 py-0.5 bg-neon-pink/15 text-neon-pink rounded">PEP</span>}
                  {c.sanctions_hit && <span className="text-[10px] px-2 py-0.5 bg-neon-pink/30 text-neon-pink rounded">SANCTIONS</span>}
                </div>
                <span className={`text-[10px] font-mono px-2 py-0.5 rounded ${c.kyc_status === 'verified' ? 'bg-neon-green/15 text-neon-green' : c.kyc_status === 'enhanced_due_diligence' ? 'bg-neon-orange/15 text-neon-orange' : 'bg-neon-pink/15 text-neon-pink'}`}>{c.kyc_status.replace(/_/g, ' ')}</span>
              </div>
              <div className="grid grid-cols-4 gap-2 mt-2 text-[10px] font-mono">
                <div><p className="text-gray-500">Risk</p><p className={`font-semibold ${c.risk_score > 0.7 ? 'text-neon-pink' : c.risk_score > 0.4 ? 'text-neon-orange' : 'text-neon-green'}`}>{(c.risk_score * 100).toFixed(0)}%</p></div>
                <div><p className="text-gray-500">Avg TXN</p><p className="text-white">${(c.avg_txn_usd / 1000).toFixed(0)}k</p></div>
                <div><p className="text-gray-500">24h TXNs</p><p className="text-white">{c.transactions_24h}</p></div>
                <div><p className="text-gray-500">Last Review</p><p className="text-cyber-400">{c.kyc_last_review.split('T')[0]}</p></div>
              </div>
            </div>
          ))}
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · Model: URB BankFlow.AI · AI assist actions: {r.ai_assist_actions ?? 0}</p>
    </div>
  );
}
