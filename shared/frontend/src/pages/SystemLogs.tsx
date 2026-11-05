import { useState, useEffect } from 'react';
import { Card, Text, Group, Title, Box, Table, Badge, Alert, Button, TextInput, Select, Pagination, Code, Skeleton, ActionIcon } from '@mantine/core';
import { IconBug, IconAlertCircle, IconSearch, IconRefresh, IconFilter } from '@tabler/icons-react';
import { api } from '../api/client';

export default function SystemLogs() {
  const [logs, setLogs] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [levelFilter, setLevelFilter] = useState('');
  const [serviceFilter, setServiceFilter] = useState('');
  const [page, setPage] = useState(1);
  const limit = 50;

  const fetchLogs = async () => {
    try {
      setLoading(true);
      const params: any = { limit, offset: (page - 1) * limit };
      if (levelFilter) params.level = levelFilter;
      if (serviceFilter) params.service = serviceFilter;
      const data = await api.get<any>('/api/dashboard/logs', params);
      setLogs(data.logs);
      setTotal(data.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchLogs(); }, [page, levelFilter, serviceFilter]);

  const levelColors: Record<string, string> = { error: 'red', warn: 'yellow', info: 'blue', debug: 'gray' };

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <div>
          <Title order={2} style={{ color: 'var(--text-primary)' }}>System Logs</Title>
          <Text size="sm" c="dimmed" mt={4}>Centralized logging and debugging</Text>
        </div>
        <Button variant="light" leftSection={<IconRefresh size={14} />} onClick={fetchLogs} loading={loading} size="sm">Refresh</Button>
      </Group>

      <Card padding="lg" radius="md">
        <Group gap="sm" mb="md">
          <Select placeholder="Level" value={levelFilter} onChange={v => { setLevelFilter(v || ''); setPage(1); }} data={[{ value: '', label: 'All Levels' }, 'error', 'warn', 'info', 'debug']} size="sm" style={{ width: 140 }} clearable />
          <TextInput placeholder="Filter by service..." value={serviceFilter} onChange={e => { setServiceFilter(e.currentTarget.value); setPage(1); }} leftSection={<IconSearch size={14} />} size="sm" style={{ width: 200 }} />
          <Badge size="lg">{total} entries</Badge>
        </Group>

        {error ? <Alert icon={<IconAlertCircle size={16} />} color="red">{error}</Alert> : (
          <>
            <Box style={{ maxHeight: 'calc(100vh - 350px)', overflow: 'auto' }}>
              <Table>
                <Table.Thead><Table.Tr><Table.Th>Time</Table.Th><Table.Th>Level</Table.Th><Table.Th>Service</Table.Th><Table.Th>Message</Table.Th></Table.Tr></Table.Thead>
                <Table.Tbody>
                  {loading ? Array.from({ length: 8 }).map((_, i) => (
                    <Table.Tr key={i}><Table.Td colSpan={4}><Skeleton height={20} /></Table.Td></Table.Tr>
                  )) : logs.length === 0 ? (
                    <Table.Tr><Table.Td colSpan={4}><Text c="dimmed" ta="center" py="xl">No logs found</Text></Table.Td></Table.Tr>
                  ) : logs.map((log: any) => (
                    <Table.Tr key={log.id}>
                      <Table.Td><Text size="xs" c="dimmed" style={{ whiteSpace: 'nowrap' }}>{new Date(log.timestamp).toLocaleString()}</Text></Table.Td>
                      <Table.Td><Badge color={levelColors[log.level] || 'gray'} size="sm" variant="light">{log.level}</Badge></Table.Td>
                      <Table.Td><Code style={{ fontSize: 11 }}>{log.service}</Code></Table.Td>
                      <Table.Td><Text size="sm" style={{ fontFamily: 'monospace', fontSize: 12 }}>{log.message}</Text></Table.Td>
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            </Box>
            <Group justify="center" mt="md">
              <Pagination total={Math.ceil(total / limit)} value={page} onChange={setPage} />
            </Group>
          </>
        )}
      </Card>
    </Box>
  );
}
