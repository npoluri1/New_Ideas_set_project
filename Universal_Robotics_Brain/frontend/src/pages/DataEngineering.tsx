import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Layers, Database, Workflow, BarChart3, CheckCircle, AlertTriangle, Activity, Cloud } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, AreaChart, Area, RadialBarChart, RadialBar, Legend } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function DataEngineering() {
  const dagRef = useRef<HTMLCanvasElement>(null);
  const { data, lastUpdate } = usePolling(() => API.dataengPipelines({ cluster: 'data-lakehouse-prod' }) as Promise<any>, 4500);
  const r = data?.result || {};
  const pipelines: any[] = r.pipelines || [];
  const dags: any[] = r.dag || [];
  const storage = r.warehouse_storage_tb ?? 0;
  const freshness = r.freshness_p99_min ?? 0;
  const etlFail = r.etl_failure_rate_pct ?? 0;

  useEffect(() => {
    const c = dagRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    let t = 0; let raf = 0;
    // DAG node positions (5 stages)
    const stages = [
      { y: H * 0.18, label: 'Ingest', color: '#00d4ff' },
      { y: H * 0.38, label: 'Transform', color: '#00ff88' },
      { y: H * 0.58, label: 'DQ / Validate', color: '#a855f7' },
      { y: H * 0.78, label: 'Load', color: '#ff8800' },
      { y: H * 0.92, label: 'Notify / Serve', color: '#ff006e' },
    ];
    // Sources on left, sinks on right
    const sources = ['Postgres', 'S3 raw', 'Kafka', 'Mongo', 'Salesforce'];
    const sinks = ['Warehouse', 'Lake/Silver', 'DWH/Dims', 'FeatureStore'];
    const draw = () => {
      ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
      // grid
      ctx.strokeStyle = 'rgba(41,139,255,0.05)'; ctx.lineWidth = 0.5;
      for (let x = 0; x < W; x += 30) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
      for (let y = 0; y < H; y += 30) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
      // Source nodes (left)
      sources.forEach((s, i) => {
        const y = 30 + i * (H - 60) / (sources.length - 1);
        const x = 60;
        ctx.fillStyle = '#00d4ff22'; ctx.strokeStyle = '#00d4ff'; ctx.lineWidth = 1.5;
        ctx.beginPath(); ctx.arc(x, y, 24, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        ctx.fillStyle = '#fff'; ctx.font = '8px JetBrains Mono'; ctx.textAlign = 'center';
        ctx.fillText(s, x, y + 4);
      });
      // Stage bands
      stages.forEach((s, i) => {
        ctx.strokeStyle = s.color + '44'; ctx.lineWidth = 1;
        ctx.setLineDash([4, 4]);
        ctx.beginPath(); ctx.moveTo(120, s.y); ctx.lineTo(W - 30, s.y); ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = s.color; ctx.font = 'bold 9px JetBrains Mono';
        ctx.fillText(s.label, 130, s.y - 4);
      });
      // Sink nodes (right)
      sinks.forEach((s, i) => {
        const y = 40 + i * (H - 80) / (sinks.length - 1);
        const x = W - 70;
        ctx.fillStyle = '#ff006e22'; ctx.strokeStyle = '#ff006e'; ctx.lineWidth = 1.5;
        ctx.beginPath(); ctx.arc(x, y, 22, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        ctx.fillStyle = '#fff'; ctx.font = '8px JetBrains Mono'; ctx.textAlign = 'center';
        ctx.fillText(s, x, y + 4);
      });
      // Animated data flow particles
      particles: for (let i = 0; i < 25; i++) {
        const phase = ((t * 0.6 + i * 13) % 100) / 100;
        const sx = 80; const sy = 30 + ((i * 7) % sources.length) * 30;
        let cx = sx; let cy = sy;
        for (let stage = 0; stage < 5; stage++) {
          const tx = lerp(cx, W - 50, phase);
          const ty = lerp(cy, stages[stage].y, phase) + Math.sin(phase * Math.PI * 2 + i) * 4;
          ctx.fillStyle = `rgba(0,255,136,${0.6 * (1 - phase)})`;
          ctx.beginPath(); ctx.arc(tx, ty, 2, 0, Math.PI * 2); ctx.fill();
        }
      }
      t++; raf = requestAnimationFrame(draw);
    };
    function lerp(a: number, b: number, t: number) { return a + (b - a) * t; }
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  const successPct = (100 - etlFail) / 100;

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-cyber-500/10 rounded-lg border border-cyber-500/30">
            <Workflow className="w-6 h-6 text-cyber-400" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Data Engineering Control</h1>
            <p className="text-xs font-mono text-gray-500">{r.cluster} · {storage.toFixed(0)} TB warehouse · DQ {(r.data_quality_score ?? 0).toFixed(1)}%</p>
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge status={etlFail < 2 ? 'active' : etlFail < 4 ? 'warning' : 'error'} />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">dbt test pass {(r.dbt_test_pass_rate ?? 0).toFixed(2)}%</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="Pipelines" value={pipelines.length} subtitle={`${pipelines.filter((p: any) => p.status === 'running').length} running`} icon={<Workflow className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="Warehouse" value={`${storage.toFixed(0)} TB`} subtitle={`${r.queries_today ?? 0} queries/24h`} icon={<Database className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Freshness p99" value={`${freshness.toFixed(1)} min`} subtitle="SLA tracking" icon={<Activity className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="ETL Fail" value={`${etlFail.toFixed(2)}%`} subtitle="rolling 24h" icon={<AlertTriangle className="w-5 h-5 text-neon-pink" />} />
        <MetricCard title="dbt tests" value={`${(r.dbt_test_pass_rate ?? 0).toFixed(2)}%`} subtitle={`${r.semantic_layer_models ?? 0} models`} icon={<CheckCircle className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="Cost / query" value={`$${(r.cost_per_query_usd ?? 0).toFixed(4)}`} subtitle={`${r.feature_store_features ?? 0} features`} icon={<Cloud className="w-5 h-5 text-neon-orange" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 relative scanline lg:col-span-2">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Layers className="w-4 h-4 text-cyber-400" /> Live DAG Flow · Source → Sink (animated particles)</h3>
          <canvas ref={dagRef} className="w-full h-[320px] rounded-lg" />
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Pipeline Health · Radial</h3>
          <ResponsiveContainer width="100%" height={220}>
            <RadialBarChart innerRadius="30%" outerRadius="100%" data={[
              { name: 'Success', value: successPct * 100, fill: '#00ff88' },
              { name: 'Warn', value: 12, fill: '#ff8800' },
              { name: 'Failed', value: etlFail, fill: '#ff006e' },
              { name: 'Queued', value: 8, fill: '#a855f7' },
            ]} startAngle={90} endAngle={-270}>
              <RadialBar dataKey="value" background cornerRadius={4} />
              <Legend wrapperStyle={{ fontSize: 10 }} iconSize={8} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            </RadialBarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3">Active Pipelines · Rows / Latency / Cost</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-[10px] font-mono text-gray-500 uppercase">
                  <th className="text-left pb-2">Pipeline</th>
                  <th className="text-left pb-2">Owner</th>
                  <th className="text-left pb-2">Source → Sink</th>
                  <th className="text-right pb-2">Rows/24h</th>
                  <th className="text-right pb-2">Latency</th>
                  <th className="text-center pb-2">Status</th>
                  <th className="text-right pb-2">Cost $</th>
                </tr>
              </thead>
              <tbody>
                {pipelines.map((p: any) => (
                  <tr key={p.pipeline_id} className="border-t border-dark-500/40 hover:bg-dark-700/40">
                    <td className="py-2 font-mono text-cyber-400">{p.pipeline_id}</td>
                    <td className="py-2 text-white">{p.owner}</td>
                    <td className="py-2 text-[10px] font-mono text-gray-400 truncate max-w-[200px]">{p.source.split('/').pop()} → {p.sink.split('.').pop()}</td>
                    <td className="py-2 text-right font-mono text-white">{(p.rows_today / 1_000_000).toFixed(2)}M</td>
                    <td className={`py-2 text-right font-mono ${p.latency_min < 10 ? 'text-neon-green' : p.latency_min < 30 ? 'text-cyber-400' : 'text-neon-orange'}`}>{p.latency_min.toFixed(1)}m</td>
                    <td className="py-2 text-center">
                      <span className={`text-[10px] font-mono px-2 py-0.5 rounded ${p.status === 'running' ? 'bg-neon-green/15 text-neon-green' : p.status === 'failed' ? 'bg-neon-pink/15 text-neon-pink' : 'bg-cyber-500/15 text-cyber-400'}`}>{p.status}</span>
                    </td>
                    <td className="py-2 text-right font-mono text-neon-orange">${p.cost_usd_today}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3">DAG Stage Latency</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={dags} layout="vertical" margin={{ left: 30 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis type="number" tick={{ fontSize: 9, fill: '#9ca3af' }} />
              <YAxis dataKey="step" type="category" tick={{ fontSize: 9, fill: '#9ca3af' }} width={70} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Bar dataKey="duration_s" fill="#00d4ff" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
          <div className="grid grid-cols-2 gap-2 mt-2 text-[10px] font-mono">
            <div className="p-2 rounded bg-dark-700/40 border border-dark-500">
              <p className="text-gray-500">DQ Score</p>
              <p className="text-cyber-400 font-mono">{(r.data_quality_score ?? 0).toFixed(1)}%</p>
            </div>
            <div className="p-2 rounded bg-dark-700/40 border border-dark-500">
              <p className="text-gray-500">Semantic</p>
              <p className="text-neon-green font-mono">{r.semantic_layer_models ?? 0} models</p>
            </div>
          </div>
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · URB DataMesh.AI · cost/query $${(r.cost_per_query_usd ?? 0).toFixed(5)} · Freshness p99 {freshness.toFixed(1)}m</p>
    </div>
  );
}

function Shield(props: any) { return <svg viewBox="0 0 24 24" width="1em" height="1em" stroke="currentColor" fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" /></svg>; }
