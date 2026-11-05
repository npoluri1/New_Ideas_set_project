import { Headphones, Building2, Hash, Sparkles } from 'lucide-react';
import { usePolling } from '../../hooks/usePolling';
import { API } from '../../api/client';
import { SyncStamp } from './shared';

export default function DiscordView() {
  const { data, lastUpdate } = usePolling<any>(() => API.socialDiscord({}), 12000);
  const r = data?.result || {};
  const servers: any[] = r.servers || []; const channels: any[] = r.channels || []; const voice: any[] = r.active_voice || []; const events: any[] = r.events_upcoming || []; const bots: any[] = r.bot_apps || [];
  const brand = '#5865f2';

  return (
    <div className="space-y-5">
      <div className="glass-panel p-5" style={{ background: `linear-gradient(135deg, ${brand}40 0%, #eb459e30 100%)` }}>
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl flex items-center justify-center" style={{ background: brand }}><Headphones className="w-6 h-6 text-white" /></div>
          <div>
            <h2 className="text-lg font-bold text-white">{r.user}</h2>
            <p className="text-xs font-mono text-gray-400">{servers.length} servers · {channels.length} channels watched · {voice.length} active voice</p>
          </div>
        </div>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Building2 className="w-4 h-4" /> Servers</h3>
          <div className="space-y-2">{servers.map(s => (
            <div key={s.id} className="p-3 rounded-xl bg-dark-700/40 border border-dark-500 hover:border-cyber-500/30 cursor-pointer">
              <p className="text-sm font-semibold text-white">{s.name}</p>
              <div className="flex items-center gap-3 mt-1 text-[10px] font-mono">
                <span className="text-gray-400">{Number(s.members).toLocaleString()} members</span>
                <span className="text-neon-green">{Number(s.online).toLocaleString()} online</span>
                <span className="ml-auto text-fuchsia-300">⚡ {s.boosts} boosts</span>
              </div>
              <div className="mt-2 h-1 bg-dark-600 rounded-full overflow-hidden"><div className="h-full" style={{ width: `${(s.online / s.members) * 100}%`, background: brand }} /></div>
            </div>
          ))}</div>
        </div>
        <div className="lg:col-span-2 glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Hash className="w-4 h-4" /> Channels</h3>
          <div className="grid grid-cols-2 gap-2">{channels.map(c => (
            <div key={c.id} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 hover:border-cyber-500/30 cursor-pointer flex items-center justify-between">
              <div className="min-w-0">
                <p className="text-xs text-white truncate">{c.name}</p>
                <p className="text-[10px] font-mono text-gray-500 truncate">{c.server} · {c.kind}</p>
              </div>
              {Number(c.unread) > 0 && <span className="text-[10px] font-bold px-2 py-0.5 rounded-full text-white" style={{ background: brand }}>{c.unread}</span>}
            </div>
          ))}</div>
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mt-4 mb-2"><Headphones className="w-4 h-4 text-fuchsia-400" /> Active voice</h3>
          {voice.map((v, i) => (
            <div key={i} className="p-3 rounded-xl bg-fuchsia-500/10 border border-fuchsia-500/30">
              <p className="text-xs font-mono text-white">{v.channel}</p>
              <p className="text-[10px] font-mono text-fuchsia-300 mt-1">🎤 {v.members.join(', ')} · 👥 {Number(v.listeners).toLocaleString()} listening</p>
            </div>
          ))}
        </div>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Sparkles className="w-4 h-4" /> Upcoming events</h3>
          <div className="space-y-2">{events.map(e => (
            <div key={e.id} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 flex justify-between">
              <div><p className="text-xs text-white">{e.name}</p><p className="text-[10px] font-mono text-gray-500">starts in {e.starts_in_min} min</p></div>
              <span className="text-[10px] font-mono text-fuchsia-300">{Number(e.interested).toLocaleString()} ❤️</span>
            </div>
          ))}</div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Sparkles className="w-4 h-4" /> Bot apps</h3>
          <div className="space-y-2">{bots.map((b, i) => (
            <div key={i} className="flex justify-between text-[11px] font-mono"><span className="text-white">{b.name}</span><span className="text-neon-green">{Number(b.calls_24h).toLocaleString()} calls/24h</span></div>
          ))}</div>
        </div>
      </div>
      <SyncStamp ts={lastUpdate} />
    </div>
  );
}
