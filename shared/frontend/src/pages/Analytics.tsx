import { useState, useEffect } from 'react';
import { Card, Text, Group, Title, Box, SimpleGrid, Skeleton, Alert, Badge, Table, Progress } from '@mantine/core';
import { IconChartLine, IconAlertCircle, IconTrendingUp, IconUsers, IconCoin, IconActivity } from '@tabler/icons-react';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Area, AreaChart } from 'recharts';
import { MetricCard } from '../components/MetricCard';
import { api } from '../api/client';

interface AnalyticsData {
  revenue_metrics: { mrr: number; arr: number; arpu: number; churn_rate: number; lifetime_value: number };
  usage_metrics: { daily_active_users: number; monthly_active_users: number; avg_session_duration: number; total_api_calls: number };
  growth_metrics: { user_growth_rate: number; project_growth_rate: number; agent_growth_rate: number };
}

export default function Analytics() {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [events, setEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        const [d, e] = await Promise.all([
          api.get<any>('/api/dashboard/analytics/dashboard'),
          api.get<any>('/api/dashboard/analytics/events'),
        ]);
        setData(d);
        setEvents(e.events);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed');
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (error) return <Box p="xl"><Alert icon={<IconAlertCircle size={16} />} title="Error" color="red">{error}</Alert></Box>;

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <div>
          <Title order={2} style={{ color: 'var(--text-primary)' }}>Analytics</Title>
          <Text size="sm" c="dimmed" mt={4}>Platform analytics, usage metrics, and growth tracking</Text>
        </div>
      </Group>

      <SimpleGrid cols={{ base: 1, sm: 2, md: 4 }} mb="lg">
        <MetricCard title="MRR" value={data ? `$${(data.revenue_metrics.mrr).toLocaleString()}` : '...'} icon={<IconCoin size={20} />} color="var(--success)" loading={loading} />
        <MetricCard title="ARR" value={data ? `$${(data.revenue_metrics.arr).toLocaleString()}` : '...'} icon={<IconTrendingUp size={20} />} color="var(--info)" loading={loading} />
        <MetricCard title="DAU" value={data ? data.usage_metrics.daily_active_users.toLocaleString() : '...'} icon={<IconUsers size={20} />} color="var(--accent)" loading={loading} />
        <MetricCard title="Churn Rate" value={data ? `${data.revenue_metrics.churn_rate}%` : '...'} icon={<IconActivity size={20} />} color={data && data.revenue_metrics.churn_rate > 2 ? 'var(--error)' : 'var(--success)'} loading={loading} />
      </SimpleGrid>

      <Card padding="lg" radius="md" mb="lg">
        <Group justify="space-between" mb="md">
          <Text fw={600} size="sm" style={{ color: 'var(--text-primary)' }}>Platform Activity (30 Days)</Text>
        </Group>
        {loading ? <Skeleton height={300} /> : events.length === 0 ? <Text c="dimmed" py="xl" ta="center">No data</Text> : (
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={events}>
              <defs>
                <linearGradient id="apiGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#60a5fa" stopOpacity={0.8}/><stop offset="95%" stopColor="#60a5fa" stopOpacity={0}/></linearGradient>
                <linearGradient id="userGrad" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#4ade80" stopOpacity={0.8}/><stop offset="95%" stopColor="#4ade80" stopOpacity={0}/></linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#64748b' }} />
              <YAxis tick={{ fontSize: 10, fill: '#64748b' }} />
              <Tooltip contentStyle={{ background: '#1a1a2e', border: '1px solid #2a2a4a', borderRadius: 8 }} />
              <Area type="monotone" dataKey="api_calls" stroke="#60a5fa" fill="url(#apiGrad)" name="API Calls" strokeWidth={2} />
              <Area type="monotone" dataKey="active_users" stroke="#4ade80" fill="url(#userGrad)" name="Active Users" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </Card>

      {data && (
        <SimpleGrid cols={{ base: 1, md: 3 }} mb="lg">
          <Card padding="lg" radius="md">
            <Text fw={600} size="sm" mb="md" style={{ color: 'var(--text-primary)' }}>Revenue Metrics</Text>
            <Table>
              <Table.Tbody>
                <Table.Tr><Table.Td>MRR</Table.Td><Table.Td><Text fw={600}>${data.revenue_metrics.mrr.toLocaleString()}</Text></Table.Td></Table.Tr>
                <Table.Tr><Table.Td>ARR</Table.Td><Table.Td><Text fw={600}>${data.revenue_metrics.arr.toLocaleString()}</Text></Table.Td></Table.Tr>
                <Table.Tr><Table.Td>ARPU</Table.Td><Table.Td><Text fw={600}>${data.revenue_metrics.arpu}</Text></Table.Td></Table.Tr>
                <Table.Tr><Table.Td>LTV</Table.Td><Table.Td><Text fw={600}>${data.revenue_metrics.lifetime_value.toLocaleString()}</Text></Table.Td></Table.Tr>
                <Table.Tr><Table.Td>Churn Rate</Table.Td><Table.Td><Text fw={600} c={data.revenue_metrics.churn_rate > 2 ? 'red' : 'green'}>{data.revenue_metrics.churn_rate}%</Text></Table.Td></Table.Tr>
              </Table.Tbody>
            </Table>
          </Card>
          <Card padding="lg" radius="md">
            <Text fw={600} size="sm" mb="md" style={{ color: 'var(--text-primary)' }}>Usage Metrics</Text>
            <Table>
              <Table.Tbody>
                <Table.Tr><Table.Td>Daily Active Users</Table.Td><Table.Td><Text fw={600}>{data.usage_metrics.daily_active_users.toLocaleString()}</Text></Table.Td></Table.Tr>
                <Table.Tr><Table.Td>Monthly Active Users</Table.Td><Table.Td><Text fw={600}>{data.usage_metrics.monthly_active_users.toLocaleString()}</Text></Table.Td></Table.Tr>
                <Table.Tr><Table.Td>Avg Session</Table.Td><Table.Td><Text fw={600}>{Math.floor(data.usage_metrics.avg_session_duration / 60)}m {data.usage_metrics.avg_session_duration % 60}s</Text></Table.Td></Table.Tr>
                <Table.Tr><Table.Td>Total API Calls</Table.Td><Table.Td><Text fw={600}>{data.usage_metrics.total_api_calls.toLocaleString()}</Text></Table.Td></Table.Tr>
              </Table.Tbody>
            </Table>
          </Card>
          <Card padding="lg" radius="md">
            <Text fw={600} size="sm" mb="md" style={{ color: 'var(--text-primary)' }}>Growth Metrics</Text>
            <Table>
              <Table.Tbody>
                <Table.Tr><Table.Td>User Growth</Table.Td><Table.Td><Badge color="green">{data.growth_metrics.user_growth_rate}%</Badge></Table.Td></Table.Tr>
                <Table.Tr><Table.Td>Project Growth</Table.Td><Table.Td><Badge color="blue">{data.growth_metrics.project_growth_rate}%</Badge></Table.Td></Table.Tr>
                <Table.Tr><Table.Td>Agent Growth</Table.Td><Table.Td><Badge color="violet">{data.growth_metrics.agent_growth_rate}%</Badge></Table.Td></Table.Tr>
              </Table.Tbody>
            </Table>
          </Card>
        </SimpleGrid>
      )}
    </Box>
  );
}
