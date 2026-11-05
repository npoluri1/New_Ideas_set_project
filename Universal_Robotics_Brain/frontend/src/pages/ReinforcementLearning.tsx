import { useState } from 'react';
import { motion } from 'framer-motion';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { Brain, Play, TrendingUp, Target, Gamepad2 } from 'lucide-react';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

const rlPresets = [
  { label: 'Warehouse Nav', env: 'warehouse_navigation', algo: 'PPO', episodes: 100, desc: 'Navigate warehouse shelves autonomously' },
  { label: 'Arm Control', env: 'robotic_arm_pick', algo: 'PPO', episodes: 200, desc: 'Learn to pick objects with 6-DOF arm' },
  { label: 'Path Finding', env: 'grid_pathfinding', algo: 'DQN', episodes: 150, desc: 'Find optimal path through maze' },
  { label: 'Balance Task', env: 'cartpole_balance', algo: 'PPO', episodes: 300, desc: 'Balance pole on cart' },
  { label: 'Swarm Control', env: 'multi_robot_swarm', algo: 'SAC', episodes: 250, desc: 'Coordinate multi-agent movement' },
  { label: 'Assembly Opt.', env: 'assembly_optimization', algo: 'DQN', episodes: 180, desc: 'Optimize assembly sequence timing' },
];

export default function ReinforcementLearning() {
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const train = async (preset: typeof rlPresets[0]) => {
    setLoading(true);
    try {
      const res = await API.rlTrain({ environment: preset.env, algorithm: preset.algo, episodes: preset.episodes });
      setResult(res);
    } catch (e: any) { setResult({ error: e.message }); }
    setLoading(false);
  };

  const rewardCurve = result?.training?.reward_curve || Array.from({ length: 50 }, (_, i) => +(Math.random() * 5 + i * 0.1).toFixed(2));

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">Reinforcement Learning</h1>
        <p className="text-sm text-gray-500 mt-1">PPO, DQN, SAC training with reward curves and convergence tracking</p>
      </motion.div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
          <Brain className="w-4 h-4 text-neon-purple" /> Training Scenarios
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {rlPresets.map((p) => (
            <button key={p.label} onClick={() => train(p)} disabled={loading}
              className="text-left p-4 bg-dark-700 hover:bg-dark-600 border border-dark-500 hover:border-neon-purple/30 rounded-lg transition-all disabled:opacity-50">
              <div className="flex items-center justify-between mb-1">
                <span className="text-sm font-medium text-white">{p.label}</span>
                <StatusBadge status={p.algo === 'PPO' ? 'active' : p.algo === 'DQN' ? 'running' : 'idle'} size="sm" />
              </div>
              <p className="text-xs text-gray-500 mb-2">{p.desc}</p>
              <div className="flex gap-2 text-[10px] font-mono text-gray-500">
                <span>{p.env}</span>
                <span className="ml-auto">{p.episodes} ep</span>
              </div>
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-neon-green" /> Reward Curve
          </h3>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={rewardCurve.map((r: number, i: number) => ({ t: i, reward: r }))}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="t" tick={{ fontSize: 10, fill: '#6b7280' }} label={{ value: 'Episode', position: 'insideBottom', offset: -5, fill: '#6b7280', fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} label={{ value: 'Reward', angle: -90, position: 'insideLeft', fill: '#6b7280', fontSize: 10 }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
              <Line type="monotone" dataKey="reward" stroke="#00ff88" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {result?.training && (
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-4">Training Results</h3>
            <div className="grid grid-cols-2 gap-3 mb-4">
              <div className="p-3 bg-dark-700 rounded"><p className="text-[10px] text-gray-500">Algorithm</p><p className="text-lg font-bold text-neon-purple">{result.algorithm}</p></div>
              <div className="p-3 bg-dark-700 rounded"><p className="text-[10px] text-gray-500">Environment</p><p className="text-sm font-bold text-cyber-400">{result.environment}</p></div>
              <div className="p-3 bg-dark-700 rounded"><p className="text-[10px] text-gray-500">Episodes</p><p className="text-lg font-bold text-white">{result.training.episodes}</p></div>
              <div className="p-3 bg-dark-700 rounded"><p className="text-[10px] text-gray-500">Avg Reward</p><p className="text-lg font-bold text-neon-green">{result.training.avg_reward}</p></div>
            </div>
            <div className="flex items-center gap-2 mb-3">
              <span className="text-xs text-gray-500">Converged:</span>
              <StatusBadge status={result.training.converged ? 'success' : 'warning'} size="sm" />
            </div>
            {result.frameworks && <p className="text-[10px] text-gray-500">Frameworks: {result.frameworks.join(', ')}</p>}
          </div>
        )}
      </div>
    </div>
  );
}
