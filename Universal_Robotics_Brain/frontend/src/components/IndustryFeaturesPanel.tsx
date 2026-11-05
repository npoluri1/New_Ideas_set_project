import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Search, Filter, Database, ChevronLeft, ChevronRight, ListTree } from 'lucide-react';
import { apiGet } from '../api/client';

const NEON = ['#00ff88', '#00bbff', '#ff8800', '#a855f7', '#ff3366', '#00ffff', '#ffd000'];
const G = 'rgba(15,18,32,0.72)';
const B = 'rgba(0,255,136,0.25)';

export interface FeatureCatalogPanelProps {
  industry: string;            // e.g. 'hospitality', 'aerospace'
  industryLabel?: string;       // e.g. 'Hospitality'
  accentColor?: string;
}

const PAGE_SIZE = 200;

export default function IndustryFeaturesPanel({ industry, industryLabel, accentColor }: FeatureCatalogPanelProps) {
  const label = industryLabel || industry.replace(/_/g, ' ');
  const accent = accentColor || '#00ff88';
  const [offset, setOffset] = useState(0);
  const [subcat, setSubcat] = useState<string>('all');
  const [tier, setTier] = useState<string>('all');
  const [status, setStatus] = useState<string>('all');
  const [q, setQ] = useState<string>('');
  const [data, setData] = useState<any>(null);
  const [searching, setSearching] = useState(false);

  const load = async () => {
    if (q.trim()) {
      setSearching(true);
      const params = new URLSearchParams({ q, limit: String(PAGE_SIZE), offset: '0' });
      params.set('industry', industry);
      const r: any = await apiGet(`/api/v1/tech/features/search?${params.toString()}`);
      setData({ type: 'search', ...r.result, matches: r.result.matches ?? [] });
      setSearching(false);
      return;
    }
    const params = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(offset) });
    if (subcat !== 'all') params.set('subcategory', subcat);
    if (tier !== 'all') params.set('tier', tier);
    if (status !== 'all') params.set('status', status);
    const r: any = await apiGet(`/api/v1/tech/features/${industry}/list?${params.toString()}`);
    setData({ type: 'list', ...r.result, features: r.result.features ?? [] });
  };

  useEffect(() => { setOffset(0); }, [industry, subcat, tier, status]);
  useEffect(() => { load(); }, [industry, offset, subcat, tier, status]);
  useEffect(() => { const t = setTimeout(() => { if (q !== '') load(); }, 350); return () => clearTimeout(t); }, [q]);

  const features: any[] = (data?.features ?? data?.matches ?? []).slice(0, PAGE_SIZE);
  const total = data?.feature_count_total ?? data?.feature_count_filtered ?? data?.pool_size ?? 0;
  const next = data?.next_offset;

  return (
    <div style={{ background: G, backdropFilter: 'blur(14px)', border: `1px solid ${accent}40`, borderRadius: 14, padding: 14, marginTop: 12 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <ListTree size={18} color={accent} />
          <div>
            <div style={{ fontSize: 14, color: '#fff', fontWeight: 600 }}>{label} · Feature Catalog (~10K)</div>
            <div style={{ fontSize: 10, fontFamily: 'monospace', color: accent }}>
              live agentic feature catalog · MCP/RAG/Skills · 15 subcategories × 666 = ~9990 features
            </div>
          </div>
        </div>
        <div style={{ fontSize: 11, fontFamily: 'monospace', color: '#888' }}>
          showing <span style={{ color: accent }}>{features.length}</span> of <span style={{ color: accent }}>{total.toLocaleString()}</span>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr 1fr 1fr', gap: 8, marginBottom: 10 }}>
        <div style={{ position: 'relative' }}>
          <Search size={14} color={accent} style={{ position: 'absolute', left: 8, top: 8 }} />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={`Search ${label.toLowerCase()} features...`}
            style={{ width: '100%', padding: '7px 8px 7px 28px', background: '#0a0e1a', color: '#fff', border: '1px solid #222', borderRadius: 6, fontSize: 11, fontFamily: 'monospace' }} />
        </div>
        <select value={subcat} onChange={(e) => setSubcat(e.target.value)} style={selStyle}>
          <option value="all">Subcategory: ALL</option>
          {(data?.subcategories ?? []).map((s: any) => (
            <option key={typeof s === 'string' ? s : s.name} value={typeof s === 'string' ? s : s.name}>
              {typeof s === 'string' ? s.replace(/_/g, ' ') : s.name.replace(/_/g, ' ')}
            </option>
          ))}
        </select>
        <select value={tier} onChange={(e) => setTier(e.target.value)} style={selStyle}>
          <option value="all">Tier: ALL</option>
          <option value="1">T1 · Resource-Constrained</option>
          <option value="2">T2 · Growth/Scaling</option>
          <option value="3">T3 · Regulated/Enterprise</option>
        </select>
        <select value={status} onChange={(e) => setStatus(e.target.value)} style={selStyle}>
          <option value="all">Status: ALL</option>
          <option value="deployed">Deployed</option>
          <option value="pilot">Pilot</option>
          <option value="staged">Staged</option>
          <option value="deprecation_pending">Deprecation pending</option>
        </select>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 6, maxHeight: 420, overflowY: 'auto' }}>
        {features.map((f, i) => (
          <motion.div key={f.id} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.2, delay: Math.min(i * 0.01, 0.4) }}
            style={{
              background: 'rgba(0,0,0,0.35)', borderRadius: 6, padding: 8, fontFamily: 'monospace',
              borderLeft: `4px solid ${f.tier === 3 ? '#a855f7' : f.tier === 2 ? '#00bbff' : '#00ff88'}`,
              border: '1px solid #1a1a2e', borderLeftWidth: 4,
            }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ color: NEON[i % NEON.length], fontSize: 12, fontWeight: 600 }}>{f.name}</span>
              <span style={{ fontSize: 9, color: '#888' }}>{f.id}</span>
            </div>
            <div style={{ fontSize: 10, color: '#aaa', marginTop: 3, lineHeight: 1.35 }}>{f.description}</div>
            <div style={{ display: 'flex', gap: 4, marginTop: 6, flexWrap: 'wrap' }}>
              <span style={{ fontSize: 9, padding: '1px 5px', borderRadius: 3, background: `${accent}20`, color: accent, border: `1px solid ${accent}40` }}>{f.subcategory}</span>
              <span style={{ fontSize: 9, padding: '1px 5px', borderRadius: 3, background: '#ff880020', color: '#ff8800', border: '1px solid #ff880040' }}>T{f.tier}</span>
              <span style={{ fontSize: 9, padding: '1px 5px', borderRadius: 3, background: '#a855f720', color: '#a855f7', border: '1px solid #a855f740' }}>{f.complexity}</span>
              <span style={{ fontSize: 9, padding: '1px 5px', borderRadius: 3, background: '#ff336620', color: '#ff3366', border: '1px solid #ff336640' }}>{f.status}</span>
            </div>
          </motion.div>
        ))}
        {features.length === 0 && (
          <div style={{ gridColumn: '1 / -1', padding: 30, textAlign: 'center', color: '#888', fontFamily: 'monospace', fontSize: 12 }}>
            {searching ? 'searching…' : 'no features match your filter'}
          </div>
        )}
      </div>

      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 10 }}>
        <button onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))} disabled={offset === 0}
          style={{ ...btnStyle, opacity: offset === 0 ? 0.4 : 1 }}>
          <ChevronLeft size={14} /> prev {PAGE_SIZE}
        </button>
        <div style={{ fontFamily: 'monospace', fontSize: 10, color: '#888' }}>
          offset {offset} · page size {PAGE_SIZE} · total {total.toLocaleString()} features
        </div>
        <button onClick={() => { if (next != null) setOffset(next); else setOffset(offset + PAGE_SIZE); }}
          disabled={!next && offset + PAGE_SIZE >= total}
          style={{ ...btnStyle, opacity: (!next && offset + PAGE_SIZE >= total) ? 0.4 : 1 }}>
          next {PAGE_SIZE} <ChevronRight size={14} />
        </button>
      </div>
    </div>
  );
}

const selStyle: React.CSSProperties = {
  padding: '7px', background: '#0a0e1a', color: '#fff', border: '1px solid #222',
  borderRadius: 6, fontSize: 11, fontFamily: 'monospace',
};
const btnStyle: React.CSSProperties = {
  display: 'flex', alignItems: 'center', gap: 4, padding: '6px 10px',
  background: '#0a0e1a', border: '1px solid #00ff88', borderRadius: 6,
  color: '#00ff88', cursor: 'pointer', fontFamily: 'monospace', fontSize: 11,
};
