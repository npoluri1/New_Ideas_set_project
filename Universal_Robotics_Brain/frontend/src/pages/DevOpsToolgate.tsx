import { motion } from 'framer-motion';
import { Server, Cpu, GitBranch, Layers, Activity, DollarSign, Clock, Shield, Zap, RefreshCw } from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, BarChart, Bar, PieChart, Pie, Cell, Legend } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function DevOpsToolgate() {
  const { data, lastUpdate } = usePolling(() => API.devops({ cluster: 'k8s-prod-eu-central', scope: 'all' }) as Promise<any>, 4200);
  const r = data?.result || {};
  const services: any[] = r.services || [];
  const gateway: any[] = r.gateway_throughput || [];
  const cicd: any[] = r.cicd_pipelines || [];

  const healthy = services.filter((s: any) => s.status === 'healthy').length;
  const degraded = services.filter((s: any) => s.status === 'degraded').length;
  const down = services.filter((s: any) => s.status === 'down').length;

  const langData = [
    { name: 'Go', value: services.filter((s: any) => s.language === 'Go').length, color: '#00d4ff' },
    { name: 'Python', value: services.filter((s: any) => s.language === 'Python').length, color: '#00ff88' },
    { name: 'Rust', value: services.filter((s: any) => s.language === 'Rust').length, color: '#ff8800' },
    { name: 'Java', value: services.filter((s: any) => s.language === 'Java').length, color: '#a855f7' },
    { name: 'TypeScript', value: services.filter((s: any) => s.language === 'TypeScript').length, color: '#00ffff' },
  ];

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-green/10 rounded-lg border border-neon-green/30">
            <Server className="w-6 h-6 text-neon-green" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">DevOps &amp; Tool-Gate Control</h1>
            <p className="text-xs font-mono text-gray-500">{r.cluster} · Platform Eng score {((r.platform_engineering_score ?? 0) * 100).toFixed(0)}% · CFR {(r.change_failure_rate_pct ?? 0).toFixed(2)}%</p>
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge status="active" />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">{r.deploys_today} deploys today</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="Healthy Svcs" value={`${healthy}/${services.length}`} subtitle={`${degraded} degraded · ${down} down`} icon={<Shield className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Gateway RPS" value={(gateway[gateway.length - 1]?.ingress_rps ?? 0).toLocaleString()} subtitle="ingress peak" icon={<Zap className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="MTTR" value={`${r.mttr_min ?? 0} min`} subtitle="incident resolve" icon={<Clock className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Cost today" value={`$${(r.cost_today_usd ?? 0).toLocaleString()}`} subtitle={`gCO₂/kWh ${r.carbon_grid_intensity_g_co2_kwh ?? 0}`} icon={<DollarSign className="w-5 h-5 text-neon-pink" />} />
        <MetricCard title="Active Incidents" value={r.incidents_active ?? 0} subtitle={`flag overrides ${r.feature_flag_overrides_active}`} icon={<Activity className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="CI Status" value={cicd.filter((c: any) => c.status === 'passed').length} subtitle={`of ${cicd.length} pipelines`} icon={<GitBranch className="w-5 h-5 text-neon-blue" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 relative scanline lg:col-span-2">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Zap className="w-4 h-4 text-cyber-400" /> API Gateway · Live Traffic</h3>
          <ResponsiveContainer width="100%" height={240}>
            <AreaChart data={gateway}>
              <defs>
                <linearGradient id="gwG" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#00d4ff" stopOpacity={0.4} /><stop offset="100%" stopColor="#00d4ff" stopOpacity={0.05} /></linearGradient>
                <linearGradient id="gwEG" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#a855f7" stopOpacity={0.4} /><stop offset="100%" stopColor="#a855f7" stopOpacity={0.05} /></linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="t" tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Area type="monotone" dataKey="ingress_rps" stroke="#00d4ff" fill="url(#gwG)" strokeWidth={2} name="ingress RPS" />
              <Area type="monotone" dataKey="egress_mbps" stroke="#a855f7" fill="url(#gwEG)" strokeWidth={2} name="egress Mbps" />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Layers className="w-4 h-4 text-neon-purple" /> Service Language Mix</h3>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={langData} dataKey="value" nameKey="name" outerRadius={75} innerRadius={38}>
                {langData.map((d, i) => <Cell key={i} fill={d.color} />)}
              </Pie>
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Legend wrapperStyle={{ fontSize: 10 }} />
            </PieChart>
          </ResponsiveContainer>
          <div className="grid grid-cols-2 gap-2 mt-2 text-[10px] font-mono">
            <div className="p-1.5 rounded bg-dark-700/40 border border-dark-500 text-center">
              <p className="text-gray-500">p95 Latency</p>
              <p className="text-neon-blue font-mono">{Math.max(...services.map((s: any) => s.latency_p95_ms ?? 0)).toFixed(0)}ms</p>
            </div>
            <div className="p-1.5 rounded bg-dark-700/40 border border-dark-500 text-center">
              <p className="text-gray-500">Σ Services</p>
              <p className="text-neon-green font-mono">{services.length}</p>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Cpu className="w-4 h-4 text-neon-orange" /> Microservices · p95 · RPS · Error Rate</h3>
          <div className="overflow-x-auto max-h-[300px] overflow-y-auto">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-dark-800">
                <tr className="text-[10px] font-mono text-gray-500 uppercase">
                  <th className="text-left pb-2">Service</th>
                  <th className="text-left pb-2">Lang</th>
                  <th className="text-center pb-2">Status</th>
                  <th className="text-right pb-2">p95 ms</th>
                  <th className="text-right pb-2">RPS</th>
                  <th className="text-right pb-2">Err %</th>
                  <th className="text-right pb-2">Sat %</th>
                  <th className="text-right pb-2">Pods</th>
                </tr>
              </thead>
              <tbody>
                {services.map((s: any) => (
                  <tr key={s.service} className="border-t border-dark-500/40 hover:bg-dark-700/40">
                    <td className="py-2 font-mono text-cyber-400 truncate max-w-[200px]">{s.service}</td>
                    <td className="py-2 text-white">{s.language}</td>
                    <td className="py-2 text-center">
                      <span className={`text-[10px] font-mono px-2 py-0.5 rounded ${s.status === 'healthy' ? 'bg-neon-green/15 text-neon-green' : s.status === 'degraded' ? 'bg-neon-orange/15 text-neon-orange' : 'bg-neon-pink/15 text-neon-pink'}`}>{s.status}</span>
                    </td>
                    <td className={`py-2 text-right font-mono ${s.latency_p95_ms > 250 ? 'text-neon-pink' : s.latency_p95_ms > 100 ? 'text-neon-orange' : 'text-neon-green'}`}>{s.latency_p95_ms.toFixed(0)}</td>
                    <td className="py-2 text-right font-mono text-white">{s.rps.toLocaleString()}</td>
                    <td className={`py-2 text-right font-mono ${s.error_rate_pct > 2 ? 'text-neon-pink' : s.error_rate_pct > 0.5 ? 'text-neon-orange' : 'text-neon-green'}`}>{s.error_rate_pct.toFixed(2)}%</td>
                    <td className={`py-2 text-right font-mono ${s.saturation_pct > 85 ? 'text-neon-pink' : s.saturation_pct > 65 ? 'text-neon-orange' : 'text-cyber-400'}`}>{s.saturation_pct}%</td>
                    <td className="py-2 text-right font-mono text-gray-300">{s.replicas_ready}/{s.pod_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><GitBranch className="w-4 h-4 text-neon-blue" /> CI/CD Pipeline Status</h3>
          <div className="space-y-2">
            {cicd.map((p: any) => (
              <div key={p.pipeline} className={`p-3 rounded-lg border ${p.status === 'failed' ? 'border-neon-pink/40 bg-neon-pink/5' : p.status === 'passed' ? 'border-neon-green/30 bg-neon-green/5' : 'border-cyber-500/30 bg-cyber-500/5'}`}>
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-mono text-white truncate max-w-[150px]">{p.pipeline}</span>
                  <span className={`text-[10px] font-mono px-2 py-0.5 rounded ${p.status === 'passed' ? 'bg-neon-green/20 text-neon-green' : p.status === 'failed' ? 'bg-neon-pink/20 text-neon-pink' : 'bg-cyber-500/20 text-cyber-400'}`}>{p.status}</span>
                </div>
                <div className="flex items-center gap-2 mt-1">
                  <span className="text-[10px] font-mono text-gray-400">{p.stage}</span>
                  <div className="flex-1 h-1.5 bg-dark-600 rounded-full overflow-hidden">
                    <div className={`h-full ${p.status === 'failed' ? 'bg-neon-pink' : p.status === 'passed' ? 'bg-neon-green' : 'bg-cyber-400 animate-pulse'}`} style={{ width: p.status === 'passed' ? '100%' : p.status === 'failed' ? '65%' : '40%' }} />
                  </div>
                  <span className="text-[10px] font-mono text-gray-500">{p.duration_s}s</span>
                </div>
              </div>
            ))}
          </div>
          <div className="mt-4 p-3 rounded-lg bg-neon-blue/5 border border-neon-blue/30 flex items-center justify-between">
            <div>
              <p className="text-[10px] font-mono text-gray-400">Deploy frequency</p>
              <p className="text-2xl font-mono text-neon-blue">{r.deploys_today ?? 0}</p>
            </div>
            <div className="text-right">
              <p className="text-[10px] font-mono text-gray-400">CFR today</p>
              <p className="text-2xl font-mono text-neon-orange">{(r.change_failure_rate_pct ?? 0).toFixed(1)}%</p>
            </div>
            <RefreshCw className="w-6 h-6 text-cyber-400" />
          </div>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Shield className="w-4 h-4 text-neon-purple" /> DORA Metrics · Platform Engineering</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div className="p-4 rounded-lg bg-dark-700/40 border border-neon-green/40 text-center">
            <p className="text-[10px] font-mono text-gray-400">Deploy Frequency</p>
            <p className="text-3xl font-mono text-neon-green">{r.deploys_today ?? 0}</p>
            <p className="text-[10px] font-mono text-gray-500 mt-1">per day · HIGH</p>
          </div>
          <div className="p-4 rounded-lg bg-dark-700/40 border border-neon-orange/40 text-center">
            <p className="text-[10px] font-mono text-gray-400">Lead Time</p>
            <p className="text-3xl font-mono text-neon-orange">{randomInt(12, 95)}m</p>
            <p className="text-[10px] font-mono text-gray-500 mt-1">commit → prod · MEDIUM</p>
          </div>
          <div className="p-4 rounded-lg bg-dark-700/40 border border-cyber-500/40 text-center">
            <p className="text-[10px] font-mono text-gray-400">MTTR</p>
            <p className="text-3xl font-mono text-cyber-400">{r.mttr_min ?? 0}m</p>
            <p className="text-[10px] font-mono text-gray-500 mt-1">incident → resolved</p>
          </div>
          <div className="p-4 rounded-lg bg-dark-700/40 border border-neon-pink/40 text-center">
            <p className="text-[10px] font-mono text-gray-400">Change Failure Rate</p>
            <p className="text-3xl font-mono text-neon-pink">{(r.change_failure_rate_pct ?? 0).toFixed(1)}%</p>
            <p className="text-[10px] font-mono text-gray-500 mt-1">deploys causing outage</p>
          </div>
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · Cost today ${r.cost_today_usd?.toLocaleString()} · Cluster {r.cluster} · carbon-aware routing {(r.carbon_grid_intensity_g_co2_kwh ?? 0)}g CO₂/kWh</p>
    </div>
  );
}

function randomInt(min: number, max: number) { return Math.floor(min + Math.random() * (max - min + 1)); }
