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
  NumberInput,
  Select,
  Switch,
  Textarea,
  Loader,
  Alert,
  Badge,
  Center,
  Table,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import {
  IconBrain,
  IconSettings,
  IconPlayerPlay,
  IconDownload,
  IconAlertCircle,
  IconCheck,
  IconCpu,
} from '@tabler/icons-react';
import { CodeBlock } from '../components/CodeBlock';
import { StatusBadge } from '../components/StatusBadge';
import { api } from '../api/client';
import type { DeepLearningFramework, TrainingConfig, InferenceResult } from '../types';

const defaultConfig: TrainingConfig = {
  framework: 'pytorch',
  modelArchitecture: 'resnet50',
  epochs: 10,
  batchSize: 32,
  learningRate: 0.001,
  optimizer: 'adam',
  lossFunction: 'cross_entropy',
  dataset: '',
  validationSplit: 0.2,
  earlyStopping: true,
  gpuCount: 1,
  mixedPrecision: true,
};

const frameworks = [
  { value: 'pytorch', label: 'PyTorch' },
  { value: 'tensorflow', label: 'TensorFlow' },
  { value: 'jax', label: 'JAX' },
  { value: 'keras', label: 'Keras' },
  { value: 'onnx', label: 'ONNX' },
];

const architectures: Record<string, string[]> = {
  pytorch: ['resnet50', 'resnet101', 'vit_base', 'bert_base', 'gpt2', 'llama', 'yolov8'],
  tensorflow: ['resnet50', 'efficientnet', 'bert_base', 'yolov4'],
  jax: ['resnet50', 'vit_base', 'bert_base'],
  keras: ['resnet50', 'efficientnet', 'mobileNet'],
  onnx: ['resnet50', 'bert_base', 'vit_base'],
};

