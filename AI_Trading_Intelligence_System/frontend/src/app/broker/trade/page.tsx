// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/trade/page.tsx
// Purpose: Order ticket with the full order-type family (market / limit / stop /
// stop-limit / bracket) and Indian segments (CNC/MIS/NRML) plus Time-in-Force, margin
// calculator, and the live positions table — moomoo/Kite trade surface.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import {
  apiPlaceOrder, apiCalcMargin, apiGetPositions, apiGetQuote,
  MarginCalc, PositionRow, Quote, fmtMoney, fmtPct, pnlColor,
} from '../../../lib/brokerApi';

const ORDER_TYPES = ['market', 'limit', 'stop', 'stop_limit', 'bracket'];
const TIFS = ['DAY', 'GTC', 'GTD', 'IOC'];
const SEGMENTS = ['CNC', 'MIS', 'NRML'];

export default function TradePage() {
  const [symbol, setSymbol] = useState('AAPL');
  const [side, setSide] = useState<'buy' | 'sell'>('buy');
  const [qty, setQty] = useState(1);
  const [orderType, setOrderType] = useState('market');
  const [price, setPrice] = useState('');
  const [stop, setStop] = useState('');
  const [tp, setTp] = useState('');
  const [sl, setSl] = useState('');
  const [tif, setTif] = useState('DAY');
  const [segment, setSegment] = useState('CNC');
  const [quote, setQuote] = useState<Quote | null>(null);
  const [marginCalc, setMarginCalc] = useState<MarginCalc | null>(null);
  const [positions, setPositions] = useState<PositionRow[]>([]);
  const [result, setResult] = useState<string[]>([]);
  const [msg, setMsg] = useState<string | null>(null);

  const load = useCallback(() => {
    apiGetQuote(symbol)
      .then((q) => { setQuote(q); return q; })
      .catch(() => setQuote(null));
    apiGetPositions().then((r) => setPositions(r.positions)).catch(() => setPositions([]));
  }, [symbol]);

  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    apiCalcMargin({ symbol, qty: String(qty), side, segment })
      .then(setMarginCalc).catch(() => setMarginCalc(null));
  }, [symbol, qty, side, segment]);

  const place = () => {
    apiPlaceOrder({
      symbol, side, qty, orderType, tif, segment,
      price: parseFloat(price) || 0, stopPrice: parseFloat(stop) || 0,
      takeProfit: parseFloat(tp) || 0, stopLoss: parseFloat(sl) || 0,
    }).then((r) => {
      setMsg(`${r.orders.length} order(s) placed — ${r.orderId}`);
      setResult(r.orders.map((o) => `${o.id} ${o.orderType} ${o.side} ${o.qty} ${o.symbol} → ${o.status} @ ${o.fillPrice}${o.relation ? ` (${o.relation}${o.oco ? ' OCO→' + o.oco : ''})` : ''}`));
      load();
    }).catch((e) => setMsg(`Rejected: ${e.message}`));
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div>
        <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>Trade</h1>
        <p style={{ color: '#94a3b8', fontSize: 13, margin: 0 }}>All order types, Time-in-Force and Indian segments (CNC/MIS/NRML) on the paper account.</p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '360px minmax(0,1fr)', gap: 14, alignItems: 'start' }}>
        <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 18, display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div>
            <label style={{ fontSize: 11, color: '#64748b', display: 'block', marginBottom: 4 }}>SYMBOL</label>
            <input value={symbol} onChange={(e) => setSymbol(e.target.value.toUpperCase())}
              style={{ width: '100%', boxSizing: 'border-box', background: '#0a0e17', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px 10px', fontSize: 14, fontWeight: 700 }} />
            {quote && (
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, color: '#94a3b8', marginTop: 4 }}>
                <span>{quote.name} · {quote.exchange}</span>
                <span>Last <b style={{ color: '#38bdf8' }}>{quote.last.toLocaleString()}</b> <span style={{ color: pnlColor(quote.changePct) }}>{fmtPct(quote.changePct)}</span></span>
              </div>
            )}
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
            <button onClick={() => setSide('buy')} style={{ background: side === 'buy' ? '#16a34a' : '#1e293b', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 10, padding: '10px', fontWeight: 700, cursor: 'pointer' }}>BUY</button>
            <button onClick={() => setSide('sell')} style={{ background: side === 'sell' ? '#dc2626' : '#1e293b', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 10, padding: '10px', fontWeight: 700, cursor: 'pointer' }}>SELL</button>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
            <div>
              <label style={{ fontSize: 11, color: '#64748b', display: 'block', marginBottom: 4 }}>QTY</label>
              <input type="number" min={1} value={qty} onChange={(e) => setQty(Math.max(1, parseInt(e.target.value) || 1))}
                style={{ width: '100%', boxSizing: 'border-box', background: '#0a0e17', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px 10px' }} />
            </div>
            <div>
              <label style={{ fontSize: 11, color: '#64748b', display: 'block', marginBottom: 4 }}>ORDER TYPE</label>
              <select value={orderType} onChange={(e) => setOrderType(e.target.value)}
                style={{ width: '100%', background: '#0a0e17', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px 10px' }}>
                {ORDER_TYPES.map((t) => <option key={t} value={t}>{t.toUpperCase()}</option>)}
              </select>
            </div>
          </div>

          {(orderType === 'limit' || orderType === 'stop_limit') && (
            <div>
              <label style={{ fontSize: 11, color: '#64748b', display: 'block', marginBottom: 4 }}>LIMIT PRICE</label>
              <input value={price} onChange={(e) => setPrice(e.target.value)} placeholder={quote?.last.toFixed(2)}
                style={{ width: '100%', boxSizing: 'border-box', background: '#0a0e17', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px 10px' }} />
            </div>
          )}
          {(orderType === 'stop' || orderType === 'stop_limit' || orderType === 'bracket') && (
            <div>
              <label style={{ fontSize: 11, color: '#64748b', display: 'block', marginBottom: 4 }}>STOP / TRIGGER PRICE</label>
              <input value={stop} onChange={(e) => setStop(e.target.value)} placeholder={quote?.last.toFixed(2)}
                style={{ width: '100%', boxSizing: 'border-box', background: '#0a0e17', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px 10px' }} />
            </div>
          )}
          {orderType === 'bracket' && (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
              <div>
                <label style={{ fontSize: 11, color: '#22c55e', display: 'block', marginBottom: 4 }}>TAKE PROFIT</label>
                <input value={tp} onChange={(e) => setTp(e.target.value)}
                  style={{ width: '100%', boxSizing: 'border-box', background: '#0a0e17', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px 10px' }} />
              </div>
              <div>
                <label style={{ fontSize: 11, color: '#ef4444', display: 'block', marginBottom: 4 }}>STOP LOSS</label>
                <input value={sl} onChange={(e) => setSl(e.target.value)}
                  style={{ width: '100%', boxSizing: 'border-box', background: '#0a0e17', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px 10px' }} />
              </div>
            </div>
          )}

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
            <div>
              <label style={{ fontSize: 11, color: '#64748b', display: 'block', marginBottom: 4 }}>TIF</label>
              <select value={tif} onChange={(e) => setTif(e.target.value)}
                style={{ width: '100%', background: '#0a0e17', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px 10px' }}>
                {TIFS.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </div>
            <div>
              <label style={{ fontSize: 11, color: '#64748b', display: 'block', marginBottom: 4 }}>SEGMENT</label>
              <select value={segment} onChange={(e) => setSegment(e.target.value)}
                style={{ width: '100%', background: '#0a0e17', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px 10px' }}>
                {SEGMENTS.map((t) => <option key={t} value={t}>{t} — {SEG_LABEL[t]}</option>)}
              </select>
            </div>
          </div>

          {marginCalc && (
            <div style={{ borderRadius: 10, background: '#0a0e17', border: '1px solid #1f2937', padding: '10px 12px', fontSize: 12, color: '#94a3b8' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Notional (USD)</span><b>{fmtMoney(marginCalc.notionalUsd)}</b></div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Margin required</span><b style={{ color: '#f59e0b' }}>{fmtMoney(marginCalc.marginRequired)}</b></div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Leverage</span><b>{marginCalc.leverage.toFixed(2)}×</b></div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Shortable</span><b style={{ color: marginCalc.shortable ? '#22c55e' : '#ef4444' }}>{marginCalc.shortable ? 'Yes' : 'No'}</b></div>
            </div>
          )}

          <button onClick={place} style={{ background: side === 'buy' ? '#16a34a' : '#dc2626', border: 'none', color: '#fff', borderRadius: 10, padding: '12px', fontWeight: 800, cursor: 'pointer', fontSize: 14 }}>
            {side === 'buy' ? 'BUY ' : 'SELL '}{qty} {symbol} — {orderType.toUpperCase().replace('_', '-')}
          </button>

          {msg && <div style={{ fontSize: 12, color: '#facc15' }}>{msg}</div>}
          {result.length > 0 && (
            <div style={{ fontSize: 11, color: '#94a3b8', background: '#0a0e17', borderRadius: 8, padding: 8 }}>
              {result.map((r, i) => <div key={i} style={{ marginBottom: 2 }}>{r}</div>)}
            </div>
          )}
        </section>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16 }}>
            <h3 style={{ margin: '0 0 8px', fontSize: 14 }}>Positions</h3>
            {positions.length === 0 ? <p style={{ color: '#64748b', fontSize: 13 }}>No open positions.</p> : (
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
                  <thead><tr style={{ color: '#64748b', textAlign: 'left' }}>
                    {['Symbol', 'Side', 'Segment', 'Qty', 'Avg', 'Last', 'P&L', 'P&L %'].map((h) => (<th key={h} style={{ padding: '6px 10px', borderBottom: '1px solid #1f2937' }}>{h}</th>))}
                  </tr></thead>
                  <tbody>
                    {positions.map((p) => (
                      <tr key={p.symbol} style={{ borderBottom: '1px solid #0f172a' }}>
                        <td style={{ padding: '6px 10px' }}><b>{p.symbol}</b></td>
                        <td style={{ padding: '6px 10px', color: p.qty >= 0 ? '#22c55e' : '#ef4444' }}>{p.qty >= 0 ? 'LONG' : 'SHORT'}</td>
                        <td style={{ padding: '6px 10px', color: '#94a3b8' }}>{p.segment}</td>
                        <td style={{ padding: '6px 10px' }}>{Math.abs(p.qty)}</td>
                        <td style={{ padding: '6px 10px' }}>{p.avgPrice.toLocaleString()}</td>
                        <td style={{ padding: '6px 10px' }}>{p.last.toLocaleString()}</td>
                        <td style={{ padding: '6px 10px', color: pnlColor(p.pnl), fontWeight: 600 }}>{fmtMoney(p.pnl)}</td>
                        <td style={{ padding: '6px 10px', color: pnlColor(p.pnlPct) }}>{fmtPct(p.pnlPct)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16, fontSize: 12, color: '#94a3b8' }}>
            <b style={{ color: '#e2e8f0' }}>Order type guide</b>
            <ul style={{ margin: '8px 0 0', paddingLeft: 18, lineHeight: 1.7 }}>
              <li><b>market</b> — fills at the last simulated price.</li>
              <li><b>limit</b> — fills at your price (buy: at/below, sell: at/above).</li>
              <li><b>stop</b> — triggers into a market order once the stop is crossed.</li>
              <li><b>stop_limit</b> — triggers into a limit order at your price.</li>
              <li><b>bracket</b> — parent order + take-profit &amp; stop-loss legs linked OCO.</li>
              <li>Indian segments: <b>CNC</b> (delivery, 100% upfront), <b>MIS</b> (intraday, ~20%), <b>NRML</b> (F&amp;O normal).</li>
            </ul>
          </section>
        </div>
      </div>
    </div>
  );
}

const SEG_LABEL: Record<string, string> = { CNC: 'delivery', MIS: 'intraday', NRML: 'F&O' };