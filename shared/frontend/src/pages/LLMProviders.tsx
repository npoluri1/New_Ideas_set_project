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
  Textarea,
  Select,
  Loader,
  Alert,
  Center,
  Table,
  Badge,
  ScrollArea,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import {
  IconMessages,
  IconAlertCircle,
  IconCheck,
  IconSend,
  IconBrandOpenai,
  IconChartBar,
} from '@tabler/icons-react';
import { ChatBubble } from '../components/ChatBubble';
import { StatusBadge } from '../components/StatusBadge';
import { api } from '../api/client';
import type { LLMProvider, LLMModel, ChatMessage } from '../types';

const providerIcons: Record<string, React.ReactNode> = {
  openai: <IconBrandOpenai size={20} />,
  anthropic: <IconMessages size={20} />,
  google: <IconMessages size={20} />,
  llama: <IconMessages size={20} />,
  mistral: <IconMessages size={20} />,
  cohere: <IconMessages size={20} />,
};

export default function LLMProviders() {
  const [activeTab, setActiveTab] = useState<string | null>('providers');
  const [providers, setProviders] = useState<LLMProvider[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [selectedProvider, setSelectedProvider] = useState<string>('');
  const [selectedModel, setSelectedModel] = useState<string>('');
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [streamingContent, setStreamingContent] = useState('');
  const [chatError, setChatError] = useState<string | null>(null);

  useEffect(() => {
    const fetchProviders = async () => {
      try {
        setLoading(true);
        const res = await api.getLLMProviders();
        setProviders(res.providers);
        if (res.providers.length > 0) {
          setSelectedProvider(res.providers[0].id);
          if (res.providers[0].models.length > 0) {
            setSelectedModel(res.providers[0].models[0].id);
          }
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load providers');
      } finally {
        setLoading(false);
      }
    };
    fetchProviders();
  }, []);

  const currentProvider = providers.find((p) => p.id === selectedProvider);
  const availableModels = currentProvider?.models || [];

  const handleSend = async () => {
    if (!input.trim() || !selectedModel) return;
    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: input,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setSending(true);
    setChatError(null);
    setStreamingContent('');

    try {
      const res = await api.sendChatMessage(selectedProvider, selectedModel, [...messages, userMessage]);
      setMessages((prev) => [...prev, res]);
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Chat failed';
      setChatError(msg);
      setMessages((prev) => [...prev, {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `Error: ${msg}`,
        timestamp: new Date().toISOString(),
      }]);
    } finally {
      setSending(false);
      setStreamingContent('');
    }
  };

  const handleStartStreaming = async () => {
    if (!input.trim() || !selectedModel) return;
    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: input,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setSending(true);
    setChatError(null);
    setStreamingContent('');

    try {
      const res = await api.sendChatMessage(selectedProvider, selectedModel, [...messages, userMessage]);
      setMessages((prev) => [...prev, res]);
    } catch (err) {
      setChatError(err instanceof Error ? err.message : 'Streaming failed');
    } finally {
      setSending(false);
    }
  };

  const clearChat = () => {
    setMessages([]);
    setStreamingContent('');
    setChatError(null);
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
          <Title order={2} style={{ color: 'var(--text-primary)' }}>LLM Providers</Title>
          <Text size="sm" c="dimmed" mt={4}>Chat with models from multiple providers</Text>
        </div>
      </Group>

      <Tabs value={activeTab} onChange={setActiveTab}>
        <Tabs.List mb="md">
          <Tabs.Tab value="providers" leftSection={<IconMessages size={16} />}>Providers</Tabs.Tab>
          <Tabs.Tab value="chat" leftSection={<IconSend size={16} />}>Chat Playground</Tabs.Tab>
          <Tabs.Tab value="compare" leftSection={<IconChartBar size={16} />}>Model Comparison</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="providers">
          {loading ? (
            <Center py="xl"><Loader /></Center>
          ) : providers.length === 0 ? (
            <Center py="xl"><Text c="dimmed">No providers available</Text></Center>
          ) : (
            <SimpleGrid cols={{ base: 1, sm: 2, md: 3 }}>
              {providers.map((p) => (
                <Card key={p.id} padding="lg" radius="md">
                  <Group justify="space-between" mb="sm">
                    <Group gap="sm">
                      {providerIcons[p.id] || <IconMessages size={20} />}
                      <div>
                        <Text fw={600} size="sm">{p.name}</Text>
                        <Text size="xs" c="dimmed">{p.models.length} models</Text>
                      </div>
                    </Group>
                    <StatusBadge status={p.status} />
                  </Group>
                  <Text size="sm" c="dimmed" mb="md">{p.description}</Text>
                  <Box>
                    {p.models.slice(0, 3).map((m) => (
                      <Badge key={m.id} variant="outline" size="sm" mb={4} mr={4}>
                        {m.name}
                      </Badge>
                    ))}
                    {p.models.length > 3 && (
                      <Text size="xs" c="dimmed">+{p.models.length - 3} more</Text>
                    )}
                  </Box>
                </Card>
              ))}
            </SimpleGrid>
          )}
        </Tabs.Panel>

        <Tabs.Panel value="chat">
          <SimpleGrid cols={{ base: 1, md: 3 }} spacing="md">
            <Card padding="lg" radius="md">
              <Text fw={600} size="sm" mb="md">Configuration</Text>
              <Select
                label="Provider"
                data={providers.map((p) => ({ value: p.id, label: p.name }))}
                value={selectedProvider}
                onChange={(v) => {
                  setSelectedProvider(v || '');
                  const prov = providers.find((p) => p.id === v);
                  if (prov?.models.length) setSelectedModel(prov.models[0].id);
                }}
                mb="sm"
              />
              <Select
                label="Model"
                data={availableModels.map((m) => ({ value: m.id, label: m.name }))}
                value={selectedModel}
                onChange={(v) => setSelectedModel(v || '')}
                mb="md"
              />
              <Button variant="outline" color="gray" fullWidth onClick={clearChat} size="sm">
                Clear Chat
              </Button>
            </Card>

            <Card padding="lg" radius="md" style={{ gridColumn: 'span 2' }}>
              <Box
                style={{
                  height: 400,
                  overflow: 'auto',
                  marginBottom: 16,
                  padding: '8px 0',
                }}
              >
                {messages.length === 0 && !sending ? (
                  <Center py="xl">
                    <Text c="dimmed" size="sm">Send a message to start chatting</Text>
                  </Center>
                ) : (
                  <>
                    {messages.map((msg) => (
                      <ChatBubble key={msg.id} message={msg} />
                    ))}
                    {sending && streamingContent && (
                      <ChatBubble
                        message={{
                          id: 'streaming',
                          role: 'assistant',
                          content: streamingContent,
                          timestamp: new Date().toISOString(),
                        }}
                        isStreaming
                      />
                    )}
                    {sending && !streamingContent && (
                      <Box py="md" style={{ textAlign: 'center' }}>
                        <Loader size="sm" />
                      </Box>
                    )}
                  </>
                )}
              </Box>
              {chatError && (
                <Alert icon={<IconAlertCircle size={14} />} color="red" mb="sm" py="xs">
                  {chatError}
                </Alert>
              )}
              <Group gap="sm">
                <Textarea
                  placeholder="Type your message..."
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  minRows={2}
                  maxRows={4}
                  style={{ flex: 1 }}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault();
                      handleSend();
                    }
                  }}
                />
                <Button
                  onClick={handleSend}
                  loading={sending}
                  disabled={!input.trim() || !selectedModel}
                  style={{ alignSelf: 'flex-end' }}
                >
                  Send
                </Button>
              </Group>
            </Card>
          </SimpleGrid>
        </Tabs.Panel>

        <Tabs.Panel value="compare">
          <Card padding="lg" radius="md">
            <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
              Model Comparison
            </Title>
            {loading ? (
              <Center py="xl"><Loader /></Center>
            ) : providers.length === 0 ? (
              <Center py="xl"><Text c="dimmed">No models to compare</Text></Center>
            ) : (
              <ScrollArea>
                <Table>
                  <Table.Thead>
                    <Table.Tr>
                      <Table.Th>Model</Table.Th>
                      <Table.Th>Provider</Table.Th>
                      <Table.Th>Context Length</Table.Th>
                      <Table.Th>Input Price (per 1K)</Table.Th>
                      <Table.Th>Output Price (per 1K)</Table.Th>
                      <Table.Th>Capabilities</Table.Th>
                    </Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    {providers.flatMap((p) =>
                      p.models.map((m) => (
                        <Table.Tr key={m.id}>
                          <Table.Td>
                            <Text size="sm" fw={500}>{m.name}</Text>
                          </Table.Td>
                          <Table.Td>
                            <Badge variant="outline" size="sm">{p.name}</Badge>
                          </Table.Td>
                          <Table.Td>
                            <Text size="sm">{(m.contextLength / 1000).toFixed(0)}K</Text>
                          </Table.Td>
                          <Table.Td>
                            <Text size="sm">${m.pricing.input.toFixed(4)}</Text>
                          </Table.Td>
                          <Table.Td>
                            <Text size="sm">${m.pricing.output.toFixed(4)}</Text>
                          </Table.Td>
                          <Table.Td>
                            <Group gap={4}>
                              {m.capabilities.map((cap) => (
                                <Badge key={cap} size="xs" variant="light">
                                  {cap}
                                </Badge>
                              ))}
                            </Group>
                          </Table.Td>
                        </Table.Tr>
                      ))
                    )}
                  </Table.Tbody>
                </Table>
              </ScrollArea>
            )}
          </Card>
        </Tabs.Panel>
      </Tabs>
    </Box>
  );
}
