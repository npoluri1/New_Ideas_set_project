import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { Film, Music, Image, Wand2, Clock, DollarSign, Shield, Sparkles } from 'lucide-react';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function MultimodalStudio() {
  const audioRef = useRef<HTMLCanvasElement>(null);
  const [prompt, setPrompt] = useState('A robot assembling solar panels on the Martian surface at golden hour');
  const [busy, setBusy] = useState(false);
  const [manualData, setManualData] = useState<any>(null);
  const [pollStarter, setPollStarter] = useState(0);

  const { lastUpdate } = usePolling(() => API.health() as Promise<any>, 30000);
  const { data: polledData } = usePolling(async () => {
    const res: any = await API.multimodalGen({ prompt, modalities: ['video', 'audio', 'image'] });
    return res;
  }, 10000, true, pollStarter);
  const data = manualData || polledData;

  const r = data?.result || {};
  const audio: any = r.audio || {};
  const video: any = r.video || {};
  const image: any = r.image || {};
  const tracks: any[] = r.timeline_tracks || [];
  const styleOuts: any[] = image.style_outputs || [];

  // Audio waveform on canvas
  useEffect(() => {
    const c = audioRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
    const samples: number[] = audio.waveform_samples || [];
    if (!samples.length) return;
    const barW = W / samples.length;
    samples.forEach((v: number, i: number) => {
      const hh = Math.abs(v) * H * 0.85;
      const hue = (i / samples.length) * 90 + 180;
      ctx.fillStyle = `hsla(${hue},90%,60%,0.85)`;
      ctx.fillRect(i * barW, H / 2 - hh / 2, barW * 0.9, hh);
    });
    // center line
    ctx.strokeStyle = 'rgba(0,212,255,0.4)'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(0, H / 2); ctx.lineTo(W, H / 2); ctx.stroke();
  }, [audio.waveform_samples]);

  const submit = async () => {
    setBusy(true);
    try {
      const res = await API.multimodalGen({ prompt, modalities: ['video', 'audio', 'image'] });
      setManualData(res);
      setPollStarter((s) => s + 1);
    } finally { setBusy(false); }
  };

  const maxEnd = Math.max(20, ...tracks.map((t: any) => t.end_sec));

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-pink/10 rounded-lg border border-neon-pink/30">
            <Sparkles className="w-6 h-6 text-neon-pink" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Multimodal GenMedia Studio</h1>
            <p className="text-xs font-mono text-gray-500">Text → Video · Audio · Image · (Sora / Veo / FLUX1.5 / MusicGen / Voice2.5)</p>
          </div>
        </div>
        <StatusBadge status="active" size="lg" />
      </motion.div>

      <div className="glass-panel p-5 relative scanline">
        <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
        <div className="flex items-center gap-2 mb-3">
          <Wand2 className="w-4 h-4 text-neon-pink" />
          <input value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Describe what to generate..." className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
          <div className="flex gap-2">
            {['video', 'audio', 'image'].map(m => (
              <label key={m} className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-dark-700 border border-dark-500 text-xs cursor-pointer hover:border-cyber-500/50">
                <input type="checkbox" defaultChecked className="accent-cyber-500" />
                <span className="text-gray-300">{m}</span>
              </label>
            ))}
          </div>
          <button onClick={submit} disabled={busy} className="px-4 py-2 bg-gradient-to-r from-cyber-600 to-neon-pink hover:from-cyber-500 disabled:opacity-50 rounded-lg text-white text-sm font-semibold transition-all">
            {busy ? 'Generating…' : 'Generate'}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard title="Confidence" value={`${((r.confidence_score ?? 0) * 100).toFixed(0)}%`} subtitle="Generation" icon={<Sparkles className="w-5 h-5 text-neon-pink" />} />
        <MetricCard title="Render time" value={`${((r.generation_time_ms ?? 0) / 1000).toFixed(1)}s`} subtitle="Total" icon={<Clock className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="Cost" value={`$${(r.cost_usd ?? 0).toFixed(3)}`} subtitle="This generation" icon={<DollarSign className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Safety" value={(r.safety_flags?.length ?? 0) === 0 ? 'PASS' : `${r.safety_flags?.length ?? 0} flags`} icon={<Shield className="w-5 h-5 text-neon-purple" />} subtitle="Guardrails" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3"><Film className="w-4 h-4 text-neon-blue" /> Video Track</h3>
          <div className="p-4 rounded-lg bg-gradient-to-br from-neon-purple/5 via-cyber-600/5 to-neon-orange/5 border border-cyber-500/20 aspect-video flex items-center justify-center relative">
            <div className="absolute inset-0 grid-bg opacity-30 rounded-lg" />
            <div className="text-center z-10">
              <Film className="w-10 h-10 text-cyber-400 mx-auto" />
              <p className="text-xs font-mono mt-2 text-gray-300">{video.filename || 'output.mp4'}</p>
              <p className="text-[10px] font-mono text-gray-500 mt-1">{video.resolution} · {video.fps || 24}fps · {video.duration_sec?.toFixed(1) || '—'}s</p>
              <p className="text-[10px] font-mono text-cyber-400 mt-1">{video.model}</p>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-2 mt-3 text-[10px] font-mono">
            <div className="p-2 rounded bg-dark-700"><p className="text-gray-400">Frames</p><p className="text-white text-sm">{(video.frames || []).length}</p></div>
            <div className="p-2 rounded bg-dark-700"><p className="text-gray-400">Motion Q</p><p className="text-neon-green text-sm">{((video.motion_quality ?? 0) * 100).toFixed(0)}%</p></div>
            <div className="p-2 rounded bg-dark-700"><p className="text-gray-400">Cost share</p><p className="text-white text-sm">${(r.cost_breakdown?.video_compute ?? 0).toFixed(2)}</p></div>
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3"><Music className="w-4 h-4 text-neon-purple" /> Audio Waveform</h3>
          <canvas ref={audioRef} className="w-full h-[160px] rounded-lg" />
          <div className="grid grid-cols-3 gap-2 mt-3 text-[10px] font-mono">
            <div className="p-2 rounded bg-dark-700"><p className="text-gray-400">Sample rate</p><p className="text-white text-sm">{audio.sample_rate_hz / 1000}kHz</p></div>
            <div className="p-2 rounded bg-dark-700"><p className="text-gray-400">LUFS</p><p className="text-white text-sm">{audio.loudness_lufs}</p></div>
            <div className="p-2 rounded bg-dark-700"><p className="text-gray-400">Model</p><p className="text-cyber-400 text-[10px]">{audio.model || '—'}</p></div>
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3"><Image className="w-4 h-4 text-neon-orange" /> Style Variants</h3>
          <div className="space-y-2 max-h-[280px] overflow-y-auto pr-2">
            {styleOuts.map((s: any) => (
              <div key={s.style} className="p-2 rounded-lg bg-dark-700/50 border border-dark-500 hover:border-cyber-500/30 transition-all">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono text-white">{s.style}</span>
                  <span className="text-[10px] font-mono text-cyber-400">seed {s.seed}</span>
                </div>
                <p className="text-[10px] font-mono text-gray-500">{s.filename}</p>
                <div className="grid grid-cols-2 gap-2 mt-2">
                  <div className="text-[10px] font-mono">Quality <span className="text-neon-green">{(s.quality_score * 100).toFixed(0)}%</span></div>
                  <div className="text-[10px] font-mono">Consist <span className="text-neon-purple">{(s.consistency_score * 100).toFixed(0)}%</span></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="glass-panel p-5 relative scanline">
        <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2"><Clock className="w-4 h-4 text-neon-green" /> Non-Linear Editor · Timeline</h3>
          <span className="text-[10px] font-mono text-gray-500">{tracks.length} tracks · {maxEnd}s total</span>
        </div>
        <div className="rounded-lg bg-dark-900 p-3 relative">
          {/* Time ruler */}
          <div className="relative h-5 mb-2 border-b border-dark-500">
            {Array.from({ length: maxEnd + 1 }, (_, i) => i % 4 === 0 ? (
              <span key={i} className="absolute text-[9px] font-mono text-gray-500" style={{ left: `${(i / maxEnd) * 100}%` }}>{i}s</span>
            ) : null)}
          </div>
          <div className="space-y-1.5">
            {tracks.map((t: any) => {
              const colors: any = { video: 'border-cyber-500/40 bg-cyber-600/10 text-cyber-400', audio: 'border-neon-purple/40 bg-neon-purple/10 text-neon-purple', overlay: 'border-neon-orange/40 bg-neon-orange/10 text-neon-orange' };
              const start = (t.start_sec / maxEnd) * 100;
              const width = ((t.end_sec - t.start_sec) / maxEnd) * 100;
              return (
                <div key={t.track_id} className="relative h-9">
                  <div className="absolute inset-y-0 left-0 right-0 border-y border-dark-500/30" />
                  <div className={`absolute inset-y-1 rounded border ${colors[t.type]} flex items-center px-2 text-[11px] font-mono`} style={{ left: `${start}%`, width: `${width}%` }}>
                    <span className="truncate">{t.label}</span>
                  </div>
                </div>
              );
            })}
          </div>
          {/* Playhead */}
          <div className="absolute top-0 bottom-0 w-px bg-neon-pink" style={{ left: '50%' }}>
            <div className="absolute -top-1 -left-1 w-2 h-2 rounded-full bg-neon-pink" />
          </div>
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · {data?.service ?? 'URB GenMedia.Studio'}</p>
    </div>
  );
}
