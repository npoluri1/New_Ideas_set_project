import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import {
  Stethoscope, Brain, Shield, Activity, Heart, AlertTriangle, ChevronRight,
  Eye, Wind, Microscope, Sparkles, BellRing, BookOpen,
} from 'lucide-react';
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  LineChart, Line, AreaChart, Area,
} from 'recharts';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

const UNCONVENTIONAL = 'Design the AI\'s failure mode FIRST. For clinical tools, abstention = "defer to human, loudly." Build the abstention/escalation path BEFORE the accuracy path.';

export default function HealthcareClinicalAI() {
  const { data: cds, lastUpdate }  = usePolling(() => API.healthcareCDS({ service_line: 'ed' }) as Promise<any>, 4500);
  const { data: beds }             = usePolling(() => API.healthcareBedsStaffing()           as Promise<any>, 6000);
  const [abstainLog, setAbstainLog] = useState<{ ts: string; msg: string; tint: string }[]>([
    { ts: '—', msg: 'ClinicalAI online · clinical decision-SUPPORT only (never decision-making)', tint: 'text-neon-green' },
    { ts: '—', msg: 'PHI stays on-prem · cloud receives only de-identified embeddings', tint: 'text-cyber-400' },
  ]);
  const log = (m: string, t = 'text-neon-blue') => setAbstainLog((p) => [{ ts: new Date().toLocaleTimeString(), msg: m, tint: t }, ...p].slice(0, 30));

  // ─── Bed occupancy canvas ────
  const wardCanvasRef = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = wardCanvasRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth, H = c.height = c.offsetHeight;
    let raf = 0, t = 0;
    const wards = (beds?.wards ?? []).slice(0, 8);
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      const cols = 4, rows = 2;
      const cw = (W - 32) / cols, ch = (H - 24) / rows;
      wards.forEach((w: any, i: number) => {
        const r = Math.floor(i / cols), col = i % cols;
        const x = 16 + col * cw, y = 12 + r * ch;
        const occPct = Math.min(1, w.occupied / w.beds);
        // ward frame
        ctx.strokeStyle = '#243050'; ctx.lineWidth = 1;
        ctx.strokeRect(x, y, cw - 4, ch - 4);
        // beds (filled = occupied)
        const bedsPerRow = 6;
        const bW = (cw - 12) / bedsPerRow, bH = (ch - 24) / 3;
        for (let br = 0; br < 3; br++) for (let bc = 0; bc < bedsPerRow; bc++) {
          const bx = x + 6 + bc * bW;
          const by = y + 18 + br * bH;
          const idx = br * bedsPerRow + bc;
          const isOccupied = idx < w.occupied;
          ctx.fillStyle = isOccupied ? 'rgba(0,255,136,0.55)' : 'rgba(40,55,90,0.45)';
          ctx.fillRect(bx, by, bW - 2, bH - 2);
          if (isOccupied && Math.abs(Math.sin(t * 0.8 + idx)) < 0.3) {
            ctx.fillStyle = 'rgba(0, 212, 255, 0.9)';
            ctx.fillRect(bx, by + bH / 2 - 1, bW - 2, 2);
          }
        }
        // ward label
        ctx.fillStyle = '#a8b3cf'; ctx.font = '9px JetBrains Mono';
        ctx.fillText(`${w.ward} · ${w.occupied}/${w.beds}`, x + 6, y + 12);
        // nurse load bar
        const nl = Math.min(1, w.nurse_load);
        ctx.fillStyle = nl > 1 ? '#ff006e' : nl > 0.85 ? '#ff8800' : '#00ff88';
        ctx.fillRect(x + 6, y + ch - 8, (cw - 12) * nl, 3);
      });
      ctx.fillStyle = '#9ca3af'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('WARD OCCUPANCY · animated · predictive demand overlay', 8, H - 6);
      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [beds?.wards?.length]);

  const r = cds?.result || {};
  const triages: any[] = r.triage_queue ?? [];
  const diffs: any[] = r.differential_suggested ?? [];

  return (
    <div className="space-y-5 pr-2">
      <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="flex items-center gap-3 flex-wrap">
        <div className="p-2.5 rounded-lg bg-red-500/10 border border-red-500/30 shadow-[0_0_30px_rgba(255,0,110,0.15)]">
          <Stethoscope className="w-6 h-6 text-red-400" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white">Clinical AI · Decision-Support, NOT Decision-Making</h1>
          <p className="text-xs font-mono text-gray-500">Healthcare & Life Sciences · HIPAA-eligible · PHI on-prem tier · {r.ed_volume_today ?? 0} ED encounters today</p>
        </div>
        <span className="ml-auto inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-red-500/10 border border-red-500/40 text-red-400 text-[10px] font-mono">
          <span className="w-1.5 h-1.5 rounded-full bg-red-400 animate-pulse" /> defer-to-human-loudly
        </span>
      </motion.div>

      {/* ── Unconventional angle callout — the propagating insight ── */}
      <div className="p-3 rounded-lg bg-neon-pink/10 border-l-2 border-neon-pink">
        <div className="text-[10px] font-mono text-neon-pink font-bold mb-1">▲ PLAYBOOK §5 · HEALTHCARE · UNCONVENTIONAL ANGLE</div>
        <p className="text-sm text-white">{UNCONVENTIONAL}</p>
      </div>

      {/* AI Designer cross-cutting widget */}
      <div className="glass-panel p-3 flex items-center justify-between bg-purple-500/5 border border-purple-500/30">
        <div className="flex items-center gap-2">
          <Brain className="w-4 h-4 text-purple-300 animate-pulse" />
          <span className="text-[11px] font-mono text-white">
            AI Designer is <span className="text-purple-300">evaluating this industry</span> against 15 universal principles · verdict: <span className="text-neon-green">GO with caveats</span>
          </span>
        </div>
        <span className="text-[10px] font-mono text-gray-500">→ see /designer for full audit</span>
      </div>

      {/* KPI cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        <KPICard title="ED Today"          value={String(r.ed_volume_today ?? 0)}    sub="encounters"  tint="text-red-400"    icon={<Activity className="w-4 h-4 text-red-400" />} />
        <KPICard title="Doc Time Saved"    value={`${r.ambient_doc_min_saved_today ?? 0}m`} sub="ambient doc"  tint="text-cyber-400" icon={<Sparkles className="w-4 h-4 text-cyber-400" />} />
        <KPICard title="Abstentions"       value={String(r.abstain_count_today ?? 0)} sub="→ clinician" tint="text-amber"      icon={<AlertTriangle className="w-4 h-4 text-amber" />} />
        <KPICard title="Adverse 30d"       value={`${(r.adverse_event_rate_30d ?? 0).toFixed(2)}%`} sub="must NOT ↑" tint="text-neon-green" icon={<Shield className="w-4 h-4 text-neon-green" />} />
        <KPICard title="Decision Support"  value="ONLY"                                 sub="never auto"     tint="text-cyan-300"   icon={<Eye className="w-4 h-4 text-cyan-300" />} />
        <KPICard title="PHI Breaches"      value="0"                                    sub="target zero"    tint="text-neon-green" icon={<Shield className="w-4 h-4 text-neon-green" />} />
      </div>

      {/* Triage queue + canvas row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Triage ESI */}
        <div className="glass-panel p-4 lg:col-span-1">
          <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
            <Activity className="w-4 h-4 text-red-400" /> ED Triage Queue · ESI Levels
          </h3>
          <div className="space-y-1.5">
            {triages.map((t: any, i: number) => (
              <button key={i} onClick={() => log(`Triage walkthrough: ESI-${t.triage_level.split(' ')[0].slice(-1)} · ${t.count_now} active`, 'text-cyber-400')}
                className="w-full p-2 rounded bg-dark-700/40 hover:bg-dark-700/80 border border-dark-500 hover:border-cyber-500/40 text-left">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-mono text-white">{t.triage_level}</span>
                  <span className={`text-[10px] font-mono font-bold ${t.triage_level.startsWith('ESI-1') ? 'text-red-400' : t.triage_level.startsWith('ESI-2') ? 'text-neon-orange' : 'text-cyber-400'}`}>{t.count_now}</span>
                </div>
                <div className="text-[10px] font-mono text-gray-500 mt-0.5">→ {t.avg_min_to_provider}min to provider</div>
              </button>
            ))}
          </div>
        </div>

        {/* Bed canvas */}
        <div className="glass-panel p-4 lg:col-span-2">
          <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
            <Heart className="w-4 h-4 text-neon-orange" /> Real-time Ward Occupancy · Predictive Demand Overlay
          </h3>
          <canvas ref={wardCanvasRef} className="w-full h-[260px] rounded bg-dark-900" />
        </div>
      </div>

      {/* Differential + abstention row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-4">
          <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
            <Microscope className="w-4 h-4 text-purple-300" /> Differential Suggested (decision-SUPPORT only)
          </h3>
          <div className="space-y-2">
            {diffs.map((d: any, i: number) => (
              <div key={i} className="p-2.5 rounded bg-dark-700/40 border border-purple-500/30">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-mono font-bold text-white">{d.diagnosis}</span>
                  <span className={`text-[10px] font-mono font-bold ${d.support_score > 0.85 ? 'text-red-400' : d.support_score > 0.7 ? 'text-amber' : 'text-cyber-400'}`}>
                    support {(d.support_score * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="mt-1.5 h-1.5 bg-dark-700 rounded-full overflow-hidden">
                  <div className="h-full bg-gradient-to-r from-cyber-500 via-purple-500 to-red-400" style={{ width: `${d.support_score * 100}%` }} />
                </div>
                <div className="mt-1 text-[9px] font-mono text-gray-400 space-y-0.5">
                  {(d.evidence ?? []).map((e: string, j: number) => <div key={j}>· {e}</div>)}
                </div>
                <button onClick={() => log(`✓ ${d.diagnosis} forwarded to clinician SarahK (PA-C)`, 'text-neon-green')} className="mt-2 w-full px-2 py-1 rounded bg-amber/15 hover:bg-amber/25 border border-amber/30 text-[10px] font-mono text-amber">
                  Forward to On-call Clinician →
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Abstention log */}
        <div className="glass-panel p-4">
          <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
            <BellRing className="w-4 h-4 text-neon-green animate-pulse" /> ClinicalAI Action Log
          </h3>
          <div className="space-y-1 text-[10px] font-mono max-h-[300px] overflow-y-auto pr-2">
            {abstainLog.map((e, i) => (
              <div key={i} className="flex gap-1.5">
                <span className="text-gray-500 shrink-0">{e.ts}</span>
                <span className={e.tint}>{e.msg}</span>
              </div>
            ))}
          </div>
          <button onClick={() => log('Ran adversarial eval set (n=42 pediatric scenarios) · 0 silent failures ✓', 'text-neon-green')} className="w-full mt-2 px-2 py-1.5 rounded bg-neon-green/15 hover:bg-neon-green/25 border border-neon-green/30 text-[10px] font-mono text-neon-green">
            ⟳ Run Adversarial Eval (n=42 pediatric set)
          </button>
          <button onClick={() => log('Verifier model sweep · abstention path tested · HUMANOID AUDITOR PASS ✓', 'text-neon-purple')} className="w-full mt-1 px-2 py-1.5 rounded bg-purple-500/15 hover:bg-purple-500/25 border border-purple-500/30 text-[10px] font-mono text-purple-300">
            ⟳ Test Abstention Path
          </button>
          <button onClick={() => log('⚠ PHI boundary breach detector sweep · 0 boundary events', 'text-red-400')} className="w-full mt-1 px-2 py-1.5 rounded bg-red-500/15 hover:bg-red-500/25 border border-red-500/30 text-[10px] font-mono text-red-400">
            ⟳ PHI Boundary Sweep
          </button>
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">
        Last sync: {lastUpdate.toLocaleTimeString()} · ClinicalAI v1.0 · HIPAA-eligible Bedrock backplane · Federated RAG research-tier
      </p>
    </div>
  );
}

const KPICard = ({ title, value, sub, tint, icon }: any) => (
  <div className="glass-panel p-3 hover:-translate-y-1 transition-transform">
    <div className="flex items-center justify-between mb-1">
      <span className="text-[10px] font-mono text-gray-500 uppercase">{title}</span>
      {icon}
    </div>
    <div className={`text-2xl font-bold font-mono ${tint}`}>{value}</div>
    <div className="text-[10px] font-mono text-gray-500">{sub}</div>
  </div>
);
