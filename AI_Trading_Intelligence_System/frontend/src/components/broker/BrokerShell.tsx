// AUTO-DOCUMENTATION: logical comments: frontend/src/components/broker/BrokerShell.tsx
// Purpose: Section chrome for the Broker Suite — header nav across the moomoo/IBKR/Kite
// style surfaces (Account, Markets, Trade, Portfolio). Provides the shared dark
// inline-styled dashboard language and a paper-disclaimer footer.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import Link from 'next/link';
import { ReactNode } from 'react';

const NAV = [
  { id: 'Dashboard', href: '/broker', icon: '📈' },
  { id: 'AI Agents', href: '/broker/agents', icon: '🤖' },
  { id: 'Pulse', href: '/broker/pulse', icon: '⚡' },
  { id: 'Signals', href: '/broker/signals', icon: '⚡' },
  { id: 'Markets', href: '/broker/markets', icon: '🌐' },
  { id: 'Assistant', href: '/broker/assistant', icon: '🤖' },
  { id: 'News', href: '/broker/news', icon: '📰' },
  { id: 'Strategies', href: '/broker/strategies', icon: '🧪' },
  { id: 'Risk Lab', href: '/broker/risk', icon: '⚠️' },
  { id: 'Quant Lab', href: '/broker/quant', icon: '🧮' },
  { id: 'Performance', href: '/broker/performance', icon: '📊' },
  { id: 'Options', href: '/broker/options', icon: '🥖' },
  { id: 'Futures', href: '/broker/futures', icon: '⚡' },
  { id: 'Trade', href: '/broker/trade', icon: '🛒' },
  { id: 'Portfolio', href: '/broker/portfolio', icon: '💼' },
  { id: 'Watchlists', href: '/broker/watchlists', icon: '⭐' },
  { id: 'Alerts', href: '/broker/alerts', icon: '🔔' },
  { id: 'Currencies', href: '/broker/currencies', icon: '💱' },
  { id: 'Calendars', href: '/broker/calendars', icon: '🗓️' },
];

export default function BrokerShell({ children }: { children: ReactNode }) {
  return (
    <div style={{ height: '100vh', background: '#0a0e17', color: '#e2e8f0', fontFamily: 'Inter, -apple-system, sans-serif', display: 'flex', flexDirection: 'column' }}>
      <header style={{ borderBottom: '1px solid #1f2937', background: '#111827', padding: '0 16px', height: 56, display: 'flex', alignItems: 'center', gap: 20, flexShrink: 0 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700, fontSize: 15, whiteSpace: 'nowrap' }}>
          <span style={{ fontSize: 18 }}>🏦</span> Broker Suite
          <span style={{ fontSize: 10, color: '#64748b', fontWeight: 500, background: '#1e293b', border: '1px solid #334155', padding: '2px 6px', borderRadius: 6 }}>PAPER</span>
        </div>
        <nav style={{ display: 'flex', gap: 2, flexWrap: 'wrap' }}>
          {NAV.map((n) => (
            <Link key={n.id} href={n.href} style={linkStyle}>
              {n.icon} {n.id}
            </Link>
          ))}
        </nav>
        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 8 }}>
          <Link href="/" style={{ color: '#64748b', fontSize: 12, textDecoration: 'none', whiteSpace: 'nowrap' }}>
            ← Dashboard
          </Link>
        </div>
      </header>

      <main style={{ flex: 1, overflowY: 'auto', padding: '24px 28px', maxWidth: 1200, width: '100%', margin: '0 auto' }}>
        {children}
      </main>

      <footer style={{ borderTop: '1px solid #1f2937', background: '#111827', padding: '12px 16px', fontSize: 11, color: '#64748b', flexShrink: 0 }}>
        <div style={{ fontWeight: 600, color: '#94a3b8', marginBottom: 4 }}>
          ⚠️ Simulated paper trading — no real-money execution anywhere in the Broker Suite.
        </div>
        <div>
          Quote, option and futures prices are deterministic simulations for education. Margin, buying
          power and P&L figures are illustrative. Not investment advice.
        </div>
      </footer>
    </div>
  );
}

const linkStyle: React.CSSProperties = {
  display: 'block',
  color: '#94a3b8',
  fontSize: 12,
  padding: '6px 9px',
  borderRadius: 8,
  textDecoration: 'none',
  whiteSpace: 'nowrap',
  transition: 'background 0.15s',
  textAlign: 'center',
};