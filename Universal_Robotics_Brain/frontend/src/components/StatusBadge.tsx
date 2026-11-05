interface Props {
  status: string;
  size?: 'sm' | 'md' | 'lg';
}

const colors: Record<string, string> = {
  active: 'bg-neon-green/20 text-neon-green border-neon-green/30',
  healthy: 'bg-neon-green/20 text-neon-green border-neon-green/30',
  completed: 'bg-neon-green/20 text-neon-green border-neon-green/30',
  success: 'bg-neon-green/20 text-neon-green border-neon-green/30',
  running: 'bg-neon-blue/20 text-neon-blue border-neon-blue/30',
  idle: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
  warning: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
  error: 'bg-neon-pink/20 text-neon-pink border-neon-pink/30',
  degraded: 'bg-neon-orange/20 text-neon-orange border-neon-orange/30',
  preview: 'bg-neon-purple/20 text-neon-purple border-neon-purple/30',
};

const sizes = {
  sm: 'text-[10px] px-1.5 py-0.5',
  md: 'text-xs px-2 py-1',
  lg: 'text-sm px-3 py-1.5',
};

export default function StatusBadge({ status, size = 'md' }: Props) {
  return (
    <span className={`inline-flex items-center rounded-full border font-mono font-medium ${colors[status] || colors.idle} ${sizes[size]}`}>
      <span className={`w-1.5 h-1.5 rounded-full mr-1.5 ${status === 'active' || status === 'running' || status === 'healthy' ? 'animate-pulse' : ''} bg-current`} />
      {status}
    </span>
  );
}
