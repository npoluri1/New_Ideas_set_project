import { useState, useEffect } from 'react';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import {
  AppShell,
  NavLink,
  Text,
  Group,
  Box,
  Tooltip,
  ActionIcon,
  Loader,
  Burger,
} from '@mantine/core';
import {
  IconLayoutDashboard,
  IconBrain,
  IconMessages,
  IconDatabase,
  IconRobot,
  IconChartLine,
  IconBell,
  IconMicroscope,
  IconRoute,
  IconChevronLeft,
  IconChevronRight,
  IconAlertCircle,
  IconCheck,
  IconApps,
  IconCategory,
} from '@tabler/icons-react';
import { api } from '../api/client';

const navItems = [
  { label: 'Dashboard', icon: IconLayoutDashboard, path: '/' },
  { label: 'Platform', icon: IconApps, path: '/platform' },
  { label: 'Deep Learning', icon: IconBrain, path: '/deep-learning' },
  { label: 'LLM Providers', icon: IconMessages, path: '/llm' },
  { label: 'Vector Stores', icon: IconDatabase, path: '/vector-stores' },
  { label: 'Agent Frameworks', icon: IconRobot, path: '/agents' },
];

const dataItems = [
  { label: 'MLOps', icon: IconMicroscope, path: '/mlops' },
  { label: 'Monitoring', icon: IconBell, path: '/monitoring' },
  { label: 'Inference', icon: IconChartLine, path: '/inference' },
  { label: 'Pipelines', icon: IconRoute, path: '/pipelines' },
];

export function Layout() {
  const [collapsed, setCollapsed] = useState(false);
  const [healthOk, setHealthOk] = useState<boolean | null>(null);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    const checkHealth = async () => {
      try {
        await api.getHealth();
        setHealthOk(true);
      } catch {
        setHealthOk(false);
      }
    };
    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  const sidebarWidth = collapsed ? 64 : 260;

  return (
    <AppShell
      navbar={{
        width: sidebarWidth,
        breakpoint: 0,
        collapsed: { mobile: collapsed },
      }}
      padding="md"
      styles={{
        main: {
          backgroundColor: 'var(--bg-primary)',
          minHeight: '100vh',
        },
      }}
    >
      <AppShell.Navbar
        style={{
          backgroundColor: 'var(--bg-surface)',
          borderRight: '1px solid var(--border)',
          transition: 'width 0.2s ease',
          overflow: 'hidden',
        }}
      >
        <Box
          style={{
            height: 'var(--header-height)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: collapsed ? 'center' : 'space-between',
            padding: collapsed ? 0 : '0 16px',
            borderBottom: '1px solid var(--border)',
          }}
        >
          {!collapsed && (
            <Group gap="xs">
              <IconBrain size={24} color="var(--accent)" />
              <div>
                <Text size="sm" fw={700} style={{ color: 'var(--text-primary)' }}>
                  Universal AI
                </Text>
                <Text size="xs" c="dimmed">
                  Platform
                </Text>
              </div>
            </Group>
          )}
          {collapsed && <IconBrain size={24} color="var(--accent)" />}
          <ActionIcon
            variant="subtle"
            size="sm"
            onClick={() => setCollapsed(!collapsed)}
            style={{ display: collapsed ? 'none' : 'block' }}
          >
            <IconChevronLeft size={14} />
          </ActionIcon>
        </Box>

        <Box style={{ flex: 1, overflow: 'auto', padding: collapsed ? '8px 0' : '8px' }}>
          <Box mb="xs">
            {!collapsed && (
              <Text size="xs" tt="uppercase" c="dimmed" fw={600} px="md" mb="xs">
                Core
              </Text>
            )}
            {navItems.map((item) => (
              <NavLink
                key={item.path}
                label={collapsed ? undefined : item.label}
                leftSection={<item.icon size={18} />}
                active={location.pathname === item.path}
                onClick={() => navigate(item.path)}
                styles={{
                  root: {
                    borderRadius: 6,
                    margin: '2px 0',
                    '&[data-active]': {
                      backgroundColor: 'var(--accent) !important',
                    },
                    '&:hover': {
                      backgroundColor: 'var(--bg-elevated)',
                    },
                  },
                  label: {
                    fontSize: 14,
                    fontWeight: 500,
                  },
                }}
              />
            ))}
          </Box>
          <Box>
            {!collapsed && (
              <Text size="xs" tt="uppercase" c="dimmed" fw={600} px="md" mb="xs" mt="md">
                Operations
              </Text>
            )}
            {dataItems.map((item) => (
              <NavLink
                key={item.path}
                label={collapsed ? undefined : item.label}
                leftSection={<item.icon size={18} />}
                active={location.pathname === item.path}
                onClick={() => navigate(item.path)}
                styles={{
                  root: {
                    borderRadius: 6,
                    margin: '2px 0',
                    '&[data-active]': {
                      backgroundColor: 'var(--accent) !important',
                    },
                    '&:hover': {
                      backgroundColor: 'var(--bg-elevated)',
                    },
                  },
                  label: {
                    fontSize: 14,
                    fontWeight: 500,
                  },
                }}
              />
            ))}
          </Box>
        </Box>

        <Box
          style={{
            borderTop: '1px solid var(--border)',
            padding: collapsed ? '8px' : '12px 16px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: collapsed ? 'center' : 'flex-start',
            gap: 8,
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
            <Text size="xs" c="dimmed">
              {healthOk === null ? 'Checking...' : healthOk ? 'All Systems Online' : 'Connection Error'}
            </Text>
          )}
        </Box>
      </AppShell.Navbar>

      <AppShell.Main>
        <Box
          style={{
            maxWidth: 1400,
            margin: '0 auto',
            animation: 'fadeIn 0.2s ease-out',
          }}
        >
          <Outlet />
        </Box>
      </AppShell.Main>
    </AppShell>
  );
}
