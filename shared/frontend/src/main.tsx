import React from 'react';
import ReactDOM from 'react-dom/client';
import { MantineProvider } from '@mantine/core';
import { Notifications } from '@mantine/notifications';
import { BrowserRouter } from 'react-router-dom';
import App from './App';
import '@mantine/core/styles.css';
import '@mantine/notifications/styles.css';
import './styles/global.css';

const theme = {
  primaryColor: 'red',
  primaryShade: 7 as const,
  colors: {
    dark: [
      '#eaeaea',
      '#c9c9d4',
      '#a0a0b8',
      '#6c6c8a',
      '#2a2a4a',
      '#1a1a2e',
      '#16213e',
      '#0a0a1a',
      '#080814',
      '#050510',
    ] as [string, string, string, string, string, string, string, string, string, string],
    red: [
      '#fce4ec',
      '#f8bbd0',
      '#f48fb1',
      '#f06292',
      '#ec407a',
      '#e94560',
      '#d63851',
      '#c62840',
      '#b71c32',
      '#a01228',
    ] as [string, string, string, string, string, string, string, string, string, string],
  },
  fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif",
  fontFamilyMonospace: "'SF Mono', 'Fira Code', 'Fira Mono', 'Roboto Mono', monospace",
  defaultRadius: 'md',
};

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <MantineProvider theme={theme} defaultColorScheme="dark">
      <Notifications position="top-right" />
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </MantineProvider>
  </React.StrictMode>
);
