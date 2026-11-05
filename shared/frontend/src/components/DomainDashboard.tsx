import { useState, useEffect } from 'react';
import { Card, Text, Group, Badge, SimpleGrid, Skeleton, Tooltip, Box, Progress } from '@mantine/core';
import {
  IconShoppingCart, IconBuildingBank, IconShield, IconTerminal, IconSchool,
  IconSearch, IconShieldOff, IconWorld, IconBuilding, IconHeartbeat,
  IconAlertTriangle, IconScale, IconTruck, IconActivity, IconBuildingEstate,
  IconRobot, IconCode, IconEye, IconCloud, IconHierarchy, IconMapPin, IconCpu,
} from '@tabler/icons-react';
import { api } from '../api/client';

const ICON_MAP: Record<string, React.ElementType> = {
  shopping_cart: IconShoppingCart, account_balance: IconBuildingBank, security: IconShield,
  terminal: IconTerminal, school: IconSchool, search: IconSearch, gpp_bad: IconShieldOff,
  public: IconWorld, building: IconBuilding, local_hospital: IconHeartbeat,
  warning: IconAlertTriangle, gavel: IconScale, local_shipping: IconTruck,
  monitor_heart: IconActivity, real_estate_agent: IconBuildingEstate,
  precision_manufacturing: IconRobot, code: IconCode, visibility: IconEye,
  cloud: IconCloud, hub: IconHierarchy, location_city: IconMapPin, smart_toy: IconCpu,
};

const COLOR_MAP: Record<string, string> = {
  violet: '#8b5cf6', blue: '#60a5fa', emerald: '#4ade80', red: '#ef4444',
  yellow: '#fbbf24', green: '#22c55e', cyan: '#22d3ee', teal: '#14b8a6',
  amber: '#f59e0b', rose: '#f43f5e', purple: '#a78bfa', gray: '#64748b',
  sky: '#0ea5e9', indigo: '#6366f1', pink: '#ec4899', orange: '#f97316',
};

interface DomainKPI {
  label: string; endpoint: string; field: string; color: string;
}

interface ProjectConfig {
  name: string; icon: string; color: string; features: string[];
  domain_kpis: DomainKPI[];
}

interface DomainMetrics {
  [key: string]: unknown;
}

export function DomainDashboard({ projectName }: { projectName: string }) {
  const [config, setConfig] = useState<ProjectConfig | null>(null);
  const [metrics, setMetrics] = useState<DomainMetrics | null>(null);
  const [configLoading, setConfigLoading] = useState(true);
  const [metricsLoading, setMetricsLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const cfg = await api.get<ProjectConfig>(`/api/dashboard/project/config?project_name=${encodeURIComponent(projectName)}`);
        setConfig(cfg);
        setConfigLoading(false);
      } catch {
        setConfigLoading(false);
      }
    };
    load();
  }, [projectName]);

  useEffect(() => {
    if (!config?.domain_kpis?.length) return;
    const loadMetrics = async () => {
      setMetricsLoading(true);
      const result: DomainMetrics = {};
      try {
        const results = await Promise.allSettled(
          config.domain_kpis.map(kpi =>
            api.get<any>(`/api/dashboard/metrics/${kpi.endpoint}`).catch(() => null)
          )
        );
        config.domain_kpis.forEach((kpi, i) => {
          if (results[i].status === 'fulfilled' && results[i].value) {
            result[kpi.endpoint] = results[i].value;
          }
        });
      } catch {}
      setMetrics(result);
      setMetricsLoading(false);
    };
    loadMetrics();
    const interval = setInterval(loadMetrics, 30000);
    return () => clearInterval(interval);
  }, [config]);

  if (configLoading) {
    return <SimpleGrid cols={{ base: 2, sm: 4 }} mb="lg">{Array.from({ length: 4 }).map((_, i) => <Card key={i} padding="md" radius="md"><Skeleton height={80} /></Card>)}</SimpleGrid>;
  }

  if (!config) return null;

  const IconComp = ICON_MAP[config.icon] || IconCpu;

  const getMetricValue = (kpi: DomainKPI): string => {
    const data = metrics?.[kpi.endpoint] as Record<string, unknown> | undefined;
    if (!data) return '--';
    const keys = kpi.field.split('.');
    let val: unknown = data;
    for (const k of keys) {
      if (val && typeof val === 'object') val = (val as Record<string, unknown>)[k];
      else return '--';
    }
    if (typeof val === 'number') return val.toLocaleString();
    return String(val ?? '--');
  };

  return (
    <Card padding="lg" radius="md" mb="lg" style={{ borderLeft: `4px solid ${config.color}` }}>
      <Group justify="space-between" mb="md">
        <Group gap="sm">
          <IconComp size={24} color={config.color} />
          <div>
            <Text fw={600} size="md" style={{ color: 'var(--text-primary)' }}>{config.name}</Text>
            {config.features?.length > 0 && (
              <Group gap="xs" mt={4}>
                {config.features.map(f => <Badge key={f} size="sm" variant="light" color="gray">{f}</Badge>)}
              </Group>
            )}
          </div>
        </Group>
        <Badge size="sm" color="green" variant="dot">Connected</Badge>
      </Group>
      <SimpleGrid cols={{ base: 2, sm: 4, md: config.domain_kpis.length > 4 ? 6 : 4 }} spacing="md">
        {config.domain_kpis.map(kpi => {
          const isLoading = metricsLoading;
          const val = getMetricValue(kpi);
          const barColor = COLOR_MAP[kpi.color] || 'var(--accent)';
          const barVal = typeof val === 'number' ? Math.min(val as number, 100) : 0;
          return (
            <Card key={kpi.label} padding="sm" radius="md" style={{ background: '#0a0a1a', border: '1px solid #1e293b' }}>
              <Text size="xs" c="dimmed" tt="uppercase" fw={600} mb="xs">{kpi.label}</Text>
              {isLoading ? (
                <Skeleton height={28} width="60%" />
              ) : (
                <Text size="28px" fw={700} style={{ color: barColor }}>{val}</Text>
              )}
              {typeof getMetricValue(kpi) === 'number' && (
                <Box mt={4}>
                  <Progress value={barVal} color={kpi.color} size="xs" />
                </Box>
              )}
            </Card>
          );
        })}
      </SimpleGrid>
    </Card>
  );
}
