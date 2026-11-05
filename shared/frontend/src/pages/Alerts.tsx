import { useState, useEffect } from 'react';
import { Card, Text, Group, Title, Box, SimpleGrid, Badge, Alert, Button, Table, Switch, NumberInput, TextInput, Select, Modal, Skeleton, ActionIcon, Code } from '@mantine/core';
import { IconBell, IconAlertCircle, IconPlus, IconTrash, IconSettings, IconRefresh } from '@tabler/icons-react';
import { api } from '../api/client';

export default function Alerts() {
  const [configs, setConfigs] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [newAlert, setNewAlert] = useState({ name: '', metric: 'cpu', condition: 'gt', threshold: 90, severity: 'warning' });

  const fetchAlerts = async () => {
    try {
      setLoading(true);
      const [c, h] = await Promise.all([api.get<any>('/api/dashboard/alerts/config'), api.get<any>('/api/dashboard/alerts/history')]);
      setConfigs(c.alerts);
      setHistory(h.alerts);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchAlerts(); }, []);

  const createAlert = async () => {
    try {
      await api.post('/api/dashboard/alerts/config', newAlert);
      setShowCreate(false);
      setNewAlert({ name: '', metric: 'cpu', condition: 'gt', threshold: 90, severity: 'warning' });
      fetchAlerts();
    } catch (err) {
      console.error(err);
    }
  };

  const severityColors: Record<string, string> = { critical: 'red', warning: 'yellow', info: 'blue' };

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <div>
          <Title order={2} style={{ color: 'var(--text-primary)' }}>Alerts & Monitoring</Title>
          <Text size="sm" c="dimmed" mt={4}>Configure and monitor system alerts</Text>
        </div>
        <Group gap="xs">
          <Button variant="light" color="blue" leftSection={<IconRefresh size={14} />} onClick={fetchAlerts} loading={loading} size="sm">Refresh</Button>
          <Button variant="light" color="green" leftSection={<IconPlus size={14} />} onClick={() => setShowCreate(true)} size="sm">New Alert</Button>
        </Group>
      </Group>

      {error && <Alert icon={<IconAlertCircle size={16} />} color="red" mb="lg">{error}</Alert>}

      <SimpleGrid cols={{ base: 1, md: 2 }} mb="lg">
        <Card padding="lg" radius="md">
          <Text fw={600} size="sm" mb="md" style={{ color: 'var(--text-primary)' }}>Alert Configurations</Text>
          {loading ? <Skeleton height={200} /> : (
            <Table>
              <Table.Thead><Table.Tr><Table.Th>Name</Table.Th><Table.Th>Metric</Table.Th><Table.Th>Condition</Table.Th><Table.Th>Threshold</Table.Th><Table.Th>Severity</Table.Th><Table.Th>Status</Table.Th></Table.Tr></Table.Thead>
              <Table.Tbody>
                {configs.map((a: any) => (
                  <Table.Tr key={a.name}>
                    <Table.Td><Text size="sm" fw={500}>{a.name}</Text></Table.Td>
                    <Table.Td><Badge size="xs" color="gray">{a.metric}</Badge></Table.Td>
                    <Table.Td><Text size="sm">{a.condition === 'gt' ? '>' : '<'}</Text></Table.Td>
                    <Table.Td><Text size="sm">{a.threshold}</Text></Table.Td>
                    <Table.Td><Badge color={severityColors[a.severity]} size="sm">{a.severity}</Badge></Table.Td>
                    <Table.Td><Switch checked={a.enabled} size="xs" /></Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          )}
        </Card>
        <Card padding="lg" radius="md">
          <Text fw={600} size="sm" mb="md" style={{ color: 'var(--text-primary)' }}>Alert History</Text>
          {loading ? <Skeleton height={200} /> : history.length === 0 ? <Text c="dimmed" ta="center" py="xl">No alert history</Text> : (
            <Table>
              <Table.Thead><Table.Tr><Table.Th>Alert</Table.Th><Table.Th>Status</Table.Th><Table.Th>Time</Table.Th></Table.Tr></Table.Thead>
              <Table.Tbody>
                {history.map((h: any, i: number) => (
                  <Table.Tr key={i}>
                    <Table.Td><Text size="sm">{h.name || 'Alert triggered'}</Text></Table.Td>
                    <Table.Td><Badge color={h.status === 'triggered' ? 'red' : 'green'} size="sm">{h.status}</Badge></Table.Td>
                    <Table.Td><Text size="xs" c="dimmed">{new Date(h.timestamp || Date.now()).toLocaleString()}</Text></Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          )}
        </Card>
      </SimpleGrid>

      <Modal opened={showCreate} onClose={() => setShowCreate(false)} title="Create Alert" centered>
        <TextInput label="Name" value={newAlert.name} onChange={e => setNewAlert({ ...newAlert, name: e.currentTarget.value })} mb="sm" />
        <Select label="Metric" value={newAlert.metric} onChange={v => setNewAlert({ ...newAlert, metric: v || 'cpu' })} data={['cpu', 'memory', 'latency', 'errors', 'requests']} mb="sm" />
        <Select label="Condition" value={newAlert.condition} onChange={v => setNewAlert({ ...newAlert, condition: v || 'gt' })} data={[{ value: 'gt', label: 'Greater Than' }, { value: 'lt', label: 'Less Than' }]} mb="sm" />
        <NumberInput label="Threshold" value={newAlert.threshold} onChange={v => setNewAlert({ ...newAlert, threshold: Number(v) || 90 })} mb="sm" />
        <Select label="Severity" value={newAlert.severity} onChange={v => setNewAlert({ ...newAlert, severity: v || 'warning' })} data={['critical', 'warning', 'info']} mb="lg" />
        <Button fullWidth onClick={createAlert}>Create Alert</Button>
      </Modal>
    </Box>
  );
}
