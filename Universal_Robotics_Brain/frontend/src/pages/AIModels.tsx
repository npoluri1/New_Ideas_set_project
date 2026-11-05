import { useState } from 'react';
import { motion } from 'framer-motion';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LineChart, Line, RadarChart, PolarGrid, PolarAngleAxis, Radar } from 'recharts';
import { Brain, Zap, Cpu, Activity, Play, ArrowRight } from 'lucide-react';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

const modelData = [
  { name: 'Claude Opus 4.8', provider: 'Anthropic', tier: 'premium', pricing: '$5/$25', context: '1M', benchmarks: { swebench: 69.2, terminal: 74.6, osworld: 83.4 } },
  { name: 'Claude Sonnet 4.6', provider: 'Anthropic', tier: 'premium', pricing: '$3/$15', context: '1M', benchmarks: { swebench: 55, terminal: 62, osworld: 70 } },
  { name: 'Claude Haiku 4.5', provider: 'Anthropic', tier: 'premium', pricing: '$1/$5', context: '200K', benchmarks: { swebench: 40, terminal: 48, osworld: 55 } },
  { name: 'GPT-4 Turbo', provider: 'OpenAI', tier: 'premium', pricing: '$10/$30', context: '128K', benchmarks: { swebench: 52, terminal: 58, osworld: 65 } },
  { name: 'Phi-3 Mini 4K', provider: 'Microsoft', tier: 'free', pricing: 'Free', context: '4K', benchmarks: { swebench: 15, terminal: 20, osworld: 25 } },
  { name: 'Mixtral 8x7B', provider: 'Groq', tier: 'free-tier', pricing: 'Free', context: '32K', benchmarks: { swebench: 22, terminal: 28, osworld: 32 } },
  { name: 'Llama 3 70B', provider: 'Meta/Groq', tier: 'free-tier', pricing: 'Free', context: '8K', benchmarks: { swebench: 28, terminal: 35, osworld: 40 } },
];

const benchmarkComparison = [
  { name: 'SWE-bench', 'Opus 4.8': 69.2, 'Sonnet 4.6': 55, 'GPT-4': 52, 'Haiku 4.5': 40 },
  { name: 'Terminal', 'Opus 4.8': 74.6, 'Sonnet 4.6': 62, 'GPT-4': 58, 'Haiku 4.5': 48 },
  { name: 'OSWorld', 'Opus 4.8': 83.4, 'Sonnet 4.6': 70, 'GPT-4': 65, 'Haiku 4.5': 55 },
  { name: 'Mind2Web', 'Opus 4.8': 84, 'Sonnet 4.6': 72, 'GPT-4': 68, 'Haiku 4.5': 52 },
];

const radarBench = [
  { name: 'Reasoning', A: 95 }, { name: 'Coding', A: 92 }, { name: 'Math', A: 88 },
  { name: 'Vision', A: 85 }, { name: 'Agents', A: 90 }, { name: 'Speed', A: 75 },
];

