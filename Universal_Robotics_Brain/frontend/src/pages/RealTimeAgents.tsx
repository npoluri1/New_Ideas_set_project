import { useState, useEffect, useRef, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Bot, Play, Pause, RotateCcw, Plus, Trash2, Zap, Activity, GitBranch,
  MessageSquare, Send, Clock, CheckCircle2, AlertCircle, Loader2, RefreshCw,
  ChevronDown, ChevronRight, Radio, Wifi, WifiOff, Cpu, Eye, Target, Layers,
  ArrowRight, GitMerge, Terminal, Shield, Settings, BarChart3, Bell, Workflow
} from 'lucide-react';

interface Agent {
  id: string;
  name: string;
  role: string;
  status: 'active' | 'idle' | 'thinking' | 'error' | 'offline';
  model: string;
  tasksCompleted: number;
  uptime: number;
  memoryUsage: number;
  cpuUsage: number;
  currentTask: string | null;
  lastMessage: string;
  color: string;
}

interface Task {
  id: string;
  title: string;
  status: 'queued' | 'running' | 'completed' | 'failed' | 'blocked';
  assignedTo: string | null;
  priority: 'low' | 'medium' | 'high' | 'critical';
  createdAt: number;
  progress: number;
  dependencies: string[];
  tags: string[];
}

interface Message {
  id: string;
  from: string;
  to: string;
  content: string;
  type: 'task' | 'result' | 'alert' | 'heartbeat' | 'data';
  timestamp: number;
  priority: 'normal' | 'high';
}

interface TaskNode {
  x: number;
  y: number;
  task: Task;
}

const AGENT_COLORS = ['#00ff88', '#00bbff', '#ff6600', '#ff00aa', '#ffff00', '#8b5cf6', '#00ffcc'];

const ROLE_ICONS: Record<string, any> = {
  coordinator: Layers,
  planner: GitBranch,
  executor: Bot,
  analyst: Eye,
  monitor: Activity,
  security: Shield,
};

const initialAgents: Agent[] = [
  { id: 'a1', name: 'Coordinator-01', role: 'coordinator', status: 'active', model: 'Phi-3 Mini', tasksCompleted: 142, uptime: 99.7, memoryUsage: 34, cpuUsage: 28, currentTask: 'Optimize fleet routing', lastMessage: 'Reassigning tasks to Drone-03', color: '#00ff88' },
  { id: 'a2', name: 'Planner-01', role: 'planner', status: 'active', model: 'Groq Mixtral', tasksCompleted: 89, uptime: 98.2, memoryUsage: 56, cpuUsage: 72, currentTask: 'Path planning for rover-12', lastMessage: 'Computing optimal trajectory', color: '#00bbff' },
  { id: 'a3', name: 'Executor-01', role: 'executor', status: 'thinking', model: 'Phi-3 Mini', tasksCompleted: 234, uptime: 99.1, memoryUsage: 41, cpuUsage: 89, currentTask: 'Pick-and-place sequence', lastMessage: 'Executing grasping maneuver', color: '#ff6600' },
  { id: 'a4', name: 'Analyst-01', role: 'analyst', status: 'active', model: 'all-MiniLM-L6', tasksCompleted: 567, uptime: 100, memoryUsage: 62, cpuUsage: 45, currentTask: 'Sensor fusion analysis', lastMessage: 'Processing LiDAR point cloud', color: '#ff00aa' },
  { id: 'a5', name: 'Monitor-01', role: 'monitor', status: 'idle', model: 'Phi-3 Mini', tasksCompleted: 1023, uptime: 100, memoryUsage: 18, cpuUsage: 12, currentTask: null, lastMessage: 'All systems nominal', color: '#ffff00' },
  { id: 'a6', name: 'Security-01', role: 'security', status: 'active', model: 'Phi-3 Mini', tasksCompleted: 89, uptime: 100, memoryUsage: 22, cpuUsage: 31, currentTask: 'Threat monitoring', lastMessage: 'No anomalies detected', color: '#8b5cf6' },
];

