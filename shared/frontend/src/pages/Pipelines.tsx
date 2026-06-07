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
  TextInput,
  Select,
  Loader,
  Alert,
  Center,
  Badge,
  Timeline,
  ActionIcon,
  Table,
  ScrollArea,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import {
  IconRoute,
  IconPlayerPlay,
  IconAlertCircle,
  IconCheck,
  IconPlus,
  IconTrash,
  IconHistory,
  IconStepInto,
} from '@tabler/icons-react';
import { StatusBadge } from '../components/StatusBadge';
import { MetricCard } from '../components/MetricCard';
import { api } from '../api/client';
import type { Pipeline, PipelineStep } from '../types';

const pipelineStepTypes = [
  { value: 'data_loader', label: 'Data Loader' },
  { value: 'transform', label: 'Transform' },
  { value: 'train', label: 'Train' },
  { value: 'evaluate', label: 'Evaluate' },
  { value: 'export', label: 'Export' },
  { value: 'deploy', label: 'Deploy' },
];

export default function Pipelines() {
  const [activeTab, setActiveTab] = useState<string | null>('pipelines');
  const [pipelines, setPipelines] = useState<Pipeline[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [pipelineName, setPipelineName] = useState('');
  const [builderSteps, setBuilderSteps] = useState<Partial<PipelineStep>[]>([]);
  const [creating, setCreating] = useState(false);

  const [selectedPipelineId, setSelectedPipelineId] = useState<string>('');
  const [runningId, setRunningId] = useState<string | null>(null);

  useEffect(() => {
    const fetchPipelines = async () => {
      try {
        setLoading(true);
        const res = await api.getPipelines();
        setPipelines(res.pipelines);
        if (res.pipelines.length > 0) {
          setSelectedPipelineId(res.pipelines[0].id);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load pipelines');
      } finally {
        setLoading(false);
      }
    };
    fetchPipelines();
    const interval = setInterval(fetchPipelines, 10000);
    return () => clearInterval(interval);
  }, []);

  const addStep = () => {
    setBuilderSteps([
      ...builderSteps,
      { id: `step-${Date.now()}`, name: '', type: 'transform', status: 'pending' },
    ]);
  };

  const removeStep = (index: number) => {
    setBuilderSteps(builderSteps.filter((_, i) => i !== index));
  };

  const updateStep = (index: number, field: string, value: unknown) => {
    const updated = [...builderSteps];
    updated[index] = { ...updated[index], [field]: value };
    setBuilderSteps(updated);
  };

  const handleCreatePipeline = async () => {
    if (!pipelineName.trim() || builderSteps.length === 0) {
      notifications.show({
        title: 'Validation Error',
        message: 'Pipeline name and at least one step required',
        color: 'red',
      });
      return;
    }
    try {
      setCreating(true);
      const res = await api.createPipeline({
        name: pipelineName,
        steps: builderSteps as PipelineStep[],
      });
      setPipelines([...pipelines, res]);
      setPipelineName('');
      setBuilderSteps([]);
      notifications.show({
        title: 'Pipeline Created',
        message: res.name,
        color: 'green',
        icon: <IconCheck size={16} />,
      });
    } catch (err) {
      notifications.show({
        title: 'Error',
        message: err instanceof Error ? err.message : 'Failed to create pipeline',
        color: 'red',
      });
    } finally {
      setCreating(false);
    }
  };

  const handleRunPipeline = async (pipelineId: string) => {
    try {
      setRunningId(pipelineId);
      const res = await api.runPipeline(pipelineId);
      notifications.show({
        title: 'Pipeline Started',
        message: `Run ID: ${res.runId}`,
        color: 'blue',
      });
      const updated = await api.getPipelines();
      setPipelines(updated.pipelines);
    } catch (err) {
      notifications.show({
        title: 'Run Failed',
        message: err instanceof Error ? err.message : 'Failed to run pipeline',
        color: 'red',
      });
    } finally {
      setRunningId(null);
    }
  };

  const selectedPipeline = pipelines.find((p) => p.id === selectedPipelineId);

  if (error) {
    return (
      <Box p="md">
        <Alert icon={<IconAlertCircle size={16} />} title="Error" color="red">{error}</Alert>
      </Box>
    );
  }

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <div>
          <Title order={2} style={{ color: 'var(--text-primary)' }}>Pipelines</Title>
          <Text size="sm" c="dimmed" mt={4}>Build and monitor ML pipelines</Text>
        </div>
      </Group>

      <SimpleGrid cols={{ base: 1, sm: 2, md: 4 }} mb="xl">
        <MetricCard title="Total Pipelines" value={pipelines.length} loading={loading} />
        <MetricCard
          title="Running"
          value={pipelines.filter((p) => p.status === 'running').length}
          loading={loading}
          color="var(--info)"
        />
        <MetricCard
          title="Completed"
          value={pipelines.filter((p) => p.status === 'completed').length}
          loading={loading}
          color="var(--success)"
        />
        <MetricCard
          title="Failed"
          value={pipelines.filter((p) => p.status === 'failed').length}
          loading={loading}
          color="var(--error)"
        />
      </SimpleGrid>

      <Tabs value={activeTab} onChange={setActiveTab}>
        <Tabs.List mb="md">
          <Tabs.Tab value="pipelines" leftSection={<IconRoute size={16} />}>Pipelines</Tabs.Tab>
          <Tabs.Tab value="builder" leftSection={<IconPlus size={16} />}>Builder</Tabs.Tab>
          <Tabs.Tab value="execution" leftSection={<IconHistory size={16} />}>Execution</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="pipelines">
          {loading ? (
            <Center py="xl"><Loader /></Center>
          ) : pipelines.length === 0 ? (
            <Center py="xl"><Text c="dimmed">No pipelines created</Text></Center>
          ) : (
            <SimpleGrid cols={{ base: 1, md: 2 }}>
              {pipelines.map((p) => (
                <Card key={p.id} padding="lg" radius="md">
                  <Group justify="space-between" mb="sm">
                    <div>
                      <Text fw={600} size="sm">{p.name}</Text>
                      <Text size="xs" c="dimmed">{p.steps.length} steps</Text>
                    </div>
                    <Group gap="xs">
                      <StatusBadge status={p.status} />
                      <ActionIcon
                        variant="filled"
                        color="red"
                        size="sm"
                        onClick={() => handleRunPipeline(p.id)}
                        loading={runningId === p.id}
                        disabled={p.status === 'running'}
                      >
                        <IconPlayerPlay size={14} />
                      </ActionIcon>
                    </Group>
                  </Group>
                  <Group gap={4} mb="xs">
                    {p.steps.map((step, i) => (
                      <>
                        <Badge
                          key={step.id}
                          variant="light"
                          size="sm"
                          color={
                            step.status === 'completed'
                              ? 'green'
                              : step.status === 'failed'
                                ? 'red'
                                : 'gray'
                          }
                        >
                          {step.type}
                        </Badge>
                        {i < p.steps.length - 1 && (
                          <Text size="xs" c="dimmed">→</Text>
                        )}
                      </>
                    ))}
                  </Group>
                  <Text size="xs" c="dimmed">
                    Created: {new Date(p.createdAt).toLocaleString()}
                  </Text>
                </Card>
              ))}
            </SimpleGrid>
          )}
        </Tabs.Panel>

        <Tabs.Panel value="builder">
          <Card padding="lg" radius="md" style={{ maxWidth: 600 }}>
            <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
              Pipeline Builder
            </Title>
            <TextInput
              label="Pipeline Name"
              placeholder="My Pipeline"
              value={pipelineName}
              onChange={(e) => setPipelineName(e.target.value)}
              mb="md"
            />

            <Text fw={500} size="sm" mb="sm">Steps</Text>
            {builderSteps.length === 0 && (
              <Text c="dimmed" size="sm" mb="md">No steps defined</Text>
            )}
            {builderSteps.map((step, i) => (
              <Card key={i} padding="sm" radius="md" mb="sm" style={{ borderLeft: '3px solid var(--accent)' }}>
                <Group justify="space-between" mb="xs">
                  <Text size="sm" fw={500}>Step {i + 1}</Text>
                  <ActionIcon color="red" variant="subtle" size="sm" onClick={() => removeStep(i)}>
                    <IconTrash size={14} />
                  </ActionIcon>
                </Group>
                <SimpleGrid cols={2} spacing="xs">
                  <TextInput
                    label="Name"
                    size="xs"
                    placeholder="Step name"
                    value={step.name || ''}
                    onChange={(e) => updateStep(i, 'name', e.target.value)}
                  />
                  <Select
                    label="Type"
                    size="xs"
                    data={pipelineStepTypes}
                    value={step.type || 'transform'}
                    onChange={(v) => updateStep(i, 'type', v || 'transform')}
                  />
                </SimpleGrid>
              </Card>
            ))}
            <Group mb="md">
              <Button
                variant="outline"
                leftSection={<IconPlus size={14} />}
                onClick={addStep}
                size="sm"
              >
                Add Step
              </Button>
            </Group>
            <Button
              onClick={handleCreatePipeline}
              loading={creating}
              disabled={!pipelineName.trim() || builderSteps.length === 0}
              fullWidth
            >
              Create Pipeline
            </Button>
          </Card>
        </Tabs.Panel>

        <Tabs.Panel value="execution">
          <SimpleGrid cols={{ base: 1, md: 2 }} spacing="md">
            <Card padding="lg" radius="md">
              <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
                Execution History
              </Title>
              {pipelines.length === 0 ? (
                <Center py="xl"><Text c="dimmed">No pipeline executions</Text></Center>
              ) : (
                <ScrollArea>
                  <Table>
                    <Table.Thead>
                      <Table.Tr>
                        <Table.Th>Pipeline</Table.Th>
                        <Table.Th>Status</Table.Th>
                        <Table.Th>Steps</Table.Th>
                        <Table.Th>Actions</Table.Th>
                      </Table.Tr>
                    </Table.Thead>
                    <Table.Tbody>
                      {pipelines.map((p) => (
                        <Table.Tr key={p.id}>
                          <Table.Td><Text size="sm" fw={500}>{p.name}</Text></Table.Td>
                          <Table.Td><StatusBadge status={p.status} /></Table.Td>
                          <Table.Td>
                            <Text size="sm">
                              {p.steps.filter((s) => s.status === 'completed').length}/{p.steps.length}
                            </Text>
                          </Table.Td>
                          <Table.Td>
                            <Button
                              size="xs"
                              variant="outline"
                              leftSection={<IconPlayerPlay size={12} />}
                              onClick={() => handleRunPipeline(p.id)}
                              loading={runningId === p.id}
                              disabled={p.status === 'running'}
                            >
                              Run
                            </Button>
                          </Table.Td>
                        </Table.Tr>
                      ))}
                    </Table.Tbody>
                  </Table>
                </ScrollArea>
              )}
            </Card>

            <Card padding="lg" radius="md">
              <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
                Step Results
              </Title>
              {selectedPipeline ? (
                <Timeline active={selectedPipeline.steps.filter((s) => s.status === 'completed').length - 1} bulletSize={24} lineWidth={2}>
                  {selectedPipeline.steps.map((step) => (
                    <Timeline.Item
                      key={step.id}
                      title={step.name || step.type}
                      bullet={
                        <IconStepInto size={12} />
                      }
                      color={
                        step.status === 'completed'
                          ? 'green'
                          : step.status === 'failed'
                            ? 'red'
                            : step.status === 'running'
                              ? 'blue'
                              : 'gray'
                      }
                    >
                      <Text c="dimmed" size="xs">
                        Type: {step.type}
                      </Text>
                      {step.duration && (
                        <Text c="dimmed" size="xs">
                          Duration: {step.duration}ms
                        </Text>
                      )}
                      <StatusBadge status={step.status} />
                    </Timeline.Item>
                  ))}
                </Timeline>
              ) : (
                <Center py="xl">
                  <Text c="dimmed" size="sm">Select a pipeline to view steps</Text>
                </Center>
              )}
            </Card>
          </SimpleGrid>
        </Tabs.Panel>
      </Tabs>
    </Box>
  );
}
