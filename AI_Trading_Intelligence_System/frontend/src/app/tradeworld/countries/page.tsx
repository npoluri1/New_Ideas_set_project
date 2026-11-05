// AUTO-DOCUMENTATION: logical comments: frontend/src/app/tradeworld/countries/page.tsx
// Purpose: Searchable 196-country regime table — languages, currency, payment
// rails, EU membership, mode (education-only/launch) and sanctions risk, with a
// working free-text filter and region x risk combo filters.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useEffect, useState } from 'react';
import { useDict } from '../../../components/tradeworld/locale';
import { apiGetCountries, CountryRegime } from '../../../lib/tradeworldApi';

export default function CountriesPage() {
  const { dict } = useDict();
  const [rows, setRows] = useState<CountryRegime[]>([]);
  const [q, setQ] = useState('');
  const [region, setRegion] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiGetCountries().then((c) => { setRows(c); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  const filtered = rows.filter((c) => {
    const needle = q.trim().toLowerCase();
    const matchText = !needle
      || c.name.toLowerCase().includes(needle)
      || c.iso2.toLowerCase().includes(needle)
      || c.iso3.toLowerCase().includes(needle)
      || c.currency.toLowerCase().includes(needle);
    const matchRegion = !region || c.region === region;
    return matchText && matchRegion;
  });

  const riskColor = (r: string) => (r === 'high' ? '#f87171' : r === 'elevated' ? '#fbbf24' : '#34d399');

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div>
        <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>{dict.countries.title}</h1>
        <p style={{ color: '#94a3b8', fontSize: 13, margin: 0, maxWidth: 780 }}>{dict.countries.sub}</p>
      </div>

      <div style={{ display: 'flex', gap: 10 }}>
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder={dict.countries.search}
          style={{ flex: 1, background: '#111827', border: '1px solid #374151', color: '#e2e8f0', borderRadius: 10, padding: '10px 14px', fontSize: 14 }}
        />
        <select value={region} onChange={(e) => setRegion(e.target.value)} style={{ background: '#111827', border: '1px solid #374151', color: '#e2e8f0', borderRadius: 10, padding: '10px 14px', fontSize: 14 }}>
          <option value="">All regions</option>
          {Object.entries(dict.region).map(([k, label]) => (
            <option key={k} value={k}>{label}</option>
          ))}
        </select>
      </div>

      {loading ? (
        <p style={{ color: '#64748b' }}>Loading…</p>
      ) : filtered.length === 0 ? (
        <p style={{ color: '#64748b' }}>{dict.countries.empty}</p>
      ) : (
        <div style={{ overflowX: 'auto', borderRadius: 12, border: '1px solid #1f2937' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
            <thead>
              <tr style={{ background: '#111827', color: '#64748b', textAlign: 'left' }}>
                {Object.values(dict.countries.col).map((h, i) => (
                  <th key={i} style={{ padding: '10px 14px', borderBottom: '1px solid #1f2937', whiteSpace: 'nowrap' }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filtered.map((c) => (
                <tr key={c.iso2} style={{ borderBottom: '1px solid #111827' }}>
                  <td style={{ padding: '8px 14px' }}>{c.flag} <b>{c.name}</b>{c.launch ? ' 🚀' : ''}</td>
                  <td style={{ padding: '8px 14px', color: '#94a3b8' }}>{c.iso2}/{c.iso3}</td>
                  <td style={{ padding: '8px 14px' }}>{c.languages.join(', ')}</td>
                  <td style={{ padding: '8px 14px' }}>{c.currency}{c.eu ? ' · 🇪🇺' : ''}</td>
                  <td style={{ padding: '8px 14px', color: '#94a3b8' }}>{dict.region[c.region] ?? c.region}</td>
                  <td style={{ padding: '8px 14px', color: '#94a3b8' }}>{c.rails.join(', ')}</td>
                  <td style={{ padding: '8px 14px' }}>
                    {c.educationOnly ? '📘 ' : ''}{c.launch ? 'Education → Launch' : 'Education-only'}
                  </td>
                  <td style={{ padding: '8px 14px' }}>
                    <span style={{ color: riskColor(c.sanctionsRisk), fontWeight: 600 }}>{c.sanctionsRisk}</span>
                    {typeof c.cryptoAllowed === 'boolean' && !c.cryptoAllowed && <span style={{ color: '#64748b' }}> · no crypto</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p style={{ color: '#475569', fontSize: 11 }}>{filtered.length} / {rows.length}</p>
    </div>
  );
}