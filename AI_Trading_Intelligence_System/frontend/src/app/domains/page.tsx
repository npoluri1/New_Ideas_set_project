'use client';
// AUTO-DOCUMENTATION: logical comments: frontend/src/app/domains/page.tsx
// Purpose: Provide one maintainable screen for the enterprise technology guide and the 305 fintech functional domains.
// Execution guide: load typed catalog data, derive filter options, render the catalog, then reveal numbered lifecycle controls.

import { useMemo, useState } from 'react';
import {
  blueprintCounts,
  functionalDomains,
  technologyDomains,
  type FunctionalDomain,
  type TechnologyDomain,
} from '../../data/functionalDomains';

const panelStyle = {
  background: '#111827',
  border: '1px solid #1f2937',
  borderRadius: 14,
};

const buttonStyle = {
  border: '1px solid #374151',
  borderRadius: 8,
  background: '#0a0e17',
  color: '#cbd5e1',
  cursor: 'pointer',
};

type CatalogTab = 'functional' | 'technology';
type CatalogItem = FunctionalDomain | TechnologyDomain;

/** Type guard used by the shared detail renderer to keep technology and functional rows type-safe. */
function isFunctionalDomain(item: CatalogItem): item is FunctionalDomain {
  return 'category' in item;
}

/** Render a small consistent label used for categories, stack components, and lifecycle phases. */
function Tag({ children, tone = 'blue' }: { children: React.ReactNode; tone?: 'blue' | 'purple' | 'green' | 'amber' }) {
  const colors = {
    blue: { background: '#172554', color: '#93c5fd', border: '#1d4ed8' },
    purple: { background: '#2e1065', color: '#d8b4fe', border: '#7e22ce' },
    green: { background: '#052e16', color: '#86efac', border: '#15803d' },
    amber: { background: '#451a03', color: '#fcd34d', border: '#b45309' },
  }[tone];
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', padding: '4px 8px', borderRadius: 999, border: `1px solid ${colors.border}`, background: colors.background, color: colors.color, fontSize: '0.68rem', fontWeight: 700, whiteSpace: 'nowrap' }}>
      {children}
    </span>
  );
}

