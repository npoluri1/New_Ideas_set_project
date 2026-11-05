// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/advanced/src/app/layout.tsx
// Purpose: Root layout for the advanced order-desk example.
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'NextJS Advanced — bank-grade order desk',
  description: 'Idempotent order submission with HITL approval via Next route handlers.',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{ fontFamily: 'Inter, system-ui, sans-serif', margin: 0, padding: 24, color: '#0f172a' }}>
        {children}
      </body>
    </html>
  );
}
