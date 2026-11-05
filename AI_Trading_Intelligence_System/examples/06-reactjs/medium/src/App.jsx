// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/medium/src/App.jsx
// Purpose: Live-ticker product slice: a custom hook feeds prices, a controlled
//          search input filters them, and memoised rows render the list —
//          demonstrating hooks, effects, controlled components, and memo.
// Important: The search input is *controlled* (value + onChange), so React is
//            the single source of truth for the text box.
import { useMemo, useState } from 'react';
import useTicker from './hooks/useTicker.js';
import PriceRow from './components/PriceRow.jsx';

const STYLE = {
  fontFamily: 'Inter, system-ui, sans-serif',
  maxWidth: 480,
  margin: '40px auto',
  color: '#0f172a',
};

export default function App() {
  const [running, setRunning] = useState(true);
  const [query, setQuery] = useState('');
  const { rows, status } = useTicker(running, 500);

  // Purpose: Derive the filtered list; useMemo keeps it stable unless the
  //          inputs change, so memoised PriceRows do not re-render for free.
  const visible = useMemo(
    () => rows.filter((r) => r.symbol.toLowerCase().includes(query.trim().toLowerCase())),
    [rows, query]
  );

  return (
    <div style={STYLE}>
      <h1>React Medium — live ticker</h1>
      <div style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Filter symbols..."
          style={{ flex: 1, padding: 8, border: '1px solid #cbd5e1', borderRadius: 6 }}
        />
        <button
          onClick={() => setRunning((v) => !v)}
          style={{ padding: '8px 16px', borderRadius: 6, cursor: 'pointer' }}
        >
          {running ? 'Pause' : 'Resume'}
        </button>
      </div>
      <div style={{ fontSize: 12, color: '#64748b', marginBottom: 8 }}>
        feed {status} · {visible.length} rows
      </div>
      <div style={{ border: '1px solid #e2e8f0', borderRadius: 8, overflow: 'hidden' }}>
        {visible.map((row) => (
          <PriceRow key={row.symbol} row={row} />
        ))}
      </div>
    </div>
  );
}
