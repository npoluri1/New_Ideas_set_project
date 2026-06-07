import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  SimpleGrid,
  Card,
  Text,
  Group,
  Title,
  Button,
  Box,
  Skeleton,
  Center,
  Alert,
} from '@mantine/core';
import {
  IconBrain,
  IconMessages,
  IconDatabase,
  IconRobot,
  IconChartLine,
  IconBell,
  IconMicroscope,
  IconRoute,
  IconAlertCircle,
  IconArrowRight,
} from '@tabler/icons-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { MetricCard } from '../components/MetricCard';
import { StatusBadge } from '../components/StatusBadge';
import { api } from '../api/client';
import type { TechnologyCategory, SystemMetrics } from '../types';

const categoryIcons: Record<string, React.ReactNode> = {
  'deep-learning': <IconBrain size={24} />,
  'llm': <IconMessages size={24} />,
  'vector-stores': <IconDatabase size={24} />,
  'agents': <IconRobot size={24} />,
  'mlops': <IconMicroscope size={24} />,
  'monitoring': <IconBell size={24} />,
  'inference': <IconChartLine size={24} />,
  'pipelines': <IconRoute size={24} />,
};

const categoryRoutes: Record<string, string> = {
  'deep-learning': '/deep-learning',
  'llm': '/llm',
  'vector-stores': '/vector-stores',
  'agents': '/agents',
  'mlops': '/mlops',
  'monitoring': '/monitoring',
  'inference': '/inference',
  'pipelines': '/pipelines',
};

export default function Dashboard() {
  const [categories, setCategories] = useState<TechnologyCategory[]>([]);
  const [metrics, setMetrics] = useState<SystemMetrics[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        setError(null);
        const [catRes, metRes] = await Promise.all([
          api.getTechnologyCategories(),
          api.getSystemMetrics(),
        ]);
        setCategories(catRes.categories);
        setMetrics(metRes.metrics);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load dashboard data');
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (error) {
    return (
      <Box p="xl">
        <Alert icon={<IconAlertCircle size={16} />} title="Error" color="red">
          {error}
        </Alert>
      </Box>
    );
  }

  const totalServices = categories.reduce((sum, c) => sum + c.count, 0);
  const healthyServices = categories.filter((c) => c.status === 'healthy').length;

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <div>
          <Title order={2} style={{ color: 'var(--text-primary)' }}>
            AI Stack Dashboard
          </Title>
          <Text size="sm" c="dimmed" mt={4}>
            Overview of all platform technologies and services
          </Text>
        </div>
        <Group gap="xs">
          <StatusBadge status={healthyServices === categories.length ? 'healthy' : 'degraded'} size="lg" />
          <Text size="sm" c="dimmed">
            {healthyServices}/{categories.length} healthy
          </Text>
        </Group>
      </Group>

      <SimpleGrid cols={{ base: 1, sm: 2, md: 4 }} mb="xl">
        <MetricCard
          title="Total Services"
          value={totalServices}
          icon={<IconChartLine size={20} />}
          color="var(--info)"
          loading={loading}
        />
        <MetricCard
          title="Categories"
          value={categories.length}
          icon={<IconBrain size={20} />}
          color="var(--accent)"
          loading={loading}
        />
        <MetricCard
          title="Health"
          value={healthyServices === categories.length ? '100%' : `${Math.round((healthyServices / categories.length) * 100)}%`}
          subtitle={`${healthyServices} healthy, ${categories.length - healthyServices} degraded`}
          trend={healthyServices === categories.length ? 'up' : 'down'}
          trendValue={healthyServices === categories.length ? 'All ok' : 'Issues detected'}
          loading={loading}
        />
        <MetricCard
          title="Uptime"
          value="99.9%"
          subtitle="Last 30 days"
          trend="up"
          trendValue="+0.1%"
          loading={loading}
        />
      </SimpleGrid>

      <Title order={3} mb="md" size="h4" style={{ color: 'var(--text-primary)' }}>
        Technology Categories
      </Title>
      <SimpleGrid cols={{ base: 1, sm: 2, md: 4 }} mb="xl">
        {loading
          ? Array.from({ length: 8 }).map((_, i) => (
              <Card key={i} padding="lg" radius="md">
                <Skeleton height={60} />
              </Card>
            ))
          : categories.map((cat) => (
              <Card
                key={cat.id}
                padding="lg"
                radius="md"
                className="animate-slide-in"
                style={{ cursor: 'pointer', transition: 'border-color 0.2s' }}
                onClick={() => navigate(categoryRoutes[cat.id] || '/')}
              >
                <Group justify="space-between" mb="sm">
                  <Box style={{ color: 'var(--accent)' }}>{categoryIcons[cat.id]}</Box>
                  <StatusBadge status={cat.status} />
                </Group>
                <Text fw={600} size="sm" style={{ color: 'var(--text-primary)' }}>
                  {cat.name}
                </Text>
                <Text size="xs" c="dimmed">
                  {cat.count} services
                </Text>
              </Card>
            ))}
      </SimpleGrid>

      <Card padding="lg" radius="md" mb="xl">
        <Group justify="space-between" mb="md">
          <Text fw={600} size="sm" style={{ color: 'var(--text-primary)' }}>
            System Metrics (Last 24h)
          </Text>
          {loading && <Skeleton height={20} width={100} />}
        </Group>
        {loading ? (
          <Skeleton height={300} />
        ) : metrics.length === 0 ? (
          <Center py="xl">
            <Text c="dimmed">No metrics data available</Text>
          </Center>
        ) : (
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={metrics}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="timestamp" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: 'var(--bg-surface)',
                  border: '1px solid var(--border)',
                  borderRadius: 8,
                }}
              />
              <Line type="monotone" dataKey="cpu" stroke="#e94560" name="CPU %" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="memory" stroke="#60a5fa" name="Memory %" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="requests" stroke="#4ade80" name="Requests/s" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        )}
      </Card>

      <SimpleGrid cols={{ base: 1, sm: 2, md: 4 }}>
        {[
          { label: 'Deep Learning', path: '/deep-learning', icon: <IconBrain size={18} /> },
          { label: 'LLM Playground', path: '/llm', icon: <IconMessages size={18} /> },
          { label: 'Vector Search', path: '/vector-stores', icon: <IconDatabase size={18} /> },
          { label: 'Inference', path: '/inference', icon: <IconChartLine size={18} /> },
        ].map((action) => (
          <Button
            key={action.path}
            variant="outline"
            color="gray"
            leftSection={action.icon}
            rightSection={<IconArrowRight size={14} />}
            onClick={() => navigate(action.path)}
            styles={{
              root: {
                borderColor: 'var(--border)',
                color: 'var(--text-primary)',
                '&:hover': {
                  backgroundColor: 'var(--bg-elevated)',
                  borderColor: 'var(--accent)',
                },
              },
            }}
          >
            {action.label}
          </Button>
        ))}
      </SimpleGrid>
    </Box>
  );
}
