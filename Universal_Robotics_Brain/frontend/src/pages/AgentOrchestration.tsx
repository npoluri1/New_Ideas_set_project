import { useState } from 'react';
import { motion } from 'framer-motion';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { Users, Zap, GitBranch, Play, RotateCcw, Brain, Send } from 'lucide-react';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

const agentPresets = [
  { label: 'Warehouse Navigation', query: 'Navigate warehouse autonomously and pick package from shelf B7', agents: ['navigator', 'planner', 'critic'], icon: <Users className="w-4 h-4" /> },
  { label: 'Quality Inspection', query: 'Inspect manufactured parts for surface defects using computer vision', agents: ['vision_agent', 'anomaly_detector', 'reporter'], icon: <Brain className="w-4 h-4" /> },
  { label: 'Assembly Optimization', query: 'Optimize assembly line throughput by reassigning robot tasks dynamically', agents: ['optimizer', 'scheduler', 'monitor'], icon: <Zap className="w-4 h-4" /> },
  { label: 'Emergency Response', query: 'Detect and respond to safety hazard in production floor zone C', agents: ['safety_agent', 'evacuation_planner', 'communication'], icon: <GitBranch className="w-4 h-4" /> },
  { label: 'Inventory Management', query: 'Scan inventory, detect discrepancies, and reorder low-stock items', agents: ['scanner', 'inventory_db', 'ordering'], icon: <Send className="w-4 h-4" /> },
  { label: 'Multi-Robot Patrol', query: 'Coordinate patrol routes across facility perimeter with overlapping coverage', agents: ['route_planner', 'coverage_monitor', 'alert_handler'], icon: <Users className="w-4 h-4" /> },
];

const workflowPresets = [
  { label: 'Fetch-Process-Store', objective: 'Fetch sensor data, process with AI, store results', subagents: 3 },
  { label: 'Detect-Act-Verify', objective: 'Detect anomaly, execute corrective action, verify resolution', subagents: 4 },
  { label: 'Plan-Execute-Monitor', objective: 'Plan robot trajectory, execute motion, monitor safety', subagents: 5 },
  { label: 'Scan-Analyze-Report', objective: 'Scan environment, analyze with vision AI, generate report', subagents: 4 },
];

