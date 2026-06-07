import { Box, Text, ActionIcon, Tooltip, Group } from '@mantine/core';
import { IconCopy, IconCheck } from '@tabler/icons-react';
import { useState } from 'react';

interface CodeBlockProps {
  code: string;
  language?: string;
  title?: string;
  maxHeight?: number;
}

export function CodeBlock({ code, language, title, maxHeight }: CodeBlockProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <Box
      style={{
        backgroundColor: '#0d0d1a',
        borderRadius: 8,
        border: '1px solid var(--border)',
        overflow: 'hidden',
      }}
    >
      {(title || language) && (
        <Box
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            padding: '8px 12px',
            borderBottom: '1px solid var(--border)',
            backgroundColor: '#111122',
          }}
        >
          <Group gap="xs">
            {language && (
              <Text size="xs" c="dimmed" tt="uppercase" fw={600}>
                {language}
              </Text>
            )}
            {title && (
              <Text size="xs" c="dimmed">
                {title}
              </Text>
            )}
          </Group>
          <Tooltip label={copied ? 'Copied' : 'Copy code'}>
            <ActionIcon size="sm" variant="subtle" onClick={handleCopy}>
              {copied ? <IconCheck size={14} /> : <IconCopy size={14} />}
            </ActionIcon>
          </Tooltip>
        </Box>
      )}
      <Box
        component="pre"
        style={{
          padding: 16,
          margin: 0,
          overflow: 'auto',
          maxHeight: maxHeight || 400,
          fontSize: 13,
          lineHeight: 1.6,
          fontFamily: "'SF Mono', 'Fira Code', 'Fira Mono', 'Roboto Mono', monospace",
          color: '#e2e8f0',
        }}
      >
        <code>{code}</code>
      </Box>
    </Box>
  );
}

