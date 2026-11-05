// AUTO-DOCUMENTATION: logical comments: frontend/src/components/tradeworld/TradeWorldShell.tsx
// Purpose: Section chrome for the TradeWorld area — header nav, locale/RTL
// switcher, disclaimer footer. Keeps every TradeWorld page in the repo's
// dark inline-styled dashboard language.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import Link from 'next/link';
import { ReactNode } from 'react';
import { APP_LOCALES, useDict } from './locale';

const NAV = [
  { id: 'home', href: '/tradeworld' },
  { id: 'countries', href: '/tradeworld/countries' },
  { id: 'portfolio', href: '/tradeworld/portfolio' },
  { id: 'trade', href: '/tradeworld/trade' },
  { id: 'learn', href: '/tradeworld/learn' },
  { id: 'advisor', href: '/tradeworld/advisor' },
];

const byId = (_: string, dict: Record<string, string>) => dict[_];

const LOCAL_FLAG: Record<string, string> = {
  en: '🇬🇧', ar: '🇸🇦', ms: '🇲🇾', hi: '🇮🇳', zh: '🇨🇳', ja: '🇯🇵', ko: '🇰🇷', pt: '🇧🇷', es: '🇪🇸', fr: '🇫🇷', de: '🇩🇪',
};

export default function TradeWorldShell({ children }: { children: ReactNode }) {
  const { dict, locale, setLocale } = useDict();

  return (
    <div style={{ height: '100vh', background: '#0a0e17', color: '#e2e8f0', fontFamily: 'Inter, -apple-system, sans-serif', display: 'flex', flexDirection: 'column' }}>
      <header style={{ borderBottom: '1px solid #1f2937', background: '#111827', padding: '0 16px', height: 56, display: 'flex', alignItems: 'center', gap: 20, flexShrink: 0 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontWeight: 700, fontSize: 15, whiteSpace: 'nowrap' }}>
          <span style={{ fontSize: 18 }}>🌍</span> TradeWorld
        </div>
        <nav style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
          {NAV.map((n) => (
            <Link key={n.id} href={n.href} style={linkStyle}>
              {byId(n.id, dict.nav)}
            </Link>
          ))}
        </nav>
        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 8 }}>
          <select
            value={locale}
            onChange={(e) => setLocale(e.target.value)}
            style={{ background: '#1f2937', color: '#e2e8f0', border: '1px solid #374151', borderRadius: 8, padding: '6px 8px', fontSize: 13 }}
            aria-label="locale"
          >
            {APP_LOCALES.map((l) => (
              <option key={l} value={l}>{LOCAL_FLAG[l] ?? ''} {l.toUpperCase()}</option>
            ))}
          </select>
          <Link href="/" style={{ color: '#64748b', fontSize: 12, textDecoration: 'none', whiteSpace: 'nowrap' }} title={dict.back}>
            {dict.back} →
          </Link>
        </div>
      </header>

      <main style={{ flex: 1, overflowY: 'auto', padding: '24px 28px', maxWidth: 1200, width: '100%', margin: '0 auto' }}>
        {children}
      </main>

      <footer style={{ borderTop: '1px solid #1f2937', background: '#111827', padding: '12px 16px', fontSize: 11, color: '#64748b', flexShrink: 0 }}>
        <div style={{ fontWeight: 600, color: '#94a3b8', marginBottom: 4 }}>{dict.disclaimer}</div>
        <div>
          {dict.footer.notice} · {dict.footer.research} · {dict.footer.risk}
        </div>
      </footer>
    </div>
  );
}

const linkStyle = {
  display: 'block',
  color: '#94a3b8',
  fontSize: 13,
  padding: '6px 10px',
  borderRadius: 8,
  textDecoration: 'none',
  whiteSpace: 'nowrap' as const,
  transition: 'background 0.15s',
};