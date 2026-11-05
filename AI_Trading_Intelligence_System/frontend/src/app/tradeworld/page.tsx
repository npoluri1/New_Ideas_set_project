// AUTO-DOCUMENTATION: logical comments: frontend/src/app/tradeworld/page.tsx
// Purpose: TradeWorld landing page — hero, live stats pulled from the FastAPI
// surface, feature cards and a call-to-action into paper trading.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import Link from 'next/link';
import { useEffect, useState } from 'react';
import { useDict } from '../../components/tradeworld/locale';
import { apiGetCountries, apiGetInstruments, apiGetPortfolio, fmtMoney } from '../../lib/tradeworldApi';

export default function TradeWorldLanding() {
  const { dict } = useDict();
  const [countries, setCountries] = useState(196);
  const [instruments, setInstruments] = useState(17);
  const [totalUsd, setTotalUsd] = useState(0);

  useEffect(() => {
    apiGetCountries().then((c) => setCountries(c.length)).catch(() => {});
    apiGetInstruments().then((i) => setInstruments(i.length)).catch(() => {});
    apiGetPortfolio().then((p) => setTotalUsd(p.totalUsd)).catch(() => {});
  }, []);

  const stats = [
    { value: countries, label: dict.stats.countries },
    { value: instruments, label: dict.stats.markets },
    { value: '2', label: dict.stats.topics },
    { value: '11', label: dict.stats.safety },
  ];

  const features = [
    { icon: '🛡️', title: dict.feat.advisor, desc: dict.advisor.sub },
    { icon: '💱', title: dict.feat.currency, desc: dict.countries.sub },
    { icon: '🎓', title: dict.feat.education, desc: dict.learn.sub },
    { icon: '🔐', title: dict.feat.security, desc: dict.disclaimer },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 28 }}>
      <section style={{ borderRadius: 16, border: '1px solid #1f2937', background: 'linear-gradient(135deg,#111827 0%,#1e293b 100%)', padding: '48px 40px' }}>
        <div style={{ display: 'inline-block', background: '#0ea5e9', color: '#082f49', fontWeight: 700, fontSize: 12, padding: '4px 12px', borderRadius: 999, marginBottom: 16 }}>
          {dict.hero.badge}
        </div>
        <h1 style={{ fontSize: 34, lineHeight: 1.2, margin: '0 0 14px', maxWidth: 720 }}>{dict.hero.title}</h1>
        <p style={{ color: '#94a3b8', fontSize: 15, margin: '0 0 26px', maxWidth: 680 }}>{dict.hero.sub}</p>
        <div style={{ display: 'flex', gap: 10 }}>
          <Link href="/tradeworld/trade" style={{ background: '#0ea5e9', color: '#fff', padding: '12px 20px', borderRadius: 10, textDecoration: 'none', fontWeight: 600, fontSize: 14 }}>
            {dict.hero.cta} →
          </Link>
          <Link href="/tradeworld/countries" style={{ border: '1px solid #334155', color: '#cbd5e1', padding: '12px 20px', borderRadius: 10, textDecoration: 'none', fontWeight: 600, fontSize: 14 }}>
            {dict.nav.countries}
          </Link>
        </div>
      </section>

      <section style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 12 }}>
        {stats.map((s, i) => (
          <div key={i} style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: '18px 20px' }}>
            <div style={{ fontSize: 28, fontWeight: 800, color: '#0ea5e9' }}>{s.value}</div>
            <div style={{ fontSize: 12, color: '#64748b', marginTop: 4 }}>{s.label}</div>
          </div>
        ))}
      </section>

      <section style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 12 }}>
        {features.map((f, i) => (
          <Link key={i} href={['/tradeworld/trade', '/tradeworld/countries', '/tradeworld/learn', '/tradeworld/advisor'][i]} style={{ textDecoration: 'none', borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: '20px', display: 'block' }}>
            <div style={{ fontSize: 22, marginBottom: 8 }}>{f.icon}</div>
            <div style={{ color: '#e2e8f0', fontWeight: 600, fontSize: 14, marginBottom: 6 }}>{f.title}</div>
            <div style={{ color: '#64748b', fontSize: 12, lineHeight: 1.5 }}>{f.desc}</div>
          </Link>
        ))}
      </section>

      <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: '18px 22px', display: 'flex', alignItems: 'center', gap: 12, fontSize: 13, color: '#94a3b8' }}>
        <span>💼</span>
        <span>
          {dict.portfolio.title}: <b style={{ color: '#e2e8f0' }}>{fmtMoney(totalUsd)}</b> {dict.portfolio.total.toLowerCase()} ·{' '}
          <Link href="/tradeworld/portfolio" style={{ color: '#0ea5e9', textDecoration: 'none' }}>{dict.portfolio.holdings} →</Link>
        </span>
      </section>
    </div>
  );
}