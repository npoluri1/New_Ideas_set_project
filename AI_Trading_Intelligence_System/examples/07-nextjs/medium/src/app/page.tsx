// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/medium/src/app/page.tsx
// Purpose: SSR landing page — a Server Component that renders a per-request
//          server timestamp, proving data is fetched on the server for every
//          request (force-dynamic) rather than prerendered at build time.
export const dynamic = 'force-dynamic';

export default function HomePage() {
  const now = new Date();
  return (
    <main>
      <h1>SSR landing page</h1>
      <p>
        Server time: <b>{now.toLocaleTimeString()}</b> — refresh to see it change;
        view-source proves this value is baked into the HTML.
      </p>
      <p style={{ color: '#64748b', fontSize: 13 }}>
        This page has zero client JS. Navigate to <a href="/quote">/quote</a> for
        the interactive client component backed by a route handler.
      </p>
    </main>
  );
}
