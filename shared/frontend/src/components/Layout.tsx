import { useState, useEffect } from 'react';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import {
  AppShell, NavLink, Text, Group, Box, Tooltip, ActionIcon, Loader, Badge, Menu,
} from '@mantine/core';
import {
  IconLayoutDashboard, IconBrain, IconMessages, IconDatabase, IconRobot,
  IconChartLine, IconBell, IconMicroscope, IconRoute, IconChevronLeft,
  IconChevronRight, IconAlertCircle, IconCheck, IconApps, IconActivity,
  IconRocket, IconShield, IconUsers, IconBug, IconTrendingUp,
  IconCpu, IconCategory, IconSettings, IconNotification,
} from '@tabler/icons-react';
import { api } from '../api/client';

const mainNav = [
  { label: 'Enterprise Dashboard', icon: IconCpu, path: '/' },
  { label: 'Platform Overview', icon: IconApps, path: '/platform' },
  { label: 'Deep Learning', icon: IconBrain, path: '/deep-learning' },
  { label: 'LLM Providers', icon: IconMessages, path: '/llm' },
  { label: 'Vector Stores', icon: IconDatabase, path: '/vector-stores' },
  { label: 'Agent Frameworks', icon: IconRobot, path: '/agents' },
];

const opsNav = [
  { label: 'MLOps', icon: IconMicroscope, path: '/mlops' },
  { label: 'Monitoring', icon: IconBell, path: '/monitoring' },
  { label: 'Inference', icon: IconChartLine, path: '/inference' },
  { label: 'Pipelines', icon: IconRoute, path: '/pipelines' },
];

const enterpriseNav = [
  { label: 'Analytics', icon: IconTrendingUp, path: '/analytics' },
  { label: 'Audit Trail', icon: IconShield, path: '/audit' },
  { label: 'Alerts', icon: IconAlertCircle, path: '/alerts' },
  { label: 'Deployments', icon: IconRocket, path: '/deployments' },
  { label: 'Tenants & RBAC', icon: IconUsers, path: '/tenants' },
  { label: 'System Logs', icon: IconBug, path: '/logs' },
];

export function Layout() {
  const [collapsed, setCollapsed] = useState(false);
  const [healthOk, setHealthOk] = useState<boolean | null>(null);
  const [notifCount, setNotifCount] = useState(0);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    const checkHealth = async () => {
      try {
        const notifs = await api.get<any>('/api/dashboard/notifications', { unread_only: true }).catch(() => ({ notifications: [] }));
        setHealthOk(true);
        setNotifCount(notifs?.notifications?.length || 0);
      } catch {
        setHealthOk(false);
      }
    };
    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  const isActive = (path: string) => {
    if (path === '/') return location.pathname === '/';
    return location.pathname.startsWith(path);
  };

  const sidebarWidth = collapsed ? 64 : 260;

  const renderNavLinks = (items: { label: string; icon: any; path: string }[]) =>
    items.map((item) => (
      <NavLink
        key={item.path}
        label={collapsed ? undefined : item.label}
        leftSection={<item.icon size={18} />}
        active={isActive(item.path)}
        onClick={() => navigate(item.path)}
        styles={{
          root: {
            borderRadius: 6, margin: '2px 0',
            '&[data-active]': { backgroundColor: 'var(--accent) !important' },
            '&:hover': { backgroundColor: 'var(--bg-elevated)' },
          },
          label: { fontSize: 14, fontWeight: 500 },
        }}
      />
    ));

  return (
    <AppShell
      navbar={{ width: sidebarWidth, breakpoint: 0, collapsed: { mobile: collapsed } }}
      padding="md"
      styles={{ main: { backgroundColor: 'var(--bg-primary)', minHeight: '100vh' } }}
    >
      <AppShell.Navbar
        style={{
          backgroundColor: 'var(--bg-surface)', borderRight: '1px solid var(--border)',
          transition: 'width 0.2s ease', overflow: 'hidden',
        }}
      >
        <Box
          style={{
            height: 'var(--header-height)', display: 'flex', alignItems: 'center',
            justifyContent: collapsed ? 'center' : 'space-between',
            padding: collapsed ? 0 : '0 16px', borderBottom: '1px solid var(--border)',
          }}
        >
          {!collapsed ? (
            <Group gap="xs">
              <IconCpu size={24} color="var(--accent)" />
              <div>
                <Text size="sm" fw={700} style={{ color: 'var(--text-primary)' }}>Enterprise AI</Text>
                <Text size="xs" c="dimmed">Platform v3.0</Text>
              </div>
            </Group>
          ) : <IconCpu size={24} color="var(--accent)" />}
          <ActionIcon variant="subtle" size="sm" onClick={() => setCollapsed(!collapsed)} style={{ display: collapsed ? 'none' : 'block' }}>
            <IconChevronLeft size={14} />
          </ActionIcon>
          {collapsed && (
            <ActionIcon variant="subtle" size="sm" onClick={() => setCollapsed(!collapsed)} style={{ position: 'absolute', right: 8 }}>
              <IconChevronRight size={14} />
            </ActionIcon>
          )}
        </Box>

        <Box style={{ flex: 1, overflow: 'auto', padding: collapsed ? '8px 0' : '8px' }}>
          {!collapsed && <Text size="xs" tt="uppercase" c="dimmed" fw={600} px="md" mb="xs">Overview</Text>}
          {renderNavLinks(mainNav)}

          {!collapsed && <Text size="xs" tt="uppercase" c="dimmed" fw={600} px="md" mb="xs" mt="md">Operations</Text>}
          {renderNavLinks(opsNav)}

          {!collapsed && <Text size="xs" tt="uppercase" c="dimmed" fw={600} px="md" mb="xs" mt="md">Enterprise</Text>}
          {renderNavLinks(enterpriseNav)}
        </Box>

        <Box
          style={{
            borderTop: '1px solid var(--border)', padding: collapsed ? '8px' : '12px 16px',
            display: 'flex', alignItems: 'center', justifyContent: collapsed ? 'center' : 'flex-start', gap: 8,
          }}
        >
          {healthOk === null ? (
            <Loader size="xs" />
          ) : healthOk ? (
            <IconCheck size={14} color="var(--success)" />
          ) : (
            <IconAlertCircle size={14} color="var(--error)" />
          )}
          {!collapsed && (
            <>
              <Text size="xs" c="dimmed" style={{ flex: 1 }}>
                {healthOk === null ? 'Checking...' : healthOk ? 'All Systems Online' : 'Connection Error'}
              </Text>
              {notifCount > 0 && (
                <Badge size="xs" color="red" variant="filled" style={{ cursor: 'pointer' }} onClick={() => navigate('/alerts')}>
                  {notifCount}
                </Badge>
              )}
            </>
          )}
        </Box>
      </AppShell.Navbar>

      <AppShell.Main>
        <Box style={{ maxWidth: 1400, margin: '0 auto', animation: 'fadeIn 0.2s ease-out' }}>
          <Outlet />
        </Box>
      </AppShell.Main>
    </AppShell>
  );
}
