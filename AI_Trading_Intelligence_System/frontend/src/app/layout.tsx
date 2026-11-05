// AUTO-DOCUMENTATION: logical comments: frontend/src/app/layout.tsx
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'AI Trading Intelligence System',
  description: 'Real-time AI-powered trading platform with multi-agents, RAG, technical analysis, and 1000+ features',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body suppressHydrationWarning style={{ margin: 0, padding: 0, minHeight: '100vh', overflow: 'hidden' }}>
        {children}
      </body>
    </html>
  );
}
