// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/advanced/src/components/OrderTicket.jsx
// Purpose: Bank-grade order entry UI: rate-limited, idempotent submission,
//          retry with backoff over a flaky venue, and a human-in-the-loop
//          approval gate before execution. Emits audit events to the parent.
// Important: The HITL gate mirrors the backend pattern — the venue is only
//            contacted after a human clicks Approve.
import { useRef, useState } from 'react';
import useRetryWithBackoff from '../hooks/useRetryWithBackoff.js';
import useIdempotentSubmit from '../hooks/useIdempotentSubmit.js';

const RATE_LIMIT_PER_WINDOW = 5;
const RATE_WINDOW_MS = 20000;

export default function OrderTicket({ onAudit }) {
  const [symbol, setSymbol] = useState('AAPL');
  const [side, setSide] = useState('BUY');
  const [qty, setQty] = useState(100);
  const [price, setPrice] = useState(190.0);

  const [order, setOrder] = useState(null);       // { orderId, status, execRef }
  const [rateMsg, setRateMsg] = useState('');
  const keyRef = useRef(null);
  const stampRef = useRef([]);

  const retry = useRetryWithBackoff({ maxAttempts: 4 });
  const idem = useIdempotentSubmit(async (payload) => {
    // Purpose: The "submit to venue" job — flaky on the first attempt so the
    //          retry/backoff path is actually exercised.
    const result = await retry.run(async (attempt) => {
      if (attempt === 1 && Math.random() < 0.45) {
        const err = new Error('venue timeout (transient)');
        err.transient = true;
        throw err;
      }
      return { orderId: `ord-${Date.now().toString(36)}`, status: 'PENDING_APPROVAL' };
    });
    if (!result.ok) throw result.error;
    return result.value;
  });

  // Purpose: Client-side token-bucket rate limit mirroring the backend 429.
  const allowThrough = () => {
    const now = Date.now();
    stampRef.current = stampRef.current.filter((t) => now - t < RATE_WINDOW_MS);
    if (stampRef.current.length >= RATE_LIMIT_PER_WINDOW) {
      setRateMsg(`Rate limited — max ${RATE_LIMIT_PER_WINDOW} submissions / ${RATE_WINDOW_MS / 1000}s`);
      return false;
    }
    stampRef.current.push(now);
    setRateMsg('');
    return true;
  };

  const submit = async () => {
    if (!allowThrough()) return;
    // A stable key per submission makes retries safe and replay cheap.
    keyRef.current = keyRef.current || `key-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
    onAudit('system', 'ORDER_SUBMITTED', { key: keyRef.current, symbol, side, qty });

    const res = await idem.submit(keyRef.current, { symbol, side, qty, price });
    if (!res.ok) {
      onAudit('system', 'ORDER_FAILED', { key: keyRef.current, reason: String(res.error?.message || res.error) });
      return;
    }
    setOrder(res.value);
    onAudit('system', 'ORDER_PENDING', res.value);
  };

  const approve = async () => {
    if (!order) return;
    onAudit('trader.jane@bank.example', 'APPROVAL_GRANTED', { orderId: order.orderId });
    const fill = await retry.run(async (attempt) => {
      if (attempt <= 2 && Math.random() < 0.5) {
        const err = new Error('venue timeout (transient)');
        err.transient = true;
        throw err;
      }
      return { ...order, status: 'FILLED', execRef: `exec-${Math.random().toString(36).slice(2, 10)}` };
    });
    if (fill.ok) {
      setOrder(fill.value);
      onAudit('system', 'ORDER_FILLED', { orderId: order.orderId, execRef: fill.value.execRef });
    } else {
      onAudit('system', 'ORDER_FAILED', { orderId: order.orderId, reason: String(fill.error?.message || fill.error) });
    }
  };

  const inputStyle = {
    width: '100%', boxSizing: 'border-box', padding: 8, marginBottom: 8,
    border: '1px solid #cbd5e1', borderRadius: 6,
  };

  return (
    <div style={{ border: '1px solid #cbd5e1', borderRadius: 10, padding: 16 }}>
      <h2 style={{ marginTop: 0 }}>Order ticket</h2>
      <select value={symbol} onChange={(e) => { setSymbol(e.target.value); keyRef.current = null; }} style={inputStyle}>
        <option>AAPL</option><option>MSFT</option><option>NVDA</option><option>TSLA</option>
      </select>
      <select value={side} onChange={(e) => { setSide(e.target.value); keyRef.current = null; }} style={inputStyle}>
        <option>BUY</option><option>SELL</option>
      </select>
      <input type="number" value={qty} onChange={(e) => setQty(Number(e.target.value))} style={inputStyle} />
      <input type="number" step="0.01" value={price} onChange={(e) => setPrice(Number(e.target.value))} style={inputStyle} />

      <button onClick={submit} disabled={idem.pending} style={{ width: '100%', padding: 10, background: '#2563eb', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer' }}>
        {idem.pending ? 'Submitting...' : `Submit ${side} ${qty} ${symbol}`}
      </button>

      {retry.attempt > 0 && retry.attempt < 4 && (
        <p style={{ color: '#b45309', fontSize: 13 }}>retry attempt {retry.attempt}/4 (backoff)</p>
      )}
      {rateMsg && <p style={{ color: '#b91c1c', fontSize: 13 }}>{rateMsg}</p>}

      {order && (
        <div style={{ marginTop: 12, padding: 10, background: '#f8fafc', borderRadius: 6 }}>
          <div><b>Order</b> {order.orderId} · {order.status}</div>
          {order.status === 'PENDING_APPROVAL' && (
            <button onClick={approve} style={{ marginTop: 8, padding: '8px 16px', background: '#16a34a', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer' }}>
              Approve &amp; execute (HITL)
            </button>
          )}
          {order.execRef && <div style={{ marginTop: 6, color: '#166534' }}>Filled via {order.execRef}</div>}
        </div>
      )}
    </div>
  );
}
