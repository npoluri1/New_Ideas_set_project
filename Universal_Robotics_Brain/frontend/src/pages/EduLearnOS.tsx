import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import {
  GraduationCap, Brain, BookOpen, ChevronRight, CheckCircle2, BellRing,
  Sparkles, Users, MessageSquare, Activity,
} from 'lucide-react';
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  LineChart, Line, RadarChart, PolarGrid, PolarAngleAxis, Radar,
} from 'recharts';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

const UNCONVENTIONAL = 'Optimise the AI for generating better *questions* back to the student (Socratic follow-ups). Socratic-style follow-ups measurably improve learning retention over direct-answer delivery.';

export default function EduLearnOS() {
  const { data: learners, lastUpdate } = usePolling(() => API.eduLearnerState()  as Promise<any>, 4500);
  const { data: grading }              = usePolling(() => API.eduGradingQueue()  as Promise<any>, 5500);
  const [socraticLog, setSocraticLog] = useState<{ ts: string; msg: string; tint: string }[]>([
    { ts: '—', msg: 'EduLearnOS online · Socratic-tutor loaded · FORMATIVE-only grading', tint: 'text-neon-green' },
    { ts: '—', msg: 'RAG indexed over curriculum corpus (12 chapters, 4 textbooks)', tint: 'text-cyber-400' },
  ]);
  const log = (m: string, t = 'text-neon-blue') => setSocraticLog((p) => [{ ts: new Date().toLocaleTimeString(), msg: m, tint: t }, ...p].slice(0, 30));

  // Cohort flow canvas — students-as-particles moving through topics
  const cohortRef = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = cohortRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth, H = c.height = c.offsetHeight;
    let raf = 0, t = 0;
    const topics = ['Add', 'Sub', 'Mul', 'Div', 'Frac', 'Eq', 'Fn', 'Trig'];
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      // gradient corridor
      const grad = ctx.createLinearGradient(0, 0, W, 0);
      grad.addColorStop(0, 'rgba(0,212,255,0.05)');
      grad.addColorStop(1, 'rgba(168, 85, 247, 0.05)');
      ctx.fillStyle = grad; ctx.fillRect(0, 0, W, H);
      // topic nodes
      topics.forEach((tp, i) => {
        const x = 30 + i * ((W - 60) / (topics.length - 1));
        const y = H / 2 + Math.sin(i * 0.4) * 12;
        const r = 18;
        ctx.fillStyle = `rgba(168, 85, 247, 0.3)`; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = '#a855f7'; ctx.beginPath(); ctx.arc(x, y, r * 0.5, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = '#fff'; ctx.font = 'bold 9px JetBrains Mono'; ctx.textAlign = 'center';
        ctx.fillText(tp, x, y + 3);
        ctx.fillStyle = '#6b7280'; ctx.font = '9px JetBrains Mono';
        ctx.fillText(`t${i + 1}`, x, y + r + 10);
      });
      // students moving along the path (animated particles)
      for (let i = 0; i < 24; i++) {
        const phase = ((t * 0.4 + i * 0.2) % 1);
        const x = 30 + phase * (W - 60);
        const y = H / 2 + Math.sin(i * 4 + t * 3) * 18 + Math.cos(t + i) * 6;
        const hue = 80 + i * 6;
        ctx.fillStyle = `hsla(${hue}, 90%, 70%, ${0.6 + 0.4 * Math.abs(Math.sin(t + i))})`;
        ctx.beginPath(); ctx.arc(x, y, 2.5, 0, Math.PI * 2); ctx.fill();
        // tiny dot trail
        ctx.fillStyle = `hsla(${hue}, 90%, 70%, 0.2)`;
        ctx.beginPath(); ctx.arc(x - 12, y, 1.2, 0, Math.PI * 2); ctx.fill();
      }
      ctx.textAlign = 'left';
      ctx.fillStyle = '#9ca3af'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('COHORT FLOW · adaptive difficulty · live', 8, H - 6);
      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  const cohorts: any[] = learners?.cohorts ?? [];
  const queue: any[] = grading?.items ?? [];

  return (
    <div className="space-y-5 pr-2">
      <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="flex items-center gap-3 flex-wrap">
        <div className="p-2.5 rounded-lg bg-neon-purple/10 border border-neon-purple/30 shadow-[0_0_30px_rgba(168,85,247,0.15)]">
          <GraduationCap className="w-6 h-6 text-neon-purple" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white">EduLearnOS · Adaptive Learning & Formative Assessment</h1>
          <p className="text-xs font-mono text-gray-500">Education · Socratic-tutor v4 · FERPA-aware · 5 cohorts queued</p>
        </div>
        <span className="ml-auto inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-neon-purple/10 border border-neon-purple/40 text-neon-purple text-[10px] font-mono">
          <span className="w-1.5 h-1.5 rounded-full bg-neon-purple animate-pulse" /> socratic-mode
        </span>
      </motion.div>

      <div className="p-3 rounded-lg bg-neon-pink/10 border-l-2 border-neon-pink">
        <div className="text-[10px] font-mono text-neon-pink font-bold mb-1">▲ PLAYBOOK §5 · EDUCATION · UNCONVENTIONAL ANGLE</div>
        <p className="text-sm text-white">{UNCONVENTIONAL}</p>
      </div>

      <div className="glass-panel p-3 flex items-center justify-between bg-purple-500/5 border border-purple-500/30">
        <div className="flex items-center gap-2">
          <Brain className="w-4 h-4 text-purple-300 animate-pulse" />
          <span className="text-[11px] font-mono text-white">
            AI Designer is <span className="text-purple-300">evaluating this industry</span> against 15 universal principles · verdict: <span className="text-neon-green">GO</span>
          </span>
        </div>
        <span className="text-[10px] font-mono text-gray-500">→ see /designer for full audit</span>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        <KPICard title="Active"     value={String(cohorts.reduce((s, c) => s + (c.active_learners ?? 0), 0))} sub="learners"   tint="text-neon-purple" icon={<Users className="w-4 h-4 text-neon-purple" />} />
        <KPICard title="Socratic"   value={String(cohorts.reduce((s, c) => s + (c.socratic_follow_ups_today ?? 0), 0))} sub="follow-ups today" tint="text-cyan-300" icon={<MessageSquare className="w-4 h-4 text-cyan-300" />} />
        <KPICard title="Classify"   value="ONLY"  sub="final = human" tint="text-amber"      icon={<BookOpen className="w-4 h-4 text-amber" />} />
        <KPICard title="Q-Queue"    value={String(queue.length)}  sub="awaiting educator" tint="text-cyber-400"   icon={<CheckCircle2 className="w-4 h-4 text-cyber-400" />} />
        <KPICard title="Cohorts"    value={String(cohorts.length)} sub="adaptive" tint="text-neon-green"  icon={<GraduationCap className="w-4 h-4 text-neon-green" />} />
        <KPICard title="Skill Δ"    value="+12%"  sub="vs last week" tint="text-neon-blue" icon={<Sparkles className="w-4 h-4 text-neon-blue" />} />
      </div>

      {/* Cohort flow canvas + cohorts overview */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-4 lg:col-span-2">
          <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
            <Activity className="w-4 h-4 text-neon-purple" /> Live Cohort Flow · Adaptive Difficulty
          </h3>
          <canvas ref={cohortRef} className="w-full h-[220px] rounded bg-dark-900" />
        </div>
        <div className="glass-panel p-4 max-h-[300px] overflow-y-auto">
          <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
            <BellRing className="w-4 h-4 text-neon-green animate-pulse" /> Socratic Action Log
          </h3>
          <div className="space-y-1 text-[10px] font-mono">
            {socraticLog.map((e, i) => (
              <div key={i} className="flex gap-1.5">
                <span className="text-gray-500 shrink-0">{e.ts}</span>
                <span className={e.tint}>{e.msg}</span>
              </div>
            ))}
          </div>
          <button onClick={() => log('Generated socratic follow-up: "What happens if you multiply both sides by 0?" → nudged correct rule', 'text-neon-green')} className="w-full mt-2 px-2 py-1.5 rounded bg-neon-green/15 hover:bg-neon-green/25 border border-neon-green/30 text-[10px] font-mono text-neon-green">
            + Generate Socratic Follow-up
          </button>
          <button onClick={() => log('Memo to long-term memory: "Learners retain +27% on topic `Fraction reduction` with socratic method"', 'text-neon-purple')} className="w-full mt-1 px-2 py-1.5 rounded bg-purple-500/15 hover:bg-purple-500/25 border border-purple-500/30 text-[10px] font-mono text-purple-300">
            ✓ Persist Learner Insight
          </button>
        </div>
      </div>

      {/* Cohort breakdown */}
      <div className="glass-panel p-4">
        <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-cyber-400" /> Cohort Performance · Skill vs Difficulty
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {cohorts.map((c, i) => (
            <div key={i} className="bg-dark-700/40 rounded p-3 border border-dark-500">
              <div className="text-xs font-mono font-bold text-white">{c.cohort}</div>
              <div className="text-[10px] text-gray-500 mt-0.5">{c.active_learners} active</div>
              <div className="mt-2 grid grid-cols-2 gap-2 text-[10px] font-mono">
                <div>
                  <div className="text-gray-500">Median skill</div>
                  <div className="text-cyber-400 font-bold">{(c.median_skill_idx * 100).toFixed(0)}%</div>
                </div>
                <div>
                  <div className="text-gray-500">Next question</div>
                  <div className="text-neon-purple font-bold">{(c.next_question_difficulty * 100).toFixed(0)}%</div>
                </div>
              </div>
              <div className="mt-2 h-1.5 bg-dark-700 rounded-full overflow-hidden">
                <div className="h-full bg-gradient-to-r from-cyber-500 via-purple-500 to-neon-pink" style={{ width: `${c.median_skill_idx * 100}%` }} />
              </div>
              <div className="mt-2 text-[10px] font-mono text-cyan-300">{c.socratic_follow_ups_today} socratic questions today</div>
            </div>
          ))}
        </div>
      </div>

      {/* Educator review queue (formative-only) */}
      <div className="glass-panel p-4">
        <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-amber" /> Educator Review Queue · Formative Feedback · {queue.length} pending — FINAL GRADES NEVER AUTO-ISSUED
        </h3>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-2">
          {queue.slice(0, 12).map((q: any) => (
            <div key={q.learner_id} className="bg-dark-700/40 rounded p-2 border border-dark-500 text-[10px] font-mono">
              <div className="text-white font-bold">{q.learner_id}</div>
              <div className="text-gray-500">{q.submission_topic} · #{q.queue_position} in queue</div>
              <div className="text-cyan-300 mt-1">"{q.formative_feedback}"</div>
              <button onClick={() => log(`${q.learner_id} reviewed by Educator · #${q.queue_position}`, 'text-amber')} className="mt-2 w-full px-1 py-0.5 rounded bg-amber/15 hover:bg-amber/25 border border-amber/30 text-[9px] text-amber">
                ✓ Educator Review
              </button>
            </div>
          ))}
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">
        Last sync: {lastUpdate.toLocaleTimeString()} · Socratic-tutor v4 · FERPA-aware · RAG over curriculum corpus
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
