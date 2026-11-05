import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { TrendingUp, Shield, AlertTriangle, Activity, DollarSign, Scale, Sigma, BarChart3 } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, ReferenceLine, Area, ComposedChart } from 'recharts';
import MetricCard from '../components/MetricCard';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function FinanceAlgo() {
  const candleRef = useRef<HTMLCanvasElement>(null);
  const { data, lastUpdate } = usePolling(() => API.financeRisk({ portfolio: 'URB-Asset-Mgmt', horizon_hrs: 8 }) as Promise<any>, 6000);
  const r = data?.result || {};
  const candles: any[] = r.candlesticks || [];
  const pred: any[] = r.predictions || [];
  const flagged = r.fraud_detected?.flagged || [];
  const bias = r.bias_metrics || {};
  const drift = r.drift_monitoring || {};
  const sent = r.market_sentiment || {};

  // Candlestick canvas
  useEffect(() => {
    const c = candleRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
    if (!candles.length) return;
    const min = Math.min(...candles.map((cd: any) => cd.low));
    const max = Math.max(...candles.map((cd: any) => cd.high));
    const range = max - min || 1;
    const cw = W / candles.length;
    candles.forEach((cd: any, i: number) => {
      const x = i * cw + cw / 2;
      const yh = H - ((cd.high - min) / range) * (H - 20) - 10;
      const yl = H - ((cd.low - min) / range) * (H - 20) - 10;
      const yo = H - ((cd.open - min) / range) * (H - 20) - 10;
      const yc = H - ((cd.close - min) / range) * (H - 20) - 10;
      ctx.strokeStyle = '#243050'; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x, yh); ctx.lineTo(x, yl); ctx.stroke();
      // body
      const up = cd.close >= cd.open;
      const color = up ? '#00ff88' : '#ff006e';
      ctx.fillStyle = color;
      const top = Math.min(yo, yc); const bodyH = Math.max(2, Math.abs(yc - yo));
      ctx.fillRect(x - cw / 3, top, (cw * 2) / 3, bodyH);
      // volume bar
      const vh = (cd.volume / 10000) * 30;
      ctx.fillStyle = up ? 'rgba(0,255,136,0.35)' : 'rgba(255,0,110,0.35)';
      ctx.fillRect(x - cw / 3, H - vh, (cw * 2) / 3, vh);
    });
    // baseline mean
    const mean = candles.reduce((s: number, c: any) => s + c.close, 0) / candles.length;
    ctx.strokeStyle = 'rgba(0,212,255,0.45)'; ctx.setLineDash([4, 4]); ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(0, H - ((mean - min) / range) * (H - 20) - 10);
    ctx.lineTo(W, H - ((mean - min) / range) * (H - 20) - 10);
    ctx.stroke(); ctx.setLineDash([]);
  }, [candles]);

  const predChart = pred.map((p: any) => ({ hr: p.horizon_min, pred: p.predicted_price, low: p.confidence_interval_low, high: p.confidence_interval_high }));

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-green/10 rounded-lg border border-neon-green/30">
            <TrendingUp className="w-6 h-6 text-neon-green" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Algorithmic Finance + Bias/Fraud AI</h1>
            <p className="text-xs font-mono text-gray-500">Portfolio: {r.portfolio} · Horizon: {r.horizon_hrs}h · SR-11.7 compliant</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className={`text-[10px] font-mono px-3 py-1.5 rounded-lg border ${sent.label === 'bullish' ? 'border-neon-green/30 bg-neon-green/5 text-neon-green' : sent.label === 'bearish' ? 'border-neon-pink/30 bg-neon-pink/5 text-neon-pink' : 'border-yellow-500/30 bg-yellow-500/5 text-yellow-400'}`}>
            Market · {sent.label?.toUpperCase() ?? '—'} · {(sent.score * 100).toFixed(0)}
          </span>
          <span className={`text-[10px] font-mono px-3 py-1.5 rounded-lg border ${bias.status === 'compliant' ? 'border-neon-green/30 bg-neon-green/5 text-neon-green' : 'border-neon-pink/30 bg-neon-pink/5 text-neon-pink'}`}>BIAS: {bias.status?.toUpperCase() ?? '—'}</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="Sentiment" value={((sent.score ?? 0) * 100).toFixed(0)} subtitle={sent.label} icon={<BarChart3 className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Vol scanned" value={r.fraud_detected?.total_transactions ?? 0} subtitle={`${r.fraud_detected?.high_risk_count ?? 0} high-risk`} icon={<AlertTriangle className="w-5 h-5 text-neon-pink" />} />
        <MetricCard title="Pattern" value={r.fraud_detected?.common_pattern ?? '—'} subtitle="Latest detected" icon={<Sigma className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="Disparate impact" value={(bias.disparate_impact ?? 0).toFixed(3)} subtitle="Below 0.08 = safe" icon={<Scale className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Calibration" value={((bias.calibration_score ?? 0) * 100).toFixed(0) + '%'} subtitle="Brier score proxy" icon={<Shield className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="Drift" value={`${((drift.concept_drift_score ?? 0) * 100).toFixed(0)}%`} subtitle={drift.retrain_recommended ? 'retrain recommended' : 'stable'} icon={<Activity className="w-5 h-5 text-neon-blue" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2 relative scanline">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><DollarSign className="w-4 h-4 text-neon-green" /> Tick Candlesticks · {candles.length} bars</h3>
          <canvas ref={candleRef} className="w-full h-[320px] rounded-lg" />
          <div className="flex gap-3 mt-3 text-[10px] font-mono text-gray-500">
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-green mr-1" />close ≥ open</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-pink mr-1" />close &lt; open</span>
            <span>dashed = mean</span>
          </div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Shield className="w-4 h-4 text-neon-pink" /> Fraud Detection · Flagged Txns</h3>
          <div className="space-y-2 max-h-[320px] overflow-y-auto pr-2">
            {flagged.map((t: any) => (
              <div key={t.tx_id} className="p-2.5 rounded-lg bg-dark-700/50 border border-neon-pink/30">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-mono text-white">{t.tx_id}</span>
                  <span className={`text-[10px] font-mono ${t.risk_score > 0.9 ? 'text-neon-pink' : 'text-neon-orange'}`}>RISK {t.risk_score.toFixed(2)}</span>
                </div>
                <p className="text-[10px] font-mono text-gray-500 mt-1">{t.from} → {t.to}</p>
                <p className="text-[10px] font-mono text-gray-300">${t.amount_usd.toLocaleString()} · {t.latency_ms}ms</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3">Forward Prediction w/ Confidence Band</h3>
          <ResponsiveContainer width="100%" height={260}>
            <ComposedChart data={predChart}>
              <defs>
                <linearGradient id="bandG" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#00d4ff" stopOpacity={0.35} /><stop offset="100%" stopColor="#00d4ff" stopOpacity={0.05} /></linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="hr" tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <ReferenceLine y={predChart[0]?.pred ?? 100} stroke="#ff006e" strokeDasharray="3 3" label={{ value: 'now', fill: '#ff006e', fontSize: 10 }} />
              <Area type="monotone" dataKey="high" stroke="transparent" fill="url(#bandG)" />
              <Area type="monotone" dataKey="low" stroke="transparent" fill="#0a0e1a" />
              <Line type="monotone" dataKey="pred" stroke="#00d4ff" strokeWidth={2.5} dot={{ fill: '#00d4ff', r: 3 }} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Model Governance</h3>
          <div className="space-y-3">
            <div className="p-3 rounded-lg bg-dark-700/50 border border-dark-500">
              <p className="text-xs font-mono text-gray-400">Protected Attributes</p>
              <div className="flex flex-wrap gap-1 mt-1.5">
                {(bias.protected_attributes_monitored || []).map((a: string) => (
                  <span key={a} className="text-[10px] font-mono px-2 py-0.5 bg-cyber-600/10 border border-cyber-500/30 text-cyber-400 rounded">{a}</span>
                ))}
              </div>
            </div>
            <GaugeBar label="Equal opportunity difference" value={bias.equal_opportunity_diff ?? 0} max={0.1} color="#a855f7" fmt={(v: number) => v.toFixed(3)} />
            <GaugeBar label="Demographic parity" value={bias.demographic_parity ?? 0} max={1} color="#00ff88" fmt={(v: number) => (v * 100).toFixed(0) + '%'} />
            <GaugeBar label="Concept drift" value={drift.concept_drift_score ?? 0} max={0.4} color="#ff8800" fmt={(v: number) => (v * 100).toFixed(0) + '%'} />
            <GaugeBar label="Data drift" value={drift.data_drift_score ?? 0} max={0.4} color="#ff006e" fmt={(v: number) => (v * 100).toFixed(0) + '%'} />
            <div className="p-3 rounded-lg bg-neon-green/5 border border-neon-green/30 text-center">
              <p className="text-[10px] font-mono text-gray-400">Explainability Score</p>
              <p className="text-2xl font-mono text-neon-green">{((r.regulatory_readiness?.explainability_score ?? 0) * 100).toFixed(0)}%</p>
              <p className="text-[10px] font-mono text-gray-500 mt-1">Model audit · {r.regulatory_readiness?.model_governance_audit ?? '—'}</p>
            </div>
          </div>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3">Top Market Signals</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {(sent.top_signals || []).map((s: string, i: number) => (
            <div key={i} className="p-3 rounded-lg bg-dark-700/50 border border-cyber-500/30 text-center">
              <p className="text-sm font-mono text-cyber-400">📈 {s}</p>
            </div>
          ))}
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · {data?.service || 'URB Finance.AI'} · Model age {(drift.model_age_days ?? 0)}d</p>
    </div>
  );
}

function GaugeBar({ label, value, max, color, fmt }: { label: string; value: number; max: number; color: string; fmt: (v: number) => string }) {
  const pct = Math.min(1, value / max);
  return (
    <div>
      <div className="flex justify-between text-[10px] font-mono mb-1">
        <span className="text-gray-400">{label}</span>
        <span className="text-white">{fmt(value)}</span>
      </div>
      <div className="h-1.5 bg-dark-600 rounded-full overflow-hidden">
        <div className="h-full rounded-full" style={{ width: `${pct * 100}%`, background: color }} />
      </div>
    </div>
  );
}
