import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Card, Text, Group, Title, Button, Box, Skeleton, Alert, Badge,
  SimpleGrid, Tabs, Code, List, ThemeIcon, Timeline, Tooltip, ActionIcon,
} from '@mantine/core';
import {
  IconArrowLeft, IconRobot, IconBrain, IconDatabase, IconAlertCircle,
  IconCpu, IconCoins, IconFlame, IconPlayerPlay, IconActivity,
  IconCheck, IconX, IconRefresh,
} from '@tabler/icons-react';
import { api } from '../api/client';

interface ProjectSpec {
  name: string;
  display_name: string;
  description: string;
  category: string;
  tech_stack: string[];
  agents: Record<string, unknown>[];
  workflows: Record<string, unknown>[];
  mcp_tools: Record<string, unknown>[];
  rag_collections: string[];
  quantum_algorithms: string[];
  robot_types: string[];
  model_tier: string;
  use_quantum: boolean;
  use_robotics: boolean;
  use_rag: boolean;
  requires_realtime: boolean;
}

const categoryColors: Record<string, string> = {
  ai: 'violet', agent: 'green', quantum: 'teal', robotics: 'blue',
  agi: 'indigo', hybrid: 'pink', infrastructure: 'gray', industry: 'yellow',
  autonomous: 'orange', digital_twin: 'cyan', cybersecurity: 'red',
  finance: 'yellow', healthcare: 'pink', manufacturing: 'orange',
};

