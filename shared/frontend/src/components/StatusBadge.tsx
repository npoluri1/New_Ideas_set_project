import { Badge } from '@mantine/core';

interface StatusBadgeProps {
  status: 'healthy' | 'degraded' | 'down' | 'active' | 'inactive' | 'error' | 'online' | 'offline' | 'rate_limited' | 'running' | 'completed' | 'failed' | 'stopped' | 'pending' | 'ok' | 'unknown' | 'warning' | 'connected' | 'disconnected' | 'registered' | 'validated' | 'deployed' | 'archived' | 'idle' | 'pass' | 'fail' | 'triggered' | 'skipped';
  size?: 'sm' | 'md' | 'lg';
}

const statusColors: Record<string, string> = {
  healthy: 'green',
  active: 'green',
  online: 'green',
  connected: 'green',
  running: 'blue',
  completed: 'green',
  ok: 'green',
  pass: 'green',
  deployed: 'green',
  registered: 'cyan',
  validated: 'teal',
  degraded: 'yellow',
  warning: 'yellow',
  idle: 'gray',
  pending: 'gray',
  inactive: 'gray',
  offline: 'gray',
  disconnected: 'gray',
  archived: 'gray',
  unknown: 'gray',
  down: 'red',
  error: 'red',
  failed: 'red',
  stopped: 'red',
  rate_limited: 'orange',
  triggered: 'orange',
  skipped: 'gray',
};

export function StatusBadge({ status, size = 'sm' }: StatusBadgeProps) {
  const color = statusColors[status] || 'gray';

  return (
    <Badge
      color={color}
      size={size}
      variant="dot"
      styles={{
        root: {
          textTransform: 'none',
          fontWeight: 500,
        },
      }}
    >
      {status}
    </Badge>
  );
}
