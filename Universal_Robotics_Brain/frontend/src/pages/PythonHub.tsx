import { useEffect, useMemo, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  GraduationCap, BookOpen, Code2, Clock, Hash, Sparkles, Search,
  ChevronRight, ArrowLeft, ArrowRight, Bookmark, CheckCircle2, Layers, Filter, X, Copy, Check, ListTree, Globe,
  ChevronDown, Target, XCircle, Trophy, Undo2
} from 'lucide-react';

// stores a small version marker so future slug renames don't silently orphan scores
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

type Difficulty = 'Beginner' | 'Intermediate' | 'Advanced';

// ─── helpers ────────────────────────────────────────────────────────────────

const DIFFICULTY_TINT: Record<Difficulty, { hex: string; label: string; ring: string }> = {
  Beginner:     { hex: '#00ff88', label: 'bg-neon-green/15 text-neon-green border-neon-green/30',  ring: 'border-neon-green/60' },
  Intermediate: { hex: '#00d4ff', label: 'bg-cyber-500/15 text-cyber-400 border-cyber-500/30',     ring: 'border-cyber-500/60' },
  Advanced:     { hex: '#a855f7', label: 'bg-purple-500/15 text-purple-300 border-purple-500/30', ring: 'border-purple-500/60' },
};

function tintFor(diff: Difficulty) { return DIFFICULTY_TINT[diff] || DIFFICULTY_TINT.Intermediate; }

// ─── Course drill-down lookup map ──────────────────────────────────────────
// Any tutorial whose id appears in COURSE_API_MAP triggers the deep course
// drill-down (chapter list, chapter detail, quiz, subsections). Add new
// courses here (e.g. pythonFlaskCourse) and the rest of the page adapts.
const COURSE_API_MAP: Record<string, () => Promise<any>> = {
  ai_with_python:           API.pythonAICourse,
  beautifulsoup:            API.pythonBs4Course,
  behave:                   API.pythonBehaveCourse,
  biopython:                API.pythonBiopythonCourse,
  bokeh:                    API.pythonBokehCourse,
  concurrency_with_python:  API.pythonConcurrencyCourse,
  cryptography_with_python: API.pythonCryptographyCourse,
  fastapi:                  API.pythonFastApiCourse,
  jupyter:                  API.pythonJupyterCourse,
  jython:                   API.pythonJythonCourse,
  ml_with_python:           API.pythonMlCourse,
  matplotlib:               API.pythonMatplotlibCourse,
  // ─── 13-Week AI Stack Mastery courses (Phase 0 Flask → Phase 5 LoRA) ────
  flask:                    API.pythonFlaskCourse,
  prompting:                API.pythonPromptingCourse,
  rag_vector:               API.pythonRagVectorCourse,
  langgraph_agentic:        API.pythonLangGraphAgenticCourse,
  mcp:                      API.pythonMcpCourse,
  fine_tuning_lora:         API.pythonFineTuningLoraCourse,
};
const COURSE_CHAPTER_MAP: Record<string, (body: { id: string }) => Promise<any>> = {
  ai_with_python:           API.pythonAIChapter,
  beautifulsoup:            API.pythonBs4Chapter,
  behave:                   API.pythonBehaveChapter,
  biopython:                API.pythonBiopythonChapter,
  bokeh:                    API.pythonBokehChapter,
  concurrency_with_python:  API.pythonConcurrencyChapter,
  cryptography_with_python: API.pythonCryptographyChapter,
  fastapi:                  API.pythonFastApiChapter,
  jupyter:                  API.pythonJupyterChapter,
  jython:                   API.pythonJythonChapter,
  ml_with_python:           API.pythonMlChapter,
  matplotlib:               API.pythonMatplotlibChapter,
  // ─── 13-Week AI Stack Mastery courses (Phase 0 Flask → Phase 5 LoRA) ────
  flask:                    API.pythonFlaskChapter,
  prompting:                API.pythonPromptingChapter,
  rag_vector:               API.pythonRagVectorChapter,
  langgraph_agentic:        API.pythonLangGraphAgenticChapter,
  mcp:                      API.pythonMcpChapter,
  fine_tuning_lora:         API.pythonFineTuningLoraChapter,
};

