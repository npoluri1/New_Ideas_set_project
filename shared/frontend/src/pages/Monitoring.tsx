import { useState, useEffect } from 'react';
import {
  Tabs,
  Card,
  Text,
  Group,
  Title,
  Button,
  Box,
  SimpleGrid,
  Badge,
  Loader,
  Alert,
  Center,
  Table,
  ScrollArea,
} from '@mantine/core';
import {
  IconBell,
  IconAlertCircle,
  IconChartLine,
  IconWaveSine,
  IconSearch,
} from '@tabler/icons-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { StatusBadge } from '../components/StatusBadge';
import { MetricCard } from '../components/MetricCard';
import { api } from '../api/client';
import type { Alert as AlertType, TraceSpan, DriftMetric } from '../types';

export default function Monitoring() {
  const [activeTab, setActiveTab] = useState<string | null>('dashboard');
  const [alerts, setAlerts] = useState<AlertType[]>([]);
  const [traces, setTraces] = useState<TraceSpan[]>([]);
  const [drift, setDrift] = useState<DriftMetric[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        const [alertRes, traceRes, driftRes] = await Promise.all([
          api.getAlerts(),
          api.getTraces(),
          api.getDriftMetrics(),
        ]);
        setAlerts(alertRes.alerts);
        setTraces(traceRes.traces);
        setDrift(driftRes.metrics);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load monitoring data');
      } finally {
        setLoading(false);
      }
    };
    fetchData();
    const interval = setInterval(fetchData, 15000);
    return () => clearInterval(interval);
  }, []);

  const chartData = Array.from({ length: 24 }, (_, i) => ({
    time: `${i}:00`,
    requests: Math.floor(Math.random() * 1000) + 100,
    errors: Math.floor(Math.random() * 20),
    latency: Math.floor(Math.random() * 200) + 50,
  }));

  if (error) {
    return (
      <Box p="md">
        <Alert icon={<IconAlertCircle size={16} />} title="Error" color="red">{error}</Alert>
      </Box>
    );
  }

  const triggeredAlerts = alerts.filter((a) => a.status === 'triggered').length;
  const failedTraces = traces.filter((t) => t.status === 'error').length;
  const failedDrift = drift.filter((d) => d.status === 'fail').length;

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <div>
          <Title order={2} style={{ color: 'var(--text-primary)' }}>Monitoring</Title>
          <Text size="sm" c="dimmed" mt={4}>System observability, tracing, and alerting</Text>
        </div>
      </Group>

      <SimpleGrid cols={{ base: 1, sm: 2, md: 4 }} mb="xl">
        <MetricCard title="Active Alerts" value={triggeredAlerts} loading={loading} color="var(--error)" />
        <MetricCard title="Failed Traces" value={failedTraces} loading={loading} color="var(--warning)" />
        <MetricCard title="Drift Failures" value={failedDrift} loading={loading} color="var(--error)" />
        <MetricCard title="Total Traces" value={traces.length} loading={loading} />
      </SimpleGrid>

      <Tabs value={activeTab} onChange={setActiveTab}>
        <Tabs.List mb="md">
          <Tabs.Tab value="dashboard" leftSection={<IconChartLine size={16} />}>Dashboard</Tabs.Tab>
          <Tabs.Tab value="traces" leftSection={<IconSearch size={16} />}>Traces</Tabs.Tab>
          <Tabs.Tab value="alerts" leftSection={<IconBell size={16} />}>Alerts</Tabs.Tab>
          <Tabs.Tab value="drift" leftSection={<IconWaveSine size={16} />}>Drift</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="dashboard">
          <Card padding="lg" radius="md" mb="md">
            <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
              Request Rate
            </Title>
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'var(--bg-surface)',
                    border: '1px solid var(--border)',
                    borderRadius: 8,
                  }}
                />
                <Line type="monotone" dataKey="requests" stroke="#4ade80" name="Requests" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="errors" stroke="#ef4444" name="Errors" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </Card>
          <Card padding="lg" radius="md">
            <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
              Latency (p95)
            </Title>
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'var(--bg-surface)',
                    border: '1px solid var(--border)',
                    borderRadius: 8,
                  }}
                />
                <Line type="monotone" dataKey="latency" stroke="#60a5fa" name="Latency (ms)" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </Card>
        </Tabs.Panel>

        <Tabs.Panel value="traces">
          {loading ? (
            <Center py="xl"><Loader /></Center>
          ) : traces.length === 0 ? (
            <Center py="xl"><Text c="dimmed">No traces available</Text></Center>
          ) : (
            <Card padding="lg" radius="md">
              <ScrollArea>
                <Table>
                  <Table.Thead>
                    <Table.Tr>
                      <Table.Th>Trace ID</Table.Th>
                      <Table.Th>Service</Table.Th>
                      <Table.Th>Duration</Table.Th>
                      <Table.Th>Status</Table.Th>
                      <Table.Th>Time</Table.Th>
                    </Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    {traces.map((t) => (
                      <Table.Tr key={t.id}>
                        <Table.Td>
                          <Text size="xs" style={{ fontFamily: 'monospace' }}>
                            {t.traceId.slice(0, 12)}...
                          </Text>
                        </Table.Td>
                        <Table.Td><Badge variant="outline" size="sm">{t.service}</Badge></Table.Td>
                        <Table.Td>
                          <Text size="sm" fw={t.duration > 200 ? 700 : 400}>
                            {t.duration}ms
                          </Text>
                        </Table.Td>
                        <Table.Td><StatusBadge status={t.status === 'ok' ? 'pass' : 'error'} /></Table.Td>
                        <Table.Td>
                          <Text size="xs" c="dimmed">
                            {new Date(t.startTime).toLocaleTimeString()}
                          </Text>
                        </Table.Td>
                      </Table.Tr>
                    ))}
                  </Table.Tbody>
                </Table>
              </ScrollArea>
            </Card>
          )}
        </Tabs.Panel>

        <Tabs.Panel value="alerts">
          {loading ? (
            <Center py="xl"><Loader /></Center>
          ) : alerts.length === 0 ? (
            <Center py="xl"><Text c="dimmed">No alerts configured</Text></Center>
          ) : (
            <SimpleGrid cols={{ base: 1, md: 2 }}>
              {alerts.map((a) => (
                <Card key={a.id} padding="lg" radius="md">
                  <Group justify="space-between" mb="sm">
                    <Group gap="sm">
                      <IconBell
                        size={18}
                        color={
                          a.severity === 'critical'
                            ? 'var(--error)'
                            : a.severity === 'warning'
                              ? 'var(--warning)'
                              : 'var(--info)'
                        }
                      />
                      <div>
                        <Text fw={600} size="sm">{a.name}</Text>
                        <Text size="xs" c="dimmed">{a.metric} {a.condition} {a.threshold}</Text>
                      </div>
                    </Group>
                    <StatusBadge
                      status={a.status === 'triggered' ? 'triggered' : a.status as 'ok' | 'unknown'}
                    />
                  </Group>
                  <Badge
                    color={
                      a.severity === 'critical'
                        ? 'red'
                        : a.severity === 'warning'
                          ? 'yellow'
                          : 'blue'
                    }
                    size="sm"
                    variant="light"
                  >
                    {a.severity}
                  </Badge>
                </Card>
              ))}
            </SimpleGrid>
          )}
        </Tabs.Panel>

        <Tabs.Panel value="drift">
          {loading ? (
            <Center py="xl"><Loader /></Center>
          ) : drift.length === 0 ? (
            <Center py="xl"><Text c="dimmed">No drift metrics available</Text></Center>
          ) : (
            <SimpleGrid cols={{ base: 1, md: 2, lg: 3 }}>
              {drift.map((d) => (
                <Card key={d.name} padding="lg" radius="md">
                  <Group justify="space-between" mb="sm">
                    <Text fw={600} size="sm">{d.name}</Text>
                    <StatusBadge status={d.status} />
                  </Group>
                  <Group justify="space-between" mb="xs">
                    <Text size="xs" c="dimmed">Value</Text>
                    <Text size="sm" fw={500}>{d.value.toFixed(4)}</Text>
                  </Group>
                  <Group justify="space-between">
                    <Text size="xs" c="dimmed">Threshold</Text>
                    <Text size="sm" fw={500}>{d.threshold.toFixed(4)}</Text>
                  </Group>
                  <Text size="xs" c="dimmed" mt="xs">
                    {new Date(d.timestamp).toLocaleString()}
                  </Text>
                </Card>
              ))}
            </SimpleGrid>
          )}
        </Tabs.Panel>
      </Tabs>
    </Box>
  );
}
