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
  NumberInput,
  Loader,
  Alert,
  Center,
  Table,
  ScrollArea,
  Badge,
} from '@mantine/core';
import {
  IconDatabase,
  IconSearch,
  IconAlertCircle,
  IconTable,
} from '@tabler/icons-react';
import { CodeBlock } from '../components/CodeBlock';
import { StatusBadge } from '../components/StatusBadge';
import { api } from '../api/client';
import type { VectorStore, Collection, VectorSearchResult } from '../types';

export default function VectorStores() {
  const [activeTab, setActiveTab] = useState<string | null>('stores');
  const [stores, setStores] = useState<VectorStore[]>([]);
  const [collections, setCollections] = useState<Collection[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [selectedStore, setSelectedStore] = useState<string>('');
  const [selectedCollection, setSelectedCollection] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState('');
  const [topK, setTopK] = useState(10);
  const [searchResults, setSearchResults] = useState<VectorSearchResult[]>([]);
  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [collectionsLoading, setCollectionsLoading] = useState(false);

  useEffect(() => {
    const fetchStores = async () => {
      try {
        setLoading(true);
        const res = await api.getVectorStores();
        setStores(res.stores);
        if (res.stores.length > 0) {
          setSelectedStore(res.stores[0].id);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load vector stores');
      } finally {
        setLoading(false);
      }
    };
    fetchStores();
  }, []);

  useEffect(() => {
    if (!selectedStore) return;
    const fetchCollections = async () => {
      try {
        setCollectionsLoading(true);
        const res = await api.getCollections(selectedStore);
        setCollections(res.collections);
        if (res.collections.length > 0) {
          setSelectedCollection(res.collections[0].id);
        }
      } catch {
        setCollections([]);
      } finally {
        setCollectionsLoading(false);
      }
    };
    fetchCollections();
  }, [selectedStore]);

  const currentStore = stores.find((s) => s.id === selectedStore);

  const handleSearch = async () => {
    if (!searchQuery.trim() || !selectedStore || !selectedCollection) return;
    try {
      setSearching(true);
      setSearchError(null);
      const res = await api.vectorSearch(selectedStore, selectedCollection, searchQuery, topK);
      setSearchResults(res.results);
    } catch (err) {
      setSearchError(err instanceof Error ? err.message : 'Search failed');
    } finally {
      setSearching(false);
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
          <Title order={2} style={{ color: 'var(--text-primary)' }}>Vector Stores</Title>
          <Text size="sm" c="dimmed" mt={4}>Manage vector databases and embeddings</Text>
        </div>
      </Group>

      <Tabs value={activeTab} onChange={setActiveTab}>
        <Tabs.List mb="md">
          <Tabs.Tab value="stores" leftSection={<IconDatabase size={16} />}>Stores</Tabs.Tab>
          <Tabs.Tab value="collections" leftSection={<IconTable size={16} />}>Collections</Tabs.Tab>
          <Tabs.Tab value="search" leftSection={<IconSearch size={16} />}>Vector Search</Tabs.Tab>
        </Tabs.List>

        <Tabs.Panel value="stores">
          {loading ? (
            <Center py="xl"><Loader /></Center>
          ) : stores.length === 0 ? (
            <Center py="xl"><Text c="dimmed">No vector stores configured</Text></Center>
          ) : (
            <SimpleGrid cols={{ base: 1, sm: 2, md: 3 }}>
              {stores.map((s) => (
                <Card key={s.id} padding="lg" radius="md">
                  <Group justify="space-between" mb="sm">
                    <Group gap="sm">
                      <IconDatabase size={20} color="var(--accent)" />
                      <div>
                        <Text fw={600} size="sm">{s.name}</Text>
                        <Badge variant="outline" size="xs">{s.type}</Badge>
                      </div>
                    </Group>
                    <StatusBadge status={s.status} />
                  </Group>
                  <SimpleGrid cols={2} spacing="xs" mt="md">
                    <Box>
                      <Text size="xs" c="dimmed">Dimensions</Text>
                      <Text fw={600} size="sm">{s.dimensions}</Text>
                    </Box>
                    <Box>
                      <Text size="xs" c="dimmed">Collections</Text>
                      <Text fw={600} size="sm">{s.collectionCount}</Text>
                    </Box>
                    <Box>
                      <Text size="xs" c="dimmed">Documents</Text>
                      <Text fw={600} size="sm">{s.documentCount}</Text>
                    </Box>
                  </SimpleGrid>
                </Card>
              ))}
            </SimpleGrid>
          )}
        </Tabs.Panel>

        <Tabs.Panel value="collections">
          <Card padding="lg" radius="md">
            <Group mb="md">
              <Select
                label="Vector Store"
                data={stores.map((s) => ({ value: s.id, label: s.name }))}
                value={selectedStore}
                onChange={(v) => setSelectedStore(v || '')}
                style={{ flex: 1 }}
              />
            </Group>
            {collectionsLoading ? (
              <Center py="xl"><Loader /></Center>
            ) : collections.length === 0 ? (
              <Center py="xl"><Text c="dimmed">No collections in this store</Text></Center>
            ) : (
              <ScrollArea>
                <Table>
                  <Table.Thead>
                    <Table.Tr>
                      <Table.Th>Name</Table.Th>
                      <Table.Th>Dimensions</Table.Th>
                      <Table.Th>Documents</Table.Th>
                      <Table.Th>Metric</Table.Th>
                    </Table.Tr>
                  </Table.Thead>
                  <Table.Tbody>
                    {collections.map((c) => (
                      <Table.Tr key={c.id}>
                        <Table.Td><Text fw={500} size="sm">{c.name}</Text></Table.Td>
                        <Table.Td><Text size="sm">{c.dimension}</Text></Table.Td>
                        <Table.Td><Text size="sm">{c.documentCount}</Text></Table.Td>
                        <Table.Td><Badge variant="outline" size="sm">{c.metric}</Badge></Table.Td>
                      </Table.Tr>
                    ))}
                  </Table.Tbody>
                </Table>
              </ScrollArea>
            )}
          </Card>
        </Tabs.Panel>

        <Tabs.Panel value="search">
          <Card padding="lg" radius="md">
            <Title order={4} mb="md" style={{ color: 'var(--text-primary)' }}>
              Vector Search Playground
            </Title>
            <SimpleGrid cols={{ base: 1, md: 3 }} spacing="md" mb="md">
              <Select
                label="Vector Store"
                data={stores.map((s) => ({ value: s.id, label: s.name }))}
                value={selectedStore}
                onChange={(v) => setSelectedStore(v || '')}
              />
              <Select
                label="Collection"
                data={collections.map((c) => ({ value: c.id, label: c.name }))}
                value={selectedCollection}
                onChange={(v) => setSelectedCollection(v || '')}
                disabled={collections.length === 0}
              />
              <NumberInput
                label="Top K Results"
                value={topK}
                onChange={(v) => setTopK(Number(v) || 5)}
                min={1}
                max={100}
              />
            </SimpleGrid>
            <Group align="flex-end" mb="md">
              <TextInput
                label="Search Query"
                placeholder="Enter search text..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                style={{ flex: 1 }}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') handleSearch();
                }}
              />
              <Button
                leftSection={<IconSearch size={16} />}
                onClick={handleSearch}
                loading={searching}
                disabled={!searchQuery.trim() || !selectedCollection}
              >
                Search
              </Button>
            </Group>

            {searchError && (
              <Alert icon={<IconAlertCircle size={14} />} color="red" mb="md">{searchError}</Alert>
            )}

            {searchResults.length > 0 ? (
              <Box>
                <Text size="sm" fw={600} mb="sm">
                  Results ({searchResults.length})
                </Text>
                {searchResults.map((r, i) => (
                  <Card key={r.id} padding="md" radius="md" mb="sm">
                    <Group justify="space-between" mb="xs">
                      <Badge size="sm">Score: {r.score.toFixed(4)}</Badge>
                      <Text size="xs" c="dimmed">#{i + 1}</Text>
                    </Group>
                    <Text size="sm" mb="xs">{r.content}</Text>
                    {Object.keys(r.metadata).length > 0 && (
                      <CodeBlock
                        code={JSON.stringify(r.metadata, null, 2)}
                        language="json"
                        title="Metadata"
                        maxHeight={120}
                      />
                    )}
                  </Card>
                ))}
              </Box>
            ) : (
              !searching && (
                <Center py="xl">
                  <Text c="dimmed">Run a search to see results</Text>
                </Center>
              )
            )}
          </Card>
        </Tabs.Panel>
      </Tabs>
    </Box>
  );
}
