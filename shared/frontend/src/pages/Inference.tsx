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
  Select,
  TextInput,
  Textarea,
  NumberInput,
  Switch,
  Loader,
  Alert,
  Center,
  Badge,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import {
  IconChartLine,
  IconSettings,
  IconPlayerPlay,
  IconAlertCircle,
  IconCheck,
  IconCpu,
} from '@tabler/icons-react';
import { MetricCard } from '../components/MetricCard';
import { StatusBadge } from '../components/StatusBadge';
import { api } from '../api/client';
import type { InferenceEndpoint } from '../types';

const backendOptions = [
  { value: 'vllm', label: 'vLLM' },
  { value: 'ollama', label: 'Ollama' },
  { value: 'llamacpp', label: 'llama.cpp' },
  { value: 'onnx', label: 'ONNX Runtime' },
  { value: 'tensorrt', label: 'TensorRT' },
];

export default function Inference() {
  const [activeTab, setActiveTab] = useState<string | null>('endpoints');
  const [endpoints, setEndpoints] = useState<InferenceEndpoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [newBackend, setNewBackend] = useState<string>('vllm');
  const [newModel, setNewModel] = useState('');
  const [creating, setCreating] = useState(false);

  const [playInput, setPlayInput] = useState('');
  const [playResult, setPlayResult] = useState<string | null>(null);
  const [playLoading, setPlayLoading] = useState(false);

  useEffect(() => {
    const fetchEndpoints = async () => {
      try {
        setLoading(true);
        const res = await api.getInferenceEndpoints();
        setEndpoints(res.endpoints);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load endpoints');
      } finally {
        setLoading(false);
      }
    };
    fetchEndpoints();
    const interval = setInterval(fetchEndpoints, 10000);
    return () => clearInterval(interval);
  }, []);

  const handleCreateEndpoint = async () => {
    if (!newModel.trim()) return;
    try {
      setCreating(true);
      const res = await api.createInferenceEndpoint({
        backend: newBackend as InferenceEndpoint['backend'],
        model: newModel,
      });
      setEndpoints([...endpoints, res]);
      setNewModel('');
      notifications.show({
        title: 'Endpoint Created',
        message: `${res.name} (${newBackend})`,
        color: 'green',
        icon: <IconCheck size={16} />,
      });
    } catch (err) {
      notifications.show({
        title: 'Error',
        message: err instanceof Error ? err.message : 'Failed to create endpoint',
        color: 'red',
      });
    } finally {
      setCreating(false);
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
          <Title order={2} style={{ color: 'var(--text-primary)' }}>Inference</Title>
          <Text size="sm" c="dimmed" mt={4}>Model serving and inference endpoints</Text>
        </div>
      </Group>

      <SimpleGrid cols={{ base: 1, sm: 2, md: 4 }} mb="xl">
        <MetricCard title="Endpoints" value={endpoints.length} loading={loading} />
        <MetricCard
          title="Running"
          value={endpoints.filter((e) => e.status === 'running').length}
          loading={loading}
          color="var(--success)"
        />
        <MetricCard
          title="Avg Latency"
          value={
            endpoints.length > 0
              ? `${Math.round(endpoints.reduce((s, e) => s + e.metrics.avgLatency, 0) / endpoints.length)}ms`
              : '0ms'
          }
          loading={loading}
        />
        <MetricCard
          title="Total Throughput"
          value={
            endpoints.length > 0
              ? `${endpoints.reduce((s, e) => s + e.metrics.throughput, 0).toFixed(0)}/s`
              : '0/s'
          }
          loading={loading}
        />
      </SimpleGrid>

      <Tabs value={activeTab} onChange={setActiveTab}>
        <Tabs.List mb="md">
          <Tabs.Tab value="endpoints" leftSection={<IconCpu size={16} />}>Endpoints</Tabs.Tab>
          <Tabs.Tab value="create" leftSection={<IconSettings size={16} />}>New Endpoint</Tabs.Tab>
          <Tabs.Tab value="playground" leftSection={<IconPlayerPlay size={16} />}>Playground</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="endpoints">
          {loading ? (
            <Center py="xl"><Loader /></Center>
          ) : endpoints.length === 0 ? (
            <Center py="xl"><Text c="dimmed">No inference endpoints configured</Text></Center>
          ) : (
            <SimpleGrid cols={{ base: 1, md: 2 }}>
              {endpoints.map((ep) => (
                <Card key={ep.id} padding="lg" radius="md">
                  <Group justify="space-between" mb="sm">
                    <div>
                      <Text fw={600} size="sm">{ep.name}</Text>
                      <Badge variant="outline" size="sm">{ep.backend}</Badge>
                    </div>
                    <StatusBadge status={ep.status} />
                  </Group>
                  <Text size="xs" c="dimmed" mb="md">Model: {ep.model}</Text>
                  <SimpleGrid cols={2} spacing="xs">
                    <Box>
                      <Text size="xs" c="dimmed">Requests/s</Text>
                      <Text fw={600} size="sm">{ep.metrics.requestsPerSecond.toFixed(1)}</Text>
                    </Box>
                    <Box>
                      <Text size="xs" c="dimmed">Avg Latency</Text>
                      <Text fw={600} size="sm">{ep.metrics.avgLatency}ms</Text>
                    </Box>
                    <Box>
                      <Text size="xs" c="dimmed">p95 Latency</Text>
                      <Text fw={600} size="sm">{ep.metrics.p95Latency}ms</Text>
                    </Box>
                    <Box>
                      <Text size="xs" c="dimmed">Throughput</Text>
                      <Text fw={600} size="sm">{ep.metrics.throughput.toFixed(1)}/s</Text>
                    </Box>
                  </SimpleGrid>
                </Card>
              ))}
            </SimpleGrid>
          )}
        </Tabs.Panel>

        <Tabs.Panel value="create">
          <Card padding="lg" radius="md" style={{ maxWidth: 500 }}>
            <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
              Create Inference Endpoint
            </Title>
            <Select
              label="Backend"
              data={backendOptions}
              value={newBackend}
              onChange={(v) => setNewBackend(v || 'vllm')}
              mb="sm"
            />
            <TextInput
              label="Model Name"
              placeholder="mistralai/Mistral-7B-v0.1"
              value={newModel}
              onChange={(e) => setNewModel(e.target.value)}
              mb="md"
            />
            <Button
              onClick={handleCreateEndpoint}
              loading={creating}
              disabled={!newModel.trim()}
              fullWidth
            >
              Create Endpoint
            </Button>
          </Card>
        </Tabs.Panel>

        <Tabs.Panel value="playground">
          <SimpleGrid cols={{ base: 1, md: 2 }} spacing="md">
            <Card padding="lg" radius="md">
              <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
                Inference Playground
              </Title>
              <Select
                label="Endpoint"
                data={endpoints
                  .filter((e) => e.status === 'running')
                  .map((e) => ({ value: e.id, label: e.name }))}
                mb="sm"
              />
              <Textarea
                label="Input"
                placeholder="Enter prompt..."
                minRows={6}
                value={playInput}
                onChange={(e) => setPlayInput(e.target.value)}
                mb="md"
              />
              <Button
                leftSection={<IconPlayerPlay size={16} />}
                onClick={async () => {
                  setPlayLoading(true);
                  setTimeout(() => {
                    setPlayResult(`Simulated inference output for:\n\n${playInput}\n\n[Inference complete - connect to backend for real results]`);
                    setPlayLoading(false);
                  }, 1000);
                }}
                loading={playLoading}
                disabled={!playInput.trim() || endpoints.filter((e) => e.status === 'running').length === 0}
                fullWidth
              >
                Run Inference
              </Button>
            </Card>

            <Card padding="lg" radius="md">
              <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
                Output
              </Title>
              {playResult ? (
                <Box>
                  <Text size="sm" style={{ whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>
                    {playResult}
                  </Text>
                </Box>
              ) : (
                <Center py="xl">
                  <Text c="dimmed" size="sm">Run inference to see output</Text>
                </Center>
              )}
            </Card>
          </SimpleGrid>
        </Tabs.Panel>
      </Tabs>
    </Box>
  );
}
