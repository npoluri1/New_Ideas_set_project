'use client';
// AUTO-DOCUMENTATION: logical comments: frontend/src/app/page.tsx
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import Link from 'next/link';
import { useState, useEffect, useRef, useCallback } from 'react';
import LiveChart from '../components/LiveChart';
import AgentLiveFeed from '../components/AgentLiveFeed';
import LiveAnalyticsBar from '../components/LiveAnalyticsBar';
import CorrelationHeatmap from '../components/CorrelationHeatmap';
import RegimeCard from '../components/RegimeCard';
import AgentNetwork3D from '../components/AgentNetwork3D';
import VolSurface3D from '../components/VolSurface3D';
import FactorsPage from './factors/page';

const API = '/api/v1';

function useFetch(url: string, deps: any[] = []) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    setLoading(true);
    fetch(`${API}${url}`).then(r => r.json()).then(d => { setData(d); setLoading(false); })
      .catch(e => { setError(e.message); setLoading(false); });
  }, deps);
  return { data, loading, error };
}

function fmt(n: number, decimals = 2) {
  return n?.toFixed(decimals) ?? '0.00';
}
function fmtPct(n: number) { return `${n >= 0 ? '+' : ''}${fmt(n)}%`; }
function fmtMoney(n: number) { return n >= 1e9 ? `$${fmt(n/1e9)}B` : n >= 1e6 ? `$${fmt(n/1e6)}M` : `$${fmt(n)}`; }
function pnlColor(n: number) { return n >= 0 ? '#22c55e' : '#ef4444'; }
// Defensive array fallback: backend may return {key: {...}} dict instead of [..] array (e.g. /sectors, /portfolio). Use Object.values to flatten either shape.
function arraySafe(x: any): any[] { return Array.isArray(x) ? x : Object.values(x || {}); }

type DashboardNavItem = { id: string; label: string; icon: string; href?: string };

export default function TradingDashboard() {
  const [activePage, setActivePage] = useState('dashboard');
  const [selectedSymbol, setSelectedSymbol] = useState('AAPL');

  const pages: DashboardNavItem[] = [
    { id: 'dashboard', label: 'Dashboard', icon: '📊' },
    { id: 'markets', label: 'Markets', icon: '📈' },
    { id: 'trading', label: 'Trade', icon: '💹' },
    { id: 'portfolio', label: 'Portfolio', icon: '💼' },
    { id: 'scanner', label: 'Scanner', icon: '🔍' },
    { id: 'ai', label: 'AI Agents', icon: '🤖' },
    { id: 'news', label: 'News', icon: '📰' },
    { id: 'options', label: 'Options', icon: '📋' },
    { id: 'risk', label: 'Risk', icon: '🛡️' },
    { id: 'backtest', label: 'Backtest', icon: '⏱️' },
    { id: 'alerts', label: 'Alerts', icon: '🔔' },
    { id: 'factors', label: 'Factors/3D', icon: '🧬' },
    // External route: the blueprint has its own URL and scroll context instead of joining this dashboard's SPA state.
    { id: 'domains', label: 'Domain Blueprint', icon: '🗺️', href: '/domains' },
    // TradeWorld route: ported paper-trading + advisor section (196 countries,
    // paper desk, portfolio, learn) with its own locale/RTL chrome.
    { id: 'tradeworld', label: 'TradeWorld', icon: '🌍', href: '/tradeworld' },
    // Broker Suite route: moomoo / IBKR Mobile / Kite-style multi-market features
    // (global markets, options & futures, advanced orders, margin, watchlists, alerts).
    { id: 'broker', label: 'Broker Suite', icon: '🏦', href: '/broker' },
  ];

  return (
    <div style={{ display: 'flex', height: '100vh', background: '#0a0e17', color: '#e2e8f0', fontFamily: 'Inter, -apple-system, sans-serif', overflow: 'hidden' }}>
      {/* Live Agent Activity Feed — fixed right column */}
      <div style={{ width: 320, borderLeft: '1px solid #1f2937', flexShrink: 0, display: 'flex', flexDirection: 'column' }}>
        <AgentLiveFeed maxEvents={40} />
      </div>

      {/* Sidebar */}
      <div style={{ width: 200, background: '#111827', borderRight: '1px solid #1f2937', display: 'flex', flexDirection: 'column', flexShrink: 0 }}>
        <div style={{ padding: '16px 12px', borderBottom: '1px solid #1f2937' }}>
          <div style={{ fontSize: '1rem', fontWeight: 700, color: '#60a5fa' }}>AI Trading</div>
          <div style={{ fontSize: '0.7rem', color: '#9ca3af' }}>Intelligence System v2.0</div>
        </div>
        <nav style={{ flex: 1, padding: '8px 0', overflowY: 'auto' }}>
          {pages.map(p => {
            const itemStyle = {
              display: 'flex', alignItems: 'center', gap: 8, width: '100%',
              padding: '10px 16px', border: 'none', cursor: 'pointer', fontSize: '0.82rem',
              background: activePage === p.id ? '#1e3a5f' : 'transparent',
              color: activePage === p.id ? '#60a5fa' : '#9ca3af',
              borderLeft: activePage === p.id ? '3px solid #60a5fa' : '3px solid transparent',
              textAlign: 'left' as const,
              textDecoration: 'none',
            };
            return p.href ? (
              <Link key={p.id} href={p.href} style={itemStyle}>
                <span>{p.icon}</span> {p.label}
              </Link>
            ) : (
              <button key={p.id} onClick={() => setActivePage(p.id)} style={itemStyle}>
                <span>{p.icon}</span> {p.label}
              </button>
            );
          })}
        </nav>
        <div style={{ padding: 12, borderTop: '1px solid #1f2937', fontSize: '0.7rem', color: '#6b7280' }}>
          <MarketClock />
        </div>
      </div>

      {/* Main Content */}
      <div style={{ flex: 1, overflow: 'auto', padding: 16 }}>
        {activePage === 'dashboard' && <DashboardPage symbol={selectedSymbol} />}
        {activePage === 'markets' && <MarketsPage symbol={selectedSymbol} setSymbol={setSelectedSymbol} />}
        {activePage === 'trading' && <TradingPage symbol={selectedSymbol} setSymbol={setSelectedSymbol} />}
        {activePage === 'portfolio' && <PortfolioPage />}
        {activePage === 'scanner' && <ScannerPage />}
        {activePage === 'ai' && <AIPage symbol={selectedSymbol} />}
        {activePage === 'news' && <NewsPage />}
        {activePage === 'options' && <OptionsPage symbol={selectedSymbol} />}
        {activePage === 'risk' && <RiskPage />}
        {activePage === 'backtest' && <BacktestPage />}
        {activePage === 'alerts' && <AlertsPage />}
        {activePage === 'factors' && <FactorsPage />}
      </div>
    </div>
  );
}