export default function ProjectDetail() {
  const { name } = useParams<{ name: string }>();
  const navigate = useNavigate();
  const [spec, setSpec] = useState<ProjectSpec | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [executing, setExecuting] = useState(false);
  const [execResult, setExecResult] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    if (!name) return;
    const fetchDetail = async () => {
      try {
        setLoading(true);
        const data = await api.getPlatformProjectDetail(name);
        setSpec(data.spec);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Not found');
      } finally {
        setLoading(false);
      }
    };
    fetchDetail();
  }, [name]);

  const handleExecute = async () => {
    if (!name) return;
    setExecuting(true);
    setExecResult(null);
    try {
      const result = await api.executeProject(name);
      setExecResult(result.result);
    } catch (err) {
      setExecResult({ error: String(err) });
    } finally {
      setExecuting(false);
    }
  };

  if (loading) {
    return (
      <Box p="md">
        <Skeleton height={40} mb="md" />
        <Skeleton height={200} mb="md" />
        <Skeleton height={400} />
      </Box>
    );
  }

  if (error || !spec) {
    return (
      <Box p="xl">
        <Alert icon={<IconAlertCircle size={16} />} title="Error" color="red">
          {error || 'Project not found'}
        </Alert>
        <Button mt="md" variant="light" onClick={() => navigate('/platform')}>
          Back to Platform
        </Button>
      </Box>
    );
  }

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <Group>
          <ActionIcon variant="subtle" onClick={() => navigate('/platform')}>
            <IconArrowLeft size={18} />
          </ActionIcon>
          <div>
            <Group gap="sm">
              <Title order={2}>{spec.display_name}</Title>
              <Badge color={categoryColors[spec.category] || 'gray'} size="lg">
                {spec.category.replace('_', ' ').toUpperCase()}
              </Badge>
              <Badge color={spec.model_tier === 'premium' ? 'violet' : 'green'}>
                {spec.model_tier.toUpperCase()}
              </Badge>
            </Group>
            <Text size="sm" c="dimmed" mt={4}>{spec.name}</Text>
          </div>
        </Group>
        <Group>
          <Button
            leftSection={<IconPlayerPlay size={14} />}
            onClick={handleExecute}
            loading={executing}
            color="green"
          >
            Execute
          </Button>
          <Button variant="light" leftSection={<IconArrowLeft size={14} />}
            onClick={() => navigate('/platform')}>
            All Projects
          </Button>
        </Group>
      </Group>

      <SimpleGrid cols={{ base: 1, md: 3 }} mb="lg">
        <Card padding="md" radius="md">
          <Text size="xs" c="dimmed" tt="uppercase" fw={600}>Description</Text>
          <Text size="sm" mt="sm">{spec.description}</Text>
        </Card>
        <Card padding="md" radius="md">
          <Text size="xs" c="dimmed" tt="uppercase" fw={600}>Tech Stack</Text>
          <Group gap="xs" mt="sm">
            {spec.tech_stack.map((t: string) => (
              <Badge key={t} variant="light" color="gray">{t}</Badge>
            ))}
          </Group>
          <Group gap="lg" mt="md">
            <Box><Text size="sm" fw={600}>{spec.agents.length}</Text><Text size="xs" c="dimmed">Agents</Text></Box>
            <Box><Text size="sm" fw={600}>{spec.mcp_tools.length}</Text><Text size="xs" c="dimmed">MCP Tools</Text></Box>
            <Box><Text size="sm" fw={600}>{spec.workflows.length}</Text><Text size="xs" c="dimmed">Workflows</Text></Box>
            <Box><Text size="sm" fw={600}>{spec.rag_collections.length}</Text><Text size="xs" c="dimmed">RAG Collections</Text></Box>
          </Group>
        </Card>
        <Card padding="md" radius="md">
          <Text size="xs" c="dimmed" tt="uppercase" fw={600}>Capabilities</Text>
          <Group gap="xs" mt="sm">
            {spec.use_rag && <Badge leftSection={<IconBrain size={10} />} color="violet">RAG</Badge>}
            {spec.use_quantum && <Badge leftSection={<IconCpu size={10} />} color="cyan">Quantum</Badge>}
            {spec.use_robotics && <Badge leftSection={<IconRobot size={10} />} color="orange">Robotics</Badge>}
            {spec.requires_realtime && <Badge leftSection={<IconActivity size={10} />} color="green">Real-Time</Badge>}
          </Group>
          {spec.quantum_algorithms.length > 0 && (
            <Box mt="sm">
              <Text size="xs" c="dimmed">Quantum Algorithms:</Text>
              <List size="xs" mt={4}>
                {spec.quantum_algorithms.map((a: string) => (
                  <List.Item key={a} icon={<ThemeIcon color="cyan" size={14} radius="xl"><IconCpu size={8} /></ThemeIcon>}>
                    {a}
                  </List.Item>
                ))}
              </List>
            </Box>
          )}
          {spec.robot_types.length > 0 && (
            <Box mt="sm">
              <Text size="xs" c="dimmed">Robot Types:</Text>
              <List size="xs" mt={4}>
                {spec.robot_types.map((r: string) => (
                  <List.Item key={r} icon={<ThemeIcon color="orange" size={14} radius="xl"><IconRobot size={8} /></ThemeIcon>}>
                    {r}
                  </List.Item>
                ))}
              </List>
            </Box>
          )}
        </Card>
      </SimpleGrid>

      {execResult && (
        <Card padding="md" radius="md" mb="lg" style={{ borderColor: execResult.error ? '#ef4444' : '#22c55e' }}>
          <Group justify="space-between" mb="sm">
            <Group>
              {execResult.error
                ? <IconX size={18} color="#ef4444" />
                : <IconCheck size={18} color="#22c55e" />}
              <Text fw={600}>{execResult.error ? 'Execution Failed' : `Execution Complete (${(execResult as Record<string, unknown>).execution_time_ms || '?'}ms)`}</Text>
            </Group>
            <Button size="xs" variant="subtle" onClick={() => setExecResult(null)}>Dismiss</Button>
          </Group>
          <Code block style={{ maxHeight: 300, overflow: 'auto', fontSize: 11 }}>
            {JSON.stringify(execResult, null, 2)}
          </Code>
        </Card>
      )}

      <Tabs defaultValue="agents">
        <Tabs.List>
          <Tabs.Tab value="agents" leftSection={<IconRobot size={14} />}>AI Agents ({spec.agents.length})</Tabs.Tab>
          <Tabs.Tab value="mcp" leftSection={<IconBrain size={14} />}>MCP Tools ({spec.mcp_tools.length})</Tabs.Tab>
          <Tabs.Tab value="workflows" leftSection={<IconActivity size={14} />}>Workflows ({spec.workflows.length})</Tabs.Tab>
          <Tabs.Tab value="rag" leftSection={<IconDatabase size={14} />}>RAG Collections ({spec.rag_collections.length})</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="agents" pt="md">
          {spec.agents.length === 0 ? (
            <Text c="dimmed" py="xl">No agents defined</Text>
          ) : (
            <SimpleGrid cols={{ base: 1, md: 2 }}>
              {spec.agents.map((agent: Record<string, unknown>, i: number) => (
                <Card key={i} padding="md" radius="md" style={{ border: '1px solid #1e293b' }}>
                  <Group gap="sm" mb="xs">
                    <IconRobot size={16} color="var(--accent)" />
                    <Text fw={600} size="sm">{agent.name as string}</Text>
                    <Badge size="xs" color={(agent.tier as string) === 'premium' ? 'violet' : 'green'}>
                      {agent.tier as string}
                    </Badge>
                  </Group>
                  <Text size="xs" c="dimmed">{agent.description as string}</Text>
                  <Group gap="xs" mt="sm">
                    {(agent.capabilities as string[])?.map((c: string) => (
                      <Badge key={c} size="xs" variant="outline" color="gray">{c}</Badge>
                    ))}
                  </Group>
                  <Code block style={{ fontSize: 10, marginTop: 8 }}>
                    Model: {agent.model as string}
                  </Code>
                </Card>
              ))}
            </SimpleGrid>
          )}
        </Tabs.Panel>

        <Tabs.Panel value="mcp" pt="md">
          {spec.mcp_tools.length === 0 ? (
            <Text c="dimmed" py="xl">No MCP tools defined</Text>
          ) : (
            <SimpleGrid cols={{ base: 1, md: 2 }}>
              {spec.mcp_tools.map((tool: Record<string, unknown>, i: number) => (
                <Card key={i} padding="md" radius="md" style={{ border: '1px solid #1e293b' }}>
                  <Text fw={600} size="sm">{tool.name as string}</Text>
                  <Text size="xs" c="dimmed" mt={4}>{tool.description as string}</Text>
                  <Code block style={{ fontSize: 10, marginTop: 8 }}>
                    Required: {(tool.required as string[])?.join(', ') || 'none'}
                  </Code>
                </Card>
              ))}
            </SimpleGrid>
          )}
        </Tabs.Panel>

        <Tabs.Panel value="workflows" pt="md">
          {spec.workflows.length === 0 ? (
            <Text c="dimmed" py="xl">No workflows defined</Text>
          ) : (
            spec.workflows.map((wf: Record<string, unknown>, i: number) => (
              <Card key={i} padding="md" radius="md" mb="sm">
                <Text fw={600} size="sm">{wf.name as string}</Text>
                <Text size="xs" c="dimmed">{wf.description as string}</Text>
                <Timeline active={0} bulletSize={16} lineWidth={2} mt="sm">
                  {(wf.nodes as Record<string, unknown>[])?.map((node: Record<string, unknown>, j: number) => (
                    <Timeline.Item
                      key={j}
                      title={node.name as string}
                      bullet={<IconActivity size={8} />}
                    >
                      <Badge size="xs" color="gray">{node.type as string}</Badge>
                      <Text size="xs" c="dimmed">→ {(node.next as string[])?.join(', ') || 'end'}</Text>
                    </Timeline.Item>
                  ))}
                </Timeline>
              </Card>
            ))
          )}
        </Tabs.Panel>

        <Tabs.Panel value="rag" pt="md">
          {spec.rag_collections.length === 0 ? (
            <Text c="dimmed" py="xl">No RAG collections defined</Text>
          ) : (
            <SimpleGrid cols={{ base: 1, md: 3 }}>
              {spec.rag_collections.map((coll: string, i: number) => (
                <Card key={i} padding="md" radius="md" style={{ border: '1px solid #1e293b' }}>
                  <Group gap="sm">
                    <IconDatabase size={16} color="var(--accent)" />
                    <Text fw={500} size="sm">{coll}</Text>
                  </Group>
                </Card>
              ))}
            </SimpleGrid>
          )}
        </Tabs.Panel>
      </Tabs>
    </Box>
  );
}
