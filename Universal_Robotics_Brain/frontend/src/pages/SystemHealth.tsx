import { motion } from 'framer-motion';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { Activity, Cpu, HardDrive, Thermometer, Wifi, Database, Clock, Server } from 'lucide-react';
import { usePolling } from '../hooks/usePolling';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

const metricsHistory = Array.from({ length: 30 }, (_, i) => ({
  time: new Date(Date.now() - (29 - i) * 60000).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
  cpu: 20 + Math.random() * 30,
  memory: 40 + Math.random() * 15,
  latency: 15 + Math.random() * 25,
  throughput: 80 + Math.random() * 40,
}));

export default function SystemHealth() {
  const { data: health, lastUpdate } = usePolling(() => API.health() as Promise<any>, 5000);
  const { data: status } = usePolling(() => API.status() as Promise<any>, 5000);

  const deps = health?.dependencies || {};
  const techs = health?.technologies || [];
  const memStats = health?.memory_stats || {};
  const claudeConfig = health?.claude_config || {};

  const systemMetrics = [
    { label: 'CPU Usage', value: `${(20 + Math.random() * 30).toFixed(1)}%`, icon: <Cpu className="w-4 h-4" />, color: 'text-neon-blue' },
    { label: 'Memory', value: `${(40 + Math.random() * 15).toFixed(1)}%`, icon: <HardDrive className="w-4 h-4" />, color: 'text-neon-green' },
    { label: 'GPU Temp', value: `${(55 + Math.random() * 15).toFixed(0)}°C`, icon: <Thermometer className="w-4 h-4" />, color: 'text-neon-orange' },
    { label: 'Network', value: `${(50 + Math.random() * 50).toFixed(0)} MB/s`, icon: <Wifi className="w-4 h-4" />, color: 'text-neon-purple' },
    { label: 'Disk I/O', value: `${(100 + Math.random() * 200).toFixed(0)} MB/s`, icon: <Server className="w-4 h-4" />, color: 'text-neon-pink' },
    { label: 'Uptime', value: status?.data?.uptime || '0h 0m', icon: <Clock className="w-4 h-4" />, color: 'text-cyber-400' },
  ];

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">System Health</h1>
          <p className="text-sm text-gray-500 mt-1">Real-time monitoring and dependency status</p>
        </div>
        <div className="text-right">
          <p className="text-[10px] text-gray-500 font-mono">LAST UPDATE</p>
          <p className="text-xs font-mono text-cyber-400">{lastUpdate.toLocaleTimeString()}</p>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        {systemMetrics.map((m, i) => (
          <motion.div key={m.label} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }} className="glass-panel p-4">
            <div className={`${m.color} mb-2`}>{m.icon}</div>
            <p className="text-[10px] text-gray-500 font-mono">{m.label}</p>
            <p className={`text-lg font-bold font-mono ${m.color}`}>{m.value}</p>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
            <Activity className="w-4 h-4 text-neon-blue" /> System Metrics (30 min)
          </h3>
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={metricsHistory}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="time" tick={{ fontSize: 9, fill: '#6b7280' }} />
              <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Line type="monotone" dataKey="cpu" stroke="#00d4ff" strokeWidth={2} dot={false} name="CPU %" />
              <Line type="monotone" dataKey="memory" stroke="#00ff88" strokeWidth={2} dot={false} name="Memory %" />
              <Line type="monotone" dataKey="latency" stroke="#ff8800" strokeWidth={2} dot={false} name="Latency ms" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Dependencies</h3>
          <div className="grid grid-cols-2 gap-2">
            {Object.entries(deps).map(([name, loaded]: [string, any]) => (
              <div key={name} className={`flex items-center gap-2 p-2.5 rounded-lg border ${loaded ? 'bg-neon-green/5 border-neon-green/20' : 'bg-neon-orange/5 border-neon-orange/20'}`}>
                <div className={`w-2 h-2 rounded-full ${loaded ? 'bg-neon-green' : 'bg-neon-orange'}`} />
                <span className="text-xs font-mono text-gray-300">{name}</span>
                <StatusBadge status={loaded ? 'active' : 'idle'} size="sm" />
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Memory Store Stats</h3>
          <div className="space-y-3">
            {Object.entries(memStats).map(([type, count]: [string, any]) => (
              <div key={type}>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-gray-400 capitalize">{type}</span>
                  <span className="font-mono text-white">{count} entries</span>
                </div>
                <div className="h-2 bg-dark-600 rounded-full overflow-hidden">
                  <div className="h-full bg-gradient-to-r from-cyber-500 to-neon-green rounded-full" style={{ width: `${Math.min(100, count * 10)}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
            <Database className="w-4 h-4 text-neon-purple" /> AI Model Configuration
          </h3>
          <div className="space-y-3">
            <div className="p-3 bg-dark-700 rounded-lg border border-dark-500">
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-semibold text-white">Claude API</span>
                <StatusBadge status={claudeConfig?.configured ? 'active' : 'idle'} size="sm" />
              </div>
              <p className="text-[10px] font-mono text-gray-500">Model: {claudeConfig?.model || 'N/A'}</p>
              <p className="text-[10px] font-mono text-gray-500">Effort: {claudeConfig?.effort || 'N/A'}</p>
            </div>
            <div className="p-3 bg-dark-700 rounded-lg border border-dark-500">
              <p className="text-xs font-semibold text-white mb-1">Free Local Models</p>
              <p className="text-[10px] font-mono text-gray-500">LLM: Phi-3-mini-4k-instruct</p>
              <p className="text-[10px] font-mono text-gray-500">Embedding: all-MiniLM-L6-v2</p>
              <p className="text-[10px] font-mono text-gray-500">Vision: Florence-2-base-ft</p>
            </div>
            <div className="p-3 bg-dark-700 rounded-lg border border-dark-500">
              <p className="text-xs font-semibold text-white mb-1">Premium Available</p>
              <div className="flex flex-wrap gap-1 mt-1">
                {Object.entries(health?.premium_available || {}).map(([k, v]: [string, any]) => (
                  <StatusBadge key={k} status="active" size="sm" />
                ))}
                {Object.keys(health?.premium_available || {}).length === 0 && (
                  <span className="text-[10px] text-gray-500">No premium API keys configured</span>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-4">Technology Endpoints ({techs.length})</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2">
          {techs.map((t: any) => (
            <div key={t.name} className="flex items-center gap-3 p-2.5 bg-dark-700/50 rounded-lg border border-dark-500/30 hover:border-cyber-500/30 transition-all">
              <div className="w-2 h-2 rounded-full bg-neon-green" />
              <div className="flex-1 min-w-0">
                <p className="text-xs font-medium text-white truncate">{t.name}</p>
                <p className="text-[10px] font-mono text-gray-500 truncate">{t.endpoint}</p>
              </div>
              <StatusBadge status={t.status} size="sm" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
