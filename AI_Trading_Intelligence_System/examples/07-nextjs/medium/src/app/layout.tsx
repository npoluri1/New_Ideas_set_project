// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/medium/src/app/layout.tsx
// Purpose: Root layout for the medium example — wraps the landing page and the
//          /quote client page in a common <html>/<body> shell.
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'NextJS Medium — SSR + client page',
  description: 'SSR landing page, client quote page, and an API route handler.',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{ fontFamily: 'Inter, system-ui, sans-serif', margin: 0, padding: 24, color: '#0f172a' }}>
        <nav style={{ marginBottom: 16 }}>
          <a href="/" style={{ marginRight: 12 }}>Home</a>
          <a href="/quote">Quote lookup</a>
        </nav>
        {children}
      </body>
    </html>
  );
}