const initialTasks: Task[] = [
  { id: 't1', title: 'Optimize fleet routing', status: 'running', assignedTo: 'a1', priority: 'high', createdAt: Date.now() - 120000, progress: 67, dependencies: [], tags: ['routing', 'fleet'] },
  { id: 't2', title: 'Path planning rover-12', status: 'running', assignedTo: 'a2', priority: 'medium', createdAt: Date.now() - 90000, progress: 43, dependencies: ['t1'], tags: ['navigation'] },
  { id: 't3', title: 'Pick-and-place sequence', status: 'running', assignedTo: 'a3', priority: 'critical', createdAt: Date.now() - 60000, progress: 28, dependencies: ['t2'], tags: ['manipulation'] },
  { id: 't4', title: 'Sensor fusion analysis', status: 'running', assignedTo: 'a4', priority: 'medium', createdAt: Date.now() - 200000, progress: 89, dependencies: [], tags: ['sensors', 'AI'] },
  { id: 't5', title: 'Battery health check', status: 'completed', assignedTo: 'a5', priority: 'low', createdAt: Date.now() - 300000, progress: 100, dependencies: [], tags: ['diagnostics'] },
  { id: 't6', title: 'Network security audit', status: 'running', assignedTo: 'a6', priority: 'high', createdAt: Date.now() - 180000, progress: 55, dependencies: [], tags: ['security'] },
  { id: 't7', title: 'Map obstacle avoidance', status: 'queued', assignedTo: null, priority: 'high', createdAt: Date.now() - 30000, progress: 0, dependencies: ['t4'], tags: ['navigation', 'safety'] },
  { id: 't8', title: 'Inventory scan report', status: 'queued', assignedTo: null, priority: 'medium', createdAt: Date.now() - 15000, progress: 0, dependencies: ['t1'], tags: ['warehouse'] },
];

const initialMessages: Message[] = [
  { id: 'm1', from: 'a1', to: 'a2', content: 'New route coordinates ready', type: 'task', timestamp: Date.now() - 5000, priority: 'normal' },
  { id: 'm2', from: 'a4', to: 'a1', content: 'Obstacle detected at (23, 45)', type: 'alert', timestamp: Date.now() - 8000, priority: 'high' },
  { id: 'm3', from: 'a3', to: 'a5', content: 'Task completed: grasp confirmation', type: 'result', timestamp: Date.now() - 12000, priority: 'normal' },
  { id: 'm4', from: 'a6', to: 'a1', content: 'All security checks passed', type: 'heartbeat', timestamp: Date.now() - 3000, priority: 'normal' },
  { id: 'm5', from: 'a2', to: 'a3', content: 'Path data streamed successfully', type: 'data', timestamp: Date.now() - 15000, priority: 'normal' },
  { id: 'm6', from: 'a5', to: 'a6', content: 'System health: 98.4%', type: 'heartbeat', timestamp: Date.now() - 20000, priority: 'normal' },
  { id: 'm7', from: 'a1', to: 'a4', content: 'Request sensor data update', type: 'task', timestamp: Date.now() - 1000, priority: 'normal' },
  { id: 'm8', from: 'a3', to: 'a1', content: 'Critical: gripper overload warning', type: 'alert', timestamp: Date.now() - 1000, priority: 'high' },
];

