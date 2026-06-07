import { Card, Text, Group, Skeleton } from '@mantine/core';
import { IconArrowUp, IconArrowDown } from '@tabler/icons-react';

interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  trend?: 'up' | 'down' | 'neutral';
  trendValue?: string;
  icon?: React.ReactNode;
  loading?: boolean;
  color?: string;
}

export function MetricCard({ title, value, subtitle, trend, trendValue, icon, loading, color }: MetricCardProps) {
  if (loading) {
    return (
      <Card padding="lg" radius="md">
        <Skeleton height={14} width="60%" mb="sm" />
        <Skeleton height={28} width="40%" mb="xs" />
        <Skeleton height={12} width="80%" />
      </Card>
    );
  }

  return (
    <Card padding="lg" radius="md" className="animate-fade-in">
      <Group justify="space-between" mb="xs">
        <Text size="sm" c="dimmed" tt="uppercase" fw={600}>
          {title}
        </Text>
        {icon && (
          <div style={{ color: color || 'var(--accent)', opacity: 0.8 }}>
            {icon}
          </div>
        )}
      </Group>
      <Text
        size="xl"
        fw={700}
        style={{ color: color || 'var(--text-primary)' }}
      >
        {value}
      </Text>
      <Group gap="xs" mt="xs">
        {trend && trend !== 'neutral' && (
          <Group gap={4}>
            {trend === 'up' ? (
              <IconArrowUp size={14} color="var(--success)" />
            ) : (
              <IconArrowDown size={14} color="var(--error)" />
            )}
            <Text size="xs" c={trend === 'up' ? 'teal' : 'red'}>
              {trendValue}
            </Text>
          </Group>
        )}
        {subtitle && (
          <Text size="xs" c="dimmed">
            {subtitle}
          </Text>
        )}
      </Group>
    </Card>
  );
}