export default function AgentOrchestration() {
  const [activePreset, setActivePreset] = useState<number | null>(null);
  const [multiResult, setMultiResult] = useState<any>(null);
  const [workflowResult, setWorkflowResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [customObjective, setCustomObjective] = useState('');
  const [customAgents, setCustomAgents] = useState('navigator,planner,critic');

  const runMultiAgent = async (preset?: typeof agentPresets[0]) => {
    const p = preset || agentPresets[activePreset ?? 0];
    if (!p) return;
    setLoading(true);
    try {
      const res = await API.multiAgent({ objective: p.query, agents: p.agents, coordination: 'hierarchical' });
      setMultiResult(res);
    } catch (e: any) { setMultiResult({ error: e.message }); }
    setLoading(false);
  };

  const runCustom = async () => {
    if (!customObjective.trim()) return;
    setLoading(true);
    try {
      const agents = customAgents.split(',').map(a => a.trim()).filter(Boolean);
      const res = await API.multiAgent({ objective: customObjective, agents, coordination: 'hierarchical' });
      setMultiResult(res);
    } catch (e: any) { setMultiResult({ error: e.message }); }
    setLoading(false);
  };

  const runWorkflow = async (preset: typeof workflowPresets[0]) => {
    setLoading(true);
    try {
      const res = await API.dynamicWorkflow({ objective: preset.objective, subagent_count: preset.subagents, effort: 'high' });
      setWorkflowResult(res);
    } catch (e: any) { setWorkflowResult({ error: e.message }); }
    setLoading(false);
  };

  const consensusData = Array.from({ length: 15 }, (_, i) => ({
    t: i, consensus: Math.min(0.99, 0.3 + i * 0.05 + Math.random() * 0.03), messages: Math.max(5, 50 - i * 3 + Math.random() * 10)
  }));

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">Agent Orchestration</h1>
        <p className="text-sm text-gray-500 mt-1">Multi-agent coordination, dynamic workflows, and consensus building</p>
      </motion.div>

      {/* Multi-Agent Presets */}
      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
          <Users className="w-4 h-4 text-neon-blue" /> Multi-Agent Scenarios
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 mb-4">
          {agentPresets.map((p, i) => (
            <button key={i} onClick={() => { setActivePreset(i); runMultiAgent(p); }} disabled={loading}
              className="text-left p-4 bg-dark-700 hover:bg-dark-600 border border-dark-500 hover:border-cyber-500/30 rounded-lg transition-all disabled:opacity-50">
              <div className="flex items-center gap-2 mb-2">
                <span className="text-cyber-400">{p.icon}</span>
                <span className="text-sm font-medium text-white">{p.label}</span>
              </div>
              <p className="text-xs text-gray-500 mb-2 line-clamp-2">{p.query}</p>
              <div className="flex flex-wrap gap-1">
                {p.agents.map(a => <span key={a} className="text-[10px] px-1.5 py-0.5 bg-dark-600 rounded text-neon-green font-mono">{a}</span>)}
              </div>
            </button>
          ))}
        </div>

        {/* Custom Input */}
        <div className="border-t border-dark-500 pt-4">
          <p className="text-xs text-gray-500 font-mono mb-2">CUSTOM OBJECTIVE</p>
          <div className="flex gap-2 mb-2">
            <input value={customObjective} onChange={(e) => setCustomObjective(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && runCustom()} placeholder="Describe multi-agent objective..." className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-4 py-2 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
            <button onClick={runCustom} disabled={loading} className="flex items-center gap-2 px-4 py-2 bg-cyber-600 hover:bg-cyber-500 rounded-lg text-sm text-white disabled:opacity-50">
              <Play className="w-4 h-4" /> Run
            </button>
          </div>
          <input value={customAgents} onChange={(e) => setCustomAgents(e.target.value)} placeholder="Agents (comma-separated): planner,executor,critic" className="w-full bg-dark-700 border border-dark-500 rounded-lg px-4 py-2 text-xs text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none font-mono" />
        </div>
      </div>

      {/* Dynamic Workflows */}
      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
          <GitBranch className="w-4 h-4 text-neon-purple" /> Dynamic Workflows (Claude-style Parallel Subagents)
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
          {workflowPresets.map((w, i) => (
            <button key={i} onClick={() => runWorkflow(w)} disabled={loading}
              className="text-left p-4 bg-dark-700 hover:bg-dark-600 border border-dark-500 hover:border-neon-purple/30 rounded-lg transition-all disabled:opacity-50">
              <span className="text-sm font-medium text-white">{w.label}</span>
              <p className="text-xs text-gray-500 mt-1">{w.objective}</p>
              <p className="text-[10px] text-neon-purple font-mono mt-2">{w.subagents} subagents</p>
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Consensus Building</h3>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={consensusData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="t" tick={{ fontSize: 10, fill: '#6b7280' }} />
              <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
              <Line type="monotone" dataKey="consensus" stroke="#a855f7" strokeWidth={2} dot={false} name="Consensus" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Agent Communication</h3>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={consensusData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="t" tick={{ fontSize: 10, fill: '#6b7280' }} />
              <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
              <Line type="monotone" dataKey="messages" stroke="#00ff88" strokeWidth={2} dot={false} name="Messages" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Multi-Agent Results */}
      {multiResult && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <StatusBadge status={multiResult.status} size="sm" />
            Multi-Agent Result
          </h3>
          {multiResult.agents && (
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-2 mb-3">
              {multiResult.agents.map((a: any, i: number) => (
                <div key={i} className="p-3 bg-dark-700 rounded border border-dark-500">
                  <p className="text-xs font-medium text-white">{a.name}</p>
                  <p className="text-[10px] text-gray-500">{a.role}</p>
                  <StatusBadge status={a.status} size="sm" />
                  <p className="text-[10px] text-gray-500 font-mono mt-1">{a.model}</p>
                </div>
              ))}
            </div>
          )}
          {multiResult.orchestrator_output && (
            <p className="text-xs text-gray-300 bg-dark-700 p-3 rounded">{multiResult.orchestrator_output}</p>
          )}
          <pre className="text-[10px] text-gray-500 font-mono mt-2 overflow-x-auto">{JSON.stringify(multiResult, null, 2).substring(0, 500)}</pre>
        </motion.div>
      )}

      {/* Workflow Results */}
      {workflowResult && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <StatusBadge status={workflowResult.status} size="sm" />
            Dynamic Workflow Result
          </h3>
          {workflowResult.subagents?.agents && (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2 mb-3">
              {workflowResult.subagents.agents.map((a: any) => (
                <div key={a.id} className="p-3 bg-dark-700 rounded border border-dark-500">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-mono text-neon-green">{a.id}</span>
                    <StatusBadge status={a.status} size="sm" />
                  </div>
                  <p className="text-[10px] text-gray-400">{a.task}</p>
                  <p className="text-[10px] text-gray-500 font-mono mt-1">{a.model}</p>
                </div>
              ))}
            </div>
          )}
          {workflowResult.plan && (
            <p className="text-xs text-gray-300 bg-dark-700 p-3 rounded">{workflowResult.plan}</p>
          )}
        </motion.div>
      )}
    </div>
  );
}
