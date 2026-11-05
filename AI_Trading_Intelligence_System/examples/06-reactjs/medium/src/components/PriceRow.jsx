// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/medium/src/components/PriceRow.jsx
// Purpose: One price row, wrapped in React.memo so it re-renders only when its
//          props actually change (the search-query filter passes new arrays,
//          but each unchanged row object is referentially stable).
import { memo } from 'react';

function PriceRow({ row }) {
  const color = row.change >= 0 ? '#16a34a' : '#dc2626';
  return (
    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 12px', borderBottom: '1px solid #e2e8f0' }}>
      <span style={{ fontWeight: 600 }}>{row.symbol}</span>
      <span>${row.price.toFixed(2)}</span>
      <span style={{ color }}>{row.change >= 0 ? '+' : ''}{row.change.toFixed(2)}%</span>
    </div>
  );
}

// Purpose: memo() skips re-renders when props are referentially equal.
export default memo(PriceRow);