function MarketClock() {
  // Defer time init to client mount to avoid SSR/CSR hydration mismatch (server clock ticks differently than client clock).
  const [time, setTime] = useState<Date | null>(null);
  useEffect(() => {
    setTime(new Date());
    const i = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(i);
  }, []);
  if (!time) {
    return (
      <div>
        <div style={{ fontWeight: 600, color: '#9ca3af' }}>● —</div>
        <div suppressHydrationWarning>—</div>
      </div>
    );
  }
  const h = time.getHours();
  const isOpen = (h >= 9 && h < 16) && time.getDay() > 0 && time.getDay() < 6;
  return (
    <div>
      <div style={{ fontWeight: 600, color: isOpen ? '#22c55e' : '#ef4444' }}>
        {isOpen ? '● MARKET OPEN' : '● MARKET CLOSED'}
      </div>
      <div suppressHydrationWarning>{time.toLocaleTimeString()}</div>
    </div>
  );
}

// ─── Dashboard Page ───────────────────────────────────────────────────────
function DashboardPage({ symbol }: { symbol: string }) {
  const { data: status } = useFetch('/trading/market/top-gainers');
  const { data: losers } = useFetch('/trading/market/top-losers');
  const { data: active } = useFetch('/trading/market/most-active');
  const { data: sectors } = useFetch('/trading/market/sectors');
  const { data: fg } = useFetch('/trading/market/fear-greed');
  const { data: portfolio } = useFetch('/trading/portfolio');
  const { data: news } = useFetch('/trading/news?limit=5');

  return (
    <div>
      <LiveAnalyticsBar symbol={symbol} />
      <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 16 }}>Trading Dashboard</h1>

      {/* Portfolio Summary */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 12, marginBottom: 20 }}>
        <StatCard label="Portfolio Value" value={fmtMoney(portfolio?.total_value || 1247832)} color="#60a5fa" />
        <StatCard label="Daily P&L" value={fmtMoney(portfolio?.daily_pnl || 12453)} pct={fmtPct(portfolio?.daily_pnl_pct || 0.98)} color={pnlColor(portfolio?.daily_pnl || 12453)} />
        <StatCard label="Total P&L" value={fmtMoney(portfolio?.total_pnl || 247832)} pct={fmtPct(portfolio?.total_pnl_pct || 24.78)} color={pnlColor(portfolio?.total_pnl || 247832)} />
        <StatCard label="Cash" value={fmtMoney(portfolio?.cash || 189234)} color="#f59e0b" />
        <StatCard label="Positions" value={String(portfolio?.positions_count || 12)} color="#8b5cf6" />
      </div>

      {/* Regime Snapshot + Fear & Greed + Sectors */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 300px 1fr', gap: 16, marginBottom: 20 }}>
        <RegimeCard symbol="SPY" />
        <div style={{ background: '#111827', borderRadius: 12, padding: 20, border: '1px solid #1f2937' }}>
          <h3 style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: 12, color: '#9ca3af' }}>Fear & Greed Index</h3>
          <FearGreedGauge value={fg?.value || 65} label={fg?.label || 'Greed'} />
        </div>
        <div style={{ background: '#111827', borderRadius: 12, padding: 20, border: '1px solid #1f2937' }}>
          <h3 style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: 12, color: '#9ca3af' }}>Sector Performance</h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 8 }}>
            {(Array.isArray(sectors?.sectors) ? sectors.sectors : Object.values(sectors?.sectors || {})).slice(0, 12).map((s: any, i: number) => {
              const pct = s.change_pct ?? s.performance_pct ?? 0;
              const name = s.name || s.sector || '';
              return (
                <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 10px', background: '#0a0e17', borderRadius: 6, fontSize: '0.8rem' }}>
                  <span style={{ color: '#e2e8f0' }}>{name}</span>
                  <span style={{ color: pnlColor(pct), fontWeight: 600 }}>{fmtPct(pct)}</span>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* 3D Vol Surface + Agent Network */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 20 }}>
        <VolSurface3D symbol={symbol} strikes={9} expiries={6} />
        <AgentNetwork3D height={300} />
      </div>

      {/* Correlation Heatmap */}
      <div style={{ marginBottom: 20 }}>
        <CorrelationHeatmap symbols={['AAPL', 'MSFT', 'GOOGL', 'NVDA', 'META', 'AMZN', 'TSLA', 'SPY']} />
      </div>

      {/* Top Gainers / Losers / Active */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 16, marginBottom: 20 }}>
        <DataTable title="Top Gainers" data={status?.gainers || []} columns={['Symbol', 'Price', 'Change%']} renderRow={(g: any) => (
          <><td style={{ fontWeight: 600, color: '#60a5fa' }}>{g.symbol}</td><td>${fmt(g.price)}</td><td style={{ color: '#22c55e', fontWeight: 600 }}>{fmtPct(g.change_pct)}</td></>
        )} />
        <DataTable title="Top Losers" data={losers?.losers || []} columns={['Symbol', 'Price', 'Change%']} renderRow={(g: any) => (
          <><td style={{ fontWeight: 600, color: '#60a5fa' }}>{g.symbol}</td><td>${fmt(g.price)}</td><td style={{ color: '#ef4444', fontWeight: 600 }}>{fmtPct(g.change_pct)}</td></>
        )} />
        <DataTable title="Most Active" data={active?.most_active || []} columns={['Symbol', 'Price', 'Volume']} renderRow={(g: any) => (
          <><td style={{ fontWeight: 600, color: '#60a5fa' }}>{g.symbol}</td><td>${fmt(g.price)}</td><td>{fmtMoney(g.volume)}</td></>
        )} />
      </div>

      {/* News Feed */}
      <div style={{ background: '#111827', borderRadius: 12, padding: 20, border: '1px solid #1f2937' }}>
        <h3 style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: 12, color: '#9ca3af' }}>Latest News</h3>
        {(news?.articles || []).map((a: any, i: number) => (
          <div key={i} style={{ display: 'flex', gap: 12, padding: '10px 0', borderBottom: '1px solid #1f2937' }}>
            <div style={{ width: 8, height: 8, borderRadius: 4, marginTop: 6, background: a.sentiment > 0.3 ? '#22c55e' : a.sentiment < -0.3 ? '#ef4444' : '#f59e0b', flexShrink: 0 }} />
            <div>
              <div style={{ fontSize: '0.85rem', fontWeight: 500 }}>{a.title}</div>
              <div style={{ fontSize: '0.75rem', color: '#6b7280', marginTop: 2 }}>{a.source} · {a.published_at?.split('T')[0]}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Markets Page ─────────────────────────────────────────────────────────
function MarketsPage({ symbol, setSymbol }: { symbol: string; setSymbol: (s: string) => void }) {
  const [timeframe, setTimeframe] = useState('1d');
  const { data: snapshot } = useFetch(`/trading/market/snapshot/${symbol}`, [symbol]);
  const { data: history } = useFetch(`/trading/market/historical/${symbol}?timeframe=${timeframe}&limit=100`, [symbol, timeframe]);
  const { data: orderbook } = useFetch(`/trading/market/orderbook/${symbol}`, [symbol]);
  const { data: symbols } = useFetch('/trading/market/symbols');
  const [search, setSearch] = useState('');

  const filteredSymbols = (symbols?.symbols || []).filter((s: any) => s.symbol?.toLowerCase().includes(search.toLowerCase()));

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '250px 1fr 300px', gap: 16, height: 'calc(100vh - 80px)' }}>
      {/* Symbol List */}
      <div style={{ background: '#111827', borderRadius: 12, border: '1px solid #1f2937', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        <div style={{ padding: 12, borderBottom: '1px solid #1f2937' }}>
          <input placeholder="Search symbols..." value={search} onChange={e => setSearch(e.target.value)}
            style={{ width: '100%', padding: '8px 12px', background: '#0a0e17', border: '1px solid #374151', borderRadius: 6, color: '#e2e8f0', fontSize: '0.82rem' }} />
        </div>
        <div style={{ flex: 1, overflow: 'auto' }}>
          {filteredSymbols.slice(0, 50).map((s: any) => (
            <div key={s.symbol} onClick={() => setSymbol(s.symbol)}
              style={{
                padding: '8px 12px', cursor: 'pointer', borderBottom: '1px solid #1f2937',
                background: symbol === s.symbol ? '#1e3a5f' : 'transparent',
                display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem',
              }}>
              <div>
                <div style={{ fontWeight: 600, color: symbol === s.symbol ? '#60a5fa' : '#e2e8f0' }}>{s.symbol}</div>
                <div style={{ color: '#6b7280', fontSize: '0.7rem' }}>{s.name?.slice(0, 20)}</div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div>${fmt(s.price)}</div>
                <div style={{ color: pnlColor(s.change_pct || 0), fontSize: '0.75rem' }}>{fmtPct(s.change_pct || 0)}</div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Chart Area */}
      <div style={{ background: '#111827', borderRadius: 12, border: '1px solid #1f2937', padding: 16, display: 'flex', flexDirection: 'column' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
          <div>
            <span style={{ fontSize: '1.2rem', fontWeight: 700, color: '#60a5fa' }}>{symbol}</span>
            <span style={{ marginLeft: 12, fontSize: '1.2rem', fontWeight: 700 }}>${fmt(snapshot?.price || 0)}</span>
            <span style={{ marginLeft: 8, color: pnlColor(snapshot?.change_pct || 0), fontWeight: 600 }}>{fmtPct(snapshot?.change_pct || 0)}</span>
          </div>
          <div style={{ display: 'flex', gap: 4 }}>
            {['1m', '5m', '15m', '1h', '1d', '1w', '1M'].map(tf => (
              <button key={tf} onClick={() => setTimeframe(tf)}
                style={{ padding: '4px 10px', borderRadius: 4, border: 'none', cursor: 'pointer', fontSize: '0.75rem',
                  background: timeframe === tf ? '#60a5fa' : '#1f2937', color: timeframe === tf ? '#fff' : '#9ca3af' }}>
                {tf}
              </button>
            ))}
          </div>
        </div>

        {/* Real-time recharts chart (replaces ASCII; subscribes to /ws/prices/{symbol}) */}
        <div style={{ flex: 1, background: '#0a0e17', borderRadius: 8, padding: 16, overflow: 'auto' }}>
          <LiveChart symbol={symbol} timeframe={timeframe} limit={60} />
        </div>

        {/* Quick Stats */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: 8, marginTop: 12 }}>
          <MiniStat label="Open" value={`$${fmt(snapshot?.open || 0)}`} />
          <MiniStat label="High" value={`$${fmt(snapshot?.high || 0)}`} />
          <MiniStat label="Low" value={`$${fmt(snapshot?.low || 0)}`} />
          <MiniStat label="Volume" value={fmtMoney(snapshot?.volume || 0)} />
          <MiniStat label="Mkt Cap" value={fmtMoney(snapshot?.market_cap || 0)} />
          <MiniStat label="P/E" value={fmt(snapshot?.pe_ratio || 0)} />
        </div>
      </div>

      {/* Order Book */}
      <div style={{ background: '#111827', borderRadius: 12, border: '1px solid #1f2937', padding: 16, overflow: 'auto' }}>
        <h3 style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: 12, color: '#9ca3af' }}>Order Book (L2)</h3>
        <div style={{ fontSize: '0.75rem' }}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', marginBottom: 4, color: '#6b7280' }}>
            <span>Bid Size</span><span style={{ textAlign: 'center' }}>Price</span><span style={{ textAlign: 'right' }}>Ask Size</span>
          </div>
          {(orderbook?.asks || []).slice(0, 10).reverse().map((ask: any, i: number) => (
            <div key={`ask-${i}`} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', padding: '3px 0', position: 'relative' }}>
              <span></span>
              <span style={{ textAlign: 'center', color: '#ef4444' }}>${fmt(ask.price)}</span>
              <span style={{ textAlign: 'right', color: '#ef4444' }}>{ask.quantity}</span>
            </div>
          ))}
          <div style={{ padding: '6px 0', textAlign: 'center', color: '#60a5fa', fontWeight: 700, borderTop: '1px solid #374151', borderBottom: '1px solid #374151' }}>
            ${fmt(snapshot?.price || 0)} | Spread: ${fmt(orderbook?.spread || 0)}
          </div>
          {(orderbook?.bids || []).slice(0, 10).map((bid: any, i: number) => (
            <div key={`bid-${i}`} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', padding: '3px 0' }}>
              <span style={{ color: '#22c55e' }}>{bid.quantity}</span>
              <span style={{ textAlign: 'center', color: '#22c55e' }}>${fmt(bid.price)}</span>
              <span></span>
            </div>
          ))}
        </div>

        {/* Key Stats */}
        <div style={{ marginTop: 16 }}>
          <h3 style={{ fontSize: '0.85rem', fontWeight: 600, marginBottom: 8, color: '#9ca3af' }}>Key Statistics</h3>
          {[
            ['52W High', `$${fmt(snapshot?.high_52w || 0)}`],
            ['52W Low', `$${fmt(snapshot?.low_52w || 0)}`],
            ['Avg Volume', fmtMoney(snapshot?.avg_volume || 0)],
            ['Div Yield', `${fmt(snapshot?.dividend_yield || 0)}%`],
            ['Beta', fmt(snapshot?.beta || 0)],
            ['Sector', snapshot?.sector || 'Technology'],
          ].map(([label, value], i) => (
            <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0', fontSize: '0.8rem', borderBottom: '1px solid #1f2937' }}>
              <span style={{ color: '#6b7280' }}>{label}</span>
              <span style={{ color: '#e2e8f0' }}>{value}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// ─── Trading Page ─────────────────────────────────────────────────────────
function TradingPage({ symbol, setSymbol }: { symbol: string; setSymbol: (s: string) => void }) {
  const { data: snapshot } = useFetch(`/trading/market/snapshot/${symbol}`, [symbol]);
  const [side, setSide] = useState<'BUY' | 'SELL'>('BUY');
  const [orderType, setOrderType] = useState('LIMIT');
  const [quantity, setQuantity] = useState('100');
  const [price, setPrice] = useState('');
  const [stopPrice, setStopPrice] = useState('');
  const [result, setResult] = useState<any>(null);

  useEffect(() => { if (snapshot?.price) setPrice(fmt(snapshot.price)); }, [snapshot]);

  const placeOrder = async () => {
    const r = await fetch(`${API}/trading/orders`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ symbol, side, order_type: orderType, quantity: parseInt(quantity), price: parseFloat(price), stop_price: stopPrice ? parseFloat(stopPrice) : null }),
    }).then(r => r.json());
    setResult(r);
  };

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 400px', gap: 16 }}>
      <div>
        <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 16 }}>Trade {symbol}</h1>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8, marginBottom: 16 }}>
          {['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'TSLA', 'META', 'BTC-USD'].map(s => (
            <button key={s} onClick={() => setSymbol(s)}
              style={{ padding: '8px', borderRadius: 6, border: '1px solid #374151', background: symbol === s ? '#1e3a5f' : '#0a0e17',
                color: symbol === s ? '#60a5fa' : '#9ca3af', cursor: 'pointer', fontSize: '0.8rem', fontWeight: 600 }}>
              {s}
            </button>
          ))}
        </div>
        <div style={{ background: '#111827', borderRadius: 12, padding: 20, border: '1px solid #1f2937', marginBottom: 16 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
            <span style={{ fontSize: '1.5rem', fontWeight: 700 }}>${fmt(snapshot?.price || 0)}</span>
            <span style={{ color: pnlColor(snapshot?.change_pct || 0), fontWeight: 600 }}>{fmtPct(snapshot?.change_pct || 0)}</span>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8, fontSize: '0.8rem' }}>
            <MiniStat label="Open" value={`$${fmt(snapshot?.open || 0)}`} />
            <MiniStat label="High" value={`$${fmt(snapshot?.high || 0)}`} />
            <MiniStat label="Low" value={`$${fmt(snapshot?.low || 0)}`} />
            <MiniStat label="Volume" value={fmtMoney(snapshot?.volume || 0)} />
          </div>
        </div>
      </div>

      {/* Order Ticket */}
      <div style={{ background: '#111827', borderRadius: 12, padding: 20, border: '1px solid #1f2937', height: 'fit-content' }}>
        <h3 style={{ fontSize: '1rem', fontWeight: 600, marginBottom: 16 }}>Place Order</h3>

        <div style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
          <button onClick={() => setSide('BUY')} style={{ flex: 1, padding: '12px', borderRadius: 6, border: 'none', cursor: 'pointer', fontWeight: 700, fontSize: '0.9rem',
            background: side === 'BUY' ? '#22c55e' : '#1f2937', color: side === 'BUY' ? '#fff' : '#9ca3af' }}>BUY</button>
          <button onClick={() => setSide('SELL')} style={{ flex: 1, padding: '12px', borderRadius: 6, border: 'none', cursor: 'pointer', fontWeight: 700, fontSize: '0.9rem',
            background: side === 'SELL' ? '#ef4444' : '#1f2937', color: side === 'SELL' ? '#fff' : '#9ca3af' }}>SELL</button>
        </div>

        <div style={{ marginBottom: 12 }}>
          <label style={{ fontSize: '0.75rem', color: '#9ca3af', marginBottom: 4, display: 'block' }}>Order Type</label>
          <select value={orderType} onChange={e => setOrderType(e.target.value)}
            style={{ width: '100%', padding: '10px', background: '#0a0e17', border: '1px solid #374151', borderRadius: 6, color: '#e2e8f0', fontSize: '0.85rem' }}>
            {['MARKET', 'LIMIT', 'STOP', 'STOP_LIMIT', 'TRAILING_STOP'].map(t => <option key={t} value={t}>{t}</option>)}
          </select>
        </div>

        <div style={{ marginBottom: 12 }}>
          <label style={{ fontSize: '0.75rem', color: '#9ca3af', marginBottom: 4, display: 'block' }}>Quantity</label>
          <input type="number" value={quantity} onChange={e => setQuantity(e.target.value)}
            style={{ width: '100%', padding: '10px', background: '#0a0e17', border: '1px solid #374151', borderRadius: 6, color: '#e2e8f0', fontSize: '0.85rem' }} />
        </div>

        {orderType !== 'MARKET' && (
          <div style={{ marginBottom: 12 }}>
            <label style={{ fontSize: '0.75rem', color: '#9ca3af', marginBottom: 4, display: 'block' }}>Price</label>
            <input type="number" step="0.01" value={price} onChange={e => setPrice(e.target.value)}
              style={{ width: '100%', padding: '10px', background: '#0a0e17', border: '1px solid #374151', borderRadius: 6, color: '#e2e8f0', fontSize: '0.85rem' }} />
          </div>
        )}

        {(orderType === 'STOP' || orderType === 'STOP_LIMIT') && (
          <div style={{ marginBottom: 12 }}>
            <label style={{ fontSize: '0.75rem', color: '#9ca3af', marginBottom: 4, display: 'block' }}>Stop Price</label>
            <input type="number" step="0.01" value={stopPrice} onChange={e => setStopPrice(e.target.value)}
              style={{ width: '100%', padding: '10px', background: '#0a0e17', border: '1px solid #374151', borderRadius: 6, color: '#e2e8f0', fontSize: '0.85rem' }} />
          </div>
        )}

        <div style={{ background: '#0a0e17', borderRadius: 8, padding: 12, marginBottom: 16, fontSize: '0.8rem' }}>
          <div style={{ display: 'flex', justifyContent: 'spaceBetween', marginBottom: 4 }}>
            <span style={{ color: '#6b7280' }}>Est. Order Value</span>
            <span style={{ fontWeight: 600 }}>{fmtMoney((parseFloat(price) || 0) * parseInt(quantity || '0'))}</span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <span style={{ color: '#6b7280' }}>Est. Commission</span>
            <span style={{ fontWeight: 600 }}>$0.00</span>
          </div>
        </div>

        <button onClick={placeOrder}
          style={{ width: '100%', padding: '14px', borderRadius: 8, border: 'none', cursor: 'pointer', fontWeight: 700, fontSize: '1rem',
            background: side === 'BUY' ? '#22c55e' : '#ef4444', color: '#fff' }}>
          {side} {quantity} {symbol}
        </button>

        {result && (
          <div style={{ marginTop: 12, padding: 12, borderRadius: 8, background: result.order ? '#065f4620' : '#7f1d1d20', border: `1px solid ${result.order ? '#22c55e' : '#ef4444'}`, fontSize: '0.8rem' }}>
            {result.order ? `Order placed: ${result.order.id?.slice(0, 12)}` : result.error || 'Order failed'}
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Portfolio Page ───────────────────────────────────────────────────────
function PortfolioPage() {
  const { data: portfolio } = useFetch('/trading/portfolio');
  const { data: positions } = useFetch('/trading/portfolio/positions');
  const { data: pnl } = useFetch('/trading/portfolio/pnl');
  const { data: allocation } = useFetch('/trading/portfolio/allocation');
  const { data: equity } = useFetch('/trading/portfolio/equity-curve');

  return (
    <div>
      <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 16 }}>Portfolio</h1>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: 12, marginBottom: 20 }}>
        <StatCard label="Total Value" value={fmtMoney(portfolio?.total_value || 1247832)} color="#60a5fa" />
        <StatCard label="Cash" value={fmtMoney(portfolio?.cash || 189234)} color="#f59e0b" />
        <StatCard label="Invested" value={fmtMoney(portfolio?.invested || 1058598)} color="#8b5cf6" />
        <StatCard label="Unrealized P&L" value={fmtMoney(pnl?.unrealized_pnl || 89234)} color={pnlColor(pnl?.unrealized_pnl || 89234)} />
        <StatCard label="Realized P&L" value={fmtMoney(pnl?.realized_pnl || 158598)} color={pnlColor(pnl?.realized_pnl || 158598)} />
        <StatCard label="Win Rate" value={`${fmt(pnl?.win_rate || 62)}%`} color="#22c55e" />
      </div>

      {/* Positions Table */}
      <div style={{ background: '#111827', borderRadius: 12, border: '1px solid #1f2937', overflow: 'hidden', marginBottom: 20 }}>
        <div style={{ padding: '12px 16px', borderBottom: '1px solid #1f2937', fontSize: '0.9rem', fontWeight: 600 }}>Positions</div>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.82rem' }}>
          <thead>
            <tr style={{ borderBottom: '1px solid #1f2937', color: '#6b7280' }}>
              {['Symbol', 'Qty', 'Avg Entry', 'Current', 'Mkt Value', 'P&L', 'P&L %', 'Weight', 'Sector'].map(h => (
                <th key={h} style={{ padding: '10px 12px', textAlign: h === 'Symbol' ? 'left' : 'right', fontWeight: 500 }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {arraySafe(positions?.positions).map((p: any, i: number) => (
              <tr key={i} style={{ borderBottom: '1px solid #1f2937' }}>
                <td style={{ padding: '10px 12px', fontWeight: 600, color: '#60a5fa' }}>{p.symbol}</td>
                <td style={{ padding: '10px 12px', textAlign: 'right' }}>{p.quantity}</td>
                <td style={{ padding: '10px 12px', textAlign: 'right' }}>${fmt(p.avg_entry)}</td>
                <td style={{ padding: '10px 12px', textAlign: 'right' }}>${fmt(p.current_price)}</td>
                <td style={{ padding: '10px 12px', textAlign: 'right' }}>{fmtMoney(p.market_value)}</td>
                <td style={{ padding: '10px 12px', textAlign: 'right', color: pnlColor(p.unrealized_pnl) }}>{fmtMoney(p.unrealized_pnl)}</td>
                <td style={{ padding: '10px 12px', textAlign: 'right', color: pnlColor(p.unrealized_pnl_pct || 0) }}>{fmtPct(p.unrealized_pnl_pct || 0)}</td>
                <td style={{ padding: '10px 12px', textAlign: 'right' }}>{fmt(p.weight || 0)}%</td>
                <td style={{ padding: '10px 12px', textAlign: 'right', color: '#9ca3af' }}>{p.sector || '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Allocation */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
        <div style={{ background: '#111827', borderRadius: 12, padding: 20, border: '1px solid #1f2937' }}>
          <h3 style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: 12, color: '#9ca3af' }}>Sector Allocation</h3>
          {arraySafe(allocation?.by_sector).map((a: any, i: number) => (
            <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '6px 0' }}>
              <div style={{ width: 8, height: 8, borderRadius: 4, background: ['#60a5fa', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4'][i % 7] }} />
              <span style={{ flex: 1, fontSize: '0.8rem' }}>{a.name}</span>
              <span style={{ fontSize: '0.8rem', fontWeight: 600 }}>{fmt(a.percentage)}%</span>
              <div style={{ width: 80, height: 6, background: '#1f2937', borderRadius: 3, overflow: 'hidden' }}>
                <div style={{ width: `${a.percentage}%`, height: '100%', background: ['#60a5fa', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4'][i % 7], borderRadius: 3 }} />
              </div>
            </div>
          ))}
        </div>
        <div style={{ background: '#111827', borderRadius: 12, padding: 20, border: '1px solid #1f2937' }}>
          <h3 style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: 12, color: '#9ca3af' }}>Asset Class Allocation</h3>
          {arraySafe(allocation?.by_asset_class).map((a: any, i: number) => (
            <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '6px 0' }}>
              <div style={{ width: 8, height: 8, borderRadius: 4, background: ['#60a5fa', '#22c55e', '#f59e0b', '#8b5cf6'][i % 4] }} />
              <span style={{ flex: 1, fontSize: '0.8rem' }}>{a.name}</span>
              <span style={{ fontSize: '0.8rem', fontWeight: 600 }}>{fmt(a.percentage)}%</span>
              <div style={{ width: 80, height: 6, background: '#1f2937', borderRadius: 3, overflow: 'hidden' }}>
                <div style={{ width: `${a.percentage}%`, height: '100%', background: ['#60a5fa', '#22c55e', '#f59e0b', '#8b5cf6'][i % 4], borderRadius: 3 }} />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// ─── Scanner Page ─────────────────────────────────────────────────────────
function ScannerPage() {
  const [scanType, setScanType] = useState('gainers');
  const [results, setResults] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  const runScan = async (type: string) => {
    setScanType(type);
    setLoading(true);
    const r = await fetch(`${API}/trading/market/scan`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scan_type: type }),
    }).then(r => r.json());
    setResults(r.results || r.gainers || r.losers || []);
    setLoading(false);
  };

  useEffect(() => { runScan('gainers'); }, []);

  const scans = [
    { id: 'gainers', label: '📈 Top Gainers', desc: 'Biggest price increases today' },
    { id: 'losers', label: '📉 Top Losers', desc: 'Biggest price decreases today' },
    { id: 'volume', label: '📊 Volume Breakouts', desc: 'Unusual volume activity' },
    { id: 'momentum', label: '🚀 High Momentum', desc: 'Strong momentum scores' },
    { id: 'oversold', label: '⬇️ Oversold (RSI<30)', desc: 'Potentially oversold' },
    { id: 'overbought', label: '⬆️ Overbought (RSI>70)', desc: 'Potentially overbought' },
  ];

  return (
    <div>
      <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 16 }}>Market Scanner</h1>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 12, marginBottom: 20 }}>
        {scans.map(s => (
          <button key={s.id} onClick={() => runScan(s.id)}
            style={{ padding: 16, borderRadius: 10, border: '1px solid #1f2937', background: scanType === s.id ? '#1e3a5f' : '#111827',
              color: '#e2e8f0', cursor: 'pointer', textAlign: 'left' }}>
            <div style={{ fontWeight: 600, marginBottom: 4 }}>{s.label}</div>
            <div style={{ fontSize: '0.75rem', color: '#6b7280' }}>{s.desc}</div>
          </button>
        ))}
      </div>

      <div style={{ background: '#111827', borderRadius: 12, border: '1px solid #1f2937', overflow: 'hidden' }}>
        {loading ? (
          <div style={{ padding: 40, textAlign: 'center', color: '#6b7280' }}>Scanning market...</div>
        ) : (
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.82rem' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid #1f2937', color: '#6b7280' }}>
                {['Symbol', 'Name', 'Price', 'Change', 'Volume', 'Score'].map(h => (
                  <th key={h} style={{ padding: '10px 12px', textAlign: h === 'Symbol' || h === 'Name' ? 'left' : 'right', fontWeight: 500 }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {(results || []).slice(0, 30).map((r: any, i: number) => (
                <tr key={i} style={{ borderBottom: '1px solid #1f2937' }}>
                  <td style={{ padding: '10px 12px', fontWeight: 600, color: '#60a5fa' }}>{r.symbol}</td>
                  <td style={{ padding: '10px 12px', color: '#9ca3af' }}>{(r.name || '').slice(0, 25)}</td>
                  <td style={{ padding: '10px 12px', textAlign: 'right' }}>${fmt(r.price)}</td>
                  <td style={{ padding: '10px 12px', textAlign: 'right', color: pnlColor(r.change_pct || 0) }}>{fmtPct(r.change_pct || 0)}</td>
                  <td style={{ padding: '10px 12px', textAlign: 'right' }}>{fmtMoney(r.volume || 0)}</td>
                  <td style={{ padding: '10px 12px', textAlign: 'right' }}>{fmt(r.score || 0, 0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

// ─── AI Agents Page ───────────────────────────────────────────────────────
function AIPage({ symbol }: { symbol: string }) {
  const [analysis, setAnalysis] = useState<any>(null);
  const [consensus, setConsensus] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const analyzeSymbol = async () => {
    setLoading(true);
    try {
      const [a, c] = await Promise.all([
        // NOTE: both endpoints are POST-only — a plain GET returns 405 and the error
        // body poisons the UI with NaN scores.
        fetch(`${API}/trading/ai/analyze/${symbol}`, { method: 'POST' }).then(r => r.json()),
        fetch(`${API}/trading/ai/consensus/${symbol}`, { method: 'POST' }).then(r => r.json()),
      ]);
      setAnalysis(a && !a.detail ? a : null);
      setConsensus(c && !c.detail ? c : null);
    } catch {
      setAnalysis(null);
      setConsensus(null);
    } finally {
      setLoading(false);
    }
  };

  // Auto-run the analysis on mount + whenever the selected symbol changes,
  // so the panel is alive immediately instead of waiting for a click.
  useEffect(() => {
    analyzeSymbol();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [symbol]);

  return (
    <div>
      <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 16 }}>AI Trading Agents</h1>
      <div style={{ display: 'flex', gap: 12, marginBottom: 20, alignItems: 'center' }}>
        <input value={symbol} readOnly style={{ padding: '10px 16px', background: '#0a0e17', border: '1px solid #374151', borderRadius: 8, color: '#60a5fa', fontSize: '1rem', fontWeight: 700, width: 120 }} />
        <button onClick={analyzeSymbol} style={{ padding: '10px 24px', borderRadius: 8, border: 'none', background: '#60a5fa', color: '#fff', cursor: 'pointer', fontWeight: 600 }}>
          {loading ? 'Analyzing...' : '🤖 Analyze with AI'}
        </button>
      </div>

      {analysis && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          <div style={{ background: '#111827', borderRadius: 12, padding: 20, border: '1px solid #1f2937' }}>
            <h3 style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: 12, color: '#9ca3af' }}>Market Analysis</h3>
            <div style={{ marginBottom: 12 }}>
              <div style={{ fontSize: '0.8rem', color: '#6b7280', marginBottom: 4 }}>Trend</div>
              <div style={{ fontSize: '1.2rem', fontWeight: 700, color: analysis.trend === 'BULLISH' ? '#22c55e' : analysis.trend === 'BEARISH' ? '#ef4444' : '#f59e0b' }}>
                {analysis.trend || 'NEUTRAL'} ({fmtPct((analysis.strength || 0) * 100)})
              </div>
            </div>
            <div style={{ marginBottom: 12 }}>
              <div style={{ fontSize: '0.8rem', color: '#6b7280', marginBottom: 4 }}>Scores</div>
              {['technical', 'fundamental', 'sentiment'].map(key => (
                <div key={key} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '4px 0' }}>
                  <span style={{ width: 80, fontSize: '0.8rem', color: '#9ca3af', textTransform: 'capitalize' }}>{key}</span>
                  <div style={{ flex: 1, height: 6, background: '#1f2937', borderRadius: 3, overflow: 'hidden' }}>
                    <div style={{ width: `${(analysis[key + '_score'] || 0) * 100}%`, height: '100%', background: pnlColor(analysis[key + '_score'] - 0.5), borderRadius: 3 }} />
                  </div>
                  <span style={{ fontSize: '0.8rem', fontWeight: 600 }}>{fmt(analysis[key + '_score'] || 0)}</span>
                </div>
              ))}
            </div>
            {analysis.key_factors && (
              <div>
                <div style={{ fontSize: '0.8rem', color: '#6b7280', marginBottom: 4 }}>Key Factors</div>
                {analysis.key_factors.map((f: string, i: number) => (
                  <div key={i} style={{ padding: '4px 0', fontSize: '0.8rem', color: '#e2e8f0' }}>• {f}</div>
                ))}
              </div>
            )}
          </div>

          <div style={{ background: '#111827', borderRadius: 12, padding: 20, border: '1px solid #1f2937' }}>
            <h3 style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: 12, color: '#9ca3af' }}>AI Consensus Signal</h3>
            {consensus && (
              <div>
                <div style={{ textAlign: 'center', padding: 20, marginBottom: 16 }}>
                  <div style={{ fontSize: '2rem', fontWeight: 700, color: consensus.action === 'BUY' ? '#22c55e' : consensus.action === 'SELL' ? '#ef4444' : '#f59e0b' }}>
                    {consensus.action || 'HOLD'}
                  </div>
                  <div style={{ fontSize: '0.9rem', color: '#9ca3af', marginTop: 4 }}>
                    Confidence: {fmt((consensus.confidence || 0) * 100)}%
                  </div>
                </div>
                {consensus.stop_loss && (
                  <div style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', fontSize: '0.8rem', borderTop: '1px solid #1f2937' }}>
                    <span style={{ color: '#6b7280' }}>Stop Loss</span>
                    <span style={{ color: '#ef4444' }}>${fmt(consensus.stop_loss)}</span>
                  </div>
                )}
                {consensus.take_profit && (
                  <div style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', fontSize: '0.8rem' }}>
                    <span style={{ color: '#6b7280' }}>Take Profit</span>
                    <span style={{ color: '#22c55e' }}>${fmt(consensus.take_profit)}</span>
                  </div>
                )}
                {consensus.reasoning && (
                  <div style={{ marginTop: 12, padding: 12, background: '#0a0e17', borderRadius: 8, fontSize: '0.8rem', color: '#9ca3af' }}>
                    {consensus.reasoning}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

// ─── News Page ────────────────────────────────────────────────────────────
function NewsPage() {
  const { data: news } = useFetch('/trading/news?limit=30');
  const { data: sentiment } = useFetch('/trading/news/market-sentiment');
  return (
    <div>
      <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 16 }}>News & Sentiment</h1>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 300px', gap: 16 }}>
        <div style={{ background: '#111827', borderRadius: 12, border: '1px solid #1f2937' }}>
          {(news?.articles || []).map((a: any, i: number) => (
            <div key={i} style={{ padding: '14px 16px', borderBottom: '1px solid #1f2937', display: 'flex', gap: 12 }}>
              <div style={{ width: 6, borderRadius: 3, background: a.sentiment > 0.3 ? '#22c55e' : a.sentiment < -0.3 ? '#ef4444' : '#f59e0b', flexShrink: 0 }} />
              <div>
                <div style={{ fontWeight: 500, fontSize: '0.88rem', marginBottom: 4 }}>{a.title}</div>
                <div style={{ fontSize: '0.78rem', color: '#6b7280', marginBottom: 4 }}>{a.summary?.slice(0, 120)}</div>
                <div style={{ fontSize: '0.72rem', color: '#4b5563' }}>
                  {a.source} · {a.published_at?.split('T')[0]} · {a.symbols?.join(', ')}
                </div>
              </div>
            </div>
          ))}
        </div>
        <div style={{ background: '#111827', borderRadius: 12, padding: 20, border: '1px solid #1f2937', height: 'fit-content' }}>
          <h3 style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: 12, color: '#9ca3af' }}>Market Sentiment</h3>
          <div style={{ textAlign: 'center', marginBottom: 16 }}>
            <div style={{ fontSize: '2rem', fontWeight: 700, color: (sentiment?.score || 0) > 0 ? '#22c55e' : '#ef4444' }}>
              {fmt(sentiment?.score || 0.15, 2)}
            </div>
            <div style={{ fontSize: '0.8rem', color: '#9ca3af' }}>{sentiment?.label || 'Slightly Bullish'}</div>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 8, textAlign: 'center' }}>
            <div><div style={{ color: '#22c55e', fontSize: '1.2rem', fontWeight: 700 }}>{sentiment?.positive_pct || 45}%</div><div style={{ fontSize: '0.7rem', color: '#6b7280' }}>Bullish</div></div>
            <div><div style={{ color: '#f59e0b', fontSize: '1.2rem', fontWeight: 700 }}>{sentiment?.neutral_pct || 35}%</div><div style={{ fontSize: '0.7rem', color: '#6b7280' }}>Neutral</div></div>
            <div><div style={{ color: '#ef4444', fontSize: '1.2rem', fontWeight: 700 }}>{sentiment?.bearish_pct || 20}%</div><div style={{ fontSize: '0.7rem', color: '#6b7280' }}>Bearish</div></div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── Options Page ─────────────────────────────────────────────────────────
function OptionsPage({ symbol }: { symbol: string }) {
  const { data: chain } = useFetch(`/trading/options/chain/${symbol}`, [symbol]);
  return (
    <div>
      <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 16 }}>Options Chain — {symbol}</h1>
      <div style={{ background: '#111827', borderRadius: 12, border: '1px solid #1f2937', overflow: 'auto', padding: 16 }}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20 }}>
          <div>
            <h3 style={{ color: '#22c55e', fontSize: '0.9rem', marginBottom: 12 }}>CALLS</h3>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.78rem' }}>
              <thead><tr style={{ color: '#6b7280' }}>
                {['Strike', 'Bid', 'Ask', 'Volume', 'OI', 'IV', 'Delta'].map(h => <th key={h} style={{ padding: '6px 8px', textAlign: 'right' }}>{h}</th>)}
              </tr></thead>
              <tbody>
                {(chain?.calls || []).slice(0, 15).map((c: any, i: number) => (
                  <tr key={i} style={{ borderTop: '1px solid #1f2937' }}>
                    <td style={{ padding: '6px 8px', textAlign: 'right', fontWeight: 600, color: '#60a5fa' }}>${fmt(c.strike)}</td>
                    <td style={{ padding: '6px 8px', textAlign: 'right', color: '#22c55e' }}>${fmt(c.bid)}</td>
                    <td style={{ padding: '6px 8px', textAlign: 'right', color: '#22c55e' }}>${fmt(c.ask)}</td>
                    <td style={{ padding: '6px 8px', textAlign: 'right' }}>{c.volume}</td>
                    <td style={{ padding: '6px 8px', textAlign: 'right' }}>{c.open_interest}</td>
                    <td style={{ padding: '6px 8px', textAlign: 'right' }}>{fmt(c.iv * 100)}%</td>
                    <td style={{ padding: '6px 8px', textAlign: 'right' }}>{fmt(c.delta)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div>
            <h3 style={{ color: '#ef4444', fontSize: '0.9rem', marginBottom: 12 }}>PUTS</h3>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.78rem' }}>
              <thead><tr style={{ color: '#6b7280' }}>
                {['Strike', 'Bid', 'Ask', 'Volume', 'OI', 'IV', 'Delta'].map(h => <th key={h} style={{ padding: '6px 8px', textAlign: 'right' }}>{h}</th>)}
              </tr></thead>
              <tbody>
                {(chain?.puts || []).slice(0, 15).map((p: any, i: number) => (
                  <tr key={i} style={{ borderTop: '1px solid #1f2937' }}>
                    <td style={{ padding: '6px 8px', textAlign: 'right', fontWeight: 600, color: '#60a5fa' }}>${fmt(p.strike)}</td>
                    <td style={{ padding: '6px 8px', textAlign: 'right', color: '#ef4444' }}>${fmt(p.bid)}</td>
                    <td style={{ padding: '6px 8px', textAlign: 'right', color: '#ef4444' }}>${fmt(p.ask)}</td>
                    <td style={{ padding: '6px 8px', textAlign: 'right' }}>{p.volume}</td>
                    <td style={{ padding: '6px 8px', textAlign: 'right' }}>{p.open_interest}</td>
                    <td style={{ padding: '6px 8px', textAlign: 'right' }}>{fmt(p.iv * 100)}%</td>
                    <td style={{ padding: '6px 8px', textAlign: 'right' }}>{fmt(p.delta)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── Risk Page ────────────────────────────────────────────────────────────
function RiskPage() {
  const { data: risk } = useFetch('/trading/risk/metrics');
  return (
    <div>
      <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 16 }}>Risk Management</h1>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12, marginBottom: 20 }}>
        <StatCard label="Portfolio VaR (95%)" value={fmtMoney(risk?.var_95 || -12500)} color="#ef4444" />
        <StatCard label="Sharpe Ratio" value={fmt(risk?.sharpe_ratio || 1.82)} color="#22c55e" />
        <StatCard label="Max Drawdown" value={fmtPct(risk?.max_drawdown || -8.5)} color="#ef4444" />
        <StatCard label="Volatility" value={`${fmt(risk?.volatility || 18.3)}%`} color="#f59e0b" />
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12, marginBottom: 20 }}>
        <StatCard label="Sortino Ratio" value={fmt(risk?.sortino_ratio || 2.45)} color="#22c55e" />
        <StatCard label="Beta" value={fmt(risk?.beta || 0.85)} color="#60a5fa" />
        <StatCard label="Alpha" value={`${fmt((risk?.alpha || 0.04) * 100)}%`} color="#22c55e" />
        <StatCard label="Calmar Ratio" value={fmt(risk?.calmar_ratio || 2.1)} color="#8b5cf6" />
      </div>
    </div>
  );
}

// ─── Backtest Page ────────────────────────────────────────────────────────
function BacktestPage() {
  const [strategy, setStrategy] = useState('momentum');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const runBacktest = async () => {
    setLoading(true);
    const r = await fetch(`${API}/trading/backtest/run`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ strategy, symbol: 'AAPL', timeframe: '1d', initial_capital: 100000 }),
    }).then(r => r.json());
    setResult(r);
    setLoading(false);
  };

  return (
    <div>
      <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 16 }}>Backtesting</h1>
      <div style={{ display: 'flex', gap: 12, marginBottom: 20, alignItems: 'center' }}>
        <select value={strategy} onChange={e => setStrategy(e.target.value)}
          style={{ padding: '10px 16px', background: '#0a0e17', border: '1px solid #374151', borderRadius: 8, color: '#e2e8f0', fontSize: '0.85rem' }}>
          {['momentum', 'mean_reversion', 'trend_following', 'breakout', 'pairs_trading', 'grid'].map(s => (
            <option key={s} value={s}>{s.replace('_', ' ').toUpperCase()}</option>
          ))}
        </select>
        <button onClick={runBacktest} style={{ padding: '10px 24px', borderRadius: 8, border: 'none', background: '#8b5cf6', color: '#fff', cursor: 'pointer', fontWeight: 600 }}>
          {loading ? 'Running...' : '▶ Run Backtest'}
        </button>
      </div>
      {result && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12 }}>
          <StatCard label="Total Return" value={fmtPct(result.total_return || 0)} color={pnlColor(result.total_return || 0)} />
          <StatCard label="Sharpe Ratio" value={fmt(result.sharpe || 0)} color="#60a5fa" />
          <StatCard label="Max Drawdown" value={fmtPct(result.max_drawdown || 0)} color="#ef4444" />
          <StatCard label="Win Rate" value={`${fmt(result.win_rate || 0)}%`} color="#22c55e" />
          <StatCard label="Total Trades" value={String(result.total_trades || 0)} color="#9ca3af" />
          <StatCard label="Profit Factor" value={fmt(result.profit_factor || 0)} color="#22c55e" />
          <StatCard label="Avg Trade" value={fmtMoney(result.avg_trade_pnl || 0)} color={pnlColor(result.avg_trade_pnl || 0)} />
          <StatCard label="Final Capital" value={fmtMoney(result.final_capital || 100000)} color="#60a5fa" />
        </div>
      )}
    </div>
  );
}

// ─── Alerts Page ──────────────────────────────────────────────────────────
function AlertsPage() {
  const { data: alerts } = useFetch('/trading/alerts');
  return (
    <div>
      <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 16 }}>Alerts & Watchlists</h1>
      <div style={{ background: '#111827', borderRadius: 12, border: '1px solid #1f2937', overflow: 'hidden' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.82rem' }}>
          <thead>
            <tr style={{ borderBottom: '1px solid #1f2937', color: '#6b7280' }}>
              {['Symbol', 'Type', 'Condition', 'Status', 'Created'].map(h => (
                <th key={h} style={{ padding: '10px 12px', textAlign: 'left', fontWeight: 500 }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {(alerts?.alerts || []).map((a: any, i: number) => (
              <tr key={i} style={{ borderBottom: '1px solid #1f2937' }}>
                <td style={{ padding: '10px 12px', fontWeight: 600, color: '#60a5fa' }}>{a.symbol}</td>
                <td style={{ padding: '10px 12px' }}>{a.alert_type}</td>
                <td style={{ padding: '10px 12px' }}>{a.condition_value}</td>
                <td style={{ padding: '10px 12px', color: a.triggered ? '#f59e0b' : '#22c55e' }}>{a.triggered ? 'Triggered' : 'Active'}</td>
                <td style={{ padding: '10px 12px', color: '#6b7280' }}>{a.created_at?.split('T')[0]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// ─── Shared Components ────────────────────────────────────────────────────
function StatCard({ label, value, pct, color }: { label: string; value: string; pct?: string; color: string }) {
  return (
    <div style={{ background: '#111827', borderRadius: 10, padding: 16, border: '1px solid #1f2937' }}>
      <div style={{ fontSize: '0.75rem', color: '#6b7280', marginBottom: 4 }}>{label}</div>
      <div style={{ fontSize: '1.3rem', fontWeight: 700, color }}>{value}</div>
      {pct && <div style={{ fontSize: '0.78rem', color, marginTop: 2 }}>{pct}</div>}
    </div>
  );
}

function MiniStat({ label, value }: { label: string; value: string }) {
  return (
    <div style={{ padding: 8, background: '#0a0e17', borderRadius: 6 }}>
      <div style={{ fontSize: '0.7rem', color: '#6b7280' }}>{label}</div>
      <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>{value}</div>
    </div>
  );
}

function DataTable({ title, data, columns, renderRow }: { title: string; data: any[]; columns: string[]; renderRow: (item: any) => React.ReactNode }) {
  return (
    <div style={{ background: '#111827', borderRadius: 12, border: '1px solid #1f2937', overflow: 'hidden' }}>
      <div style={{ padding: '10px 16px', borderBottom: '1px solid #1f2937', fontSize: '0.85rem', fontWeight: 600, color: '#9ca3af' }}>{title}</div>
      <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem' }}>
        <thead>
          <tr style={{ borderBottom: '1px solid #1f2937', color: '#6b7280' }}>
            {columns.map(c => <th key={c} style={{ padding: '8px 12px', textAlign: c === columns[0] ? 'left' : 'right', fontWeight: 500 }}>{c}</th>)}
          </tr>
        </thead>
        <tbody>
          {(data || []).slice(0, 8).map((item: any, i: number) => (
            <tr key={i} style={{ borderBottom: '1px solid #1f2937' }}>
              {renderRow(item)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function FearGreedGauge({ value, label }: { value: number; label: string }) {
  const color = value < 25 ? '#ef4444' : value < 45 ? '#f59e0b' : value < 55 ? '#eab308' : value < 75 ? '#22c55e' : '#10b981';
  return (
    <div style={{ textAlign: 'center' }}>
      <div style={{ position: 'relative', width: 160, height: 80, margin: '0 auto' }}>
        <svg viewBox="0 0 200 100" width={160} height={80}>
          <path d="M 20 90 A 80 80 0 0 1 180 90" fill="none" stroke="#1f2937" strokeWidth="12" strokeLinecap="round" />
          <path d="M 20 90 A 80 80 0 0 1 180 90" fill="none" stroke={color} strokeWidth="12" strokeLinecap="round"
            strokeDasharray={`${(value / 100) * 251} 251`} />
        </svg>
      </div>
      <div style={{ fontSize: '2rem', fontWeight: 700, color, marginTop: 8 }}>{value}</div>
      <div style={{ fontSize: '0.85rem', color: '#9ca3af' }}>{label}</div>
    </div>
  );
}

function ASCIICandlestickChart({ data, width = 80, height = 25 }: { data: any[]; width?: number; height?: number }) {
  if (!data || data.length === 0) return <div style={{ color: '#6b7280', textAlign: 'center', padding: 40 }}>No chart data available</div>;

  const prices = data.flatMap((c: any) => [c.high, c.low]);
  const minP = Math.min(...prices);
  const maxP = Math.max(...prices);
  const range = maxP - minP || 1;

  const rows: string[] = [];
  for (let row = height; row >= 0; row--) {
    let line = '';
    const priceAtRow = minP + (row / height) * range;
    for (let col = 0; col < Math.min(data.length, width); col++) {
      const c = data[col];
      const openY = ((c.open - minP) / range) * height;
      const closeY = ((c.close - minP) / range) * height;
      const highY = ((c.high - minP) / range) * height;
      const lowY = ((c.low - minP) / range) * height;
      const minCandle = Math.min(openY, closeY);
      const maxCandle = Math.max(openY, closeY);

      if (row === Math.round(highY) && row > maxCandle) line += '|';
      else if (row === Math.round(lowY) && row < minCandle) line += '|';
      else if (row >= minCandle && row <= maxCandle) line += c.close >= c.open ? '█' : '░';
      else line += ' ';
    }
    rows.push(line);
  }

  return (
    <pre style={{ fontSize: '0.65rem', lineHeight: '0.8rem', color: '#60a5fa', margin: 0, fontFamily: 'monospace' }}>
      {rows.join('\n')}
    </pre>
  );
}
