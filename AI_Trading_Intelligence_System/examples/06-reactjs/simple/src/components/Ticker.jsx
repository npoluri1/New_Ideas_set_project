// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/simple/src/components/Ticker.jsx
// Purpose: Pure presentational component — renders whatever props it is given.
// Important: No state here, so React can skip re-rendering it when unrelated
//            parts of the tree change (props unchanged => same output).
export default function Ticker({ symbol, price, changePct }) {
  const color = changePct >= 0 ? '#16a34a' : '#dc2626';
  return (
    <div style={{ border: '1px solid #cbd5e1', borderRadius: 10, padding: 16, marginBottom: 16 }}>
      <div style={{ fontSize: 20, fontWeight: 700 }}>{symbol}</div>
      <div style={{ fontSize: 28 }}>${price.toFixed(2)}</div>
      <div style={{ color }}>{changePct >= 0 ? '+' : ''}{changePct.toFixed(2)}% today</div>
    </div>
  );
}