// ─── sub-components ─────────────────────────────────────────────────────────

function CodeBlock({ code, language = 'python' }: { code: string; language?: string }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try { await navigator.clipboard.writeText(code); setCopied(true); setTimeout(() => setCopied(false), 1500); } catch { /* ignore */ }
  };
  return (
    <div className="relative rounded-xl overflow-hidden border border-dark-500 bg-[#060912]">
      <div className="flex items-center justify-between px-3 py-1.5 text-[10px] font-mono border-b border-dark-500" style={{ background: '#0a1020' }}>
        <span className="text-gray-400">●&nbsp;{language}</span>
        <button onClick={copy} className={'flex items-center gap-1 px-2 py-0.5 rounded transition-colors ' + (copied ? 'text-neon-green' : 'text-gray-400 hover:text-white')}>
          {copied ? <><Check className="w-3 h-3" /> copied</> : <><Copy className="w-3 h-3" /> copy</>}
        </button>
      </div>
      <pre className="text-[12px] leading-relaxed font-mono text-gray-200 p-3 overflow-x-auto whitespace-pre">
{code}
      </pre>
    </div>
  );
}

// ─── quiz (persists score to localStorage so refresh doesn't reset) ───────
const QUIZ_SCORES_KEY = 'urb.python_ai_quiz_scores.v1';
type QuizScore = { selectedIndex: number; isCorrect: boolean };
const QUIZ_STORAGE_VALUE = (s: Record<string, QuizScore>) => JSON.stringify({ v: 1, scores: s });

function QuizBlock({
  quiz, currentAnswer, onAnswer,
}: { quiz: { question: string; choices: string[]; answer_index: number };
    currentAnswer: number | null;
    onAnswer: (idx: number) => void }) {
  const answered = currentAnswer !== null;
  const isCorrect = answered && currentAnswer === quiz.answer_index;
  return (
    <div className="space-y-2">
      <p className="text-[11px] text-white leading-snug font-medium">{quiz.question}</p>
      <div className="space-y-1.5">
        {quiz.choices.map((choice: string, i: number) => {
          const isPicked = currentAnswer === i;
          const isAnswer = i === quiz.answer_index;
          let cls = 'w-full text-left text-[11px] px-2.5 py-1.5 rounded-lg border transition-all flex items-center gap-2 ';
          if (!answered) {
            cls += 'border-dark-500 bg-dark-700/40 text-gray-200 hover:border-cyber-500/60 hover:bg-dark-700 cursor-pointer';
          } else if (isAnswer) {
            cls += 'border-neon-green/60 bg-neon-green/10 text-neon-green';
          } else if (isPicked && !isAnswer) {
            cls += 'border-red-500/60 bg-red-500/10 text-red-300';
          } else {
            cls += 'border-dark-500 bg-dark-700/20 text-gray-500';
          }
          return (
            <button key={i} disabled={answered} onClick={() => onAnswer(i)} className={cls}>
              <span className="font-mono shrink-0 text-[10px] text-gray-400">{String.fromCharCode(65 + i)}.</span>
              <span className="flex-1">{choice}</span>
              {answered && isAnswer && <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />}
              {answered && isPicked && !isAnswer && <XCircle className="w-3.5 h-3.5 shrink-0" />}
            </button>
          );
        })}
      </div>
      {answered && (
        // key forces remount on (chapter, answer correctness) change so the pop replays per click
        <motion.p
          key={(currentAnswer ?? -1) + ':' + (isCorrect ? 'c' : 'w')}
          initial={{ opacity: 0, y: 6, scale: 0.95 }} animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ type: 'spring', stiffness: 280, damping: 18 }}
          className={'text-[10px] font-mono flex items-center gap-1.5 ' + (isCorrect ? 'text-neon-green' : 'text-red-400')}>
          {isCorrect
            ? <><Trophy className="w-3 h-3" /> Correct! +1 to your course score.</>
            : <><XCircle className="w-3 h-3" /> Not quite — the green choice is the right answer.</>}
        </motion.p>
      )}
    </div>
  );
}

