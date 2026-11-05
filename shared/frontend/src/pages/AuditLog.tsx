import { useState, useEffect } from 'react';
import { Card, Text, Group, Title, Box, Table, Badge, Alert, Button, TextInput, Select, Pagination, Code, Skeleton, ActionIcon, Tooltip as MantineTooltip } from '@mantine/core';
import { IconShield, IconAlertCircle, IconSearch, IconRefresh, IconFilter, IconEye } from '@tabler/icons-react';
import { api } from '../api/client';

export default function AuditLog() {
  const [entries, setEntries] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionFilter, setActionFilter] = useState('');
  const [resourceFilter, setResourceFilter] = useState('');
  const [page, setPage] = useState(1);
  const limit = 25;

  const fetchAudit = async () => {
    try {
      setLoading(true);
      const params: any = { limit, offset: (page - 1) * limit };
      if (actionFilter) params.action = actionFilter;
      if (resourceFilter) params.resource = resourceFilter;
      const data = await api.get<any>('/api/dashboard/audit', params);
      setEntries(data.entries);
      setTotal(data.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchAudit(); }, [page, actionFilter, resourceFilter]);

  const actionColors: Record<string, string> = {
    'deployment.create': 'blue', 'deployment.rollback': 'red',
    'pipeline.trigger': 'cyan', 'pipeline.cancel': 'orange',
    'alert.create': 'yellow', 'config.update': 'violet',
    'tenant.create': 'green',
  };

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <div>
          <Title order={2} style={{ color: 'var(--text-primary)' }}>Audit Trail</Title>
          <Text size="sm" c="dimmed" mt={4}>Immutable audit log of all platform actions</Text>
        </div>
        <Button variant="light" leftSection={<IconRefresh size={14} />} onClick={fetchAudit} loading={loading} size="sm">Refresh</Button>
      </Group>

      <Card padding="lg" radius="md" mb="lg">
        <Group gap="sm" mb="md">
          <TextInput placeholder="Filter by action..." value={actionFilter} onChange={e => { setActionFilter(e.currentTarget.value); setPage(1); }} leftSection={<IconSearch size={14} />} size="sm" style={{ width: 200 }} />
          <TextInput placeholder="Filter by resource..." value={resourceFilter} onChange={e => { setResourceFilter(e.currentTarget.value); setPage(1); }} leftSection={<IconFilter size={14} />} size="sm" style={{ width: 200 }} />
          <Badge size="lg">{total} total entries</Badge>
        </Group>

        {error ? <Alert icon={<IconAlertCircle size={16} />} color="red">{error}</Alert> : (
          <>
            <Table>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Timestamp</Table.Th>
                  <Table.Th>Action</Table.Th>
                  <Table.Th>Resource</Table.Th>
                  <Table.Th>Details</Table.Th>
                  <Table.Th>User</Table.Th>
                  <Table.Th>Tenant</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {loading ? Array.from({ length: 8 }).map((_, i) => (
                  <Table.Tr key={i}><Table.Td colSpan={6}><Skeleton height={24} /></Table.Td></Table.Tr>
                )) : entries.length === 0 ? (
                  <Table.Tr><Table.Td colSpan={6}><Text c="dimmed" ta="center" py="xl">No audit entries found</Text></Table.Td></Table.Tr>
                ) : entries.map((entry: any) => (
                  <Table.Tr key={entry.id}>
                    <Table.Td><Text size="xs" c="dimmed">{new Date(entry.timestamp).toLocaleString()}</Text></Table.Td>
                    <Table.Td><Badge color={actionColors[entry.action] || 'gray'} size="sm" variant="light">{entry.action}</Badge></Table.Td>
                    <Table.Td><Text size="sm">{entry.resource}</Text></Table.Td>
                    <Table.Td><Text size="sm">{entry.details}</Text></Table.Td>
                    <Table.Td><Text size="sm">{entry.user}</Text></Table.Td>
                    <Table.Td><Badge size="xs" color="gray">{entry.tenant_id}</Badge></Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
            <Group justify="center" mt="md">
              <Pagination total={Math.ceil(total / limit)} value={page} onChange={setPage} />
            </Group>
          </>
        )}
      </Card>
    </Box>
  );
}
