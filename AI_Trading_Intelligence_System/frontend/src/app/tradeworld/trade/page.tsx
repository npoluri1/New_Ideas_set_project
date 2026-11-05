// AUTO-DOCUMENTATION: logical comments: frontend/src/app/tradeworld/trade/page.tsx
// Purpose: Paper trade desk — pick an instrument, see the live demo quote,
// choose side/quantity/type and place a simulated order (lot/tick + buy-power
// checks + SGX stamp duty enforced server-side).
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import { useDict } from '../../../components/tradeworld/locale';
import {
  apiGetInstruments, apiGetQuote, apiPlaceOrder, fmtMoney, Instrument, OrderResult, Quote,
} from '../../../lib/tradeworldApi';

export default function TradePage() {
  const { dict } = useDict();
  const [instruments, setInstruments] = useState<Instrument[]>([]);
  const [symbol, setSymbol] = useState('AAPL');
  const [quote, setQuote] = useState<Quote | null>(null);
  const [side, setSide] = useState<'buy' | 'sell'>('buy');
  const [qty, setQty] = useState('1');
  const [type, setType] = useState<'market' | 'limit'>('market');
  const [limitPrice, setLimitPrice] = useState('');
  const [result, setResult] = useState<OrderResult | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    apiGetInstruments().then((i) => {
      setInstruments(i);
      if (i.length) setSymbol(i[0].symbol);
    }).catch(() => {});
  }, []);

  const loadQuote = useCallback(() => {
    if (!symbol) return;
    apiGetQuote(symbol).then(setQuote).catch(() => setQuote(null));
  }, [symbol]);

  useEffect(() => { loadQuote(); }, [loadQuote]);
  useEffect(() => {
    const t = setInterval(loadQuote, 8000);
    return () => clearInterval(t);
  }, [loadQuote]);

  const submit = async () => {
    if (busy) return;
    setBusy(true);
    setResult(null);
    try {
      const res = await apiPlaceOrder({
        symbol,
        side,
        qty: Number(qty),
        type,
        limitPrice: type === 'limit' ? Number(limitPrice) : undefined,
      });
      setResult(res);
      loadQuote();
    } catch (e) {
      setResult({ status: 'rejected', error: String(e) } as OrderResult);
    } finally {
      setBusy(false);
    }
  };

  const selected = instruments.find((i) => i.symbol === symbol);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16, maxWidth: 920 }}>
      <div>
        <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>{dict.trade.title}</h1>
        <p style={{ color: '#94a3b8', fontSize: 13, margin: 0 }}>{dict.trade.sub}</p>
      </div>

      <section style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: 14, alignItems: 'start' }}>
        <div style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 20, display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
            <label style={labelStyle}>
              {dict.trade.instrument}
              <select value={symbol} onChange={(e) => { setSymbol(e.target.value); setResult(null); }} style={inputStyle}>
                {instruments.map((i) => (
                  <option key={i.symbol} value={i.symbol}>{i.symbol} — {i.name} ({i.exchange})</option>
                ))}
              </select>
            </label>
            <label style={labelStyle}>
              {dict.trade.side}
              <select value={side} onChange={(e) => setSide(e.target.value as 'buy' | 'sell')} style={inputStyle}>
                <option value="buy">{dict.trade.buy}</option>
                <option value="sell">{dict.trade.sell}</option>
              </select>
            </label>
            <label style={labelStyle}>
              {dict.trade.qty}{selected && <em style={{ color: '#64748b', fontWeight: 400 }}> · {dict.trade.type} lot {selected.lot}, tick {selected.tick}</em>}
              <input value={qty} onChange={(e) => setQty(e.target.value)} type="number" min="0" step="any" style={inputStyle} />
            </label>
            <label style={labelStyle}>
              {dict.trade.type}
              <select value={type} onChange={(e) => setType(e.target.value as 'market' | 'limit')} style={inputStyle}>
                <option value="market">{dict.trade.market}</option>
                <option value="limit">{dict.trade.limit}</option>
              </select>
            </label>
          </div>
          {type === 'limit' && (
            <label style={labelStyle}>
              {dict.trade.limitPrice}
              <input value={limitPrice} onChange={(e) => setLimitPrice(e.target.value)} type="number" min="0" step="any" style={inputStyle} />
            </label>
          )}
          <button onClick={submit} disabled={busy} style={{ background: '#0ea5e9', color: '#fff', border: 'none', borderRadius: 10, padding: '12px 16px', fontWeight: 700, fontSize: 14, cursor: busy ? 'wait' : 'pointer' }}>
            {busy ? '…' : dict.trade.submit}
          </button>
        </div>

        <div style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 20 }}>
          <div style={{ fontSize: 12, color: '#64748b', marginBottom: 8 }}>{dict.trade.price}</div>
          {quote ? (
            <>
              <div style={{ fontSize: 34, fontWeight: 800 }}>{quote.price.toLocaleString()} {quote.currency}</div>
              <div style={{ display: 'flex', gap: 16, marginTop: 10, fontSize: 13 }}>
                <span style={{ color: '#34d399' }}>{dict.trade.bid} {quote.bid.toLocaleString()}</span>
                <span style={{ color: '#f87171' }}>{dict.trade.ask} {quote.ask.toLocaleString()}</span>
              </div>
              <div style={{ color: '#64748b', fontSize: 11, marginTop: 8 }}>{quote.exchange} · {new Date(quote.ts).toLocaleTimeString()}</div>
            </>
          ) : (
            <div style={{ fontSize: 13, color: '#64748b' }}>—</div>
          )}
        </div>
      </section>

      {result && (
        <section style={{ borderRadius: 12, border: `1px solid ${result.status === 'filled' ? '#14532d' : '#7f1d1d'}`, background: result.status === 'filled' ? '#052e16' : '#2a0a0a', padding: 18 }}>
          <div style={{ fontWeight: 700, fontSize: 15, marginBottom: 8, color: result.status === 'filled' ? '#4ade80' : '#f87171' }}>
            {result.status === 'filled' ? `${dict.trade.result} · ${result.id}` : `${dict.trade.rejected} · ${result.id}`}
          </div>
          {result.status === 'filled' ? (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: 10, fontSize: 13 }}>
              <span>{dict.trade.price}: <b>{result.fillPrice}</b></span>
              <span>{dict.trade.fees}: <b>{fmtMoney(result.feesUsd)}</b></span>
              <span>{dict.trade.total}: <b>{fmtMoney(result.totalUsd)}</b></span>
              <span>Side: <b>{result.side}</b></span>
            </div>
          ) : (
            <div style={{ color: '#fca5a5', fontSize: 13 }}>{result.error}</div>
          )}
        </section>
      )}
    </div>
  );
}

const labelStyle = { display: 'flex', flexDirection: 'column' as const, gap: 6, fontSize: 12, color: '#94a3b8' };
const inputStyle = { background: '#0a0e17', border: '1px solid #374151', color: '#e2e8f0', borderRadius: 8, padding: '9px 12px', fontSize: 14 };