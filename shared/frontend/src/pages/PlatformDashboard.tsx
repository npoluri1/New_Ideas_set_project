import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  SimpleGrid, Card, Text, Group, Title, Button, Box, Skeleton, Center, Alert,
  Badge, ScrollArea, Tooltip, ActionIcon, TextInput, Select, RingProgress,
  Table,
} from '@mantine/core';
import {
  IconLayoutDashboard, IconRobot, IconBrain, IconDatabase, IconChartLine,
  IconAlertCircle, IconArrowRight, IconSearch, IconCategory, IconCpu,
  IconCoins, IconFlame, IconRefresh, IconPlayerPlay, IconActivity,
} from '@tabler/icons-react';
import { MetricCard } from '../components/MetricCard';
import { api } from '../api/client';

interface ProjectInfo {
  name: string;
  display_name: string;
  description: string;
  category: string;
  tech_stack: string[];
  agent_count: number;
  mcp_tools: number;
  workflows: number;
  model_tier: string;
  use_quantum: boolean;
  use_robotics: boolean;
}

interface DashboardHome {
  total_projects: number;
  total_agents: number;
  total_workflows: number;
  total_robots: number;
  total_tools: number;
  categories: Record<string, number>;
  models_available: { free: number; premium: number };
}

const categoryColors: Record<string, string> = {
  ai: 'violet',
  agent: 'green',
  quantum: 'teal',
  robotics: 'blue',
  agi: 'indigo',
  hybrid: 'pink',
  infrastructure: 'gray',
  industry: 'yellow',
  autonomous: 'orange',
  digital_twin: 'cyan',
  cybersecurity: 'red',
  finance: 'yellow',
  healthcare: 'pink',
  manufacturing: 'orange',
};

