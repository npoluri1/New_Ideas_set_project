import { useState, useEffect } from 'react';
import { Card, Text, Group, Title, Box, Table, Badge, Alert, Button, TextInput, Select, Modal, Skeleton, Code, PasswordInput } from '@mantine/core';
import { IconUsers, IconAlertCircle, IconPlus, IconRefresh, IconKey, IconShield } from '@tabler/icons-react';
import { api } from '../api/client';

export default function Tenants() {
  const [tenants, setTenants] = useState<any[]>([]);
  const [users, setUsers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [newTenant, setNewTenant] = useState({ name: '', plan: 'free' });

  const fetchData = async () => {
    try {
      setLoading(true);
      const [t, u] = await Promise.all([api.get<any>('/api/dashboard/tenants'), api.get<any>('/api/dashboard/users')]);
      setTenants(t.tenants);
      setUsers(u.users);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchData(); }, []);

  const createTenant = async () => {
    try {
      await api.post('/api/dashboard/tenants', newTenant);
      setShowCreate(false);
      setNewTenant({ name: '', plan: 'free' });
      fetchData();
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <div>
          <Title order={2} style={{ color: 'var(--text-primary)' }}>Tenants & RBAC</Title>
          <Text size="sm" c="dimmed" mt={4}>Multi-tenancy, user management, and role-based access control</Text>
        </div>
        <Group gap="xs">
          <Button variant="light" leftSection={<IconRefresh size={14} />} onClick={fetchData} loading={loading} size="sm">Refresh</Button>
          <Button variant="light" color="green" leftSection={<IconPlus size={14} />} onClick={() => setShowCreate(true)} size="sm">New Tenant</Button>
        </Group>
      </Group>

      {error && <Alert icon={<IconAlertCircle size={16} />} color="red" mb="lg">{error}</Alert>}

      <Card padding="lg" radius="md" mb="lg">
        <Group justify="space-between" mb="md">
          <Text fw={600} size="sm" style={{ color: 'var(--text-primary)' }}>Tenants</Text>
        </Group>
        <Table>
          <Table.Thead><Table.Tr><Table.Th>ID</Table.Th><Table.Th>Name</Table.Th><Table.Th>Plan</Table.Th><Table.Th>Created</Table.Th></Table.Tr></Table.Thead>
          <Table.Tbody>
            {tenants.map((t: any) => (
              <Table.Tr key={t.id}>
                <Table.Td><Code style={{ fontSize: 11 }}>{t.id}</Code></Table.Td>
                <Table.Td><Text fw={500}>{t.name}</Text></Table.Td>
                <Table.Td><Badge color={t.plan === 'enterprise' ? 'violet' : t.plan === 'pro' ? 'blue' : 'gray'}>{t.plan}</Badge></Table.Td>
                <Table.Td><Text size="xs" c="dimmed">{new Date(t.created).toLocaleString()}</Text></Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Card>

      <Card padding="lg" radius="md">
        <Group justify="space-between" mb="md">
          <Text fw={600} size="sm" style={{ color: 'var(--text-primary)' }}>Users & Roles</Text>
        </Group>
        <Table>
          <Table.Thead><Table.Tr><Table.Th>ID</Table.Th><Table.Th>Username</Table.Th><Table.Th>Role</Table.Th><Table.Th>Tenant</Table.Th><Table.Th>Permissions</Table.Th></Table.Tr></Table.Thead>
          <Table.Tbody>
            {users.map((u: any) => (
              <Table.Tr key={u.id}>
                <Table.Td><Code style={{ fontSize: 11 }}>{u.id}</Code></Table.Td>
                <Table.Td><Text fw={500}>{u.username}</Text></Table.Td>
                <Table.Td><Badge color={u.role === 'admin' ? 'red' : u.role === 'operator' ? 'blue' : 'gray'}>{u.role}</Badge></Table.Td>
                <Table.Td><Badge size="xs" color="gray">{u.tenant_id}</Badge></Table.Td>
                <Table.Td><Group gap={4}>{/* perms */}</Group></Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Card>

      <Modal opened={showCreate} onClose={() => setShowCreate(false)} title="Create Tenant" centered>
        <TextInput label="Tenant Name" value={newTenant.name} onChange={e => setNewTenant({ ...newTenant, name: e.currentTarget.value })} mb="sm" />
        <Select label="Plan" value={newTenant.plan} onChange={v => setNewTenant({ ...newTenant, plan: v || 'free' })} data={['free', 'pro', 'enterprise']} mb="lg" />
        <Button fullWidth onClick={createTenant}>Create Tenant</Button>
      </Modal>
    </Box>
  );
}
