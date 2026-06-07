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
  IconMicroscope,
  IconAlertCircle,
  IconPlayerPlay,
  IconArchive,
} from '@tabler/icons-react';
import { StatusBadge } from '../components/StatusBadge';
import { MetricCard } from '../components/MetricCard';
import { api } from '../api/client';
import type { Experiment, ModelRegistry } from '../types';

export default function MLOps() {
  const [activeTab, setActiveTab] = useState<string | null>('experiments');
  const [experiments, setExperiments] = useState<Experiment[]>([]);
  const [models, setModels] = useState<ModelRegistry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        const [expRes, modRes] = await Promise.all([
          api.getExperiments(),
          api.getModelRegistry(),
        ]);
        setExperiments(expRes.experiments);
        setModels(modRes.models);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load MLOps data');
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (error) {
    return (
      <Box p="md">
        <Alert icon={<IconAlertCircle size={16} />} title="Error" color="red">{error}</Alert>
      </Box>
    );
  }

  const runningExperiments = experiments.filter((e) => e.status === 'running').length;
  const completedExperiments = experiments.filter((e) => e.status === 'completed').length;
  const deployedModels = models.filter((m) => m.status === 'deployed').length;

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <div>
          <Title order={2} style={{ color: 'var(--text-primary)' }}>MLOps</Title>
          <Text size="sm" c="dimmed" mt={4}>Experiments, pipeline management, and model registry</Text>
        </div>
      </Group>

      <SimpleGrid cols={{ base: 1, sm: 2, md: 4 }} mb="xl">
        <MetricCard title="Experiments" value={experiments.length} loading={loading} />
        <MetricCard title="Running" value={runningExperiments} loading={loading} color="var(--info)" />
        <MetricCard title="Completed" value={completedExperiments} loading={loading} color="var(--success)" />
        <MetricCard title="Deployed Models" value={deployedModels} loading={loading} color="var(--accent)" />
      </SimpleGrid>

      <Tabs value={activeTab} onChange={setActiveTab}>
        <Tabs.List mb="md">
          <Tabs.Tab value="experiments" leftSection={<IconMicroscope size={16} />}>Experiments</Tabs.Tab>
          <Tabs.Tab value="models" leftSection={<IconArchive size={16} />}>Model Registry</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="experiments">
          {loading ? (
            <Center py="xl"><Loader /></Center>
          ) : experiments.length === 0 ? (
            <Center py="xl"><Text c="dimmed">No experiments found</Text></Center>
          ) : (
            <ScrollArea>
              <Table>
                <Table.Thead>
                  <Table.Tr>
                    <Table.Th>Name</Table.Th>
                    <Table.Th>Status</Table.Th>
                    <Table.Th>Started</Table.Th>
                    <Table.Th>Duration</Table.Th>
                    <Table.Th>Loss</Table.Th>
                    <Table.Th>Accuracy</Table.Th>
                  </Table.Tr>
                </Table.Thead>
                <Table.Tbody>
                  {experiments.map((exp) => (
                    <Table.Tr key={exp.id}>
                      <Table.Td><Text fw={500} size="sm">{exp.name}</Text></Table.Td>
                      <Table.Td><StatusBadge status={exp.status} /></Table.Td>
                      <Table.Td>
                        <Text size="sm">{new Date(exp.startedAt).toLocaleDateString()}</Text>
                      </Table.Td>
                      <Table.Td>
                        <Text size="sm">
                          {exp.completedAt
                            ? `${Math.round((new Date(exp.completedAt).getTime() - new Date(exp.startedAt).getTime()) / 60000)}m`
                            : '-'}
                        </Text>
                      </Table.Td>
                      <Table.Td>
                        <Text size="sm">
                          {exp.metrics?.loss !== undefined ? exp.metrics.loss.toFixed(4) : '-'}
                        </Text>
                      </Table.Td>
                      <Table.Td>
                        <Text size="sm">
                          {exp.metrics?.accuracy !== undefined
                            ? `${(exp.metrics.accuracy * 100).toFixed(1)}%`
                            : '-'}
                        </Text>
                      </Table.Td>
                    </Table.Tr>
                  ))}
                </Table.Tbody>
              </Table>
            </ScrollArea>
          )}
        </Tabs.Panel>

        <Tabs.Panel value="models">
          {loading ? (
            <Center py="xl"><Loader /></Center>
          ) : models.length === 0 ? (
            <Center py="xl"><Text c="dimmed">No models in registry</Text></Center>
          ) : (
            <SimpleGrid cols={{ base: 1, sm: 2, md: 3 }}>
              {models.map((m) => (
                <Card key={m.id} padding="lg" radius="md">
                  <Group justify="space-between" mb="sm">
                    <div>
                      <Text fw={600} size="sm">{m.name}</Text>
                      <Text size="xs" c="dimmed">v{m.version}</Text>
                    </div>
                    <StatusBadge status={m.status} />
                  </Group>
                  <Badge variant="outline" size="sm" mb="sm">{m.framework}</Badge>
                  <Box mb="md">
                    {m.metrics && Object.entries(m.metrics).slice(0, 3).map(([key, val]) => (
                      <Group key={key} justify="space-between" mb={4}>
                        <Text size="xs" c="dimmed">{key}</Text>
                        <Text size="xs" fw={500}>{typeof val === 'number' ? val.toFixed(4) : val}</Text>
                      </Group>
                    ))}
                  </Box>
                  <Text size="xs" c="dimmed">
                    Created: {new Date(m.createdAt).toLocaleDateString()}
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
