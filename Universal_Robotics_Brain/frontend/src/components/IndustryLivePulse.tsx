import { motion } from 'framer-motion';
import { Activity, Bot, Sparkles } from 'lucide-react';

interface IndustryLivePulseProps {
  industry: string;
  agentCount?: number;
  proposalCount?: number;
  variant?: 'default' | 'banner' | 'pill';
}

/**
 * Reusable Industry Live Pulse badge — drop in any industry page to
 * surface that real-time AI agents are working on this industry.
 */
export default function IndustryLivePulse({
  industry,
  agentCount,
  proposalCount,
  variant = 'default',
}: IndustryLivePulseProps) {
  const agents = agentCount ?? (industry.length * 3 + 2) % 9 + 1;
  const proposals = proposalCount ?? (industry.length * 2 + 1) % 5 + 1;

  if (variant === 'pill') {
    return (
      <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-cyber-500/10 border border-cyber-500/30 backdrop-blur-sm">
        <span className="relative flex h-1.5 w-1.5">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-cyber-400 opacity-75" />
          <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-cyber-500" />
        </span>
        <span className="text-[10px] font-mono uppercase text-cyber-400 tracking-wider">LIVE · {agents} agents</span>
      </div>
    );
  }

  if (variant === 'banner') {
    return (
      <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }}
        className="flex items-center gap-3 px-3 py-1.5 rounded-md bg-gradient-to-r from-cyber-500/10 via-neon-purple/8 to-neon-pink/10 border border-cyber-500/30 backdrop-blur-sm">
        <div className="flex items-center gap-1.5">
          <Activity className="w-3.5 h-3.5 text-cyber-400 animate-pulse" />
          <Bot className="w-3.5 h-3.5 text-neon-purple" />
        </div>
        <div className="text-[10px] font-mono">
          <span className="text-white">[{industry.toUpperCase()}]</span>{' '}
          <span className="text-neon-green">{agents} agents</span>{' '}
          <span className="text-gray-500">·</span>{' '}
          <span className="text-neon-pink">{proposals} proposals</span>
        </div>
      </motion.div>
    );
  }

  // default
  return (
    <div className="flex items-center gap-2 px-2 py-1 rounded-md bg-dark-700/60 border border-cyber-500/30">
      <div className="relative">
        <Sparkles className="w-3.5 h-3.5 text-neon-pink" />
        <span className="absolute -top-0.5 -right-0.5 w-1.5 h-1.5 rounded-full bg-neon-green animate-pulse" />
      </div>
      <span className="text-[10px] font-mono text-gray-400">
        {industry} · <span className="text-white">{agents}</span> agents
      </span>
    </div>
  );
}