/** Render the reusable eight-stage implementation lifecycle for the selected catalog row. */
function ImplementationSteps({ item }: { item: CatalogItem }) {
  return (
    <section aria-labelledby={`steps-${item.id}`} style={{ marginTop: 18 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', gap: 12, marginBottom: 10 }}>
        <h3 id={`steps-${item.id}`} style={{ margin: 0, fontSize: '0.92rem', color: '#e2e8f0' }}>Implementation steps 1 → n</h3>
        <span style={{ fontSize: '0.7rem', color: '#64748b' }}>Review in order; do not skip control gates</span>
      </div>
      <ol style={{ display: 'grid', gap: 8, listStyle: 'none', padding: 0, margin: 0 }}>
        {item.steps.map(step => (
          <li key={step.number} style={{ display: 'grid', gridTemplateColumns: '30px 78px minmax(0, 1fr)', gap: 10, alignItems: 'start', padding: '10px 12px', borderRadius: 9, background: '#0a0e17', border: '1px solid #1f2937' }}>
            <span aria-hidden="true" style={{ width: 24, height: 24, display: 'grid', placeItems: 'center', borderRadius: 7, background: '#1e3a5f', color: '#93c5fd', fontSize: '0.72rem', fontWeight: 800 }}>{step.number}</span>
            <strong style={{ fontSize: '0.72rem', color: '#c4b5fd', paddingTop: 4 }}>{step.phase}</strong>
            <div>
              <div style={{ fontSize: '0.78rem', lineHeight: 1.45, color: '#cbd5e1' }}>{step.action}</div>
              <div style={{ marginTop: 5, fontSize: '0.68rem', color: '#64748b' }}><b style={{ color: '#94a3b8' }}>Control:</b> {step.control}</div>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}

/** Render the selected row's end-to-end understanding and implementation guidance. */
function DomainDetail({ item }: { item: CatalogItem }) {
  const functional = isFunctionalDomain(item);
  const categoryLabel = functional ? item.category : 'Technology guide';
  return (
    <article style={{ ...panelStyle, padding: 20, position: 'sticky', top: 0, alignSelf: 'start', maxHeight: 'calc(100vh - 150px)', overflowY: 'auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start', gap: 12 }}>
        <div>
          <div style={{ fontSize: '0.68rem', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.12em' }}>{functional ? `Functional domain ${item.id} / ${blueprintCounts.functionalDomains}` : `Technology ${item.id} / ${blueprintCounts.technologies}`}</div>
          <h2 style={{ margin: '6px 0 0', fontSize: '1.25rem', color: '#f8fafc' }}>{item.name}</h2>
        </div>
        <Tag tone={functional ? 'blue' : 'purple'}>{categoryLabel}</Tag>
      </div>

      {functional ? (
        <div style={{ marginTop: 18, display: 'grid', gap: 12 }}>
          <DetailBlock label="Sub-domains" value={item.subDomains} />
          <DetailBlock label="End-to-end functional area" value={item.endToEnd} />
          <DetailBlock label="What to consider" value={item.considerations} />
          <DetailBlock label="Implementation notes" value={item.implementationNotes} />
          <div>
            <div style={{ marginBottom: 7, fontSize: '0.7rem', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.08em' }}>AI stack to use</div>              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>{item.aiStack.map(stack => <Tag key={stack} tone="green">{stack}</Tag>)}</div>
              <div style={{ marginTop: 9, fontSize: '0.68rem', color: '#64748b' }}>The catalog preserves the blueprint row contract while keeping repeated lifecycle controls reusable and reviewable.</div>

          </div>
        </div>
      ) : (
        <div style={{ marginTop: 18, display: 'grid', gap: 14 }}>
          <DetailBlock label="Guide focus" value={item.focus} />
          <div>
            <div style={{ marginBottom: 7, fontSize: '0.7rem', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.08em' }}>Required controls</div>
            <ul style={{ margin: 0, paddingLeft: 18, color: '#cbd5e1', fontSize: '0.78rem', lineHeight: 1.7 }}>{item.controls.map(control => <li key={control}>{control}</li>)}</ul>
          </div>
        </div>
      )}
      <ImplementationSteps item={item} />
    </article>
  );
}

/** Keep detail text in a consistent readable style across both catalog types. */
function DetailBlock({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div style={{ marginBottom: 5, fontSize: '0.7rem', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.08em' }}>{label}</div>
      <div style={{ fontSize: '0.8rem', lineHeight: 1.5, color: '#cbd5e1' }}>{value}</div>
    </div>
  );
}

/** The domain catalog screen: filter a large typed dataset, then inspect one row at a time. */
export default function DomainsPage() {
  const [tab, setTab] = useState<CatalogTab>('functional');
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('All categories');
  const [stack, setStack] = useState('All stack components');
  const [selectedId, setSelectedId] = useState(1);

  const categories = useMemo(() => ['All categories', ...Array.from(new Set(functionalDomains.map(domain => domain.category)))], []);
  const stacks = useMemo(() => ['All stack components', ...Array.from(new Set(functionalDomains.flatMap(domain => domain.aiStack)))], []);

  const items = useMemo<CatalogItem[]>(() => {
    const normalizedQuery = query.trim().toLowerCase();
    if (tab === 'technology') {
      return technologyDomains.filter(domain => !normalizedQuery || `${domain.name} ${domain.focus}`.toLowerCase().includes(normalizedQuery));
    }
    return functionalDomains.filter(domain => {
      const matchesQuery = !normalizedQuery || `${domain.name} ${domain.category} ${domain.subDomains} ${domain.endToEnd} ${domain.aiStack.join(' ')}`.toLowerCase().includes(normalizedQuery);
      const matchesCategory = category === 'All categories' || domain.category === category;
      const matchesStack = stack === 'All stack components' || domain.aiStack.includes(stack);
      return matchesQuery && matchesCategory && matchesStack;
    });
  }, [category, query, stack, tab]);

  const selectedItem = useMemo(() => {
    const current = items.find(item => item.id === selectedId);
    return current || items[0] || null;
  }, [items, selectedId]);

  /** Reset filters as a single action so users can quickly return to the complete blueprint. */
  function resetFilters() {
    setQuery('');
    setCategory('All categories');
    setStack('All stack components');
    setSelectedId(1);
  }

  return (
    <main className="domain-catalog-page" style={{ minHeight: '100vh', overflowY: 'auto', padding: '28px 32px 48px', background: '#0a0e17', color: '#e2e8f0', fontFamily: 'Inter, -apple-system, sans-serif' }}>
      <div style={{ maxWidth: 1500, margin: '0 auto' }}>
        <header style={{ marginBottom: 22 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start', gap: 20, flexWrap: 'wrap' }}>
            <div>
              <div style={{ color: '#60a5fa', fontSize: '0.72rem', fontWeight: 800, letterSpacing: '0.16em', textTransform: 'uppercase' }}>Enterprise implementation blueprint</div>
              <h1 style={{ margin: '8px 0 8px', fontSize: 'clamp(1.7rem, 3vw, 2.55rem)', lineHeight: 1.1, letterSpacing: '-0.03em', color: '#f8fafc' }}>Functional domains, mapped end to end.</h1>
              <p style={{ maxWidth: 760, margin: 0, color: '#94a3b8', fontSize: '0.9rem', lineHeight: 1.6 }}>Explore the 37 technology controls and all 305 numbered fintech domains in one screen. Select any row to review its domain flow, AI stack, governance controls, and implementation steps 1 → n.</p>
            </div>
            <div style={{ display: 'flex', gap: 10 }}>
              <Metric label="Technologies" value={blueprintCounts.technologies} tone="purple" />
              <Metric label="Fintech domains" value={blueprintCounts.functionalDomains} tone="blue" />
            </div>
          </div>
        </header>

        <section aria-label="Catalog type" style={{ ...panelStyle, padding: 8, display: 'inline-flex', gap: 6, marginBottom: 16 }}>
          <CatalogTabButton active={tab === 'functional'} onClick={() => { setTab('functional'); setSelectedId(1); }}>Fintech functional domains <span>305</span></CatalogTabButton>
          <CatalogTabButton active={tab === 'technology'} onClick={() => { setTab('technology'); setSelectedId(1); }}>Technology guide <span>37</span></CatalogTabButton>
        </section>

        <section aria-label="Catalog filters" style={{ ...panelStyle, padding: 14, marginBottom: 18 }}>
          <div className="domain-filter-grid" style={{ display: 'grid', gridTemplateColumns: 'minmax(240px, 1.6fr) repeat(2, minmax(180px, 0.8fr)) auto', gap: 10, alignItems: 'end' }}>
            <label style={{ display: 'grid', gap: 6, fontSize: '0.72rem', color: '#94a3b8' }}>
              Search by domain, phase, stack, or capability
              <input aria-label="Search domains" value={query} onChange={event => setQuery(event.target.value)} placeholder="e.g. fraud, settlement, RAG, liquidity" style={{ width: '100%', padding: '11px 12px', ...buttonStyle, fontSize: '0.8rem' }} />
            </label>
            <label style={{ display: tab === 'functional' ? 'grid' : 'none', gap: 6, fontSize: '0.72rem', color: '#94a3b8' }}>
              Category
              <select aria-label="Filter by category" value={category} onChange={event => setCategory(event.target.value)} style={{ padding: '11px 12px', ...buttonStyle, fontSize: '0.8rem' }}>{categories.map(option => <option key={option}>{option}</option>)}</select>
            </label>
            <label style={{ display: tab === 'functional' ? 'grid' : 'none', gap: 6, fontSize: '0.72rem', color: '#94a3b8' }}>
              AI stack
              <select aria-label="Filter by AI stack" value={stack} onChange={event => setStack(event.target.value)} style={{ padding: '11px 12px', ...buttonStyle, fontSize: '0.8rem' }}>{stacks.map(option => <option key={option}>{option}</option>)}</select>
            </label>
            <button onClick={resetFilters} style={{ ...buttonStyle, padding: '11px 14px', fontSize: '0.78rem', height: 40 }}>Reset</button>
          </div>
          <div role="status" aria-live="polite" style={{ marginTop: 10, color: '#64748b', fontSize: '0.72rem' }}>Showing <b style={{ color: '#cbd5e1' }}>{items.length}</b> of {tab === 'functional' ? blueprintCounts.functionalDomains : blueprintCounts.technologies} {tab === 'functional' ? 'functional domains' : 'technology domains'}</div>
        </section>

        <div className="domain-catalog-grid" style={{ display: 'grid', gridTemplateColumns: 'minmax(360px, 0.9fr) minmax(420px, 1.1fr)', gap: 18, alignItems: 'start' }}>
          <section aria-label="Domain list" style={{ ...panelStyle, overflow: 'hidden' }}>
            <div style={{ padding: '14px 16px', borderBottom: '1px solid #1f2937', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <strong style={{ fontSize: '0.84rem' }}>{tab === 'functional' ? 'Fintech functional domains' : 'Enterprise technologies'}</strong>
              <span style={{ color: '#64748b', fontSize: '0.7rem' }}>Select a row →</span>
            </div>
            <div style={{ maxHeight: 'calc(100vh - 300px)', minHeight: 520, overflowY: 'auto' }}>
              {items.length === 0 ? (
                <div style={{ padding: 32, color: '#94a3b8', fontSize: '0.82rem' }}>No matching blueprint rows. Try a broader search or reset the filters.</div>
              ) : items.map(item => {
                const functional = isFunctionalDomain(item);
                return (
                  <button key={item.id} onClick={() => setSelectedId(item.id)} aria-pressed={selectedItem?.id === item.id} style={{ display: 'block', width: '100%', padding: '13px 16px', border: 0, borderBottom: '1px solid #1f2937', borderLeft: selectedItem?.id === item.id ? '3px solid #60a5fa' : '3px solid transparent', background: selectedItem?.id === item.id ? '#13243b' : 'transparent', color: '#e2e8f0', textAlign: 'left', cursor: 'pointer' }}>
                    <div style={{ display: 'flex', gap: 10, alignItems: 'start' }}>
                      <span style={{ minWidth: 28, color: '#64748b', fontSize: '0.7rem', paddingTop: 2 }}>#{item.id}</span>
                      <span style={{ minWidth: 0, flex: 1 }}>
                        <span style={{ display: 'block', fontSize: '0.82rem', fontWeight: 700, lineHeight: 1.35 }}>{item.name}</span>
                        <span style={{ display: 'flex', flexWrap: 'wrap', gap: 5, marginTop: 7 }}>
                          <Tag tone={functional ? 'blue' : 'purple'}>{functional ? item.category : 'technology'}</Tag>
                          {functional && <Tag tone="green">{item.aiStack[0]}</Tag>}
                        </span>
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          </section>

          {selectedItem ? <DomainDetail item={selectedItem} /> : <div style={{ ...panelStyle, padding: 24, color: '#94a3b8' }}>Select a blueprint row to inspect its implementation contract.</div>}
        </div>
      </div>
    </main>
  );
}

/** Render the two high-level catalog metrics without coupling them to the list implementation. */
function Metric({ label, value, tone }: { label: string; value: number; tone: 'blue' | 'purple' }) {
  return <div style={{ ...panelStyle, minWidth: 105, padding: '10px 12px' }}><div style={{ color: '#64748b', fontSize: '0.65rem', textTransform: 'uppercase' }}>{label}</div><div style={{ marginTop: 3, color: tone === 'blue' ? '#93c5fd' : '#d8b4fe', fontSize: '1.35rem', fontWeight: 800 }}>{value}</div></div>;
}

/** Render an accessible tab-like button for switching between catalog datasets. */
function CatalogTabButton({ active, onClick, children }: { active: boolean; onClick: () => void; children: React.ReactNode }) {
  return <button onClick={onClick} aria-pressed={active} style={{ ...buttonStyle, padding: '10px 13px', borderColor: active ? '#2563eb' : '#374151', background: active ? '#172554' : '#0a0e17', color: active ? '#bfdbfe' : '#94a3b8', fontSize: '0.78rem', fontWeight: 700 }}>{children}</button>;
}
