// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/news/page.tsx
// Purpose: AI newswire with a full fetch bar — date range (old news), country selection,
// per-company selection, category chips — plus the sentiment gauge and tone filters
// (moomoo news / IBKR news panels style).
// Execution guide: fetch params state first, then loaders, then derived lists, then layout.
'use client';
import { useCallback, useEffect, useState } from 'react';
import {
  apiGetNewsArchive,
  apiGetNewsFilters,
  apiGetSentiment,
  type NewsFilters,
  type NewsItem,
  type SentimentSummary,
} from '../../../lib/brokerApi';

// Purpose: Map a sentiment score to a color chip so readers scan news tone instantly.
const sentiColor = (s: number) => (s > 0.15 ? '#22c55e' : s < -0.15 ? '#ef4444' : '#eab308');
const sentiLabel = (s: number) => (s > 0.15 ? 'Positive' : s < -0.15 ? 'Negative' : 'Neutral');

const COUNTRY_LABELS: Record<string, string> = {
  US: '🇺🇸 United States', IN: '🇮🇳 India', SG: '🇸🇬 Singapore', HK: '🇭🇰 Hong Kong',
  JP: '🇯🇵 Japan', GB: '🇬🇧 United Kingdom', DE: '🇩🇪 Germany', AU: '🇦🇺 Australia', ALL: '🌍 All countries',
};

const inputStyle: React.CSSProperties = {
  background: '#0b1220', border: '1px solid #334155', borderRadius: 8,
  color: '#e2e8f0', padding: '7px 10px', fontSize: 12,
};

