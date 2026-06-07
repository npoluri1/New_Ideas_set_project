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
  Textarea,
  Select,
  Loader,
  Alert,
  Center,
  Badge,
  Timeline,
  ActionIcon,
  Tooltip,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import {
  IconRobot,
  IconSettings,
  IconPlayerPlay,
  IconAlertCircle,
  IconCheck,
  IconPlus,
  IconTrash,
  IconGripVertical,
  IconCode,
  IconMessage,
  IconDatabase,
  IconTransform,
} from '@tabler/icons-react';
import { CodeBlock } from '../components/CodeBlock';
import { StatusBadge } from '../components/StatusBadge';
import { api } from '../api/client';
import type { AgentFramework, AgentChain, ChainStep } from '../types';

const stepTypeIcons: Record<string, React.ReactNode> = {
  llm: <IconMessage size={14} />,
  tool: <IconCode size={14} />,
  retrieval: <IconDatabase size={14} />,
  transform: <IconTransform size={14} />,
  output: <IconCheck size={14} />,
};

export default function AgentFrameworks() {
  const [activeTab, setActiveTab] = useState<string | null>('frameworks');
  const [frameworks, setFrameworks] = useState<AgentFramework[]>([]);
  const [chains, setChains] = useState<AgentChain[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [chainName, setChainName] = useState('');
  const [steps, setSteps] = useState<Partial<ChainStep>[]>([]);
  const [chainInput, setChainInput] = useState('');
  const [runningChainId, setRunningChainId] = useState<string | null>(null);
  const [chainOutput, setChainOutput] = useState<string | null>(null);
  const [runLoading, setRunLoading] = useState(false);
  const [runError, setRunError] = useState<string | null>(null);
  const [selectedChainId, setSelectedChainId] = useState<string>('');

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        const [fwRes, chRes] = await Promise.all([
          api.getAgentFrameworks(),
          api.getAgentChains(),
        ]);
        setFrameworks(fwRes.frameworks);
        setChains(chRes.chains);
        if (chRes.chains.length > 0) {
          setSelectedChainId(chRes.chains[0].id);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load agent data');
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const addStep = () => {
    setSteps([
      ...steps,
      {
        id: `step-${Date.now()}`,
        name: '',
        type: 'llm',
        config: {},
        status: 'pending',
      },
    ]);
  };

  const removeStep = (index: number) => {
    setSteps(steps.filter((_, i) => i !== index));
  };

  const updateStep = (index: number, field: string, value: unknown) => {
    const updated = [...steps];
    updated[index] = { ...updated[index], [field]: value };
    setSteps(updated);
  };

  const handleCreateChain = async () => {
    if (!chainName.trim() || steps.length === 0) {
      notifications.show({
        title: 'Validation Error',
        message: 'Chain name and at least one step required',
        color: 'red',
      });
      return;
    }
    try {
      const res = await api.createAgentChain({
        name: chainName,
        steps: steps as ChainStep[],
      });
      setChains([...chains, res]);
      setChainName('');
      setSteps([]);
      notifications.show({
        title: 'Chain Created',
        message: res.name,
        color: 'green',
        icon: <IconCheck size={16} />,
      });
    } catch (err) {
      notifications.show({
        title: 'Error',
        message: err instanceof Error ? err.message : 'Failed to create chain',
        color: 'red',
      });
    }
  };

  const handleRunChain = async () => {
    if (!selectedChainId || !chainInput.trim()) return;
    try {
      setRunLoading(true);
      setRunError(null);
      setChainOutput(null);
      const res = await api.runAgentChain(selectedChainId, chainInput);
      setChainOutput(res.output);
    } catch (err) {
      setRunError(err instanceof Error ? err.message : 'Chain execution failed');
    } finally {
      setRunLoading(false);
    }
  };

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
          <Title order={2} style={{ color: 'var(--text-primary)' }}>Agent Frameworks</Title>
          <Text size="sm" c="dimmed" mt={4}>Build and manage AI agent chains</Text>
        </div>
      </Group>

      <Tabs value={activeTab} onChange={setActiveTab}>
        <Tabs.List mb="md">
          <Tabs.Tab value="frameworks" leftSection={<IconRobot size={16} />}>Frameworks</Tabs.Tab>
          <Tabs.Tab value="builder" leftSection={<IconSettings size={16} />}>Chain Builder</Tabs.Tab>
          <Tabs.Tab value="run" leftSection={<IconPlayerPlay size={16} />}>Run Agent</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="frameworks">
          {loading ? (
            <Center py="xl"><Loader /></Center>
          ) : frameworks.length === 0 ? (
            <Center py="xl"><Text c="dimmed">No frameworks available</Text></Center>
          ) : (
            <SimpleGrid cols={{ base: 1, sm: 2, md: 3 }}>
              {frameworks.map((fw) => (
                <Card key={fw.id} padding="lg" radius="md">
                  <Group justify="space-between" mb="sm">
                    <Text fw={600} size="sm">{fw.name}</Text>
                    <StatusBadge status={fw.status} />
                  </Group>
                  <Text size="xs" c="dimmed" mb="xs">v{fw.version}</Text>
                  <Text size="sm" c="dimmed" mb="md">{fw.description}</Text>
                  <Group gap={4}>
                    {fw.capabilities.map((cap) => (
                      <Badge key={cap} size="sm" variant="light">{cap}</Badge>
                    ))}
                  </Group>
                </Card>
              ))}
            </SimpleGrid>
          )}
        </Tabs.Panel>

        <Tabs.Panel value="builder">
          <Card padding="lg" radius="md">
            <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
              Chain Builder
            </Title>
            <TextInput
              label="Chain Name"
              placeholder="My agent chain"
              value={chainName}
              onChange={(e) => setChainName(e.target.value)}
              mb="md"
            />

            <Text fw={500} size="sm" mb="sm">Steps</Text>
            {steps.length === 0 && (
              <Text c="dimmed" size="sm" mb="md">No steps added yet. Click "Add Step" to begin.</Text>
            )}
            {steps.map((step, i) => (
              <Card key={i} padding="sm" radius="md" mb="sm" style={{ borderLeft: '3px solid var(--accent)' }}>
                <Group justify="space-between" mb="xs">
                  <Group gap="xs">
                    <IconGripVertical size={14} color="var(--text-muted)" />
                    <Text size="sm" fw={500}>Step {i + 1}</Text>
                  </Group>
                  <ActionIcon color="red" variant="subtle" size="sm" onClick={() => removeStep(i)}>
                    <IconTrash size={14} />
                  </ActionIcon>
                </Group>
                <SimpleGrid cols={2} spacing="xs">
                  <TextInput
                    label="Step Name"
                    placeholder="Step name"
                    size="xs"
                    value={step.name || ''}
                    onChange={(e) => updateStep(i, 'name', e.target.value)}
                  />
                  <Select
                    label="Type"
                    size="xs"
                    data={[
                      { value: 'llm', label: 'LLM Call' },
                      { value: 'tool', label: 'Tool' },
                      { value: 'retrieval', label: 'Retrieval' },
                      { value: 'transform', label: 'Transform' },
                      { value: 'output', label: 'Output' },
                    ]}
                    value={step.type || 'llm'}
                    onChange={(v) => updateStep(i, 'type', v || 'llm')}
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
              onClick={handleCreateChain}
              disabled={!chainName.trim() || steps.length === 0}
              fullWidth
            >
              Create Chain
            </Button>
          </Card>
        </Tabs.Panel>

        <Tabs.Panel value="run">
          <SimpleGrid cols={{ base: 1, md: 2 }} spacing="md">
            <Card padding="lg" radius="md">
              <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
                Execute Chain
              </Title>
              <Select
                label="Chain"
                data={chains.map((c) => ({ value: c.id, label: c.name }))}
                value={selectedChainId}
                onChange={(v) => setSelectedChainId(v || '')}
                mb="md"
              />
              <Textarea
                label="Input"
                placeholder="Enter input for the agent chain..."
                minRows={4}
                value={chainInput}
                onChange={(e) => setChainInput(e.target.value)}
                mb="md"
              />
              <Button
                leftSection={<IconPlayerPlay size={16} />}
                onClick={handleRunChain}
                loading={runLoading}
                disabled={!selectedChainId || !chainInput.trim()}
                fullWidth
              >
                Run Chain
              </Button>
              {runError && (
                <Alert icon={<IconAlertCircle size={14} />} color="red" mt="md">{runError}</Alert>
              )}
            </Card>

            <Card padding="lg" radius="md">
              <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
                Agent Output
              </Title>
              {chainOutput ? (
                <CodeBlock code={chainOutput} language="text" title="Output" />
              ) : (
                <Center py="xl">
                  <Text c="dimmed" size="sm">Run a chain to see output</Text>
                </Center>
              )}
            </Card>
          </SimpleGrid>
        </Tabs.Panel>
      </Tabs>
    </Box>
  );
}
