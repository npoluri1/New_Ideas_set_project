import { useState, useEffect } from 'react';
import { Card, Text, Group, Title, Box, Table, Badge, Alert, Button, TextInput, Select, Modal, Skeleton, Timeline, Code, ActionIcon, Tooltip as MantineTooltip } from '@mantine/core';
import { IconRocket, IconAlertCircle, IconPlus, IconRefresh, IconArrowBackUp, IconArrowRight } from '@tabler/icons-react';
import { api } from '../api/client';

export default function Deployments() {
  const [deployments, setDeployments] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [newDep, setNewDep] = useState({ project_name: '', version: '', environment: 'staging', strategy: 'rolling', replicas: 1 });
  const [envFilter, setEnvFilter] = useState('');

  const fetchDeployments = async () => {
    try {
      setLoading(true);
      const params: any = {};
      if (envFilter) params.environment = envFilter;
      const data = await api.get<any>('/api/dashboard/deployments', params);
      setDeployments(data.deployments);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchDeployments(); }, [envFilter]);

  const createDeployment = async () => {
    try {
      await api.post('/api/dashboard/deployments', newDep);
      setShowCreate(false);
      setNewDep({ project_name: '', version: '', environment: 'staging', strategy: 'rolling', replicas: 1 });
      fetchDeployments();
    } catch (err) {
      console.error(err);
    }
  };

  const rollback = async (id: string) => {
    try {
      await api.post(`/api/dashboard/deployments/${id}/rollback`, {});
      fetchDeployments();
    } catch (err) {
      console.error(err);
    }
  };

  const statusColors: Record<string, string> = { deploying: 'blue', deployed: 'green', failed: 'red', rolled_back: 'orange', cancelled: 'gray' };

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <div>
          <Title order={2} style={{ color: 'var(--text-primary)' }}>Deployments</Title>
          <Text size="sm" c="dimmed" mt={4}>Manage and monitor application deployments</Text>
        </div>
        <Group gap="xs">
          <Button variant="light" leftSection={<IconRefresh size={14} />} onClick={fetchDeployments} loading={loading} size="sm">Refresh</Button>
          <Button variant="light" color="green" leftSection={<IconPlus size={14} />} onClick={() => setShowCreate(true)} size="sm">New Deployment</Button>
        </Group>
      </Group>

      {error && <Alert icon={<IconAlertCircle size={16} />} color="red" mb="lg">{error}</Alert>}

      <Card padding="lg" radius="md">
        <Group gap="sm" mb="md">
          <Select placeholder="Environment" value={envFilter} onChange={v => setEnvFilter(v || '')} data={[{ value: '', label: 'All' }, 'production', 'staging', 'development']} size="sm" style={{ width: 160 }} clearable />
          <Badge size="lg">{deployments.length} deployments</Badge>
        </Group>
        <Table>
          <Table.Thead><Table.Tr><Table.Th>ID</Table.Th><Table.Th>Project</Table.Th><Table.Th>Version</Table.Th><Table.Th>Environment</Table.Th><Table.Th>Strategy</Table.Th><Table.Th>Status</Table.Th><Table.Th>Created</Table.Th><Table.Th>Actions</Table.Th></Table.Tr></Table.Thead>
          <Table.Tbody>
            {loading ? Array.from({ length: 5 }).map((_, i) => (
              <Table.Tr key={i}><Table.Td colSpan={8}><Skeleton height={24} /></Table.Td></Table.Tr>
            )) : deployments.length === 0 ? (
              <Table.Tr><Table.Td colSpan={8}><Text c="dimmed" ta="center" py="xl">No deployments found</Text></Table.Td></Table.Tr>
            ) : deployments.map((d: any) => (
              <Table.Tr key={d.id}>
                <Table.Td><Code style={{ fontSize: 11 }}>{d.id}</Code></Table.Td>
                <Table.Td><Text fw={500} size="sm">{d.project}</Text></Table.Td>
                <Table.Td><Badge size="sm" color="gray">{d.version}</Badge></Table.Td>
                <Table.Td><Badge color={d.environment === 'production' ? 'red' : d.environment === 'staging' ? 'yellow' : 'blue'} size="sm">{d.environment}</Badge></Table.Td>
                <Table.Td><Text size="sm">{d.strategy}</Text></Table.Td>
                <Table.Td><Badge color={statusColors[d.status] || 'gray'} size="sm">{d.status}</Badge></Table.Td>
                <Table.Td><Text size="xs" c="dimmed">{new Date(d.created_at).toLocaleString()}</Text></Table.Td>
                <Table.Td>
                  {d.status !== 'rolled_back' && d.status !== 'cancelled' && (
                    <Button size="xs" variant="subtle" color="orange" leftSection={<IconArrowBackUp size={12} />} onClick={() => rollback(d.id)}>Rollback</Button>
                  )}
                </Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Card>

      <Modal opened={showCreate} onClose={() => setShowCreate(false)} title="New Deployment" centered>
        <TextInput label="Project Name" value={newDep.project_name} onChange={e => setNewDep({ ...newDep, project_name: e.currentTarget.value })} mb="sm" />
        <TextInput label="Version" value={newDep.version} onChange={e => setNewDep({ ...newDep, version: e.currentTarget.value })} mb="sm" placeholder="v1.2.3" />
        <Select label="Environment" value={newDep.environment} onChange={v => setNewDep({ ...newDep, environment: v || 'staging' })} data={['production', 'staging', 'development']} mb="sm" />
        <Select label="Strategy" value={newDep.strategy} onChange={v => setNewDep({ ...newDep, strategy: v || 'rolling' })} data={['rolling', 'canary', 'blue_green', 'recreate']} mb="sm" />
        <TextInput label="Replicas" type="number" value={newDep.replicas} onChange={e => setNewDep({ ...newDep, replicas: parseInt(e.currentTarget.value) || 1 })} mb="lg" />
        <Button fullWidth onClick={createDeployment}>Deploy</Button>
      </Modal>
    </Box>
  );
}
