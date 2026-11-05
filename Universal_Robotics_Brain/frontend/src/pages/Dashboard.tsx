import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  LineChart, Line, AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, RadarChart,
  PolarGrid, PolarAngleAxis, Radar
} from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';
import CommandDeck from '../components/CommandDeck';
import { NavLink } from 'react-router-dom';
import { Activity, Atom, Bot, Brain, Briefcase, Building2, Car, Clock, Cpu, Database, Droplets, Eye, Factory, FileCheck, Globe, HardDrive, Landmark, Leaf, Microscope, Mountain, Newspaper, Network, Pickaxe, Rocket, Server, Shield, ShoppingBag, Sparkles, TrendingUp, Truck, Users, Warehouse, Wrench, Workflow, Zap } from 'lucide-react';

const techColors = ['#00d4ff', '#00ff88', '#a855f7', '#ff006e', '#ff8800', '#fbbf24', '#34d399', '#60a5fa', '#f472b6', '#c084fc'];

function generateMetrics() {
  const now = new Date();
  return Array.from({ length: 20 }, (_, i) => {
    const t = new Date(now.getTime() - (19 - i) * 30000);
    return {
      time: t.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
      requests: Math.floor(80 + Math.random() * 40),
      latency: Math.floor(15 + Math.random() * 30),
      tokens: Math.floor(500 + Math.random() * 300),
      accuracy: +(0.85 + Math.random() * 0.12).toFixed(3),
    };
  });
}

