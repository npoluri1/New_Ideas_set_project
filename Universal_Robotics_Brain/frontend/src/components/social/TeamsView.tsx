import { Video as VideoIcon, Building2, Hash, Calendar, PhoneCall, Mic, MessageSquare, Sparkles, ImagePlus } from 'lucide-react';
import { Phone, PhoneOff } from 'lucide-react';
import { usePolling } from '../../hooks/usePolling';
import { API } from '../../api/client';
import { SyncStamp } from './shared';

export default function TeamsView() {
  const { data, lastUpdate } = usePolling<any>(() => API.socialTeams({}), 10000);
  const r = data?.result || {};
  const teams: any[]     = r.teams        || [];
  const channels: any[]  = r.channels     || [];
  const meetings: any[]  = r.meetings_today || [];
  const calls: any[]     = r.calls_recent  || [];
  const files: any[]     = r.files_recent  || [];
  const activity: any[]  = r.activity_feed || [];
  const brand = '#5059c9';

  return (
    <div className="space-y-5">
      <div className="glass-panel p-5" style={{ background: `linear-gradient(135deg, ${brand}30 0%, #7b83eb30 100%)` }}>
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl flex items-center justify-center" style={{ background: brand }}><VideoIcon className="w-6 h-6 text-white" /></div>
          <div>
            <h2 className="text-lg font-bold text-white">{r.tenant}</h2>
            <p className="text-xs font-mono text-gray-400">{r.user} · {r.status}</p>
          </div>
          <div className="ml-auto flex gap-3">
            <button className="px-3 py-2 rounded-lg text-sm font-semibold text-white flex items-center gap-2 hover:opacity-90" style={{ background: brand }}><VideoIcon className="w-4 h-4" /> Meet now</button>
            <button className="px-3 py-2 rounded-lg text-sm font-semibold text-white bg-dark-700 border border-dark-500 flex items-center gap-2 hover:border-cyber-500/50"><MessageSquare className="w-4 h-4" /> New chat</button>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Building2 className="w-4 h-4" /> Teams</h3>
          <div className="space-y-2">{teams.map(t => (
            <div key={t.id} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 flex justify-between"><div><p className="text-xs text-white">{t.name}</p><p className="text-[10px] font-mono text-gray-500">{t.members} members</p></div><span className="text-[10px] font-mono text-gray-400">{t.channels} ch</span></div>
          ))}</div>
        </div>
        <div className="lg:col-span-2 glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Hash className="w-4 h-4" /> Channels</h3>
          <div className="grid grid-cols-2 gap-2">{channels.map(c => (
            <div key={c.id} className="p-3 rounded-lg bg-dark-700/40 border border-dark-500 flex justify-between hover:border-cyber-500/30 cursor-pointer">
              <div><p className="text-xs text-white">{c.name}</p><p className="text-[10px] font-mono text-gray-500">{c.team}</p></div>
              <span className="text-[10px] font-bold px-2 py-0.5 rounded-full text-white" style={{ background: brand }}>{c.unread}</span>
            </div>
          ))}</div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Calendar className="w-4 h-4" /> Today's meetings</h3>
          <div className="space-y-2">{meetings.map(m => (
            <div key={m.id} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500">
              <div className="flex justify-between"><p className="text-xs font-semibold text-white">{m.title}</p><span className="text-[10px] font-mono" style={{ color: brand }}>{m.time}</span></div>
              <p className="text-[10px] font-mono text-gray-500">{m.duration_min} min · {m.attendees} attendees</p>
            </div>
          ))}</div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><PhoneCall className="w-4 h-4" /> Calls</h3>
          <div className="space-y-2">{calls.map(c => {
            const Icn   = c.kind === 'video' ? VideoIcon : c.missed ? PhoneOff : c.direction === 'incoming' ? Phone : PhoneCall;
            const color = c.missed ? 'text-red-400' : 'text-neon-green';
            return <div key={c.id} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 flex items-center gap-2"><Icn className={`w-4 h-4 ${color}`} /><div><p className="text-xs text-white">{c.with}</p><p className="text-[10px] font-mono text-gray-500">{c.duration_min}m · {c.direction}</p></div></div>;
          })}</div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><ImagePlus className="w-4 h-4" /> Files</h3>
          <div className="space-y-2">{files.map(f => (
            <div key={f.id} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 flex justify-between items-center"><div><p className="text-xs text-white">{f.name}</p><p className="text-[10px] font-mono text-gray-500">{(f.size_kb / 1024).toFixed(1)} MB · {f.shared_by}</p></div></div>
          ))}</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Sparkles className="w-4 h-4" /> Activity feed</h3>
          <div className="space-y-2">{activity.map((a, i) => (
            <div key={i} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 flex items-center gap-2">
              <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-dark-700 uppercase">{a.kind}</span>
              <div className="flex-1"><p className="text-xs text-white">{a.where}</p><p className="text-[10px] font-mono text-gray-500">by {a.by} · {a.minutes_ago}m</p></div>
            </div>
          ))}</div>
        </div>
        <div className="glass-panel p-5" style={{ background: `radial-gradient(circle at top right, ${brand}25 0%, transparent 60%)` }}>
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3"><VideoIcon className="w-4 h-4 text-neon-blue" /> Meet now</h3>
          <div className="aspect-video rounded-xl flex items-center justify-center relative overflow-hidden" style={{ background: `linear-gradient(135deg, ${brand}40 0%, #1a1a2e 100%)` }}>
            <div className="absolute inset-0 grid-bg opacity-20" />
            <div className="text-center relative z-10"><VideoIcon className="w-12 h-12 text-white/80 mx-auto" /><p className="text-sm font-mono mt-2 text-white">Click to start a call</p><p className="text-[10px] font-mono text-gray-300">recording · transcription · live captions</p></div>
          </div>
          <div className="mt-3 grid grid-cols-3 gap-2"><button className="p-2 rounded-lg bg-dark-700 text-xs font-mono text-white flex items-center justify-center gap-1"><Mic className="w-3 h-3" /> Mute</button><button className="p-2 rounded-lg bg-dark-700 text-xs font-mono text-white flex items-center justify-center gap-1"><VideoIcon className="w-3 h-3" /> Cam</button><button className="p-2 rounded-lg text-xs font-mono text-white flex items-center justify-center gap-1" style={{ background: '#d83b3b' }}>End</button></div>
        </div>
      </div>
      <SyncStamp ts={lastUpdate} />
    </div>
  );
}