export default function DeepLearning() {
  const [activeTab, setActiveTab] = useState<string | null>('frameworks');
  const [frameworkList, setFrameworkList] = useState<DeepLearningFramework[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [config, setConfig] = useState<TrainingConfig>(defaultConfig);
  const [training, setTraining] = useState(false);
  const [inferenceInput, setInferenceInput] = useState('');
  const [inferenceResult, setInferenceResult] = useState<InferenceResult | null>(null);
  const [inferenceLoading, setInferenceLoading] = useState(false);
  const [selectedModel, setSelectedModel] = useState<string>('');
  const [inferenceError, setInferenceError] = useState<string | null>(null);

  useEffect(() => {
    const fetchFrameworks = async () => {
      try {
        setLoading(true);
        const res = await api.getDeepLearningFrameworks();
        setFrameworkList(res.frameworks);
        if (res.frameworks.length > 0) {
          setSelectedModel(res.frameworks[0].id);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load frameworks');
      } finally {
        setLoading(false);
      }
    };
    fetchFrameworks();
  }, []);

  const handleStartTraining = async () => {
    try {
      setTraining(true);
      const res = await api.startTraining(config);
      notifications.show({
        title: 'Training Started',
        message: `Job ID: ${res.jobId}`,
        color: 'green',
        icon: <IconCheck size={16} />,
      });
    } catch (err) {
      notifications.show({
        title: 'Training Failed',
        message: err instanceof Error ? err.message : 'Unknown error',
        color: 'red',
        icon: <IconAlertCircle size={16} />,
      });
    } finally {
      setTraining(false);
    }
  };

  const handleInference = async () => {
    if (!inferenceInput.trim()) return;
    try {
      setInferenceLoading(true);
      setInferenceError(null);
      const result = await api.runInference(selectedModel, inferenceInput);
      setInferenceResult(result);
    } catch (err) {
      setInferenceError(err instanceof Error ? err.message : 'Inference failed');
    } finally {
      setInferenceLoading(false);
    }
  };

  const handleExport = async (format: string) => {
    try {
      const res = await api.exportModel(selectedModel, format);
      notifications.show({
        title: 'Export Ready',
        message: `Download URL: ${res.downloadUrl}`,
        color: 'green',
      });
    } catch (err) {
      notifications.show({
        title: 'Export Failed',
        message: err instanceof Error ? err.message : 'Unknown error',
        color: 'red',
      });
    }
  };

  if (error) {
    return (
      <Box p="md">
        <Alert icon={<IconAlertCircle size={16} />} title="Error" color="red">
          {error}
        </Alert>
      </Box>
    );
  }

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <div>
          <Title order={2} style={{ color: 'var(--text-primary)' }}>
            Deep Learning
          </Title>
          <Text size="sm" c="dimmed" mt={4}>
            Frameworks, training, and model inference
          </Text>
        </div>
      </Group>

      <Tabs value={activeTab} onChange={setActiveTab}>
        <Tabs.List mb="md">
          <Tabs.Tab value="frameworks" leftSection={<IconBrain size={16} />}>
            Frameworks
          </Tabs.Tab>
          <Tabs.Tab value="training" leftSection={<IconSettings size={16} />}>
            Training
          </Tabs.Tab>
          <Tabs.Tab value="inference" leftSection={<IconPlayerPlay size={16} />}>
            Inference
          </Tabs.Tab>
          <Tabs.Tab value="export" leftSection={<IconDownload size={16} />}>
            Export
          </Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="frameworks">
          {loading ? (
            <Center py="xl"><Loader /></Center>
          ) : frameworkList.length === 0 ? (
            <Center py="xl"><Text c="dimmed">No frameworks available</Text></Center>
          ) : (
            <SimpleGrid cols={{ base: 1, sm: 2, md: 3 }}>
              {frameworkList.map((fw) => (
                <Card key={fw.id} padding="lg" radius="md">
                  <Group justify="space-between" mb="sm">
                    <Text fw={600} size="sm">{fw.name}</Text>
                    <StatusBadge status={fw.status} />
                  </Group>
                  <Text size="xs" c="dimmed" mb="xs">v{fw.version}</Text>
                  <Text size="sm" c="dimmed">{fw.description}</Text>
                </Card>
              ))}
            </SimpleGrid>
          )}
        </Tabs.Panel>

        <Tabs.Panel value="training">
          <Card padding="lg" radius="md">
            <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
              Training Configuration
            </Title>
            <SimpleGrid cols={{ base: 1, md: 2 }} spacing="md">
              <Select
                label="Framework"
                data={frameworks}
                value={config.framework}
                onChange={(v) => setConfig({ ...config, framework: v || 'pytorch' })}
              />
              <Select
                label="Model Architecture"
                data={(architectures[config.framework] || []).map((a) => ({ value: a, label: a }))}
                value={config.modelArchitecture}
                onChange={(v) => setConfig({ ...config, modelArchitecture: v || 'resnet50' })}
              />
              <NumberInput
                label="Epochs"
                value={config.epochs}
                onChange={(v) => setConfig({ ...config, epochs: Number(v) || 1 })}
                min={1}
                max={1000}
              />
              <NumberInput
                label="Batch Size"
                value={config.batchSize}
                onChange={(v) => setConfig({ ...config, batchSize: Number(v) || 1 })}
                min={1}
                max={1024}
              />
              <NumberInput
                label="Learning Rate"
                value={config.learningRate}
                onChange={(v) => setConfig({ ...config, learningRate: Number(v) || 0.001 })}
                min={0.00001}
                max={1}
                step={0.0001}
                decimalScale={5}
              />
              <Select
                label="Optimizer"
                data={[
                  { value: 'adam', label: 'Adam' },
                  { value: 'sgd', label: 'SGD' },
                  { value: 'adamw', label: 'AdamW' },
                  { value: 'rmsprop', label: 'RMSProp' },
                ]}
                value={config.optimizer}
                onChange={(v) => setConfig({ ...config, optimizer: v || 'adam' })}
              />
              <Select
                label="Loss Function"
                data={[
                  { value: 'cross_entropy', label: 'Cross Entropy' },
                  { value: 'mse', label: 'MSE' },
                  { value: 'binary_cross_entropy', label: 'Binary Cross Entropy' },
                  { value: 'huber', label: 'Huber' },
                ]}
                value={config.lossFunction}
                onChange={(v) => setConfig({ ...config, lossFunction: v || 'cross_entropy' })}
              />
              <TextInput
                label="Dataset Path"
                placeholder="/data/dataset"
                value={config.dataset}
                onChange={(e) => setConfig({ ...config, dataset: e.target.value })}
              />
              <NumberInput
                label="Validation Split"
                value={config.validationSplit}
                onChange={(v) => setConfig({ ...config, validationSplit: Number(v) || 0.2 })}
                min={0}
                max={0.5}
                step={0.05}
              />
              <NumberInput
                label="GPU Count"
                value={config.gpuCount}
                onChange={(v) => setConfig({ ...config, gpuCount: Number(v) || 0 })}
                min={0}
                max={16}
              />
              <Group gap="xl">
                <Switch
                  label="Early Stopping"
                  checked={config.earlyStopping}
                  onChange={(e) => setConfig({ ...config, earlyStopping: e.target.checked })}
                />
                <Switch
                  label="Mixed Precision"
                  checked={config.mixedPrecision}
                  onChange={(e) => setConfig({ ...config, mixedPrecision: e.target.checked })}
                />
              </Group>
            </SimpleGrid>
            <Button
              fullWidth
              mt="xl"
              leftSection={<IconCpu size={16} />}
              onClick={handleStartTraining}
              loading={training}
            >
              Start Training
            </Button>
          </Card>
        </Tabs.Panel>

        <Tabs.Panel value="inference">
          <Card padding="lg" radius="md">
            <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
              Model Inference Playground
            </Title>
            <Group mb="md">
              <Select
                label="Model"
                data={frameworkList.map((fw) => ({ value: fw.id, label: fw.name }))}
                value={selectedModel}
                onChange={(v) => setSelectedModel(v || '')}
                style={{ flex: 1 }}
              />
            </Group>
            <Textarea
              label="Input"
              placeholder="Enter input text for inference..."
              minRows={4}
              maxRows={8}
              value={inferenceInput}
              onChange={(e) => setInferenceInput(e.target.value)}
              mb="md"
            />
            <Button
              leftSection={<IconPlayerPlay size={16} />}
              onClick={handleInference}
              loading={inferenceLoading}
              disabled={!inferenceInput.trim()}
            >
              Run Inference
            </Button>
            {inferenceError && (
              <Alert icon={<IconAlertCircle size={16} />} title="Error" color="red" mt="md">
                {inferenceError}
              </Alert>
            )}
            {inferenceResult && (
              <Box mt="lg">
                <Text fw={600} mb="sm" size="sm">Output</Text>
                <CodeBlock code={inferenceResult.output} language="text" />
                <SimpleGrid cols={3} mt="md">
                  <Card padding="sm" radius="md">
                    <Text size="xs" c="dimmed">Latency</Text>
                    <Text fw={600}>{(inferenceResult.latency / 1000).toFixed(2)}s</Text>
                  </Card>
                  <Card padding="sm" radius="md">
                    <Text size="xs" c="dimmed">Tokens Used</Text>
                    <Text fw={600}>{inferenceResult.tokensUsed}</Text>
                  </Card>
                  <Card padding="sm" radius="md">
                    <Text size="xs" c="dimmed">Model</Text>
                    <Text fw={600} size="sm">{inferenceResult.modelInfo}</Text>
                  </Card>
                </SimpleGrid>
              </Box>
            )}
          </Card>
        </Tabs.Panel>

        <Tabs.Panel value="export">
          <Card padding="lg" radius="md">
            <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
              Model Export Tools
            </Title>
            <Select
              label="Select Model"
              data={frameworkList.map((fw) => ({ value: fw.id, label: fw.name }))}
              value={selectedModel}
              onChange={(v) => setSelectedModel(v || '')}
              mb="xl"
            />
            <SimpleGrid cols={{ base: 1, md: 3 }}>
              {['onnx', 'torchscript', 'tensorflow_savedmodel'].map((format) => (
                <Card key={format} padding="lg" radius="md" style={{ textAlign: 'center' }}>
                  <IconDownload size={32} style={{ color: 'var(--accent)', marginBottom: 8 }} />
                  <Text fw={600} size="sm" mb="xs">{format.replace('_', ' ').toUpperCase()}</Text>
                  <Text size="xs" c="dimmed" mb="md">
                    Export as {format.replace('_', ' ')} format
                  </Text>
                  <Button
                    variant="outline"
                    size="sm"
                    fullWidth
                    leftSection={<IconDownload size={14} />}
                    onClick={() => handleExport(format)}
                  >
                    Export
                  </Button>
                </Card>
              ))}
            </SimpleGrid>
          </Card>
        </Tabs.Panel>
      </Tabs>
    </Box>
  );
}