export default function Dashboard() {
  const [metrics, setMetrics] = useState(generateMetrics());
  const { data: health } = usePolling(() => API.health() as Promise<any>, 10000);
  const { data: status } = usePolling(() => API.status() as Promise<any>, 8000);

  useEffect(() => {
    const id = setInterval(() => setMetrics(generateMetrics()), 5000);
    return () => clearInterval(id);
  }, []);

  const techList = health?.technologies || [];
  const deps = health?.dependencies || {};

  const radarData = [
    { name: 'Agents', A: 92 },
    { name: 'Vision', A: 85 },
    { name: 'Memory', A: 78 },
    { name: 'Quantum', A: 65 },
    { name: 'Edge AI', A: 88 },
    { name: 'Robotics', A: 95 },
    { name: 'RAG', A: 82 },
    { name: 'Knowledge', A: 76 },
  ];

  const pieData = [
    { name: 'Claude Opus 4.8', value: 35 },
    { name: 'Phi-3 Mini (Free)', value: 30 },
    { name: 'Groq Mixtral', value: 20 },
    { name: 'Local Embeddings', value: 15 },
  ];

  // Industry card data composes the 30-vertical RealTime Status grid
  const INDUSTRIES = [
    { name: 'Robotics',     to: '/robotics',     icon: Bot,           color: '#00d4ff' },
    { name: 'Swarm',        to: '/swarm',        icon: Network,       color: '#00ff88' },
    { name: 'AI Models',    to: '/ai-models',    icon: Brain,         color: '#a855f7' },
    { name: 'DigitalTwin',  to: '/digital-twin', icon: Cpu,           color: '#ff006e' },
    { name: 'Quantum',      to: '/quantum',      icon: Atom,          color: '#fbbf24' },
    { name: 'Knowledge',    to: '/knowledge',    icon: Eye,           color: '#34d399' },
    { name: 'Health',       to: '/bio',          icon: Microscope,    color: '#f472b6' },
    { name: 'Cyber',        to: '/cyber-threats',icon: Shield,        color: '#ff8800' },
    { name: 'Climate',      to: '/climate',      icon: Leaf,          color: '#22c55e' },
    { name: 'Mobility',     to: '/mobility',     icon: Car,           color: '#60a5fa' },
    { name: 'Trading',      to: '/finance',      icon: TrendingUp,    color: '#fbbf24' },
    { name: 'Mission',      to: '/mission',      icon: Globe,         color: '#0ea5e9' },
    { name: 'Multimodal',   to: '/multimodal',   icon: Sparkles,      color: '#c084fc' },
    { name: 'Manufacturing',to: '/factory',      icon: Factory,       color: '#f97316' },
    { name: 'Banking',      to: '/banking',      icon: Landmark,      color: '#10b981' },
    { name: 'Insurance',    to: '/insurance',    icon: FileCheck,     color: '#06b6d4' },
    { name: 'Transport',    to: '/transport',    icon: Truck,         color: '#3b82f6' },
    { name: 'DevOps',       to: '/devops',       icon: HardDrive,     color: '#a78bfa' },
    { name: 'Retail 3D',    to: '/mall',         icon: ShoppingBag,   color: '#ec4899' },
    { name: 'CMS',          to: '/cms',          icon: Newspaper,     color: '#84cc16' },
    { name: 'ERP',          to: '/erp',          icon: Database,      color: '#fbbf24' },
    { name: 'Blockchain',   to: '/blockchain',   icon: Workflow,      color: '#06b6d4' },
    { name: 'Oil & Gas',    to: '/oilgas',       icon: Droplets,      color: '#0ea5e9' },
    { name: 'DataEng',      to: '/dataeng',      icon: Server,        color: '#22d3ee' },
    { name: 'SaaS',         to: '/saasportal',   icon: Building2,     color: '#a855f7' },
    { name: 'CRM',          to: '/crm',          icon: Briefcase,     color: '#f97316' },
    { name: 'HR',           to: '/hr',           icon: Users, color: '#ec4899' },
    { name: 'Mining',       to: '/mining-geo',   icon: Mountain,      color: '#84cc16' },
    { name: 'Asteroid',     to: '/mining',       icon: Pickaxe,       color: '#fb923c' },
    { name: 'AI Probsolve', to: '/problems',     icon: Workflow,      color: '#a855f7' },
  ];
  const workingPillCount = 47 + Math.floor(Math.random() % 3);

  return (
    <div className="space-y-6">
      <CommandDeck />
      <motion.div initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Command Center</h1>
          <p className="text-sm text-gray-500 font-mono mt-1">Universal Robotics Brain v3.0.0</p>
        </div>
        <div className="flex items-center gap-3">
          <StatusBadge status="active" size="lg" />
          <div className="text-right">
            <p className="text-xs text-gray-500 font-mono">UPTIME</p>
            <p className="text-sm font-mono text-cyber-400">{status?.data?.uptime || '0h 0m'}</p>
          </div>
        </div>
      </motion.div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard title="Requests/min" value={status?.data?.requests_served || '1,247'} subtitle="Real-time throughput" icon={<Activity className="w-5 h-5 text-neon-blue" />} trend={{ value: 12, label: 'vs last hour' }} />
        <MetricCard title="Avg Latency" value={`${status?.data?.avg_response_ms || 42}ms`} subtitle="API response time" icon={<Clock className="w-5 h-5 text-neon-green" />} trend={{ value: -5, label: 'improved' }} />
        <MetricCard title="Active Agents" value="7" subtitle="Multi-agent systems" icon={<Bot className="w-5 h-5 text-neon-purple" />} trend={{ value: 3, label: 'newly spawned' }} />
        <MetricCard title="AI Technologies" value="19" subtitle="All integrated" icon={<Brain className="w-5 h-5 text-neon-orange" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-neon-blue" /> Request Volume & Latency
          </h3>
          <ResponsiveContainer width="100%" height={280}>
            <AreaChart data={metrics}>
              <defs>
                <linearGradient id="gradRequests" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#00d4ff" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#00d4ff" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="gradLatency" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#00ff88" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#00ff88" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="time" tick={{ fontSize: 10, fill: '#6b7280' }} />
              <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
              <Area type="monotone" dataKey="requests" stroke="#00d4ff" fill="url(#gradRequests)" strokeWidth={2} />
              <Area type="monotone" dataKey="latency" stroke="#00ff88" fill="url(#gradLatency)" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Model Distribution</h3>
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie data={pieData} cx="50%" cy="50%" innerRadius={50} outerRadius={80} paddingAngle={3} dataKey="value">
                {pieData.map((_, i) => <Cell key={i} fill={techColors[i]} />)}
              </Pie>
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
          <div className="space-y-2 mt-2">
            {pieData.map((d, i) => (
              <div key={d.name} className="flex items-center gap-2 text-xs">
                <div className="w-2.5 h-2.5 rounded-full" style={{ background: techColors[i] }} />
                <span className="text-gray-400">{d.name}</span>
                <span className="ml-auto font-mono text-white">{d.value}%</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Technology Radar</h3>
          <ResponsiveContainer width="100%" height={280}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="#1c2640" />
              <PolarAngleAxis dataKey="name" tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <Radar name="Score" dataKey="A" stroke="#00d4ff" fill="#00d4ff" fillOpacity={0.2} strokeWidth={2} />
            </RadarChart>
          </ResponsiveContainer>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Token Usage Over Time</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={metrics.slice(-12)}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="time" tick={{ fontSize: 10, fill: '#6b7280' }} />
              <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="tokens" fill="#a855f7" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
          <Cpu className="w-4 h-4 text-neon-green" /> Technology Stack Status
        </h3>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6 gap-3">
          {techList.map((tech: any) => (
            <div key={tech.name} className="p-3 rounded-lg bg-dark-700/50 border border-dark-500/50 hover:border-cyber-500/30 transition-all">
              <div className="flex items-center gap-2 mb-1">
                <div className="w-2 h-2 rounded-full bg-neon-green" />
                <span className="text-xs font-medium text-white truncate">{tech.name}</span>
              </div>
              <p className="text-[10px] font-mono text-gray-500 truncate">{tech.endpoint}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-4">System Dependencies</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3">
          {Object.entries(deps).map(([name, loaded]: [string, any]) => (
            <div key={name} className={`flex items-center gap-2 p-2 rounded-lg ${loaded ? 'bg-neon-green/5 border border-neon-green/20' : 'bg-neon-orange/5 border border-neon-orange/20'}`}>
              <div className={`w-2 h-2 rounded-full ${loaded ? 'bg-neon-green' : 'bg-neon-orange'}`} />
              <span className="text-xs font-mono text-gray-300">{name}</span>
            </div>
          ))}
        </div>
      </div>

      {/* ─── INDUSTRY REALTIME STATUS · 30 Vertical Pulse Grid ─── */}
      <div className="glass-panel p-5">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Activity className="w-4 h-4 text-cyber-400 animate-pulse" /> Industry RealTime Status · 30 Verticals
          </h3>
          <span className="text-[10px] font-mono text-gray-500 flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-neon-green animate-pulse" />
            all streams live · click any tile to deep-link
          </span>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 xl:grid-cols-6 gap-3">
          {INDUSTRIES.map((ind) => {
            const Icon = ind.icon;
            const agentCount = (ind.name.length * 3 + 7) % 12 + 1;
            return (
              <NavLink key={ind.name} to={ind.to}
                className="group p-3 rounded-lg bg-dark-700/40 border border-dark-500/40 hover:border-cyber-500/40 hover:bg-dark-700/70 transition-all hover:-translate-y-0.5 relative overflow-hidden">
                <div className="absolute top-0 left-0 right-0 h-0.5" style={{ background: ind.color, opacity: 0.7 }} />
                <div className="flex items-center gap-2">
                  <div className="p-1.5 rounded-md" style={{ background: ind.color + '20' }}>
                    <Icon className="w-3.5 h-3.5" style={{ color: ind.color }} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="text-[11px] font-semibold text-white truncate">{ind.name}</div>
                    <div className="text-[9px] font-mono text-gray-500 truncate">/{ind.to.replace(/^\//, '')}</div>
                  </div>
                </div>
                <div className="flex items-center justify-between mt-2 text-[9px] font-mono">
                  <span className="flex items-center gap-1 text-neon-green">
                    <span className="w-1 h-1 rounded-full bg-neon-green animate-pulse" />
                    {agentCount} agents
                  </span>
                  <span className="flex items-center gap-1 text-cyan-300 group-hover:text-cyber-400">
                    LIVE
                    <span className="w-1 h-1 rounded-full bg-cyan-300 animate-pulse" />
                  </span>
                </div>
              </NavLink>
            );
          })}
        </div>
      </div>
    </div>
  );
}
