// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/alerts/page.tsx
// Purpose: Price alerts — armed rules with above/below conditions, manual check &
// trigger review (moomoo / Kite price-alert surface).
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import { apiGetAlerts, apiCreateAlert, apiCheckAlerts, Alert, fmtPct } from '../../../lib/brokerApi';

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [symbol, setSymbol] = useState('AAPL');
  const [condition, setCondition] = useState<'above' | 'below'>('above');
  const [price, setPrice] = useState('');
  const [result, setResult] = useState<string | null>(null);

  const load = useCallback(() => {
    apiGetAlerts().then((r) => setAlerts(r.alerts)).catch(() => setAlerts([]));
  }, []);

  useEffect(() => { load(); }, [load]);

  const create = () => {
    apiCreateAlert({ symbol: symbol.trim().toUpperCase(), condition, price: parseFloat(price), note: '' })
      .then(() => { setPrice(''); load(); })
      .catch((e) => setResult(e.message));
  };

  const check = () => {
    apiCheckAlerts().then((r) => {
      setResult(r.triggered.length ? `Triggered: ${r.triggered.map((t) => t.symbol).join(', ')}` : `Checked ${r.checked} alerts — none triggered.`);
      load();
    }).catch((e) => setResult(e.message));
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between' }}>
        <div>
          <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>Price Alerts</h1>
          <p style={{ color: '#94a3b8', fontSize: 13, margin: 0 }}>Get notified when the simulated market crosses your level.</p>
        </div>
        <button onClick={check} style={{ background: '#1e293b', border: '1px solid #334155', color: '#cbd5e1', borderRadius: 10, padding: '8px 14px', fontSize: 13, cursor: 'pointer' }}>
          ⚡ Check alerts
        </button>
      </div>

      <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16, display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
        <input value={symbol} onChange={(e) => setSymbol(e.target.value.toUpperCase())} placeholder="AAPL"
          style={{ background: '#0a0e17', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px 12px', fontSize: 13 }} />
        <select value={condition} onChange={(e) => setCondition(e.target.value as 'above' | 'below')}
          style={{ background: '#0a0e17', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px' }}>
          <option value="above">Price crosses above</option>
          <option value="below">Price drops below</option>
        </select>
        <input value={price} onChange={(e) => setPrice(e.target.value)} placeholder="trigger price"
          style={{ background: '#0a0e17', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px 12px', fontSize: 13 }} />
        <button onClick={create} style={{ background: '#2563eb', border: 'none', color: '#fff', borderRadius: 8, padding: '8px 16px', cursor: 'pointer', fontWeight: 600 }}>Create alert</button>
      </section>
      {result && <div style={{ fontSize: 12, color: '#94a3b8' }}>{result}</div>}

      {alerts.length === 0 ? (
        <p style={{ color: '#64748b' }}>No alerts yet.</p>
      ) : (
        <div style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
            <thead><tr style={{ background: '#0f172a', color: '#64748b', textAlign: 'left' }}>
              {['Symbol', 'Condition', 'Trigger', 'Last', 'Status', 'Created'].map((h) => (<th key={h} style={{ padding: '8px 12px', borderBottom: '1px solid #1f2937' }}>{h}</th>))}
            </tr></thead>
            <tbody>
              {alerts.map((a) => (
                <tr key={a.id} style={{ borderBottom: '1px solid #0f172a' }}>
                  <td style={{ padding: '8px 12px' }}><b>{a.symbol}</b></td>
                  <td style={{ padding: '8px 12px', color: '#94a3b8' }}>{a.condition === 'above' ? '≥' : '≤'} {a.price.toLocaleString()}</td>
                  <td style={{ padding: '8px 12px', fontWeight: 600 }}>{a.price.toLocaleString()}</td>
                  <td style={{ padding: '8px 12px' }}>{a.last?.toLocaleString() ?? '—'}</td>
                  <td style={{ padding: '8px 12px' }}>
                    <span style={{ background: a.status === 'TRIGGERED' ? '#dc262633' : '#16a34a22', color: a.status === 'TRIGGERED' ? '#ef4444' : '#22c55e', borderRadius: 999, padding: '2px 8px', fontSize: 11 }}>
                      {a.status}
                    </span>
                  </td>
                  <td style={{ padding: '8px 12px', color: '#64748b', fontSize: 12 }}>{new Date(a.createdAt).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}