import { useState, useEffect } from 'react';
import { Card, Text, Group, Title, Box, Table, Badge, Alert, Button, TextInput, Modal, Skeleton, Timeline, Code, Stepper } from '@mantine/core';
import { IconActivity, IconAlertCircle, IconPlus, IconRefresh, IconPlayerStop, IconPlayerPlay, IconCheck, IconX } from '@tabler/icons-react';
import { api } from '../api/client';

export default function PipelineList() {
  const [pipelines, setPipelines] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [selected, setSelected] = useState<any>(null);
  const [newPipe, setNewPipe] = useState({ project_name: '', branch: 'main', commit: '' });

  const fetchPipelines = async () => {
    try {
      setLoading(true);
      const data = await api.get<any>('/api/dashboard/pipelines');
      setPipelines(data.pipelines);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchPipelines(); }, []);

  const triggerPipeline = async () => {
    try {
      await api.post('/api/dashboard/pipelines', newPipe);
      setShowCreate(false);
      setNewPipe({ project_name: '', branch: 'main', commit: '' });
      fetchPipelines();
    } catch (err) {
      console.error(err);
    }
  };

  const cancelPipeline = async (id: string) => {
    try {
      await api.post(`/api/dashboard/pipelines/${id}/cancel`, {});
      fetchPipelines();
    } catch (err) {
      console.error(err);
    }
  };

  const statusColors: Record<string, string> = { running: 'blue', completed: 'green', failed: 'red', cancelled: 'gray', pending: 'yellow' };

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <div>
          <Title order={2} style={{ color: 'var(--text-primary)' }}>CI/CD Pipelines</Title>
          <Text size="sm" c="dimmed" mt={4}>Build, test, and deploy pipelines</Text>
        </div>
        <Group gap="xs">
          <Button variant="light" leftSection={<IconRefresh size={14} />} onClick={fetchPipelines} loading={loading} size="sm">Refresh</Button>
          <Button variant="light" color="green" leftSection={<IconPlus size={14} />} onClick={() => setShowCreate(true)} size="sm">Trigger Pipeline</Button>
        </Group>
      </Group>

      {error && <Alert icon={<IconAlertCircle size={16} />} color="red" mb="lg">{error}</Alert>}

      <Card padding="lg" radius="md">
        <Table>
          <Table.Thead><Table.Tr><Table.Th>ID</Table.Th><Table.Th>Project</Table.Th><Table.Th>Branch</Table.Th><Table.Th>Commit</Table.Th><Table.Th>Status</Table.Th><Table.Th>Triggered By</Table.Th><Table.Th>Created</Table.Th><Table.Th>Actions</Table.Th></Table.Tr></Table.Thead>
          <Table.Tbody>
            {loading ? Array.from({ length: 5 }).map((_, i) => (
              <Table.Tr key={i}><Table.Td colSpan={8}><Skeleton height={24} /></Table.Td></Table.Tr>
            )) : pipelines.length === 0 ? (
              <Table.Tr><Table.Td colSpan={8}><Text c="dimmed" ta="center" py="xl">No pipelines found</Text></Table.Td></Table.Tr>
            ) : pipelines.map((p: any) => (
              <Table.Tr key={p.id} style={{ cursor: 'pointer' }} onClick={() => setSelected(p)}>
                <Table.Td><Code style={{ fontSize: 11 }}>{p.id}</Code></Table.Td>
                <Table.Td><Text fw={500} size="sm">{p.project}</Text></Table.Td>
                <Table.Td><Badge size="sm" color="gray">{p.branch}</Badge></Table.Td>
                <Table.Td><Code style={{ fontSize: 11 }}>{p.commit?.substring(0, 8)}</Code></Table.Td>
                <Table.Td><Badge color={statusColors[p.status] || 'gray'} size="sm" variant="dot">{p.status}</Badge></Table.Td>
                <Table.Td><Text size="sm">{p.triggered_by}</Text></Table.Td>
                <Table.Td><Text size="xs" c="dimmed">{new Date(p.created_at).toLocaleString()}</Text></Table.Td>
                <Table.Td>
                  {p.status === 'running' && (
                    <Button size="xs" variant="subtle" color="red" leftSection={<IconPlayerStop size={12} />} onClick={(e) => { e.stopPropagation(); cancelPipeline(p.id); }}>Cancel</Button>
                  )}
                </Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Card>

      {selected && (
        <Modal opened={!!selected} onClose={() => setSelected(null)} title={`Pipeline: ${selected.id}`} size="lg">
          <Group gap="sm" mb="md"><Badge color={statusColors[selected.status]} size="lg">{selected.status}</Badge><Text size="sm" c="dimmed">{selected.project}/{selected.branch}</Text></Group>
          <Text size="sm" fw={600} mb="sm">Steps</Text>
          {selected.steps?.map((step: any, i: number) => (
            <Card key={i} padding="sm" radius="md" mb="xs" style={{ border: '1px solid #1e293b' }}>
              <Group justify="space-between">
                <Group gap="sm">
                  {step.status === 'completed' ? <IconCheck size={16} color="#4ade80" /> : step.status === 'running' ? <IconPlayerPlay size={16} color="#60a5fa" /> : step.status === 'failed' ? <IconX size={16} color="#ef4444" /> : <IconActivity size={16} color="#64748b" />}
                  <Text size="sm" fw={500}>{step.name}</Text>
                </Group>
                <Group gap="xs">
                  <Badge size="sm" color={statusColors[step.status] || 'gray'}>{step.status}</Badge>
                  {step.duration && <Text size="xs" c="dimmed">{step.duration}s</Text>}
                </Group>
              </Group>
            </Card>
          ))}
        </Modal>
      )}

      <Modal opened={showCreate} onClose={() => setShowCreate(false)} title="Trigger Pipeline" centered>
        <TextInput label="Project Name" value={newPipe.project_name} onChange={e => setNewPipe({ ...newPipe, project_name: e.currentTarget.value })} mb="sm" />
        <TextInput label="Branch" value={newPipe.branch} onChange={e => setNewPipe({ ...newPipe, branch: e.currentTarget.value })} mb="sm" />
        <TextInput label="Commit SHA" value={newPipe.commit} onChange={e => setNewPipe({ ...newPipe, commit: e.currentTarget.value })} mb="lg" placeholder="Optional" />
        <Button fullWidth onClick={triggerPipeline}>Trigger</Button>
      </Modal>
    </Box>
  );
}
