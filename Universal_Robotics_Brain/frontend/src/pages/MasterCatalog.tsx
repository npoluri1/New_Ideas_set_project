import React, { useEffect, useMemo, useState } from 'react';
import { motion } from 'framer-motion';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell,
} from 'recharts';
import {
  Layers, Grid3x3, Search, Filter, Database, Sparkles, Cpu, Box,
  TrendingUp, ChevronDown, ChevronRight, Atom, Telescope,
} from 'lucide-react';
import { apiGet } from '../api/client';
import IndustryPageShell, { MasterCatalogScene } from '../components/IndustryPageShell';

const NEON = ['#00ff88', '#00bbff', '#ff8800', '#a855f7', '#ff3366', '#00ffff', '#ffd000', '#7cff00'];
const G = 'rgba(15,18,32,0.72)';
const B = 'rgba(0,187,255,0.25)';
const Glass = ({ children, accent = B, style = {} }: any) => (
  <div style={{ background: G, backdropFilter: 'blur(14px)', border: `1px solid ${accent}`, borderRadius: 14, padding: 14, ...style }}>
    {children}
  </div>
);

export default function MasterCatalog() {
  const [catalog, setCatalog] = useState<any>(null);
  const [industry, setIndustry] = useState<string>('all');
  const [subcat, setSubcat] = useState<string>('all');
  const [tier, setTier] = useState<string>('all');
  const [complexity, setComplexity] = useState<string>('all');
  const [query, setQuery] = useState<string>('');
  const [features, setFeatures] = useState<any[]>([]);
  const [pageSize] = useState(40);
  const [showAll, setShowAll] = useState(false);

  useEffect(() => {
    apiGet('/api/v1/tech/features/catalog').then((r) => setCatalog(r?.result ?? r));
  }, []);    const fetchFeatures = async () => {
    const params = new URLSearchParams({ limit: '2500' });
    if (industry && industry !== 'all') params.set('industry', industry);
    if (subcat && subcat !== 'all') params.set('subcategory', subcat);
    if (tier && tier !== 'all') params.set('tier', tier);
    if (complexity && complexity !== 'all') params.set('complexity', complexity);
    if (query.trim()) {
      const url = `/api/v1/tech/features/search?${new URLSearchParams({ q: query, limit: '600' }).toString()}`;
      const r: any = await apiGet(url);
      setFeatures(r?.result?.matches ?? []);
    } else {
      const url = `/api/v1/tech/features/${industry && industry !== 'all' ? industry : 'hospitality'}/list?${params.toString()}`;
      const r: any = await apiGet(url);
      setFeatures(r?.result?.features ?? []);
    }
  };

  useEffect(() => { fetchFeatures(); }, [industry, subcat, tier, complexity, query]);

  const totals = catalog ?? {};
  const breakdown: any[] = totals.industries ?? [];
  const filteredCount = features.length;
  const totalFeatures = totals.total_features ?? breakdown.reduce((a: number, b: any) => a + (b.feature_count ?? 0), 0);

  const tierChart = useMemo(() => {
    const a = { tier_1: 0, tier_2: 0, tier_3: 0 };
    breakdown.forEach((b: any) => {
      a.tier_1 += b.tier_breakdown?.tier_1 ?? 0;
      a.tier_2 += b.tier_breakdown?.tier_2 ?? 0;
      a.tier_3 += b.tier_breakdown?.tier_3 ?? 0;
    });
    return [
      { name: 'Tier 1', value: a.tier_1 },
      { name: 'Tier 2', value: a.tier_2 },
      { name: 'Tier 3', value: a.tier_3 },
    ];
  }, [breakdown]);

  const complexityMix = useMemo(() => {
    const a = { low: 0, medium: 0, high: 0 };
    breakdown.forEach((b: any) => {
      a.low += b.complexity_breakdown?.low ?? 0;
      a.medium += b.complexity_breakdown?.medium ?? 0;
      a.high += b.complexity_breakdown?.high ?? 0;
    });
    return [
      { name: 'Low', value: a.low },
      { name: 'Medium', value: a.medium },
      { name: 'High', value: a.high },
    ];
  }, [breakdown]);

  const statusMix = useMemo(() => {
    const a = { deployed: 0, pilot: 0, staged: 0, deprecation_pending: 0 };
    breakdown.forEach((b: any) => {
      a.deployed += b.status_breakdown?.deployed ?? 0;
      a.pilot += b.status_breakdown?.pilot ?? 0;
      a.staged += b.status_breakdown?.staged ?? 0;
      a.deprecation_pending += b.status_breakdown?.deprecation_pending ?? 0;
    });
    return [
      { name: 'Deployed', value: a.deployed },
      { name: 'Pilot', value: a.pilot },
      { name: 'Staged', value: a.staged },
      { name: 'Deprecated soon', value: a.deprecation_pending },
    ];
  }, [breakdown]);

  const visibleCount = showAll ? features.length : Math.min(pageSize, features.length);

  return (
    <IndustryPageShell
      industryId="features_catalog"
      industryLabel="Feature Catalog"
      themeColor="#00ffff"
      title="URB FeatureCatalog.Mega"
      subtitle="master catalog · 28 industries · 10K+ features · MCP/RAG/Skills"
      Scene3D={MasterCatalogScene}
    >
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <Glass accent="rgba(0,187,255,0.45)" style={{ marginBottom: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <Telescope size={26} color="#00bbff" />
              <div>
                <h1 style={{ margin: 0, fontSize: 20, color: '#fff' }}>URB FeatureCatalog.Mega · 10K+ Agentic Features</h1>
                <div style={{ fontSize: 11, fontFamily: 'monospace', color: '#00bbff' }}>
                  {breakdown.length} industries × 15 subcategories × 50 features each = live catalog (DAMAC reference + 8 verticals)
                </div>
              </div>
            </div>
            <div style={{ fontSize: 10, color: '#888', textAlign: 'right' }}>
              <div style={{ color: '#00ff88', fontFamily: 'monospace', fontSize: 14 }}>{totalFeatures.toLocaleString()} features</div>
              <div>frameworks: MCP · RAG · Skills · AI Gov · Second-Brain</div>
            </div>
          </div>
        </Glass>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(6, 1fr)', gap: 10, marginBottom: 12 }}>
          <Glass accent="rgba(0,255,136,0.3)"><div style={{ fontSize: 10, color: '#666' }}>INDUSTRIES</div><div style={{ fontSize: 22, color: '#00ff88', fontWeight: 700 }}>{breakdown.length}</div><div style={{ fontSize: 9, color: '#444' }}>realms</div></Glass>
          <Glass accent="rgba(0,187,255,0.3)"><div style={{ fontSize: 10, color: '#666' }}>FEATURES</div><div style={{ fontSize: 22, color: '#00bbff', fontWeight: 700 }}>{totalFeatures.toLocaleString()}</div><div style={{ fontSize: 9, color: '#444' }}>live entries</div></Glass>
          <Glass accent="rgba(168,85,247,0.3)"><div style={{ fontSize: 10, color: '#666' }}>SUBGROUPS</div><div style={{ fontSize: 22, color: '#a855f7', fontWeight: 700 }}>{breakdown.reduce((a: number, b: any) => a + (b.subcategories?.length ?? 0), 0)}</div><div style={{ fontSize: 9, color: '#444' }}>15 per industry</div></Glass>
          <Glass accent="rgba(255,136,0,0.3)"><div style={{ fontSize: 10, color: '#666' }}>TIER-3 (REG)</div><div style={{ fontSize: 22, color: '#ff8800', fontWeight: 700 }}>{tierChart[2].value.toLocaleString()}</div><div style={{ fontSize: 9, color: '#444' }}>regulated</div></Glass>
          <Glass accent="rgba(0,255,255,0.3)"><div style={{ fontSize: 10, color: '#666' }}>DEPLOYED</div><div style={{ fontSize: 22, color: '#00ffff', fontWeight: 700 }}>{statusMix[0].value.toLocaleString()}</div><div style={{ fontSize: 9, color: '#444' }}>{((statusMix[0].value / totalFeatures) * 100).toFixed(0)}% live</div></Glass>
          <Glass accent="rgba(255,51,102,0.3)"><div style={{ fontSize: 10, color: '#666' }}>FILTERED</div><div style={{ fontSize: 22, color: '#ff3366', fontWeight: 700 }}>{filteredCount}</div><div style={{ fontSize: 9, color: '#444' }}>match your query</div></Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 12, marginBottom: 12 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#00ff88', fontFamily: 'monospace', marginBottom: 6 }}>TIER MIX</div>
            <div style={{ height: 160 }}>
              <ResponsiveContainer>
                <BarChart data={tierChart}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                  <XAxis dataKey="name" stroke="#444" tick={{ fontSize: 10 }} />
                  <YAxis stroke="#444" tick={{ fontSize: 9 }} />
                  <Tooltip contentStyle={{ background: '#0a0e1a', border: `1px solid ${B}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} />
                  <Bar dataKey="value" fill="#a855f7" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Glass>
          <Glass>
            <div style={{ fontSize: 11, color: '#ff8800', fontFamily: 'monospace', marginBottom: 6 }}>COMPLEXITY MIX</div>
            <div style={{ height: 160 }}>
              <ResponsiveContainer>
                <PieChart>
                  <Pie data={complexityMix} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={38} outerRadius={70} paddingAngle={3}>
                    {complexityMix.map((_, i) => <Cell key={i} fill={NEON[i]} />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: '#0a0e1a', border: `1px solid ${B}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </Glass>
          <Glass>
            <div style={{ fontSize: 11, color: '#00bbff', fontFamily: 'monospace', marginBottom: 6 }}>ROLL-OUT STATUS</div>
            <div style={{ height: 160 }}>
              <ResponsiveContainer>
                <PieChart>
                  <Pie data={statusMix} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={38} outerRadius={70} paddingAngle={3}>
                    {statusMix.map((_, i) => <Cell key={i} fill={[NEON[0], NEON[3], NEON[2], NEON[4]][i]} />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: '#0a0e1a', border: `1px solid ${B}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </Glass>
        </div>

        <Glass style={{ marginBottom: 12 }}>
          <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr 1fr 1fr 1fr', gap: 8 }}>
            <div style={{ position: 'relative' }}>
              <Search size={16} color="#00bbff" style={{ position: 'absolute', left: 8, top: 10 }} />
              <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search 10K+ features by name, description, or subcategory..."
                style={{ width: '100%', padding: '8px 8px 8px 32px', background: '#0a0e1a', color: '#fff', border: '1px solid #222', borderRadius: 6, fontSize: 12 }} />
            </div>
            <select value={industry} onChange={(e) => { setIndustry(e.target.value); setSubcat('all'); }} style={selStyle}>
              <option value="all">Industry: ALL</option>
              {breakdown.map((b: any) => <option key={b.industry} value={b.industry}>{b.industry_label}</option>)}
            </select>
            <select value={subcat} onChange={(e) => setSubcat(e.target.value)} style={selStyle}>
              <option value="all">Subcategory: ALL</option>
              {(catalog?.industries?.find((b: any) => b.industry === industry)?.subcategories ?? []).map((s: any) => (
                <option key={s.name} value={s.name}>{s.name}</option>
              ))}
            </select>
            <select value={tier} onChange={(e) => setTier(e.target.value)} style={selStyle}>
              <option value="all">Tier: ALL</option>
              <option value="1">Tier 1 (Resource-Constrained)</option>
              <option value="2">Tier 2 (Growth / Scaling)</option>
              <option value="3">Tier 3 (Regulated / Enterprise)</option>
            </select>
            <select value={complexity} onChange={(e) => setComplexity(e.target.value)} style={selStyle}>
              <option value="all">Complexity: ALL</option>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </select>
          </div>
        </Glass>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 6, marginBottom: 12 }}>
          {breakdown.map((b: any, i: number) => (
            <div key={b.industry} onClick={() => setIndustry(b.industry)} style={{
              background: 'rgba(0,0,0,0.3)', border: '1px solid #1a1a2e', borderLeft: `4px solid ${NEON[i % NEON.length]}`,
              borderRadius: 8, padding: 8, cursor: 'pointer', transition: 'transform 0.2s',
            }}>
              <div style={{ fontSize: 11, color: NEON[i % NEON.length], fontWeight: 700, fontFamily: 'monospace' }}>{b.industry_label}</div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, color: '#888', fontFamily: 'monospace', marginTop: 2 }}>
                <span>{(b.feature_count ?? 0).toLocaleString()} feats</span>
                <span>{b.subcategories?.length ?? 0} subs</span>
              </div>
              <div style={{ fontSize: 9, color: '#666', fontFamily: 'monospace', marginTop: 4 }}>
                T1 {b.tier_breakdown?.tier_1 ?? 0} / T2 {b.tier_breakdown?.tier_2 ?? 0} / T3 {b.tier_breakdown?.tier_3 ?? 0}
              </div>
            </div>
          ))}
        </div>

        <Glass>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
            <div style={{ fontSize: 11, color: '#00ffff', fontFamily: 'monospace' }}>
              FEATURES BROWSE — showing {visibleCount} of {features.length} (live)
            </div>
            <button onClick={() => setShowAll(!showAll)} style={{
              padding: '5px 12px', background: '#0a0e1a', border: '1px solid #00bbff',
              borderRadius: 6, color: '#00bbff', cursor: 'pointer', fontFamily: 'monospace', fontSize: 11
            }}>
              {showAll ? `collapse (top ${pageSize})` : `expand all (${features.length})`}
            </button>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 6, maxHeight: 600, overflowY: 'auto' }}>
            {features.slice(0, visibleCount).map((f: any, i: number) => (
              <div key={f.id} style={{
                background: 'rgba(0,0,0,0.35)', border: '1px solid #1a1a2e',
                borderLeft: `4px solid ${f.tier === 3 ? '#a855f7' : f.tier === 2 ? '#00bbff' : '#00ff88'}`,
                borderRadius: 8, padding: 8, fontFamily: 'monospace'
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: NEON[i % NEON.length], fontSize: 12, fontWeight: 700 }}>{f.name}</span>
                  <span style={{ fontSize: 9, color: '#888' }}>{f.id}</span>
                </div>
                <div style={{ fontSize: 10, color: '#aaa', marginTop: 4 }}>{f.description}</div>
                <div style={{ display: 'flex', gap: 4, marginTop: 6, flexWrap: 'wrap' }}>
                  <span style={{ fontSize: 9, padding: '1px 5px', borderRadius: 3, background: '#00ff8820', color: '#00ff88', border: '1px solid #00ff8840' }}>{f.subcategory}</span>
                  <span style={{ fontSize: 9, padding: '1px 5px', borderRadius: 3, background: '#00bbff20', color: '#00bbff', border: '1px solid #00bbff40' }}>arch: {f.archetype}</span>
                  <span style={{ fontSize: 9, padding: '1px 5px', borderRadius: 3, background: '#ff880020', color: '#ff8800', border: '1px solid #ff880040' }}>T{f.tier}</span>
                  <span style={{ fontSize: 9, padding: '1px 5px', borderRadius: 3, background: '#a855f720', color: '#a855f7', border: '1px solid #a855f740' }}>{f.complexity}</span>
                  <span style={{ fontSize: 9, padding: '1px 5px', borderRadius: 3, background: '#ff336620', color: '#ff3366', border: '1px solid #ff336640' }}>{f.status}</span>
                </div>
              </div>
            ))}
          </div>
        </Glass>
      </motion.div>
    </IndustryPageShell>
  );
}

const selStyle: React.CSSProperties = {
  padding: '8px', background: '#0a0e1a', color: '#fff', border: '1px solid #222',
  borderRadius: 6, fontSize: 11, fontFamily: 'monospace'
};
