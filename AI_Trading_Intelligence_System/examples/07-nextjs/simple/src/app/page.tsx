// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/simple/src/app/page.tsx
// Purpose: A Server Component (no 'use client') — rendered into HTML on the
//          server at request time (SSR) with zero client-side JS for the page
//          shell. Also statically prerendered at build time by default.
// Important: This is RSC in action — the component never ships to the browser;
//            its output HTML does. Data fetching here runs on the server.

type Symbol = { symbol: string; price: number; changePct: number };

// Purpose: Simulated server-side data fetch (replace with DB/API call).
// Important: Because this runs on the server, secrets used inside it never
//            reach the client bundle.
async function getQuotes(): Promise<Symbol[]> {
  return [
    { symbol: 'AAPL', price: 192.4, changePct: 1.2 },
    { symbol: 'MSFT', price: 421.3, changePct: -0.4 },
    { symbol: 'NVDA', price: 128.9, changePct: 2.7 },
    { symbol: 'TSLA', price: 248.2, changePct: 0.8 },
  ];
}

// Purpose: Server component that renders the table directly to HTML.
export default async function HomePage() {
  const quotes = await getQuotes();
  return (
    <main>
      <h1>Market summary (SSR)</h1>
      <table style={{ borderCollapse: 'collapse', width: 420 }}>
        <thead>
          <tr style={{ textAlign: 'left' }}>
            <th style={th}>Symbol</th>
            <th style={th}>Price</th>
            <th style={th}>Change</th>
          </tr>
        </thead>
        <tbody>
          {quotes.map((q) => (
            <tr key={q.symbol}>
              <td style={td}>{q.symbol}</td>
              <td style={td}>${q.price.toFixed(2)}</td>
              <td style={{ ...td, color: q.changePct >= 0 ? '#16a34a' : '#dc2626' }}>
                {q.changePct >= 0 ? '+' : ''}{q.changePct.toFixed(2)}%
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p style={{ color: '#64748b', fontSize: 13 }}>Rendered as HTML on the server — no hydration JS needed.</p>
    </main>
  );
}

const th = { border: '1px solid #cbd5e1', padding: 8, background: '#f1f5f9' };
const td = { border: '1px solid #cbd5e1', padding: 8 };