export default function RealTimeAgents() {
  const [agents, setAgents] = useState<Agent[]>(initialAgents);
  const [tasks, setTasks] = useState<Task[]>(initialTasks);
  const [messages, setMessages] = useState<Message[]>(initialMessages);
  const [isRunning, setIsRunning] = useState(true);
  const [selectedAgent, setSelectedAgent] = useState<string | null>(null);
  const [selectedTask, setSelectedTask] = useState<string | null>(null);
  const [messageInput, setMessageInput] = useState('');
  const [broadcastTarget, setBroadcastTarget] = useState('all');
  const [view, setView] = useState<'agents' | 'tasks' | 'messages' | 'graph'>('agents');
  const [taskFilter, setTaskFilter] = useState<string>('all');
  const messageEndRef = useRef<HTMLDivElement>(null);
  const graphRef = useRef<HTMLCanvasElement>(null);

  const tick = useCallback(() => {
    setAgents(prev => prev.map(a => ({
      ...a,
      cpuUsage: Math.max(5, Math.min(95, a.cpuUsage + (Math.random() - 0.5) * 8)),
      memoryUsage: Math.max(10, Math.min(90, a.memoryUsage + (Math.random() - 0.5) * 4)),
      uptime: Math.min(100, a.uptime + Math.random() * 0.01),
      tasksCompleted: a.status !== 'offline' && Math.random() > 0.92 ? a.tasksCompleted + 1 : a.tasksCompleted,
    })));

    setTasks(prev => prev.map(t => {
      if (t.status === 'running') {
        const newProgress = Math.min(100, t.progress + Math.random() * 2);
        if (newProgress >= 100) {
          return { ...t, progress: 100, status: 'completed' as const };
        }
        return { ...t, progress: newProgress };
      }
      if (t.status === 'queued' && Math.random() > 0.7) {
        const agent = agents.find(a => a.status === 'idle' || a.cpuUsage < 60);
        if (agent) {
          return { ...t, status: 'running' as const, assignedTo: agent.id, progress: 5 };
        }
      }
      return t;
    }));

    if (Math.random() > 0.6) {
      const agent = agents[Math.floor(Math.random() * agents.length)];
      const types: Message['type'][] = ['task', 'result', 'alert', 'heartbeat', 'data'];
      const contents = [
        'Status update received', 'Data packet transmitted', 'Telemetry synced',
        'Command acknowledged', 'New coordinates available', 'Calibration complete',
        'Memory checkpoint saved', 'Sensor reading nominal', 'Network latency: 2ms',
        'Checkpoint saved', 'Path recalculated', 'Object detected in sector 7',
      ];
      const targets = agents.filter(a => a.id !== agent.id);
      const target = targets[Math.floor(Math.random() * targets.length)];
      setMessages(prev => [...prev, {
        id: `m${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        from: agent.id,
        to: target.id,
        content: contents[Math.floor(Math.random() * contents.length)],
        type: types[Math.floor(Math.random() * types.length)],
        timestamp: Date.now(),
        priority: Math.random() > 0.85 ? 'high' : 'normal',
      }]);
    }
  }, [agents]);

  useEffect(() => {
    if (!isRunning) return;
    const id = setInterval(tick, 1200);
    return () => clearInterval(id);
  }, [isRunning, tick]);

  useEffect(() => {
    if (messageEndRef.current) {
      messageEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages]);

  const drawGraph = useCallback(() => {
    const canvas = graphRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const W = canvas.width;
    const H = canvas.height;

    ctx.fillStyle = '#0a0e1a';
    ctx.fillRect(0, 0, W, H);

    const nodePositions: Record<string, { x: number; y: number }> = {};
    const runningTasks = tasks.filter(t => t.status === 'running' || t.status === 'queued');
    const cols = Math.ceil(Math.sqrt(runningTasks.length));
    const spacingX = W / (cols + 1);
    const spacingY = H / (Math.ceil(runningTasks.length / cols) + 1);

    runningTasks.forEach((task, i) => {
      const col = i % cols;
      const row = Math.floor(i / cols);
      const x = spacingX * (col + 1);
      const y = spacingY * (row + 1);
      nodePositions[task.id] = { x, y };
    });

    ctx.lineWidth = 1;
    Object.values(nodePositions).forEach((pos, i) => {
      tasks.filter(t => t.status === 'running').forEach(t => {
        if (t.dependencies.includes(tasks[i]?.id) && nodePositions[t.id]) {
          ctx.strokeStyle = 'rgba(0,187,255,0.25)';
          ctx.beginPath();
          ctx.moveTo(pos.x, pos.y);
          ctx.lineTo(nodePositions[t.id].x, nodePositions[t.id].y);
          ctx.stroke();
        }
      });
    });

    runningTasks.forEach(task => {
      const pos = nodePositions[task.id];
      if (!pos) return;
      const colors: Record<string, string> = {
        running: '#00ff88', queued: '#ffff00', completed: '#00bbff', failed: '#ff4444', blocked: '#ff6600',
      };
      const c = colors[task.status] || '#666';
      const radius = 18 + (task.progress / 100) * 8;

      ctx.beginPath();
      ctx.arc(pos.x, pos.y, radius, 0, Math.PI * 2);
      ctx.fillStyle = `${c}22`;
      ctx.fill();
      ctx.strokeStyle = c;
      ctx.lineWidth = 2;
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(pos.x, pos.y, radius * 0.7, -Math.PI / 2, -Math.PI / 2 + (Math.PI * 2 * task.progress / 100));
      ctx.strokeStyle = c;
      ctx.lineWidth = 3;
      ctx.stroke();

      ctx.fillStyle = '#ffffff';
      ctx.font = '9px monospace';
      ctx.textAlign = 'center';
      ctx.fillText(`${task.progress.toFixed(0)}%`, pos.x, pos.y + 3);

      ctx.fillStyle = '#ccc';
      ctx.font = '8px monospace';
      const label = task.title.length > 18 ? task.title.slice(0, 18) + '...' : task.title;
      ctx.fillText(label, pos.x, pos.y + radius + 12);

      if (task.assignedTo) {
        const agent = agents.find(a => a.id === task.assignedTo);
        if (agent) {
          ctx.fillStyle = agent.color;
          ctx.font = '7px monospace';
          ctx.fillText(agent.name, pos.x, pos.y + radius + 22);
        }
      }
    });
  }, [tasks, agents]);

  useEffect(() => {
    if (view === 'graph') {
      const id = setInterval(drawGraph, 100);
      return () => clearInterval(id);
    }
  }, [view, drawGraph]);

  const sendBroadcast = () => {
    if (!messageInput.trim()) return;
    setMessages(prev => [...prev, {
      id: `m${Date.now()}-bc`,
      from: 'user',
      to: broadcastTarget,
      content: messageInput,
      type: 'task',
      timestamp: Date.now(),
      priority: 'high',
    }]);
    setMessageInput('');
  };

  const resetAll = () => {
    setAgents(initialAgents.map(a => ({ ...a, status: 'active' as const })));
    setTasks(initialTasks);
    setMessages(initialMessages);
  };

  const statusIcon = (status: Agent['status']) => {
    switch (status) {
      case 'active': return <div className="w-2 h-2 rounded-full bg-neon-green animate-pulse" />;
      case 'idle': return <div className="w-2 h-2 rounded-full bg-yellow-500" />;
      case 'thinking': return <Loader2 className="w-3 h-3 text-neon-blue animate-spin" />;
      case 'error': return <div className="w-2 h-2 rounded-full bg-red-500" />;
      case 'offline': return <div className="w-2 h-2 rounded-full bg-gray-600" />;
    }
  };

  const taskStatusBadge = (status: Task['status']) => {
    const map: Record<string, { bg: string; text: string }> = {
      queued: 'bg-yellow-900/40 text-yellow-400',
      running: 'bg-neon-green/10 text-neon-green',
      completed: 'bg-neon-blue/10 text-neon-blue',
      failed: 'bg-red-900/40 text-red-400',
      blocked: 'bg-orange-900/40 text-orange-400',
    };
    return map[status] || 'bg-gray-800 text-gray-400';
  };

  const priorityBadge = (p: Task['priority']) => {
    const map: Record<string, string> = {
      low: 'bg-gray-800 text-gray-400',
      medium: 'bg-blue-900/40 text-blue-400',
      high: 'bg-orange-900/40 text-orange-400',
      critical: 'bg-red-900/40 text-red-400',
    };
    return map[p] || '';
  };

  const agentName = (id: string | null) => {
    if (!id) return 'Unassigned';
    const a = agents.find(ag => ag.id === id);
    return a ? a.name : id;
  };

  const filteredTasks = taskFilter === 'all' ? tasks : tasks.filter(t => t.status === taskFilter);

  return (
    <div className="min-h-screen p-6 space-y-6">
      <motion.div initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white flex items-center gap-3">
            <Workflow className="w-8 h-8 text-neon-green" />
            Real-Time Agent Swarm
          </h1>
          <p className="text-gray-400 mt-1 text-sm font-mono">Live task graph • Message bus • Multi-agent coordination</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => setIsRunning(!isRunning)}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
              isRunning ? 'bg-red-900/40 text-red-400 hover:bg-red-900/60' : 'bg-neon-green/20 text-neon-green hover:bg-neon-green/30'
            }`}
          >
            {isRunning ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
            {isRunning ? 'Pause' : 'Resume'}
          </button>
          <button onClick={resetAll} className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm bg-dark-700 text-gray-300 hover:bg-dark-600 transition-all">
            <RotateCcw className="w-4 h-4" /> Reset
          </button>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        {[
          { label: 'Agents Online', value: agents.filter(a => a.status !== 'offline').length, icon: Bot, color: 'text-neon-green' },
          { label: 'Tasks Running', value: tasks.filter(t => t.status === 'running').length, icon: Play, color: 'text-neon-blue' },
          { label: 'Tasks Queued', value: tasks.filter(t => t.status === 'queued').length, icon: Clock, color: 'text-yellow-400' },
          { label: 'Messages / min', value: Math.round(messages.length * 12), icon: MessageSquare, color: 'text-orange-400' },
          { label: 'Total Completed', value: tasks.filter(t => t.status === 'completed').length, icon: CheckCircle2, color: 'text-neon-green' },
        ].map((s, i) => (
          <motion.div key={s.label} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}
            className="glass-panel p-4 rounded-xl">
            <div className="flex items-center gap-2 mb-2">
              <s.icon className={`w-4 h-4 ${s.color}`} />
              <span className="text-[10px] font-mono text-gray-500 uppercase tracking-wider">{s.label}</span>
            </div>
            <p className={`text-2xl font-bold ${s.color}`}>{s.value}</p>
          </motion.div>
        ))}
      </div>

      <div className="flex gap-2">
        {(['agents', 'tasks', 'messages', 'graph'] as const).map(v => (
          <button key={v} onClick={() => setView(v)}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-all capitalize ${
              view === v ? 'bg-cyber-500/20 text-cyber-400 border border-cyber-500/30' : 'bg-dark-700 text-gray-400 hover:text-gray-200'
            }`}>
            {v === 'graph' ? 'Task Graph' : v}
          </button>
        ))}
      </div>

      {view === 'graph' && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="glass-panel p-4 rounded-xl">
          <div className="flex items-center gap-2 mb-4">
            <GitBranch className="w-4 h-4 text-neon-blue" />
            <span className="text-sm font-mono text-gray-400">Live Task Dependency Graph</span>
            <div className="ml-auto flex items-center gap-4 text-[10px] font-mono">
              <span className="text-neon-green">● Running</span>
              <span className="text-yellow-400">● Queued</span>
              <span className="text-neon-blue">● Completed</span>
            </div>
          </div>
          <canvas ref={graphRef} width={900} height={350} className="w-full rounded-lg bg-dark-900" />
        </motion.div>
      )}

      {view === 'agents' && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          <AnimatePresence>
            {agents.map((agent, i) => {
              const Icon = ROLE_ICONS[agent.role] || Bot;
              return (
                <motion.div key={agent.id}
                  initial={{ opacity: 0, scale: 0.95 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ delay: i * 0.05 }}
                  onClick={() => setSelectedAgent(selectedAgent === agent.id ? null : agent.id)}
                  className={`glass-panel p-4 rounded-xl cursor-pointer transition-all hover:border-cyber-500/30 ${
                    selectedAgent === agent.id ? 'border-2 border-cyber-400/50' : ''
                  }`}>
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg flex items-center justify-center"
                        style={{ backgroundColor: `${agent.color}15`, border: `1px solid ${agent.color}33` }}>
                        <Icon className="w-5 h-5" style={{ color: agent.color }} />
                      </div>
                      <div>
                        <h3 className="text-sm font-semibold text-white">{agent.name}</h3>
                        <p className="text-[10px] font-mono text-gray-500 uppercase">{agent.role} • {agent.model}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      {statusIcon(agent.status)}
                      <span className="text-[10px] font-mono text-gray-400 capitalize">{agent.status}</span>
                    </div>
                  </div>

                  {agent.currentTask && (
                    <div className="bg-dark-900/60 rounded-lg p-2 mb-3 border border-dark-600">
                      <div className="flex items-center gap-1.5">
                        <Loader2 className="w-3 h-3 text-cyber-400 animate-spin" />
                        <span className="text-[10px] font-mono text-cyber-400 truncate">{agent.currentTask}</span>
                      </div>
                    </div>
                  )}

                  <div className="grid grid-cols-3 gap-2 mb-3">
                    {[
                      { label: 'CPU', value: agent.cpuUsage, color: agent.cpuUsage > 80 ? 'text-red-400' : 'text-neon-green' },
                      { label: 'MEM', value: agent.memoryUsage, color: agent.memoryUsage > 80 ? 'text-red-400' : 'text-neon-blue' },
                      { label: 'Tasks', value: agent.tasksCompleted, color: 'text-white', isNumber: true },
                    ].map(m => (
                      <div key={m.label} className="text-center">
                        <p className={`text-xs font-mono font-bold ${m.color}`}>
                          {m.isNumber ? m.value : `${m.value.toFixed(0)}%`}
                        </p>
                        <p className="text-[9px] font-mono text-gray-600 uppercase">{m.label}</p>
                      </div>
                    ))}
                  </div>

                  <div className="h-1.5 bg-dark-900 rounded-full overflow-hidden mb-2">
                    <div className="h-full rounded-full transition-all duration-500"
                      style={{ width: `${agent.cpuUsage}%`, backgroundColor: agent.color }} />
                  </div>

                  {selectedAgent === agent.id && (
                    <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }}
                      className="border-t border-dark-600 pt-3 mt-3 space-y-2">
                      <p className="text-[10px] font-mono text-gray-400">
                        <span className="text-gray-600">Uptime:</span> {agent.uptime.toFixed(1)}%
                      </p>
                      <p className="text-[10px] font-mono text-gray-400">
                        <span className="text-gray-600">Last msg:</span> {agent.lastMessage}
                      </p>
                      <div className="flex gap-2">
                        <button className="flex-1 text-[10px] py-1.5 bg-neon-green/10 text-neon-green rounded-lg hover:bg-neon-green/20 transition-all font-mono">
                          Assign Task
                        </button>
                        <button className="flex-1 text-[10px] py-1.5 bg-red-900/20 text-red-400 rounded-lg hover:bg-red-900/40 transition-all font-mono">
                          Kill Agent
                        </button>
                      </div>
                    </motion.div>
                  )}
                </motion.div>
              );
            })}
          </AnimatePresence>
        </div>
      )}

      {view === 'tasks' && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="glass-panel p-4 rounded-xl">
          <div className="flex items-center gap-3 mb-4">
            <span className="text-sm font-mono text-gray-400">Task Queue</span>
            <div className="ml-auto flex gap-2">
              {['all', 'queued', 'running', 'completed', 'failed'].map(f => (
                <button key={f} onClick={() => setTaskFilter(f)}
                  className={`px-3 py-1 rounded text-[10px] font-mono capitalize transition-all ${
                    taskFilter === f ? 'bg-cyber-500/20 text-cyber-400' : 'bg-dark-700 text-gray-500 hover:text-gray-300'
                  }`}>{f}</button>
              ))}
            </div>
          </div>
          <div className="space-y-2 max-h-[500px] overflow-y-auto pr-2">
            <AnimatePresence>
              {filteredTasks.map((task, i) => (
                <motion.div key={task.id}
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.03 }}
                  onClick={() => setSelectedTask(selectedTask === task.id ? null : task.id)}
                  className={`flex items-center gap-3 p-3 rounded-lg bg-dark-900/60 border border-dark-600 cursor-pointer hover:border-dark-500 transition-all ${
                    selectedTask === task.id ? 'border-cyber-500/40' : ''
                  }`}>
                  <div className="flex-shrink-0">
                    {task.status === 'running' && <Loader2 className="w-4 h-4 text-neon-green animate-spin" />}
                    {task.status === 'completed' && <CheckCircle2 className="w-4 h-4 text-neon-blue" />}
                    {task.status === 'queued' && <Clock className="w-4 h-4 text-yellow-400" />}
                    {task.status === 'failed' && <AlertCircle className="w-4 h-4 text-red-400" />}
                    {task.status === 'blocked' && <AlertCircle className="w-4 h-4 text-orange-400" />}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-sm text-white truncate">{task.title}</span>
                      <span className={`px-1.5 py-0.5 rounded text-[9px] font-mono ${taskStatusBadge(task.status)}`}>
                        {task.status}
                      </span>
                      <span className={`px-1.5 py-0.5 rounded text-[9px] font-mono ${priorityBadge(task.priority)}`}>
                        {task.priority}
                      </span>
                    </div>
                    <div className="flex items-center gap-3 mt-1">
                      <span className="text-[10px] font-mono text-gray-500">
                        → {agentName(task.assignedTo)}
                      </span>
                      {task.dependencies.length > 0 && (
                        <span className="text-[10px] font-mono text-gray-600">
                          depends: {task.dependencies.join(', ')}
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <div className="w-24 h-1.5 bg-dark-900 rounded-full overflow-hidden">
                      <div className="h-full rounded-full bg-neon-green transition-all duration-500"
                        style={{ width: `${task.progress}%` }} />
                    </div>
                    <span className="text-[10px] font-mono text-gray-400 w-10 text-right">
                      {task.progress.toFixed(0)}%
                    </span>
                  </div>
                </motion.div>
              ))}
            </AnimatePresence>
          </div>
        </motion.div>
      )}

      {view === 'messages' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <div className="lg:col-span-2 glass-panel p-4 rounded-xl">
            <div className="flex items-center gap-2 mb-4">
              <MessageSquare className="w-4 h-4 text-neon-green" />
              <span className="text-sm font-mono text-gray-400">Message Bus</span>
              <span className="text-[10px] font-mono text-gray-600 ml-2">{messages.length} messages</span>
            </div>
            <div className="h-[400px] overflow-y-auto pr-2 space-y-2">
              {messages.slice(-50).map((msg, i) => (
                <motion.div key={msg.id}
                  initial={{ opacity: 0, x: -5 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.01 }}
                  className={`flex gap-2 p-2 rounded-lg text-[11px] font-mono ${
                    msg.priority === 'high'
                      ? 'bg-orange-900/15 border border-orange-900/30'
                      : 'bg-dark-900/40 border border-transparent'
                  }`}>
                  <div className="flex-shrink-0">
                    {msg.type === 'alert' && <AlertCircle className="w-3.5 h-3.5 text-orange-400" />}
                    {msg.type === 'heartbeat' && <Radio className="w-3.5 h-3.5 text-gray-500" />}
                    {msg.type === 'task' && <Send className="w-3.5 h-3.5 text-neon-blue" />}
                    {msg.type === 'result' && <CheckCircle2 className="w-3.5 h-3.5 text-neon-green" />}
                    {msg.type === 'data' && <Cpu className="w-3.5 h-3.5 text-purple-400" />}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-neon-blue">{agentName(msg.from)}</span>
                      <ArrowRight className="w-3 h-3 text-gray-600" />
                      <span className="text-orange-400">{agentName(msg.to)}</span>
                      <span className={`ml-auto text-[9px] px-1.5 py-0.5 rounded ${
                        msg.type === 'alert' ? 'bg-orange-900/30 text-orange-400' : 'bg-dark-700 text-gray-500'
                      }`}>{msg.type}</span>
                    </div>
                    <p className="text-gray-300 mt-0.5">{msg.content}</p>
                  </div>
                  <span className="text-[9px] text-gray-600 flex-shrink-0">
                    {((Date.now() - msg.timestamp) / 1000).toFixed(0)}s
                  </span>
                </motion.div>
              ))}
              <div ref={messageEndRef} />
            </div>
          </div>
          <div className="glass-panel p-4 rounded-xl">
            <h3 className="text-sm font-mono text-gray-400 mb-4">Broadcast Message</h3>
            <div className="space-y-3">
              <div>
                <label className="text-[10px] font-mono text-gray-600 block mb-1">Target</label>
                <select value={broadcastTarget} onChange={e => setBroadcastTarget(e.target.value)}
                  className="w-full bg-dark-900 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white font-mono focus:border-cyber-500/50 focus:outline-none">
                  <option value="all">All Agents</option>
                  {agents.map(a => (
                    <option key={a.id} value={a.id}>{a.name}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-[10px] font-mono text-gray-600 block mb-1">Message</label>
                <textarea value={messageInput} onChange={e => setMessageInput(e.target.value)}
                  placeholder="Enter message..."
                  className="w-full bg-dark-900 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white font-mono h-24 resize-none focus:border-cyber-500/50 focus:outline-none" />
              </div>
              <button onClick={sendBroadcast}
                className="w-full py-2 bg-neon-green/20 text-neon-green rounded-lg hover:bg-neon-green/30 transition-all text-sm font-mono flex items-center justify-center gap-2">
                <Send className="w-4 h-4" /> Send Broadcast
              </button>
              <div className="border-t border-dark-600 pt-3 mt-3">
                <h4 className="text-[10px] font-mono text-gray-600 uppercase tracking-wider mb-2">Quick Commands</h4>
                <div className="space-y-1.5">
                  {['Emergency stop all agents', 'Restart failed tasks', 'Sync all sensors', 'Status report'].map(cmd => (
                    <button key={cmd}
                      onClick={() => { setMessageInput(cmd); setBroadcastTarget('all'); }}
                      className="w-full text-left text-[11px] font-mono px-3 py-1.5 rounded bg-dark-800 text-gray-400 hover:text-gray-200 hover:bg-dark-700 transition-all">
                      $ {cmd}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
