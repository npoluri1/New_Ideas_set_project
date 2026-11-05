import { Slack as SlackIcon, Hash, MessageSquare, Send, BarChart3, Sparkles, Headphones } from 'lucide-react';
import { usePolling } from '../../hooks/usePolling';
import { API } from '../../api/client';
import { SyncStamp } from './shared';

export default function SlackView() {
  const { data, lastUpdate } = usePolling<any>(() => API.socialSlack({}), 8000);
  const ws: any = data?.result?.workspace || {};
  const channels: any[] = ws.channels || []; const thread: any[] = ws.active_thread?.messages || []; const huddle: any = ws.huddle_running;
  const brand = '#4a154b';

  return (
    <div className="space-y-5">
      <div className="glass-panel p-5" style={{ background: `linear-gradient(135deg, ${brand}40 0%, #36c5f030 100%)` }}>
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl flex items-center justify-center" style={{ background: brand }}><SlackIcon className="w-7 h-7 text-white" /></div>
            <div>
              <h2 className="text-lg font-bold text-white">{ws.workspace} <span className="text-xs text-gray-400 font-mono">· {ws.user}</span></h2>
              <p className="text-sm text-gray-300">{ws.status}</p>
            </div>
          </div>
          <div className="text-right">
            <p className="text-[10px] font-mono text-gray-500">Unread total</p>
            <p className="text-2xl font-bold text-white">{Object.values<number>(ws.unreads_by_channel || {}).reduce((a, b) => (a ?? 0) + (b ?? 0), 0)}</p>
          </div>
        </div>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: '#36c5f0' }}><Hash className="w-4 h-4" /> Channels</h3>
          <div className="space-y-2 max-h-[420px] overflow-y-auto pr-2">
            {channels.map(c => (
              <div key={c.id} className="p-3 rounded-lg bg-dark-700/40 border border-dark-500 hover:border-cyber-500/30 flex items-center justify-between cursor-pointer">
                <div className="flex items-center gap-2 min-w-0">
                  {c.kind === 'im' ? <MessageSquare className="w-4 h-4" style={{ color: brand }} /> : <Hash className="w-4 h-4" style={{ color: brand }} />}
                  <div className="min-w-0"><p className="text-xs font-semibold text-white truncate">{c.name}</p><p className="text-[10px] font-mono text-gray-500 truncate">{c.topic} · {c.members} members</p></div>
                </div>
                {Number(c.unread_total) > 0 ? <span className="text-[10px] font-bold px-2 py-0.5 rounded-full text-white" style={{ background: brand }}>{c.unread_total}</span> : <span className="text-[10px] font-mono text-gray-500">·</span>}
              </div>
            ))}
          </div>
        </div>
        <div className="lg:col-span-2 glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><MessageSquare className="w-4 h-4" /> Active thread · {ws.active_thread?.channel}</h3>
          <div className="space-y-3 max-h-[420px] overflow-y-auto pr-2">
            {thread.map((m, i) => (
              <div key={i} className="flex gap-3">
                <div className="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 text-[10px] font-mono" style={{ background: brand }}>{String(m.author).replace('@', '').slice(0, 2).toUpperCase()}</div>
                <div className="flex-1">
                  <div className="flex items-center gap-2"><span className="text-xs font-semibold text-white">{m.author}</span><span className="text-[10px] font-mono text-gray-500">{new Date(m.ts).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span></div>
                  <p className="text-sm text-gray-200 mt-1">{m.text}</p>
                  {Array.isArray(m.reactions) && m.reactions.length > 0 && <div className="flex gap-1 mt-1">{m.reactions.map((r: string, k: number) => <span key={k} className="text-[10px] px-1.5 py-0.5 rounded bg-dark-600 font-mono">{r}</span>)}</div>}
                </div>
              </div>
            ))}
          </div>
          <div className="mt-4 pt-4 border-t border-dark-500 flex items-center gap-2">
            <input placeholder={`Message ${ws.active_thread?.channel}`} className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
            <button className="p-2 rounded-lg" style={{ background: brand }}><Send className="w-4 h-4 text-white" /></button>
          </div>
        </div>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Headphones className="w-4 h-4" /> Huddle now</h3>
          {huddle ? <div className="p-3 rounded-lg bg-dark-700/40 border" style={{ borderColor: `${brand}` }}>
            <p className="text-xs font-mono text-white">Huddle {huddle.call_id}</p>
            <p className="text-[10px] font-mono text-gray-400">with {huddle.with.join(', ')}</p>
            <p className="text-[10px] font-mono text-neon-green">⏱ {Math.floor((huddle.duration_s ?? 0) / 60)}m live</p>
          </div> : <p className="text-xs font-mono text-gray-500">No active huddle</p>}
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3"><BarChart3 className="w-4 h-4 text-neon-blue" /> Workflows</h3>
          <div className="space-y-2">{(ws.workflows || []).map((w: any, i: number) => (
            <div key={i} className="flex justify-between text-[11px] font-mono"><span className="text-white">{w.name}</span><span className="text-neon-green">{w.runs_24h} runs · {Math.round((w.ok_pct ?? 0) * 100)}%</span></div>
          ))}</div>
          <div className="mt-3 pt-3 border-t border-dark-500 grid grid-cols-2 gap-2 text-center"><div><p className="text-[10px] font-mono text-gray-500">Canvases</p><p className="text-lg font-mono text-white">{ws.canvases}</p></div><div><p className="text-[10px] font-mono text-gray-500">Files (24h)</p><p className="text-lg font-mono text-white">{ws.files_shared_24h}</p></div></div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3"><Sparkles className="w-4 h-4 text-neon-purple" /> Kanban · by channel</h3>
          <div className="space-y-2">{Object.entries<number>(ws.unreads_by_channel || {}).map(([k, v]) => (
            <div key={k} className="flex items-center gap-2">
              <span className="text-[10px] font-mono text-white w-32 truncate">{k}</span>
              <div className="flex-1 h-2 bg-dark-700 rounded-full overflow-hidden"><div className="h-full" style={{ width: `${Math.min(100, ((v ?? 0) / 50) * 100)}%`, background: brand }} /></div>
              <span className="text-[10px] font-mono text-gray-400 w-8 text-right">{v}</span>
            </div>
          ))}</div>
        </div>
      </div>
      <SyncStamp ts={lastUpdate} />
    </div>
  );
}
