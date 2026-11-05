// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/currencies/page.tsx
// Purpose: Multi-currency wallets and an FX converter — buy global equities in their own
// currency the way moomoo / IBKR manage multi-currency cash. Currencies are converted
// value-preservingly against the broker FX table.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import { apiGetFunds, apiConvert, Funds } from '../../../lib/brokerApi';

export default function CurrenciesPage() {
  const [funds, setFunds] = useState<Funds | null>(null);
  const [amount, setAmount] = useState('1000');
  const [from, setFrom] = useState('USD');
  const [to, setTo] = useState('SGD');
  const [result, setResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    apiGetFunds().then(setFunds).catch(() => setFunds(null));
  }, []);

  useEffect(() => { load(); }, [load]);

  const convert = () => {
    setError(null); setResult(null);
    apiConvert({ amount: parseFloat(amount), fromCurrency: from, toCurrency: to })
      .then((r) => {
        setResult(`${r.amount.toLocaleString()} ${from} → ${r.result.toLocaleString()} ${to} @ ${r.rate}`);
        load();
      })
      .catch((e) => setError(e.message));
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div>
        <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>Currencies</h1>
        <p style={{ color: '#94a3b8', fontSize: 13, margin: 0 }}>Multi-currency cash and instant paper FX conversion.</p>
      </div>

      <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16, display: 'flex', gap: 10, alignItems: 'flex-end', flexWrap: 'wrap' }}>
        <div>
          <label style={{ fontSize: 11, color: '#64748b', display: 'block', marginBottom: 4 }}>AMOUNT</label>
          <input value={amount} onChange={(e) => setAmount(e.target.value)} type="number"
            style={{ width: 130, background: '#0a0e17', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px 10px' }} />
        </div>
        <CurSelect label="FROM" value={from} onChange={setFrom} currencies={balances()}/>
        <div style={{ fontSize: 18, color: '#64748b', paddingBottom: 8 }}>→</div>
        <CurSelect label="TO" value={to} onChange={setTo} currencies={balances()}/>
        <button onClick={convert} style={{ background: '#2563eb', border: 'none', color: '#fff', borderRadius: 8, padding: '9px 16px', cursor: 'pointer', fontWeight: 700 }}>Convert</button>
      </section>

      {result && <div style={{ fontSize: 13, color: '#22c55e', fontWeight: 600 }}>✓ {result}</div>}
      {error && <div style={{ fontSize: 13, color: '#ef4444' }}>✗ {error}</div>}

      {funds && (
        <div style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
            <thead><tr style={{ background: '#0f172a', color: '#64748b', textAlign: 'left' }}>
              {['Currency', 'Fx (→ USD)', 'Balance', 'USD equivalent'].map((h) => (<th key={h} style={{ padding: '8px 14px', borderBottom: '1px solid #1f2937' }}>{h}</th>))}
            </tr></thead>
            <tbody>
              {funds.balances.map((b) => (
                <tr key={b.currency} style={{ borderBottom: '1px solid #0f172a' }}>
                  <td style={{ padding: '8px 14px' }}><b>{b.currency}</b></td>
                  <td style={{ padding: '8px 14px', color: '#94a3b8' }}>{b.fx.toFixed(4)}</td>
                  <td style={{ padding: '8px 14px' }}>{b.balance.toLocaleString()}</td>
                  <td style={{ padding: '8px 14px', fontWeight: 600 }}>${b.usdEquivalent.toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16, fontSize: 12, color: '#94a3b8' }}>
        Converting keeps the account's total USD-equivalent value unchanged — it just re-buckets cash, the way a
        broker moves margin between currencies before you buy on another market.
      </section>
    </div>
  );

  function balances(): string[] {
    return funds?.balances.map((b) => b.currency) ?? ['USD'];
  }
}

function CurSelect({ label, value, onChange, currencies }: { label: string; value: string; onChange: (v: string) => void; currencies: string[] }) {
  return (
    <div>
      <label style={{ fontSize: 11, color: '#64748b', display: 'block', marginBottom: 4 }}>{label}</label>
      <select value={value} onChange={(e) => onChange(e.target.value)}
        style={{ background: '#0a0e17', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px', minWidth: 80 }}>
        {currencies.map((c) => <option key={c} value={c}>{c}</option>)}
      </select>
    </div>
  );
}