export default function AIModels() {
  const [prompt, setPrompt] = useState('');
  const [effort, setEffort] = useState('high');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [activeModel, setActiveModel] = useState('opus-4-8');

  const execute = async () => {
    if (!prompt.trim()) return;
    setLoading(true);
    try {
      const res = await API.claudeComplete({ prompt, effort, fast_mode: false });
      setResult(res);
    } catch (e: any) { setResult({ error: e.message }); }
    setLoading(false);
  };

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">AI Models & Inference</h1>
        <p className="text-sm text-gray-500 mt-1">Claude Opus 4.8 ecosystem, benchmarks, and LLM gateway</p>
      </motion.div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {[
          { label: 'Active Model', value: 'Claude Opus 4.8', sub: 'Effort: high • Adaptive thinking', icon: <Brain className="w-5 h-5 text-neon-purple" /> },
          { label: 'Free Models Available', value: '4', sub: 'Phi-3, MiniLM, Florence-2, Mixtral', icon: <Cpu className="w-5 h-5 text-neon-green" /> },
          { label: 'Inference Latency', value: '42ms', sub: 'Avg response time (free tier)', icon: <Zap className="w-5 h-5 text-neon-blue" /> },
        ].map((m, i) => (
          <motion.div key={m.label} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.1 }} className="glass-panel p-5">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-lg bg-dark-600">{m.icon}</div>
              <div>
                <p className="text-xs text-gray-500 font-mono">{m.label}</p>
                <p className="text-lg font-bold text-white">{m.value}</p>
                <p className="text-[10px] text-gray-500 mt-0.5">{m.sub}</p>
              </div>
            </div>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Model Benchmarks Comparison</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={benchmarkComparison}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#6b7280' }} />
              <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="Opus 4.8" fill="#a855f7" radius={[2, 2, 0, 0]} />
              <Bar dataKey="Sonnet 4.6" fill="#00d4ff" radius={[2, 2, 0, 0]} />
              <Bar dataKey="GPT-4" fill="#00ff88" radius={[2, 2, 0, 0]} />
              <Bar dataKey="Haiku 4.5" fill="#ff8800" radius={[2, 2, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Opus 4.8 Capability Radar</h3>
          <ResponsiveContainer width="100%" height={300}>
            <RadarChart data={radarBench}>
              <PolarGrid stroke="#1c2640" />
              <PolarAngleAxis dataKey="name" tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <Radar name="Score" dataKey="A" stroke="#a855f7" fill="#a855f7" fillOpacity={0.2} strokeWidth={2} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-4">Model Registry</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-dark-500">
                <th className="text-left py-2 text-xs text-gray-500 font-mono">Model</th>
                <th className="text-left py-2 text-xs text-gray-500 font-mono">Provider</th>
                <th className="text-left py-2 text-xs text-gray-500 font-mono">Tier</th>
                <th className="text-left py-2 text-xs text-gray-500 font-mono">Pricing</th>
                <th className="text-left py-2 text-xs text-gray-500 font-mono">Context</th>
                <th className="text-left py-2 text-xs text-gray-500 font-mono">SWE-bench</th>
                <th className="text-left py-2 text-xs text-gray-500 font-mono">Actions</th>
              </tr>
            </thead>
            <tbody>
              {modelData.map((m) => (
                <tr key={m.name} className="border-b border-dark-700 hover:bg-dark-700/50">
                  <td className="py-3 font-medium text-white">{m.name}</td>
                  <td className="py-3 text-gray-400">{m.provider}</td>
                  <td className="py-3"><StatusBadge status={m.tier} size="sm" /></td>
                  <td className="py-3 font-mono text-xs text-gray-300">{m.pricing}</td>
                  <td className="py-3 font-mono text-xs text-gray-300">{m.context}</td>
                  <td className="py-3 font-mono text-xs text-cyber-400">{m.benchmarks.swebench}%</td>
                  <td className="py-3">
                    <button className="text-xs text-cyber-400 hover:text-cyber-300 flex items-center gap-1">
                      <Play className="w-3 h-3" /> Test
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
          <Activity className="w-4 h-4 text-neon-green" /> Claude Opus 4.8 Features
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {[
            { name: 'Adaptive Thinking', desc: 'Model decides per-turn whether to reason deeply', status: 'active' },
            { name: 'Effort Control', desc: 'low/medium/high/xhigh/max per-request thinking depth', status: 'active' },
            { name: 'Fast Mode', desc: '2.5x speed boost at $10/$50 per MTok', status: 'active' },
            { name: 'Dynamic Workflows', desc: 'Parallel subagent orchestration (Claude Code feature)', status: 'active' },
            { name: 'Mid-Conversation System', desc: 'System entries in messages array for active learning', status: 'active' },
            { name: 'Prompt Caching', desc: '1K+ token minimum for cached prompt pricing', status: 'active' },
            { name: 'Refusal Categories', desc: 'Structured refusal responses with categories', status: 'active' },
            { name: 'Mythos Preview', desc: 'Next tier above Opus — Project Glasswing', status: 'preview' },
          ].map((f) => (
            <div key={f.name} className="p-3 rounded-lg bg-dark-700/50 border border-dark-500/50">
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-semibold text-white">{f.name}</span>
                <StatusBadge status={f.status} size="sm" />
              </div>
              <p className="text-[10px] text-gray-500">{f.desc}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-4">Test Claude API</h3>
        <div className="flex gap-3 mb-3">
          <select value={effort} onChange={(e) => setEffort(e.target.value)} className="bg-dark-700 border border-dark-500 rounded-lg px-3 py-2 text-sm text-white">
            {['low', 'medium', 'high', 'xhigh', 'max'].map((e) => <option key={e} value={e}>{e}</option>)}
          </select>
          <input value={prompt} onChange={(e) => setPrompt(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && execute()} placeholder="Enter prompt for Claude Opus 4.8..." className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-4 py-2 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
          <button onClick={execute} disabled={loading} className="flex items-center gap-2 px-5 py-2 bg-gradient-to-r from-purple-600 to-cyber-600 hover:from-purple-500 hover:to-cyber-500 rounded-lg text-sm text-white disabled:opacity-50">
            <ArrowRight className="w-4 h-4" />{loading ? 'Thinking...' : 'Send'}
          </button>
        </div>
        {result && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="p-4 bg-dark-700 rounded-lg border border-dark-500">
            <div className="flex items-center gap-3 mb-2">
              <StatusBadge status={result.status === 'success' ? 'success' : 'error'} size="sm" />
              <span className="text-xs font-mono text-gray-500">Model: {result.model}</span>
              <span className="text-xs font-mono text-gray-500">Provider: {result.provider}</span>
              <span className="text-xs font-mono text-gray-500">Effort: {result.effort}</span>
            </div>
            <p className="text-sm text-gray-300 whitespace-pre-wrap">{result.completion || JSON.stringify(result, null, 2)}</p>
          </motion.div>
        )}
      </div>
    </div>
  );
}