export default function PlatformDashboard() {
  const [home, setHome] = useState<DashboardHome | null>(null);
  const [projects, setProjects] = useState<ProjectInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<string>('');
  const [executing, setExecuting] = useState<string | null>(null);
  const navigate = useNavigate();

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const [homeData, projData] = await Promise.all([
        api.getPlatformDashboard(),
        api.getPlatformProjects(categoryFilter, 100, 0),
      ]);
      setHome(homeData);
      setProjects(projData.projects);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load');
    } finally {
      setLoading(false);
    }
  }, [categoryFilter]);

  useEffect(() => { fetchData(); }, [fetchData]);

  const handleExecute = async (name: string) => {
    setExecuting(name);
    try {
      await api.executeProject(name);
    } catch (err) {
      console.error('Execute failed:', err);
    } finally {
      setExecuting(null);
    }
  };

  const filteredProjects = projects.filter(p =>
    !search || p.display_name.toLowerCase().includes(search.toLowerCase()) ||
    p.name.toLowerCase().includes(search.toLowerCase())
  );

  const categories = home?.categories ? Object.entries(home.categories).filter(([, c]) => c > 0) : [];

  if (error) {
    return (
      <Box p="xl">
        <Alert icon={<IconAlertCircle size={16} />} title="Error" color="red">{error}</Alert>
      </Box>
    );
  }

  return (
    <Box p="md">
      <Group justify="space-between" mb="lg">
        <div>
          <Title order={2} style={{ color: 'var(--text-primary)' }}>
            Universal AI Platform — {home?.total_projects || 0} Projects
          </Title>
          <Text size="sm" c="dimmed" mt={4}>
            All 256 next-generation AI projects with real-time execution
          </Text>
        </div>
        <Group gap="xs">
          <Button variant="light" color="blue" leftSection={<IconRefresh size={14} />}
            onClick={fetchData} loading={loading} size="sm">
            Refresh
          </Button>
          <Button variant="light" color="green" leftSection={<IconPlayerPlay size={14} />}
            onClick={async () => { await api.executeAllProjects(); fetchData(); }} size="sm">
            Run All
          </Button>
        </Group>
      </Group>

      <SimpleGrid cols={{ base: 2, sm: 4, md: 8 }} mb="lg">
        {loading ? Array.from({ length: 8 }).map((_, i) => (
          <Card key={i} padding="sm" radius="md"><Skeleton height={60} /></Card>
        )) : (
          <>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: '#16213e' }}>
              <Text size="28px" fw={700} c="blue">{home?.total_projects || 0}</Text>
              <Text size="xs" c="dimmed">Projects</Text>
            </Card>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: '#1a1a2e' }}>
              <Text size="28px" fw={700} c="green">{home?.total_agents || 0}</Text>
              <Text size="xs" c="dimmed">AI Agents</Text>
            </Card>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: '#2d1b2e' }}>
              <Text size="28px" fw={700} c="pink">{home?.total_tools || 0}</Text>
              <Text size="xs" c="dimmed">MCP Tools</Text>
            </Card>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: '#1a2e1a' }}>
              <Text size="28px" fw={700} c="teal">{home?.total_workflows || 0}</Text>
              <Text size="xs" c="dimmed">Workflows</Text>
            </Card>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: '#1e1a2e' }}>
              <Text size="28px" fw={700} c="violet">
                {(home?.models_available?.free || 0) + (home?.models_available?.premium || 0)}
              </Text>
              <Text size="xs" c="dimmed">AI Models</Text>
            </Card>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: '#2e2e1a' }}>
              <Text size="28px" fw={700} c="yellow">{home?.total_robots || 0}</Text>
              <Text size="xs" c="dimmed">Robots</Text>
            </Card>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: '#0a2e2e' }}>
              <Text size="28px" fw={700} c="cyan">{Object.keys(categories).length}</Text>
              <Text size="xs" c="dimmed">Categories</Text>
            </Card>
            <Card padding="sm" radius="md" style={{ textAlign: 'center', background: '#2e1a1a' }}>
              <Text size="28px" fw={700} c="red">{home?.total_tools || 0}</Text>
              <Text size="xs" c="dimmed">Total Tools</Text>
            </Card>
          </>
        )}
      </SimpleGrid>

      <Card padding="lg" radius="md" mb="lg">
        <Group justify="space-between" mb="md">
          <Title order={4}>Project Categories</Title>
        </Group>
        <SimpleGrid cols={{ base: 2, sm: 3, md: 5, lg: 7 }}>
          {categories.map(([cat, count]) => (
            <Box
              key={cat}
              style={{
                padding: '12px', borderRadius: 8, textAlign: 'center', cursor: 'pointer',
                background: categoryFilter === cat ? '#1e3a5f' : '#0a0a1a',
                border: categoryFilter === cat ? '1px solid #60a5fa' : '1px solid #1e293b',
                transition: 'all 0.2s',
              }}
              onClick={() => setCategoryFilter(categoryFilter === cat ? '' : cat)}
            >
              <Badge color={categoryColors[cat] || 'gray'} size="lg" variant="filled">
                {cat.replace('_', ' ').toUpperCase()}
              </Badge>
              <Text size="24px" fw={700} mt={6}>{count as number}</Text>
              <Text size="xs" c="dimmed">projects</Text>
            </Box>
          ))}
        </SimpleGrid>
      </Card>

      <Card padding="lg" radius="md">
        <Group justify="space-between" mb="md">
          <Title order={4}>
            {categoryFilter ? `${categoryFilter.replace('_', ' ').toUpperCase()} Projects` : 'All Projects'}
            <Text span size="sm" c="dimmed" ml="sm">({filteredProjects.length})</Text>
          </Title>
          <Group gap="sm">
            <TextInput
              placeholder="Search projects..."
              value={search}
              onChange={(e) => setSearch(e.currentTarget.value)}
              leftSection={<IconSearch size={14} />}
              style={{ width: 250 }}
              size="sm"
            />
            <Select
              placeholder="Category"
              value={categoryFilter}
              onChange={(v) => setCategoryFilter(v || '')}
              data={[
                { value: '', label: 'All' },
                ...categories.map(([c]) => ({ value: c, label: c.replace('_', ' ').toUpperCase() })),
              ]}
              size="sm"
              style={{ width: 150 }}
              clearable
            />
          </Group>
        </Group>

        <ScrollArea style={{ height: 'calc(100vh - 500px)', minHeight: 400 }}>
          {loading ? (
            Array.from({ length: 10 }).map((_, i) => (
              <Skeleton key={i} height={36} mb="xs" />
            ))
          ) : filteredProjects.length === 0 ? (
            <Center py="xl"><Text c="dimmed">No projects found</Text></Center>
          ) : (
            <Table>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Project</Table.Th>
                  <Table.Th>Category</Table.Th>
                  <Table.Th>Tech Stack</Table.Th>
                  <Table.Th>Agents</Table.Th>
                  <Table.Th>Model Tier</Table.Th>
                  <Table.Th>Features</Table.Th>
                  <Table.Th>Actions</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {filteredProjects.map((p) => (
                  <Table.Tr
                    key={p.name}
                    style={{ cursor: 'pointer' }}
                    onClick={() => navigate(`/platform/project/${p.name}`)}
                  >
                    <Table.Td>
                      <Group gap="xs">
                        <Text fw={500} size="sm">{p.display_name}</Text>
                      </Group>
                    </Table.Td>
                    <Table.Td>
                      <Badge color={categoryColors[p.category] || 'gray'} size="sm" variant="light">
                        {p.category}
                      </Badge>
                    </Table.Td>
                    <Table.Td>
                      <Group gap={4}>
                        {p.tech_stack.slice(0, 3).map((t: string) => (
                          <Badge key={t} size="xs" variant="outline" color="gray">{t}</Badge>
                        ))}
                      </Group>
                    </Table.Td>
                    <Table.Td>
                      <Group gap={4}>
                        <IconRobot size={14} />
                        <Text size="sm">{p.agent_count}</Text>
                      </Group>
                    </Table.Td>
                    <Table.Td>
                      <Badge color={p.model_tier === 'premium' ? 'violet' : 'green'} size="sm">
                        {p.model_tier}
                      </Badge>
                    </Table.Td>
                    <Table.Td>
                      <Group gap={4}>
                        {p.use_quantum && <Tooltip label="Quantum"><IconCpu size={14} color="cyan" /></Tooltip>}
                        {p.use_robotics && <Tooltip label="Robotics"><IconRobot size={14} color="orange" /></Tooltip>}
                      </Group>
                    </Table.Td>
                    <Table.Td>
                      <Button
                        size="xs"
                        variant="light"
                        color="blue"
                        rightSection={<IconArrowRight size={12} />}
                        onClick={(e) => { e.stopPropagation(); navigate(`/platform/project/${p.name}`); }}
                      >
                        Details
                      </Button>
                      <Button
                        size="xs"
                        variant="subtle"
                        color="green"
                        ml="xs"
                        loading={executing === p.name}
                        onClick={(e) => { e.stopPropagation(); handleExecute(p.name); }}
                      >
                        Run
                      </Button>
                    </Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          )}
        </ScrollArea>
      </Card>
    </Box>
  );
}
