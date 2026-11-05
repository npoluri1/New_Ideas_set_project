// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/simple/src/components/Watchlist.jsx
// Purpose: Interactive list component — owns its own selection state, renders
//          with .map(), and notifies the parent through an event-prop callback.
// Important: Keys must be stable so React can match list items across
//            re-renders instead of rebuilding them.
import { useState } from 'react';

const SYMBOLS = ['AAPL', 'MSFT', 'NVDA', 'TSLA'];

export default function Watchlist({ onSelect, active }) {
  // Local UI state; the *selected* symbol is lifted to App.
  const [hover, setHover] = useState(null);

  return (
    <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
      {SYMBOLS.map((s) => (
        <li key={s}>
          <button
            onMouseEnter={() => setHover(s)}
            onMouseLeave={() => setHover(null)}
            onClick={() => onSelect(s)}
            style={{
              width: '100%',
              padding: 10,
              marginBottom: 8,
              border: active === s ? '2px solid #2563eb' : '1px solid #cbd5e1',
              borderRadius: 8,
              background: hover === s ? '#eff6ff' : '#fff',
              cursor: 'pointer',
              textAlign: 'left',
            }}
          >
            {s}
          </button>
        </li>
      ))}
    </ul>
  );
}
