// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/page.tsx
// Purpose: Broker Suite dashboard — account/KYC profile, funds across currencies,
// margin & buying-power snapshot and global market coverage, moomoo/IBKR style.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import {
  apiGetAccount, apiGetFunds, apiGetMargin, apiGetMarkets,
  apiGetSentiment, apiGetRiskReport, apiGetNews, apiGetQuote,
  AccountProfile, Funds, MarginSummary, MarketRow, SentimentSummary, RiskReport, NewsItem,
  fmtMoney, pnlColor,
} from '../../lib/brokerApi';
import LiveTicker from '../../components/broker/LiveTicker';

export default function BrokerDashboard() {
  const [account, setAccount] = useState<AccountProfile | null>(null);
  const [funds, setFunds] = useState<Funds | null>(null);
  const [margin, setMargin] = useState<MarginSummary | null>(null);
  const [markets, setMarkets] = useState<MarketRow[]>([]);
  const [sentiment, setSentiment] = useState<SentimentSummary | null>(null);
  const [risk, setRisk] = useState<RiskReport | null>(null);
  const [topNews, setTopNews] = useState<NewsItem[]>([]);
  const [idea, setIdea] = useState<{ symbol: string; name?: string; last: number; changePct: number } | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    setLoading(true);
    // Purpose: Load the account snapshot and the AI insight strip (sentiment + risk + top
    // headlines + a live quote for the top sentiment symbol) in one refresh cycle.
    Promise.all([
      apiGetAccount(), apiGetFunds(), apiGetMargin(), apiGetMarkets(),
      apiGetSentiment(), apiGetRiskReport(),
      apiGetNews(8).catch(() => ({ items: [] as NewsItem[] })),
    ])
      .then(async ([a, f, m, mk, sn, rk, nw]) => {
        setAccount(a); setFunds(f); setMargin(m); setMarkets(mk.markets);
        setSentiment(sn); setRisk(rk);
        const items = (nw.items ?? []) as NewsItem[];
        setTopNews(items.slice(0, 3));
        const topSym = sn.symbols && typeof sn.symbols === 'object'
          ? Object.values(sn.symbols as Record<string, { symbol?: string; sentiment?: number }>)[0]?.symbol
          : undefined;
        if (topSym) {
          try {
            const q = await apiGetQuote(topSym);
            setIdea({ symbol: q.symbol, name: q.name, last: q.last, changePct: q.changePct });
          } catch { /* chip stays hidden */ }
        }
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  useEffect(() => { load(); }, [load]);

  const summaryCards = margin
    ? [
        { label: 'Portfolio value', value: fmtMoney(margin.portfolioValue), color: '#e2e8f0' },
        { label: 'Cash (USD eq.)', value: fmtMoney(margin.cashUsd), color: '#38bdf8' },
        { label: 'Buying power', value: fmtMoney(margin.buyingPower), color: '#a78bfa' },
        { label: 'Available', value: fmtMoney(margin.available), color: '#22c55e' },
        { label: 'Margin used', value: fmtMoney(margin.marginUsed), color: '#f59e0b' },
        { label: 'Leverage', value: `${margin.leverage.toFixed(2)}×`, color: '#f472b6' },
      ]
    : [];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between', gap: 10 }}>
        <div>
          <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>Broker Dashboard</h1>
          <p style={{ color: '#94a3b8', fontSize: 13, margin: 0 }}>
            Multi-market paper account — moomoo · IBKR Mobile · Kite-style feature set.
          </p>
        </div>
        <button onClick={load} style={{ background: '#1e293b', border: '1px solid #334155', color: '#cbd5e1', borderRadius: 10, padding: '8px 14px', fontSize: 13, cursor: 'pointer' }}>
          ↻ Refresh
        </button>
      </div>

      {loading ? <p style={{ color: '#64748b' }}>Loading…</p> : (
        <>
          {/* Purpose: moomoo-style live ticker tape — WebSocket-driven, flashes on each tick. */}
          <LiveTicker />

          <section style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))', gap: 12 }}>
            {summaryCards.map((c, i) => (
              <div key={i} style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: '16px 18px' }}>
                <div style={{ fontSize: 11, color: '#64748b', marginBottom: 6, textTransform: 'uppercase', letterSpacing: 0.4 }}>{c.label}</div>
                <div style={{ fontSize: 20, fontWeight: 800, color: c.color }}>{c.value}</div>
              </div>
            ))}
          </section>

          {/* Purpose: AI insight strip — market sentiment gauge, portfolio risk band, and the
              freshest AI-scored headlines with a live quote chip for the top sentiment symbol. */}
          <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 18 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
              <h3 style={{ margin: 0, fontSize: 15 }}>AI Insights</h3>
              <div style={{ display: 'flex', gap: 8, fontSize: 11 }}>
                <a href="/broker/news" style={{ color: '#93c5fd', textDecoration: 'none' }}>News →</a>
                <a href="/broker/risk" style={{ color: '#93c5fd', textDecoration: 'none' }}>Risk Lab →</a>
                <a href="/broker/assistant" style={{ color: '#93c5fd', textDecoration: 'none' }}>Ask AI →</a>
              </div>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 12 }}>
              <div style={{ borderRadius: 10, background: '#0f172a', border: '1px solid #1f2937', padding: 14 }}>
                <div style={{ fontSize: 11, color: '#64748b', marginBottom: 6 }}>MARKET SENTIMENT</div>
                {sentiment && (
                  <>
                    <div style={{ fontSize: 22, fontWeight: 800, color: pnlColor(sentiment.marketSentiment ?? 0) }}>
                      {(sentiment.marketSentiment ?? 0) >= 0 ? '+' : ''}{(sentiment.marketSentiment ?? 0).toFixed(2)}
                    </div>
                    <div style={{ fontSize: 12, color: '#94a3b8' }}>
                      {sentiment.bias ?? '—'} · {sentiment.bullishCount ?? 0}▲ / {sentiment.bearishCount ?? 0}▼ / {sentiment.neutralCount ?? 0}＝
                    </div>
                    {idea && (
                      <a href="/broker/markets" style={{ textDecoration: 'none' }}>
                        <div style={{ marginTop: 10, fontSize: 12, display: 'flex', gap: 8, alignItems: 'baseline' }}>
                          <span style={{ color: '#93c5fd', fontWeight: 700 }}>{idea.symbol}</span>
                          <span style={{ color: '#e2e8f0' }}>{idea.last?.toFixed(2)}</span>
                          <span style={{ color: pnlColor(idea.changePct) }}>{idea.changePct >= 0 ? '+' : ''}{idea.changePct?.toFixed(2)}%</span>
                        </div>
                      </a>
                    )}
                  </>
                )}
              </div>
              <div style={{ borderRadius: 10, background: '#0f172a', border: '1px solid #1f2937', padding: 14 }}>
                <div style={{ fontSize: 11, color: '#64748b', marginBottom: 6 }}>PORTFOLIO RISK</div>
                {risk && (
                  <>
                    <div style={{ fontSize: 22, fontWeight: 800, color: risk.riskBand === 'LOW' ? '#22c55e' : risk.riskBand === 'MODERATE' ? '#eab308' : '#ef4444' }}>
                      {risk.riskScore}
                    </div>
                    <div style={{ fontSize: 12, color: '#94a3b8' }}>{risk.riskBand} · VaR {risk.var?.varPct?.toFixed?.(2) ?? '—'}%</div>
                  </>
                )}
              </div>
              <div style={{ borderRadius: 10, background: '#0f172a', border: '1px solid #1f2937', padding: 14 }}>
                <div style={{ fontSize: 11, color: '#64748b', marginBottom: 6 }}>TOP AI HEADLINES</div>
                {topNews.map((n) => (
                  <div key={n.id} style={{ fontSize: 12, color: '#cbd5e1', padding: '3px 0', display: 'flex', gap: 6, alignItems: 'baseline' }}>
                    <span style={{ color: n.sentiment > 0.15 ? '#22c55e' : n.sentiment < -0.15 ? '#ef4444' : '#eab308' }}>•</span>
                    <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{n.headline}</span>
                  </div>
                ))}
                {topNews.length === 0 && <div style={{ fontSize: 12, color: '#64748b' }}>No items.</div>}
              </div>
            </div>
          </section>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: 14 }}>
            <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 18 }}>
              <h3 style={{ margin: '0 0 12px', fontSize: 15 }}>Account & KYC</h3>
              {account && (
                <>
                  <KV k="Account" v={`${account.accountId} · ${account.type}`} />
                  <KV k="Base currency" v={account.baseCurrency} />
                  <KV k="KYC level" v={`${account.kyc.level} · ${account.kyc.status}`} />
                  <KV k="Residence" v={account.countryOfResidence} />
                  <KV k="Permissions" v={account.permissions.join(', ')} />
                </>
              )}
            </section>

            <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 18 }}>
              <h3 style={{ margin: '0 0 12px', fontSize: 15 }}>Funds & Currencies</h3>
              {funds && funds.balances.map((b) => (
                <div key={b.currency} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid #1f2937', fontSize: 13 }}>
                  <span style={{ color: '#94a3b8' }}>{b.currency}</span>
                  <span>{b.balance.toLocaleString()} <span style={{ color: '#64748b' }}>(≈ {fmtMoney(b.usdEquivalent)})</span></span>
                </div>
              ))}
            </section>
          </div>

          <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 18 }}>
            <h3 style={{ margin: '0 0 12px', fontSize: 15 }}>Global markets coverage</h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 10 }}>
              {markets.map((m) => (
                <div key={m.country} style={{ background: '#0a0e17', border: '1px solid #1f2937', borderRadius: 10, padding: '12px 14px' }}>
                  <div style={{ fontWeight: 700, fontSize: 14 }}>{flags[m.country] ?? '🌏'} {m.country}</div>
                  <div style={{ fontSize: 12, color: '#94a3b8', marginTop: 4 }}>{m.symbols} instruments</div>
                  <div style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>{m.exchanges.join(' · ')}</div>
                </div>
              ))}
            </div>
          </section>
        </>
      )}
    </div>
  );
}

const flags: Record<string, string> = { US: '🇺🇸', IN: '🇮🇳', SG: '🇸🇬', HK: '🇭🇰', JP: '🇯🇵', AU: '🇦🇺', GB: '🇬🇧', DE: '🇩🇪' };

function KV({ k, v }: { k: string; v: string }) {
  return (
    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid #0f172a', fontSize: 13, gap: 12 }}>
      <span style={{ color: '#64748b' }}>{k}</span>
      <span style={{ color: '#cbd5e1', textAlign: 'right' }}>{v}</span>
    </div>
  );
}