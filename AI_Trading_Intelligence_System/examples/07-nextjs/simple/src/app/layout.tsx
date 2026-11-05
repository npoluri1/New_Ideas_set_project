// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/simple/src/app/layout.tsx
// Purpose: Root layout — the required <html>/<body> wrapper the App Router
//          applies to every route segment below it.
// Important: The root layout must render <html> and <body>; nested segments
//            render into the {children} slot.
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'NextJS Simple — SSR table',
  description: 'A single server-rendered page with zero client JS.',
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
