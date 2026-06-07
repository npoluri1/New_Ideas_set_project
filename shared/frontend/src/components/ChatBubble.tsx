import { Box, Text, Group } from '@mantine/core';
import { IconRobot, IconUser } from '@tabler/icons-react';
import type { ChatMessage } from '../types';

interface ChatBubbleProps {
  message: ChatMessage;
  isStreaming?: boolean;
}

export function ChatBubble({ message, isStreaming }: ChatBubbleProps) {
  const isUser = message.role === 'user';
  const isSystem = message.role === 'system';

  if (isSystem) {
    return (
      <Box
        py="xs"
        px="md"
        style={{
          textAlign: 'center',
          backgroundColor: 'var(--bg-elevated)',
          borderRadius: 8,
          margin: '4px auto',
          maxWidth: '80%',
        }}
      >
        <Text size="xs" c="dimmed">
          {message.content}
        </Text>
      </Box>
    );
  }

  return (
    <Box
      style={{
        display: 'flex',
        flexDirection: isUser ? 'row-reverse' : 'row',
        gap: 10,
        marginBottom: 12,
        animation: 'slideIn 0.2s ease-out',
      }}
    >
      <Box
        style={{
          width: 32,
          height: 32,
          borderRadius: 8,
          backgroundColor: isUser ? 'var(--accent)' : 'var(--bg-elevated)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexShrink: 0,
        }}
      >
        {isUser ? <IconUser size={16} /> : <IconRobot size={16} />}
      </Box>
      <Box
        style={{
          maxWidth: '70%',
          padding: '10px 14px',
          borderRadius: 12,
          backgroundColor: isUser ? 'var(--accent)' : 'var(--bg-elevated)',
          borderBottomRightRadius: isUser ? 4 : 12,
          borderBottomLeftRadius: isUser ? 12 : 4,
        }}
      >
        <Text size="sm" style={{ whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>
          {message.content}
          {isStreaming && <span className="animate-pulse" style={{ marginLeft: 2 }}>|</span>}
        </Text>
        {message.tokens && message.latency && (
          <Group gap="xs" mt="xs">
            <Text size="xs" c="dimmed">
              {message.tokens} tokens
            </Text>
            <Text size="xs" c="dimmed">
              {(message.latency / 1000).toFixed(2)}s
            </Text>
          </Group>
        )}
      </Box>
    </Box>
  );
}