// ─── page ───────────────────────────────────────────────────────────────────

export default function PythonHub() {
  const { data: catalogData, lastUpdate } = usePolling<any>(() => API.pythonCatalog({}), 30000);
  const catalog = useMemo(() => catalogData?.result?.catalog || { categories: [], total_tutorials: 0, difficulty_breakdown: {} }, [catalogData]);

  const [category,   setCategory]   = useState<string | null>(null);
  const [difficulty, setDifficulty] = useState<Difficulty | null>(null);
  const [search,     setSearch]     = useState('');
  const [activeId,   setActiveId]   = useState<string | null>(null);
  const [detail,     setDetail]     = useState<any>(null);
  // AI-with-Python drill-down: course outline + active chapter
  const [course,     setCourse]     = useState<any>(null);
  const [chapter,    setChapter]    = useState<any>(null);
  const [chapterErr, setChapterErr] = useState<string | null>(null);

  // ── Persisted quiz scores: { chapterId: { selectedIndex, isCorrect } } ──
  // Lazy-init from localStorage on first render so the badge doesn't flash 0/23 -> N/23.
  // Accepts both the new version-tagged envelope { v: 1, scores: {...} } AND legacy bare-dict
  // payloads so users who answered quizzes BEFORE this round keep their progress on refresh.
  const [quizScores, setQuizScores] = useState<Record<string, QuizScore>>(() => {
    if (typeof window === 'undefined') return {};
    try {
      const raw = window.localStorage.getItem(QUIZ_SCORES_KEY);
      if (!raw) return {};
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === 'object') {
        if (parsed.v === 1 && parsed.scores) return parsed.scores as Record<string, QuizScore>;
        // Legacy bare dict { chapterId: { selectedIndex, isCorrect } }
        if (parsed.selectedIndex === undefined && Object.values(parsed ?? {}).every((v: any) => v && typeof v === 'object' && 'selectedIndex' in v && 'isCorrect' in v)) {
          return parsed as Record<string, QuizScore>;
        }
      }
    } catch { /* ignore */ }
    return {};
  });
  // Re-hydrate on tab focus in case another window wrote to localStorage.
  // Guard against clobbering an answer the user just made in this tab by only
  // accepting the storage value when it has strictly MORE entries.
  useEffect(() => {
    const onFocus = () => {
      try {
        const raw = window.localStorage.getItem(QUIZ_SCORES_KEY);
        if (!raw) return;
        const parsed = JSON.parse(raw);
        if (parsed?.v === 1 && parsed.scores) {
          setQuizScores(prev => (Object.keys(parsed.scores).length > Object.keys(prev).length ? parsed.scores : prev));
        }
      } catch { /* ignore */ }
    };
    window.addEventListener('focus', onFocus);
    return () => window.removeEventListener('focus', onFocus);
  }, []);
  const recordQuizAnswer = (chapterId: string, idx: number, correctIdx: number) => {
    setQuizScores(prev => {
      const next: Record<string, QuizScore> = { ...prev, [chapterId]: { selectedIndex: idx, isCorrect: idx === correctIdx } };
      try { window.localStorage.setItem(QUIZ_SCORES_KEY, QUIZ_STORAGE_VALUE(next)); } catch { /* ignore */ }
      return next;
    });
  };
  const quizzesPassed = Object.values(quizScores).filter(s => s.isCorrect).length;
  const quizzesAttempted = Object.keys(quizScores).length;

  // Fetch list (wish this were React Query — usePolling is fine for now)
  // We serialize the filter tuple and pass it as the new `deps` arg so the
  // hook refetches *immediately* when category/difficulty/search change,
  // instead of waiting up to 20s for the next interval tick.
  const filtersKey = useMemo(
    () => JSON.stringify([category ?? null, difficulty ?? null, search ?? '']),
    [category, difficulty, search]
  );
  const { data: listData } = usePolling<any>(
    () => API.pythonTutorials({ category: category || undefined, difficulty: difficulty || undefined, search: search || undefined, limit: 200 }),
    20000,
    true,
    [filtersKey]
  );
  const list: any[] = listData?.result?.items || [];

  // Fetch detail when active tutorial changes
  useEffect(() => {
    if (!activeId) { setDetail(null); return; }
    let cancelled = false;
    API.pythonTutorial({ id: activeId }).then((res: any) => {
      if (!cancelled) setDetail(res?.result?.tutorial || null);
    });
    return () => { cancelled = true; };
  }, [activeId]);

  // When a 'course-style' tutorial is selected (any id in COURSE_API_MAP — currently
  // AI-with-Python and Beautiful Soup), fetch its course outline. The chapter
  // drill-down resets whenever the user picks a different tutorial.
  useEffect(() => {
    setChapter(null);
    setChapterErr(null);
    const fetcher = activeId ? COURSE_API_MAP[activeId] : undefined;
    if (!fetcher) { setCourse(null); return; }
    let cancelled = false;
    fetcher().then((res: any) => {
      if (!cancelled) setCourse(res?.result?.course || null);
    }).catch(() => { /* swallow */ });
    return () => { cancelled = true; };
  }, [activeId]);

  // Track the in-flight chapter fetch so rapid clicks can't render stale data
  const chapterInflight = useRef<string | null>(null);

  const loadChapter = async (id: string) => {
    setChapterErr(null);
    chapterInflight.current = id;
    const fetcher = activeId ? COURSE_CHAPTER_MAP[activeId] : undefined;
    if (!fetcher) {
      setChapterErr('Selected tutorial is not a course-style tutorial.');
      return;
    }
    try {
      const res: any = await fetcher({ id });
      if (chapterInflight.current !== id) return; // a newer click superseded us
      if (res?.result?.found === false) { setChapterErr(res?.result?.suggestion || 'Chapter not found'); setChapter(null); return; }
      setChapter(res?.result?.chapter || null);
    } catch (e: any) {
      if (chapterInflight.current !== id) return;
      setChapterErr(String(e?.message ?? e));
    }
  };

  // Pick a sensible default tutorial once the list first loads
  useEffect(() => {
    if (!activeId && list.length) setActiveId(list[0].id);
  }, [list, activeId]);

  return (
    <div className="space-y-4">
      {/* Header */}
      <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="flex items-start justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-3">
            <span className="inline-flex p-2 rounded-lg bg-neon-purple/10 border border-neon-purple/30 shadow-[0_0_18px_rgba(168,85,247,0.18)]">
              <GraduationCap className="w-6 h-6 text-neon-purple" />
            </span>
            Python Hub
            <span className="text-[10px] font-mono px-2 py-0.5 rounded text-white bg-neon-purple/30 border border-neon-purple/40">
              62 tutorials · 11 categories · {catalog.total_learning_hours ?? '—'}h
            </span>
          </h1>
          <p className="text-xs font-mono text-gray-500 mt-1">
            Concept · topics · runnable Python examples · cross-tutorial prerequisites. Curated by AI Designer Atelier §5.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {(['Beginner', 'Intermediate', 'Advanced'] as Difficulty[]).map(d => {
            const t = tintFor(d);
            const n = Number(catalog.difficulty_breakdown?.[d] ?? 0);
            const active = difficulty === d;
            return (
              <button key={d} onClick={() => setDifficulty(active ? null : d)}
                className={'px-3 py-1.5 rounded-lg border text-[11px] font-mono transition-all ' + t.label + ' ' + (active ? 'ring-1 ' + t.ring : 'hover:border-cyber-500/40')}
                style={{ background: active ? t.hex + '22' : undefined }}>
                {d} · {n}
              </button>
            );
          })}
          {difficulty && <button onClick={() => setDifficulty(null)} className="p-1.5 text-gray-500 hover:text-white rounded-lg hover:bg-dark-700"><X className="w-3.5 h-3.5" /></button>}
        </div>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-[280px_minmax(0,1fr)_360px] gap-4 min-h-[calc(100vh-220px)]">
        {/* ── Left: category sidebar + search ──────────────────────────── */}
        <aside className="glass-panel p-4 space-y-3 self-start sticky top-2">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-gray-500" />
            <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search tutorials…"
              className="w-full pl-9 pr-3 py-2 rounded-lg bg-dark-700 border border-dark-500 text-xs text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
          </div>
          <div>
            <p className="text-[10px] font-mono uppercase text-gray-500 mb-2 flex items-center gap-1.5"><Layers className="w-3 h-3" /> Categories</p>
            <div className="space-y-1 max-h-[60vh] overflow-y-auto pr-1">
              <button onClick={() => setCategory(null)}
                className={'w-full text-left text-xs px-2.5 py-1.5 rounded-lg flex items-center justify-between ' + (!category ? 'bg-cyber-600/20 text-cyber-400 border border-cyber-500/40' : 'hover:bg-dark-700 text-gray-300 border border-transparent')}>
                <span>All categories</span>
                <span className="text-[10px] font-mono">{catalog.total_tutorials}</span>
              </button>
              {catalog.categories.map((c: any) => (
                <button key={c.slug || c.name} onClick={() => setCategory(c.slug || c.name)}
                  className={'w-full text-left text-xs px-2.5 py-1.5 rounded-lg flex items-center justify-between ' + (category === (c.slug || c.name) ? 'bg-cyber-600/20 text-cyber-400 border border-cyber-500/40' : 'hover:bg-dark-700 text-gray-300 border border-transparent')}>
                  <span className="truncate">{c.name}</span>
                  <span className="text-[10px] font-mono">{c.count}</span>
                </button>
              ))}
            </div>
          </div>
          {(category || difficulty || search) && (
            <button onClick={() => { setCategory(null); setDifficulty(null); setSearch(''); }}
              className="w-full text-[10px] font-mono px-2 py-1 rounded-md bg-dark-700 text-gray-400 hover:text-white">
              <Filter className="w-3 h-3 inline-block -mt-0.5 mr-1" />Clear filters
            </button>
          )}
        </aside>

        {/* ── Center: tutorial grid ───────────────────────────────────── */}
        <section className="space-y-2">
          <div className="flex items-center justify-between text-[11px] font-mono text-gray-400">
            <p>{list.length} tutorial{list.length === 1 ? '' : 's'}{category ? ` in ${category}` : ''}</p>
            {(category || difficulty) && <p className="text-neon-blue">filtered</p>}
          </div>
          {list.length === 0 ? (
            <div className="glass-panel p-8 text-center">
              <p className="text-sm text-gray-400">No tutorials match your filter.</p>
              <button onClick={() => { setCategory(null); setDifficulty(null); setSearch(''); }} className="mt-2 text-xs text-neon-blue hover:underline">Clear filters</button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
              {list.map((t: any) => {
                const tint = tintFor(t.difficulty as Difficulty);
                const active = activeId === t.id;
                return (
                  <button key={t.id} onClick={() => setActiveId(t.id)}
                    className={'text-left glass-panel p-4 transition-all hover:-translate-y-0.5 hover:border-cyber-500/50 group ' + (active ? '!border-cyber-500 shadow-[0_0_24px_rgba(0,212,255,0.18)]' : '')}>
                    <div className="flex items-center justify-between mb-2">
                      <span className={'text-[10px] font-mono px-1.5 py-0.5 rounded border ' + tint.label}>{t.difficulty}</span>
                      <span className="text-[10px] font-mono text-gray-500"><Clock className="w-3 h-3 inline -mt-0.5 mr-0.5" />{t.duration_minutes}m</span>
                    </div>
                    <p className="text-sm font-semibold text-white truncate">{t.name}</p>
                    <p className="text-[10px] font-mono text-gray-500 truncate mt-0.5">{t.category}</p>
                    <p className="text-xs text-gray-400 mt-2 line-clamp-3 leading-snug">{t.preview}</p>
                    <div className="flex items-center justify-between mt-3">
                      <div className="flex gap-1">{(t.tags ?? []).slice(0, 3).map((tg: string, i: number) => <span key={i} className="text-[9px] font-mono px-1.5 py-0.5 rounded border border-dark-500 text-gray-400">#{tg}</span>)}</div>
                      <ChevronRight className="w-4 h-4 text-gray-500 group-hover:text-cyber-400 transition-colors" />
                    </div>
                  </button>
                );
              })}
            </div>
          )}
          <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · {catalogData?.service ?? 'URB PythonLearn'}</p>
        </section>

        {/* ── Right: detail panel ─────────────────────────────────────── */}
        <aside className="sticky top-2 self-start max-h-[calc(100vh-220px)] overflow-y-auto">
          <AnimatePresence mode="wait">
            {chapter ? (
              // AI with Python · single-chapter drill-down view
              <motion.div key={'chapter-' + (chapter.id ?? 'x')} initial={{ opacity: 0, x: 12 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -8 }} transition={{ duration: 0.2 }}
                className="glass-panel p-5 space-y-3 border-neon-purple/40 shadow-[0_0_24px_rgba(168,85,247,0.18)]">
                <button onClick={() => setChapter(null)}
                  className="text-[10px] font-mono text-cyber-400 hover:text-white flex items-center gap-1 -mt-1">
                  <Undo2 className="w-3 h-3" /> Back to course outline
                </button>
                <div>
                  <p className="text-[10px] font-mono uppercase text-neon-purple">{course?.title ?? 'Course'} · Chapter {chapter.position ?? '—'}/{course?.chapters ?? '—'}</p>
                  <h2 className="text-lg font-bold text-white mt-1">{chapter.title}</h2>
                  <p className="mt-2 text-xs text-gray-300 leading-relaxed">{chapter.concept}</p>
                </div>
                <div className="flex flex-wrap gap-2 text-[10px] font-mono">
                  <span className="px-1.5 py-0.5 rounded border border-dark-500 text-gray-400"><Clock className="w-3 h-3 inline -mt-0.5 mr-0.5" />{chapter.duration_minutes}m</span>
                  <span className="px-1.5 py-0.5 rounded border border-dark-500 text-gray-400"><Hash className="w-3 h-3 inline -mt-0.5 mr-0.5" />{chapter.id}</span>
                  {chapter.kind && <span className="px-1.5 py-0.5 rounded border border-neon-purple/40 text-neon-purple">{chapter.kind}</span>}
                </div>
                <div>
                  <p className="text-[10px] font-mono uppercase text-gray-500 mb-1">Topics covered</p>
                  <ul className="space-y-1">{(chapter.topics ?? []).map((tp: string, i: number) => (
                    <li key={i} className="flex gap-2 text-xs text-gray-200">
                      <CheckCircle2 className="w-3.5 h-3.5 text-neon-green mt-0.5 flex-shrink-0" />
                      <span>{tp}</span>
                    </li>
                  ))}</ul>
                </div>
                {Array.isArray(chapter.subsections) && chapter.subsections.length > 0 && (
                  <details className="rounded-lg border border-dark-500 bg-dark-700/30 group">
                    <summary className="cursor-pointer list-none px-3 py-2 text-[10px] font-mono uppercase text-gray-400 flex items-center justify-between hover:text-white">
                      <span className="flex items-center gap-1.5"><ListTree className="w-3 h-3" /> {chapter.subsections.length} sub-sections (from Tutorials Point)</span>
                      <ChevronDown className="w-3 h-3 transition-transform group-open:rotate-180" />
                    </summary>
                    <ol className="px-3 pb-3 pt-1 space-y-1">
                      {chapter.subsections.map((s: string, i: number) => (
                        <li key={i} className="flex gap-2 text-[11px] text-gray-300">
                          <span className="font-mono text-gray-500 shrink-0 w-6">{String(i + 1).padStart(2, '0')}.</span>
                          <span>{s}</span>
                        </li>
                      ))}
                    </ol>
                  </details>
                )}
                {chapter.code && (
                  <div>
                    <p className="text-[10px] font-mono uppercase text-gray-500 mb-1 flex items-center gap-1"><Code2 className="w-3 h-3 text-neon-blue" /> Runnable example</p>
                    <CodeBlock code={String(chapter.code)} />
                  </div>
                )}
                {chapter.quiz && chapter.quiz.question && Array.isArray(chapter.quiz.choices) && (
                  <div className="rounded-lg border border-neon-purple/40 bg-neon-purple/5 p-3">
                    <p className="text-[10px] font-mono uppercase text-neon-purple mb-2 flex items-center gap-1"><Target className="w-3 h-3" /> Quick quiz · {quizScores[chapter.id] ? (quizScores[chapter.id].isCorrect ? 'passed ✓' : 'attempted') : 'untaken'}</p>
                    <QuizBlock
                      quiz={chapter.quiz}
                      currentAnswer={quizScores[chapter.id]?.selectedIndex ?? null}
                      onAnswer={(idx) => recordQuizAnswer(chapter.id, idx, chapter.quiz.answer_index)}
                    />
                  </div>
                )}
                <div className="flex items-center justify-between pt-2 border-t border-dark-500">
                  {chapter.prev_chapter_id ? (
                    <button onClick={() => loadChapter(chapter.prev_chapter_id)} className="text-[10px] font-mono text-cyber-400 hover:text-white flex items-center gap-1">
                      <ArrowLeft className="w-3 h-3" /> Prev
                    </button>
                  ) : <span />}
                  {chapter.next_chapter_id ? (
                    <button onClick={() => loadChapter(chapter.next_chapter_id)} className="text-[10px] font-mono text-cyber-400 hover:text-white flex items-center gap-1">
                      Next <ArrowRight className="w-3 h-3" />
                    </button>
                  ) : <span />}
                </div>
              </motion.div>
            ) : detail ? (
              <motion.div key={detail.id} initial={{ opacity: 0, x: 12 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -8 }} transition={{ duration: 0.2 }}
                className="glass-panel p-5 space-y-3 border-cyber-500/30 shadow-[0_0_24px_rgba(0,212,255,0.08)]">
                <div>
                  <p className="text-[10px] font-mono uppercase text-neon-purple">{detail.category}</p>
                  <h2 className="text-lg font-bold text-white mt-1">{detail.name}</h2>
                  <p className="mt-2 text-xs text-gray-300 leading-relaxed">{detail.concept}</p>
                </div>
                <div className="flex flex-wrap gap-2 text-[10px] font-mono">
                  <span className={'px-1.5 py-0.5 rounded border ' + tintFor(detail.difficulty as Difficulty).label}>{detail.difficulty}</span>
                  <span className="px-1.5 py-0.5 rounded border border-gray-500 text-gray-400"><Clock className="w-3 h-3 inline -mt-0.5 mr-0.5" />{detail.duration_minutes}m</span>
                  <span className="px-1.5 py-0.5 rounded border border-dark-500 text-gray-400"><Hash className="w-3 h-3 inline -mt-0.5 mr-0.5" />{detail.id}</span>
                </div>
                <div>
                  <p className="text-[10px] font-mono uppercase text-gray-500 mb-1">Topics covered</p>
                  <ul className="space-y-1">
                    {(detail.topics ?? []).map((tp: string, i: number) => (
                      <li key={i} className="flex gap-2 text-xs text-gray-200">
                        <CheckCircle2 className="w-3.5 h-3.5 text-neon-green mt-0.5 flex-shrink-0" />
                        <span>{tp}</span>
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <p className="text-[10px] font-mono uppercase text-gray-500 mb-1 flex items-center gap-1"><Code2 className="w-3 h-3 text-neon-blue" /> Runnable example</p>
                  <CodeBlock code={detail.code ?? ''} />
                </div>
                {Array.isArray(detail.prerequisites) && detail.prerequisites.length > 0 && (
                  <div>
                    <p className="text-[10px] font-mono uppercase text-gray-500 mb-1 flex items-center gap-1"><ArrowRight className="w-3 h-3" /> Prerequisites</p>
                    <div className="flex flex-wrap gap-1.5">
                      {detail.prerequisites.map((p: string) => (
                        <button key={p} onClick={() => setActiveId(p)} className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-dark-700 border border-dark-500 text-cyber-400 hover:border-cyber-500/50">{p}</button>
                      ))}
                    </div>
                  </div>
                )}
                {Array.isArray(detail.tags) && detail.tags.length > 0 && (
                  <div>
                    <p className="text-[10px] font-mono uppercase text-gray-500 mb-1 flex items-center gap-1"><Bookmark className="w-3 h-3" /> Tags</p>
                    <div className="flex flex-wrap gap-1.5">
                      {detail.tags.map((tg: string) => <span key={tg} className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-purple-500/10 border border-purple-500/30 text-purple-300">#{tg}</span>)}
                    </div>
                  </div>
                )}
                {Array.isArray(detail.next_steps) && detail.next_steps.length > 0 && (
                  <div>
                    <p className="text-[10px] font-mono uppercase text-gray-500 mb-1 flex items-center gap-1"><Sparkles className="w-3 h-3 text-neon-purple" /> Next steps</p>
                    <div className="flex flex-wrap gap-1.5">
                      {detail.next_steps.map((nxt: string) => (
                        <button key={nxt} onClick={() => setActiveId(nxt)} className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-cyber-600/15 border border-cyber-500/30 text-cyber-400 hover:bg-cyber-600/25">
                          <BookOpen className="w-3 h-3 inline -mt-0.5 mr-0.5" />{nxt}
                        </button>
                      ))}
                    </div>
                  </div>
                )}
                {course && COURSE_API_MAP[detail.id] && Array.isArray(course.chapters_meta) && (
                  <div className="pt-2 border-t border-dark-500">
                    <div className="flex items-center justify-between mb-2">
                      <p className="text-[10px] font-mono uppercase text-neon-purple flex items-center gap-1"><ListTree className="w-3 h-3" /> Course syllabus — {course.chapters_meta.length} chapters</p>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-neon-purple/10 border border-neon-purple/40 text-neon-purple flex items-center gap-1">
                        <Trophy className="w-3 h-3" /> {quizzesPassed}/{course.chapters_meta.length} quizzes passed{quizzesAttempted > quizzesPassed && <> · {quizzesAttempted - quizzesPassed} to revisit</>}
                      </span>
                    </div>
                    <div className="space-y-1.5 max-h-[60vh] overflow-y-auto pr-1">
                      {course.chapters_meta.map((ch: any) => (
                        <button key={ch.id} onClick={() => loadChapter(ch.id)}
                          className="w-full text-left p-2.5 rounded-lg bg-dark-700/40 border border-dark-500 hover:border-cyber-500/50 hover:bg-dark-700 transition-all group">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-[11px] font-semibold text-white leading-snug">{ch.title}</span>
                            <span className="text-[10px] font-mono text-gray-500 shrink-0"><Clock className="w-3 h-3 inline -mt-0.5 mr-0.5" />{ch.duration_minutes}m</span>
                          </div>
                          <p className="text-[10px] text-gray-400 mt-1 line-clamp-2 leading-snug">{ch.preview}</p>
                          <div className="flex items-center gap-2 mt-1.5">
                            {ch.kind === 'chapter' && <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-cyber-600/20 text-cyber-400 border border-cyber-500/40">chapter</span>}
                            {ch.kind === 'reference' && <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-neon-purple/20 text-neon-purple border border-neon-purple/40">reference</span>}
                            {Array.isArray(ch.prerequisites) && ch.prerequisites.length > 0 && <span className="text-[9px] font-mono text-gray-500">prereq: {ch.prerequisites.join(', ')}</span>}
                          </div>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
                {chapterErr && <p className="text-[10px] font-mono text-red-400">{chapterErr}</p>}
              </motion.div>
            ) : (
              <motion.div key="empty" initial={{ opacity: 0 }} animate={{ opacity: 1 }}
                className="glass-panel p-8 text-center text-xs text-gray-500">
                <GraduationCap className="w-8 h-8 text-neon-purple/50 mx-auto" />
                <p className="mt-2">Pick a tutorial to view concept, topics and runnable code.</p>
              </motion.div>
            )}
          </AnimatePresence>
        </aside>
      </div>
    </div>
  );
}