export default function NewsPage() {
  const [items, setItems] = useState<NewsItem[]>([]);
  const [sentiment, setSentiment] = useState<SentimentSummary | null>(null);
  const [filtersMeta, setFiltersMeta] = useState<NewsFilters | null>(null);
  const [tone, setTone] = useState<'all' | 'positive' | 'negative'>('all');
  const [loading, setLoading] = useState(true);

  // Fetch-bar state
  const [days, setDays] = useState(1);
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');
  const [country, setCountry] = useState('ALL');
  const [company, setCompany] = useState('');
  const [category, setCategory] = useState('all');

  const load = useCallback(() => {
    setLoading(true);
    const reqs: Promise<any>[] = [apiGetSentiment()];
    // Custom date range wins over the quick days picker.
    if (fromDate || toDate) {
      reqs.push(apiGetNewsArchive({
        count: 40, country, symbols: company || undefined,
        fromDate: fromDate || undefined, toDate: toDate || undefined,
        category,
      }));
    } else {
      reqs.push(apiGetNewsArchive({
        count: 40, days, country, symbols: company || undefined, category,
      }));
    }
    Promise.all(reqs)
      .then(([s, n]) => {
        setSentiment(s);
        setItems((n.items ?? []) as NewsItem[]);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [days, fromDate, toDate, country, company, category]);

  // Load selectable countries/companies once.
  useEffect(() => {
    apiGetNewsFilters().then(setFiltersMeta).catch(() => undefined);
  }, []);

  // Initial fetch — the Fetch News button re-runs this with current selections.
  useEffect(load, [load]);

  const rows = items.filter((i) =>
    tone === 'all' ? true : tone === 'positive' ? i.sentiment > 0.15 : i.sentiment < -0.15,
  );

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1 style={{ fontSize: 22, margin: 0 }}>AI News & Sentiment 📰</h1>
          <p style={{ color: '#94a3b8', fontSize: 12, margin: 0 }}>
            Simulated newswire scored by the AI sentiment engine — deterministic per day, with a
            reproducible archive of old news.
          </p>
        </div>
      </div>

      {/* ── Fetch bar: date range · country · company · category ── */}
      <div style={{
        borderRadius: 12, border: '1px solid #1f2937', background: '#111827',
        padding: 14, display: 'flex', flexDirection: 'column', gap: 10,
      }}>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
          <span style={{ fontSize: 12, color: '#64748b', minWidth: 74 }}>📅 Date range</span>
          {[
            { label: 'Today', d: 1 }, { label: '3 days', d: 3 }, { label: '7 days', d: 7 },
            { label: '30 days', d: 30 }, { label: '90 days', d: 90 },
          ].map((q) => (
            <button key={q.d} onClick={() => { setDays(q.d); setFromDate(''); setToDate(''); }}
              style={{
                background: !fromDate && !toDate && days === q.d ? '#1e3a5f' : '#1e293b',
                border: `1px solid ${!fromDate && !toDate && days === q.d ? '#2563eb66' : '#334155'}`,
                color: !fromDate && !toDate && days === q.d ? '#93c5fd' : '#cbd5e1',
                borderRadius: 999, padding: '5px 12px', fontSize: 12, cursor: 'pointer',
              }}>
              {q.label}
            </button>
          ))}
          <span style={{ color: '#475569', fontSize: 12 }}>or</span>
          <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} style={inputStyle} />
          <span style={{ color: '#475569', fontSize: 12 }}>→</span>
          <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} style={inputStyle} />
          {filtersMeta && (fromDate || toDate) && (new Date(toDate || Date.now()).getTime() - new Date(fromDate || Date.now()).getTime()) / 86400000 > filtersMeta.maxRangeDays && (
            <span style={{ fontSize: 11, color: '#f59e0b' }}>max {filtersMeta.maxRangeDays} days</span>
          )}
        </div>

        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
          <span style={{ fontSize: 12, color: '#64748b', minWidth: 74 }}>🌍 Country</span>
          <select value={country} onChange={(e) => setCountry(e.target.value)} style={{ ...inputStyle, minWidth: 170 }}>
            <option value="ALL">🌍 All countries</option>
            {(filtersMeta?.countries ?? ['US', 'IN', 'SG', 'HK']).map((c) => (
              <option key={c} value={c}>{COUNTRY_LABELS[c] ?? c}</option>
            ))}
          </select>

          <span style={{ fontSize: 12, color: '#64748b', minWidth: 74 }}>🏢 Company</span>
          <select value={company} onChange={(e) => setCompany(e.target.value)} style={{ ...inputStyle, minWidth: 200 }}>
            <option value="">All companies (default universe)</option>
            {(filtersMeta?.companies ?? []).filter((c) => country === 'ALL' || c.country === country).map((c) => (
              <option key={c.symbol} value={c.symbol}>{c.name} ({c.symbol})</option>
            ))}
          </select>

          <span style={{ fontSize: 12, color: '#64748b', minWidth: 74 }}>🏷️ Category</span>
          <select value={category} onChange={(e) => setCategory(e.target.value)} style={{ ...inputStyle, minWidth: 130 }}>
            <option value="all">All categories</option>
            {(filtersMeta?.categories ?? ['earnings', 'macro', 'market', 'sector']).map((c) => (
              <option key={c} value={c} style={{ textTransform: 'capitalize' }}>{c}</option>
            ))}
          </select>

          <button onClick={load} disabled={loading}
            style={{
              background: loading ? '#334155' : '#2563eb', border: 'none', color: '#fff',
              borderRadius: 8, padding: '9px 22px', fontSize: 13, fontWeight: 700,
              cursor: loading ? 'wait' : 'pointer', marginLeft: 'auto',
            }}>
            {loading ? 'Fetching…' : '🔎 Fetch News'}
          </button>
        </div>
      </div>

      {/* Sentiment gauge */}
      {sentiment && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: 10 }}>
          {[
            { label: 'Market sentiment', value: (sentiment.marketSentiment ?? 0).toFixed(2), color: sentiColor(sentiment.marketSentiment ?? 0) },
            { label: 'Bullish items', value: String(sentiment.bullishCount ?? 0), color: '#22c55e' },
            { label: 'Neutral items', value: String(sentiment.neutralCount ?? 0), color: '#eab308' },
            { label: 'Bearish items', value: String(sentiment.bearishCount ?? 0), color: '#ef4444' },
          ].map((c) => (
            <div key={c.label} style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 14 }}>
              <div style={{ fontSize: 11, color: '#64748b', marginBottom: 4 }}>{c.label}</div>
              <div style={{ fontSize: 22, fontWeight: 700, color: c.color }}>{c.value}</div>
            </div>
          ))}
        </div>
      )}

      {/* Tone chips */}
      <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
        {(['all', 'positive', 'negative'] as const).map((f) => (
          <button key={f} onClick={() => setTone(f)}
            style={{
              background: tone === f ? '#1e3a5f' : '#1e293b',
              border: `1px solid ${tone === f ? '#2563eb66' : '#334155'}`,
              color: tone === f ? '#93c5fd' : '#cbd5e1', borderRadius: 999, padding: '6px 14px',
              fontSize: 12, cursor: 'pointer', textTransform: 'capitalize',
            }}>
            {f}
          </button>
        ))}
        <span style={{ fontSize: 12, color: '#64748b', marginLeft: 'auto' }}>
          {rows.length} item{rows.length === 1 ? '' : 's'} fetched
        </span>
      </div>

      {/* News list */}
      {loading ? (
        <p style={{ color: '#64748b' }}>Loading newswire…</p>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          {rows.map((n) => (
            <div key={n.id} style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: '12px 16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, alignItems: 'baseline' }}>
                <div style={{ fontSize: 14, fontWeight: 600 }}>{n.headline}</div>
                <span style={{
                  fontSize: 11, color: sentiColor(n.sentiment),
                  border: `1px solid ${sentiColor(n.sentiment)}44`, borderRadius: 999,
                  padding: '2px 10px', whiteSpace: 'nowrap',
                }}>
                  {sentiLabel(n.sentiment)} {n.sentiment >= 0 ? '+' : ''}{n.sentiment.toFixed(2)}
                </span>
              </div>
              <div style={{ fontSize: 11, color: '#64748b', marginTop: 6 }}>
                {n.source} · {new Date(n.timestamp).toLocaleString()}
                {n.country ? ` · ${COUNTRY_LABELS[n.country] ?? n.country}` : ''}
                {n.category ? ` · ${n.category}` : ''}
                {n.symbols?.length ? ` · ${n.symbols.slice(0, 4).join(', ')}` : ''}
              </div>
            </div>
          ))}
          {rows.length === 0 && <p style={{ color: '#64748b' }}>No items match these filters — widen the date range or clear a filter.</p>}
        </div>
      )}
    </div>
  );
}
