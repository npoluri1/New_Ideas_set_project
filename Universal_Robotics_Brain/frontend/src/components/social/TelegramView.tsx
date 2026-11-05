import { Send, Hash, Megaphone, BarChart3, Sparkles } from 'lucide-react';
import { usePolling } from '../../hooks/usePolling';
import { API } from '../../api/client';
import { Stat, SyncStamp } from './shared';

export default function TelegramView() {
  const { data, lastUpdate } = usePolling(() => API.socialTelegram({}), 8000);
  const r = (data as any)?.result || {};
  const chats: any[]     = r.chats          || [];
  const channels: any[]  = r.channels_owned || [];
  const ba: any          = r.bot_analytics_24h || {};
  const funcs: any[]     = ba.funcs_used    || [];
  const packs: string[]  = r.stickers_packs_top || [];
  const brand = '#229ed9';

  return (
    <div className="space-y-5">
      <div className="glass-panel p-5" style={{ background: 'linear-gradient(135deg, ' + brand + '30 0%, #6fb7e030 100%)' }}>
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-full flex items-center justify-center" style={{ background: brand }}><Send className="w-6 h-6 text-white" /></div>
            <div>
              <h2 className="text-lg font-bold text-white">{r.bot}</h2>
              <p className="text-xs font-mono text-gray-400">User {r.user} · uptime {((ba.uptime_pct ?? 0) * 100).toFixed(2)}%</p>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3 text-right">
            <div><p className="text-[10px] font-mono text-gray-500">Active 24h</p><p className="text-lg font-bold text-white">{Number(ba.active_users ?? 0).toLocaleString()}</p></div>
            <div><p className="text-[10px] font-mono text-gray-500">Msgs out</p><p className="text-lg font-bold" style={{ color: brand }}>{Number(ba.messages_out ?? 0).toLocaleString()}</p></div>
            <div><p className="text-[10px] font-mono text-gray-500">Commands</p><p className="text-lg font-bold text-neon-green">{Number(ba.commands_run ?? 0).toLocaleString()}</p></div>
          </div>
        </div>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Hash className="w-4 h-4" /> Chats</h3>
          <div className="space-y-2">{chats.map((c: any) => (
            <div key={c.id} className="p-3 rounded-lg bg-dark-700/40 border border-dark-500 hover:border-cyber-500/30 cursor-pointer flex justify-between"><div className="min-w-0">
              <p className="text-xs font-semibold text-white truncate">{c.name}</p>
              <p className="text-[10px] font-mono text-gray-400 truncate">{c.last_msg}</p>
            </div>
              <div className="text-right">
                <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-dark-700 text-gray-400 uppercase">{c.type}</span>
                {c.subscribers && <p className="text-[10px] font-mono text-neon-blue mt-1">{Number(c.subscribers).toLocaleString()} 👥</p>}
                {Number(c.unread) > 0 && <span className="text-[10px] font-bold px-1.5 py-0.5 rounded-full text-white" style={{ background: brand }}>{c.unread}</span>}
              </div>
            </div>
          ))}</div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Megaphone className="w-4 h-4" /> Channels owned</h3>
          <div className="space-y-2">{channels.map((c: any) => (
            <div key={c.id} className="p-3 rounded-lg bg-dark-700/40 border border-dark-500">
              <p className="text-sm font-semibold text-white">{c.name}</p>
              <p className="text-[10px] font-mono text-gray-400">{Number(c.subscribers ?? 0).toLocaleString()} subscribers · {c.posts_24h} posts today</p>
              <div className="h-1.5 mt-2 bg-dark-700 rounded-full overflow-hidden"><div className="h-full" style={{ width: Math.min(100, (c.posts_24h / 6) * 100) + '%', background: brand }} /></div>
            </div>
          ))}</div>
        </div>
        <div className="space-y-4">
          <div className="glass-panel p-5">
            <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><BarChart3 className="w-4 h-4" /> Bot analytics 24h</h3>
            <div className="grid grid-cols-2 gap-2">
              <Stat label="Active" value={Number(ba.active_users ?? 0).toLocaleString()} />
              <Stat label="In"     value={Number(ba.messages_in ?? 0).toLocaleString()} />
              <Stat label="Out"    value={Number(ba.messages_out ?? 0).toLocaleString()} />
              <Stat label="Cmds"   value={Number(ba.commands_run ?? 0).toLocaleString()} />
            </div>
          </div>
          <div className="glass-panel p-5">
            <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Sparkles className="w-4 h-4" /> Top funcs</h3>
            <div className="space-y-2">{funcs.map((f: any, i: number) => (
              <div key={i} className="p-2 rounded bg-dark-700/40 border border-dark-500 flex justify-between"><span className="text-xs font-mono text-white">{f.name}</span><span className="text-[10px] font-mono text-neon-green">{f.calls}c</span></div>
            ))}</div>
          </div>
          <div className="glass-panel p-5">
            <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3"><Sparkles className="w-4 h-4 text-neon-purple" /> Sticker packs</h3>
            <div className="flex flex-wrap gap-2">{packs.map((p: string) => <span key={p} className="text-[10px] font-mono px-2 py-1 rounded-full bg-dark-700 text-gray-300">{p}</span>)}</div>
          </div>
        </div>
      </div>
      <SyncStamp ts={lastUpdate} />
    </div>
  );
}
