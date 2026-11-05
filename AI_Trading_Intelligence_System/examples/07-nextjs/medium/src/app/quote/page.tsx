// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/medium/src/app/quote/page.tsx
// Purpose: Client Component ('use client') — interactive page that fetches the
//          /api/quote route handler and renders the result with client state.
// Important: The boundary is explicit: only this subtree is hydrated in the
//            browser; the surrounding layout/page stay server-rendered.
'use client';

import { useCallback, useEffect, useState } from 'react';

// Purpose: Define the wire contract matching the route handler response.
type Quote = { symbol: string; price: number; changePct: number; ts: number };

export default function QuotePage() {
  const [symbol, setSymbol] = useState('AAPL');
  const [quote, setQuote] = useState<Quote | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const res = await fetch(`/api/quote?symbol=${encodeURIComponent(symbol)}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
      setQuote(data);
    } catch (err) {
      setError(String(err));
    }
  }, [symbol]);

  // Purpose: Load on mount and whenever the symbol input changes.
  useEffect(() => {
    load();
  }, [load]);

  return (
    <main>
      <h1>Quote lookup</h1>
      <input
        value={symbol}
        onChange={(e) => setSymbol(e.target.value.toUpperCase())}
        style={{ padding: 8, border: '1px solid #cbd5e1', borderRadius: 6, marginRight: 8 }}
      />
      <button onClick={load} style={{ padding: '8px 16px', borderRadius: 6, cursor: 'pointer' }}>
        Fetch
      </button>
      {error && <p style={{ color: '#b91c1c' }}>{error}</p>}
      {quote && (
        <p>
          {quote.symbol} ${quote.price.toFixed(2)} ({quote.changePct >= 0 ? '+' : ''}{quote.changePct.toFixed(2)}%) —
          served at {new Date(quote.ts).toLocaleTimeString()}
        </p>
      )}
    </main>
  );
}
