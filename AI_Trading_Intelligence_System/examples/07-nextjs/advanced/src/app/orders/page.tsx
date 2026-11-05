'use client';

// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/advanced/src/app/orders/page.tsx
// Purpose: Bank-grade order desk client page. Submits to POST /api/orders with
//          a fixed Idempotency-Key, then lets the user approve via
//          POST /api/orders/{id}/approve. Renders the state machine and the
//          x-request-id for traceability.
// Important: The HITL gate lives server-side (approve route); this page only
//            surfaces it. Replay with the same key returns replayed:true.
import { useCallback, useState } from 'react';

type Order = {
  orderId: string;
  symbol: string;
  side: 'BUY' | 'SELL';
  quantity: number;
  price: number;
  status: 'PENDING_APPROVAL' | 'FILLED' | 'FAILED';
  execRef?: string;
};

export default function OrdersPage() {
  const [key] = useState(() => `demo-${Math.random().toString(36).slice(2, 8)}`);
  const [symbol, setSymbol] = useState('AAPL');
  const [quantity, setQuantity] = useState(100);
  const [price, setPrice] = useState(190);
  const [order, setOrder] = useState<Order | null>(null);
  const [replayed, setReplayed] = useState(false);
  const [requestId, setRequestId] = useState('');
  const [message, setMessage] = useState('');

  const submit = useCallback(async () => {
    setMessage('');
    const res = await fetch('/api/orders', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Idempotency-Key': key },
      body: JSON.stringify({ symbol, side: 'BUY', quantity, price }),
    });
    const data = await res.json();
    setRequestId(res.headers.get('x-request-id') || '');
    if (!res.ok) {
      setMessage(`submit failed: ${data.error || res.status}`);
      return;
    }
    setOrder(data.order);
    setReplayed(Boolean(data.replayed));
  }, [key, symbol, quantity, price]);

  const approve = useCallback(async () => {
    if (!order) return;
    setMessage('');
    const res = await fetch(`/api/orders/${order.orderId}/approve`, {
      method: 'POST',
      headers: { 'x-approver': 'trader.jane@bank.example' },
    });
    const data = await res.json();
    if (!res.ok) {
      setMessage(`approve failed: ${data.error || res.status}`);
      return;
    }
    setOrder(data.order);
  }, [order]);

  const inputStyle = { width: '100%', boxSizing: 'border-box', padding: 8, marginBottom: 8, border: '1px solid #cbd5e1', borderRadius: 6 };

  return (
    <main style={{ maxWidth: 480 }}>
      <h1>Order desk</h1>
      <p style={{ fontSize: 13, color: '#64748b' }}>
        Idempotency-Key for this session: <b>{key}</b> — re-submitting replays the original order.
      </p>
      <select value={symbol} onChange={(e) => setSymbol(e.target.value)} style={inputStyle}>
        <option>AAPL</option><option>MSFT</option><option>NVDA</option>
      </select>
      <input type="number" value={quantity} onChange={(e) => setQuantity(Number(e.target.value))} style={inputStyle} />
      <input type="number" step="0.01" value={price} onChange={(e) => setPrice(Number(e.target.value))} style={inputStyle} />
      <button onClick={submit} style={{ width: '100%', padding: 10, background: '#2563eb', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer' }}>
        Submit order
      </button>

      {requestId && <p style={{ fontSize: 12, color: '#64748b' }}>x-request-id: {requestId}</p>}
      {replayed && <p style={{ color: '#b45309', fontSize: 13 }}>Replayed from idempotency cache (no duplicate).</p>}
      {message && <p style={{ color: '#b91c1c', fontSize: 13 }}>{message}</p>}

      {order && (
        <div style={{ marginTop: 12, padding: 10, background: '#f8fafc', borderRadius: 6 }}>
          <div><b>{order.orderId}</b> · {order.symbol} {order.side} {order.quantity} @ {order.price}</div>
          <div>Status: <b>{order.status}</b></div>
          {order.status === 'PENDING_APPROVAL' && (
            <button onClick={approve} style={{ marginTop: 8, padding: '8px 16px', background: '#16a34a', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer' }}>
              Approve &amp; execute (HITL)
            </button>
          )}
          {order.execRef && <div style={{ color: '#166534' }}>Filled via {order.execRef}</div>}
        </div>
      )}
    </main>
  );
}
