import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  SimpleGrid, Card, Text, Group, Title, Button, Box, Skeleton, Alert,
  Badge, RingProgress, Tooltip, ActionIcon, Grid, Table, Progress,
} from '@mantine/core';
import {
  IconLayoutDashboard, IconCpu, IconChartLine, IconAlertCircle,
  IconRefresh, IconServer, IconUsers, IconActivity, IconDatabase,
  IconCoin, IconRocket, IconShield, IconBell, IconCheck,
  IconArrowUpRight, IconArrowDownRight, IconBug,
} from '@tabler/icons-react';
import { MetricCard } from '../components/MetricCard';
import { DomainDashboard } from '../components/DomainDashboard';
import { api } from '../api/client';

interface OverviewMetrics {
  total_projects: number; total_agents: number; total_workflows: number;
  total_tools: number; total_robots: number; total_models: { free: number; premium: number };
  total_deployments: number; active_alerts: number; total_tenants: number;
  categories: Record<string, number>; system_health: string; uptime: number;
}

interface RealtimeMetrics {
  cpu: number; memory: number; requests_per_sec: number;
  latency_ms: number; error_rate: number; active_users: number;
  queue_depth: number; throughput_mbps: number;
}

export default function EnterpriseDashboard() {
  const [overview, setOverview] = useState<OverviewMetrics | null>(null);
  const [realtime, setRealtime] = useState<RealtimeMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [projectName, setProjectName] = useState('');
  const navigate = useNavigate();

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      const [ov, rt, info] = await Promise.all([
        api.get<any>('/api/dashboard/metrics/overview'),
        api.get<any>('/api/dashboard/metrics/realtime'),
        api.get<{ project_name: string }>('/api/dashboard/info').catch(() => null),
      ]);
      setOverview(ov);
      setRealtime(rt);
      if (info?.project_name) setProjectName(info.project_name);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchData(); const i = setInterval(fetchData, 15000); return () => clearInterval(i); }, [fetchData]);

  if (error) return <Box p="xl"><Alert icon={<IconAlertCircle size={16} />} title="Error" color="red">{error}<Button mt="md" variant="light" onClick={fetchData}>Retry</Button></Alert></Box>;

  const healthColor = overview?.system_health === 'healthy' ? 'green' : overview?.system_health === 'degraded' ? 'yellow' : 'red';

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <div>
          <Group gap="sm">
            <Title order={2} style={{ color: 'var(--text-primary)' }}>Enterprise Dashboard</Title>
            <Badge color={healthColor} size="lg" variant="dot">{overview?.system_health || 'loading'}</Badge>
          </Group>
          <Text size="sm" c="dimmed" mt={4}>Real-time platform overview · {overview?.uptime || '...'}% uptime</Text>
        </div>
        <Group gap="xs">
          <Button variant="light" color="blue" leftSection={<IconRefresh size={14} />} onClick={fetchData} loading={loading} size="sm">Refresh</Button>
          <Button variant="light" color="gray" leftSection={<IconLayoutDashboard size={14} />} onClick={() => navigate('/deployments')} size="sm">Deployments</Button>
        </Group>
      </Group>

      <SimpleGrid cols={{ base: 2, sm: 4, md: 8 }} mb="lg">
        {loading ? Array.from({ length: 8 }).map((_, i) => (<Card key={i} padding="sm" radius="md"><Skeleton height={60} /></Card>)) : (
          <>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: 'linear-gradient(135deg,#16213e,#1a1a2e)' }}>
              <Text size="28px" fw={700} c="blue">{overview?.total_projects || 0}</Text>
              <Text size="xs" c="dimmed">Projects</Text>
            </Card>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: 'linear-gradient(135deg,#1a2e1a,#16213e)' }}>
              <Text size="28px" fw={700} c="green">{overview?.total_agents || 0}</Text>
              <Text size="xs" c="dimmed">AI Agents</Text>
            </Card>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: 'linear-gradient(135deg,#2d1b2e,#1a1a2e)' }}>
              <Text size="28px" fw={700} c="pink">{overview?.total_tools || 0}</Text>
              <Text size="xs" c="dimmed">MCP Tools</Text>
            </Card>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: 'linear-gradient(135deg,#1e3a1e,#16213e)' }}>
              <Text size="28px" fw={700} c="teal">{overview?.total_workflows || 0}</Text>
              <Text size="xs" c="dimmed">Workflows</Text>
            </Card>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: 'linear-gradient(135deg,#1e1a3a,#1a1a2e)' }}>
              <Text size="28px" fw={700} c="violet">{overview?.total_robots || 0}</Text>
              <Text size="xs" c="dimmed">Robots</Text>
            </Card>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: 'linear-gradient(135deg,#1a3a3a,#16213e)' }}>
              <Text size="28px" fw={700} c="cyan">{(overview?.total_models?.free || 0) + (overview?.total_models?.premium || 0)}</Text>
              <Text size="xs" c="dimmed">AI Models</Text>
            </Card>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: 'linear-gradient(135deg,#3a1a1a,#1a1a2e)' }}>
              <Text size="28px" fw={700} c="red">{overview?.active_alerts || 0}</Text>
              <Text size="xs" c="dimmed">Active Alerts</Text>
            </Card>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: 'linear-gradient(135deg,#2e2e1a,#16213e)' }}>
              <Text size="28px" fw={700} c="yellow">{overview?.total_deployments || 0}</Text>
              <Text size="xs" c="dimmed">Deployments</Text>
            </Card>
          </>
        )}
      </SimpleGrid>

      {projectName && <DomainDashboard projectName={projectName} />}

      <Grid mb="lg">
        <Grid.Col span={{ base: 12, md: 8 }}>
          <Card padding="lg" radius="md">
            <Group justify="space-between" mb="md">
              <Text fw={600} size="sm" style={{ color: 'var(--text-primary)' }}>Real-Time System Metrics</Text>
              {realtime && <Badge size="sm" color="green" variant="dot">Live</Badge>}
            </Group>
            {loading ? <Skeleton height={200} /> : (
              <SimpleGrid cols={{ base: 1, sm: 2, md: 4 }}>
                <Box>
                  <Group gap="xs" mb="xs"><IconCpu size={16} color="#60a5fa" /><Text size="sm">CPU</Text></Group>
                  <Text size="32px" fw={700} c="blue">{realtime?.cpu?.toFixed(1) || '0'}%</Text>
                  <Progress value={realtime?.cpu || 0} color={realtime && realtime.cpu > 80 ? 'red' : 'blue'} size="sm" mt="xs" />
                </Box>
                <Box>
                  <Group gap="xs" mb="xs"><IconDatabase size={16} color="#4ade80" /><Text size="sm">Memory</Text></Group>
                  <Text size="32px" fw={700} c="green">{realtime?.memory?.toFixed(1) || '0'}%</Text>
                  <Progress value={realtime?.memory || 0} color={realtime && realtime.memory > 80 ? 'red' : 'green'} size="sm" mt="xs" />
                </Box>
                <Box>
                  <Group gap="xs" mb="xs"><IconActivity size={16} color="#e94560" /><Text size="sm">Requests/s</Text></Group>
                  <Text size="32px" fw={700} c="pink">{realtime?.requests_per_sec?.toFixed(0) || '0'}</Text>
                  <Progress value={Math.min((realtime?.requests_per_sec || 0) / 25, 100)} color="pink" size="sm" mt="xs" />
                </Box>
                <Box>
                  <Group gap="xs" mb="xs"><IconChartLine size={16} color="#fbbf24" /><Text size="sm">Latency</Text></Group>
                  <Text size="32px" fw={700} c="yellow">{realtime?.latency_ms?.toFixed(0) || '0'}ms</Text>
                  <Progress value={Math.min((realtime?.latency_ms || 0) / 8, 100)} color={realtime && realtime.latency_ms > 300 ? 'red' : 'yellow'} size="sm" mt="xs" />
                </Box>
              </SimpleGrid>
            )}
            <Group gap="xl" mt="lg">
              <Box><Text size="xs" c="dimmed">Active Users</Text><Text fw={600}>{realtime?.active_users || 0}</Text></Box>
              <Box><Text size="xs" c="dimmed">Error Rate</Text><Text fw={600} c={realtime && realtime.error_rate > 5 ? 'red' : 'green'}>{realtime?.error_rate?.toFixed(2) || '0'}%</Text></Box>
              <Box><Text size="xs" c="dimmed">Throughput</Text><Text fw={600}>{realtime?.throughput_mbps?.toFixed(0) || '0'} Mbps</Text></Box>
              <Box><Text size="xs" c="dimmed">Queue Depth</Text><Text fw={600}>{realtime?.queue_depth || 0}</Text></Box>
            </Group>
          </Card>
        </Grid.Col>
        <Grid.Col span={{ base: 12, md: 4 }}>
          <Card padding="lg" radius="md">
            <Text fw={600} size="sm" mb="md" style={{ color: 'var(--text-primary)' }}>Quick Actions</Text>
            <Stack gap="sm">
              {[
                { label: 'View All Projects', path: '/platform', icon: IconLayoutDashboard, color: 'blue' },
                { label: 'Deployments', path: '/deployments', icon: IconRocket, color: 'green' },
                { label: 'CI/CD Pipelines', path: '/pipelines', icon: IconActivity, color: 'cyan' },
                { label: 'Alerts & Monitoring', path: '/alerts', icon: IconBell, color: 'red' },
                { label: 'Audit Trail', path: '/audit', icon: IconShield, color: 'violet' },
                { label: 'Analytics', path: '/analytics', icon: IconChartLine, color: 'yellow' },
                { label: 'System Logs', path: '/logs', icon: IconBug, color: 'orange' },
                { label: 'Tenant Settings', path: '/tenants', icon: IconUsers, color: 'gray' },
              ].map(action => (
                <Button key={action.path} variant="light" color={action.color} leftSection={<action.icon size={16} />} onClick={() => navigate(action.path)} size="sm" fullWidth justify="start">
                  {action.label}
                </Button>
              ))}
            </Stack>
          </Card>
        </Grid.Col>
      </Grid>

      <Card padding="lg" radius="md">
        <Group justify="space-between" mb="md">
          <Text fw={600} size="sm" style={{ color: 'var(--text-primary)' }}>Project Categories</Text>
        </Group>
        <SimpleGrid cols={{ base: 2, sm: 3, md: 5, lg: 7 }}>
          {overview && Object.entries(overview.categories).map(([cat, count]) => (
            <Box key={cat} p="sm" style={{ textAlign: 'center', background: '#0a0a1a', borderRadius: 8, border: '1px solid #1e293b', cursor: 'pointer' }}
                 onClick={() => navigate(`/platform?category=${cat}`)}>
              <Badge color="gray" size="sm">{cat.replace('_', ' ').toUpperCase()}</Badge>
              <Text size="24px" fw={700} mt={4}>{count as number}</Text>
              <Text size="xs" c="dimmed">projects</Text>
            </Box>
          ))}
        </SimpleGrid>
      </Card>
    </Box>
  );
}

function Stack({ children, gap }: { children: React.ReactNode; gap: string }) {
  return <Box style={{ display: 'flex', flexDirection: 'column', gap }}>{children}</Box>;
}
