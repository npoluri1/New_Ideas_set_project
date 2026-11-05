import { Phone, MessageSquare, Users as UsersIcon, PhoneCall, PhoneOff, PhoneMissed } from 'lucide-react';
import { usePolling } from '../../hooks/usePolling';
import { API } from '../../api/client';
import { SyncStamp } from './shared';

export default function SkypeView() {
  const { data, lastUpdate } = usePolling<any>(() => API.socialSkype({}), 10000);
  const r = data?.result || {};
  const chats: any[]    = r.chats        || [];
  const contacts: any[] = r.contacts     || [];
  const calls: any[]    = r.calls_recent || [];
  const brand = '#00aff0';

  return (
    <div className="space-y-5">
      <div className="glass-panel p-5" style={{ background: `linear-gradient(135deg, ${brand}30 0%, #0078d430 100%)` }}>
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-full flex items-center justify-center" style={{ background: brand }}><Phone className="w-6 h-6 text-white" /></div>
            <div>
              <h2 className="text-lg font-bold text-white">{r.user}</h2>
              <p className="text-xs font-mono text-gray-400">{r.status}</p>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3 text-right">
            <div><p className="text-[10px] font-mono text-gray-500">Skype credits</p><p className="text-lg font-bold text-white">${r.balance_usd}</p></div>
            <div><p className="text-[10px] font-mono text-gray-500">Voicemail</p><p className="text-lg font-bold text-neon-orange">{r.voicemail_count}</p></div>
            <div><p className="text-[10px] font-mono text-gray-500">SIP min left</p><p className="text-lg font-bold text-neon-green">{Number(r.credits_sip_min_left ?? 0).toLocaleString()}</p></div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><MessageSquare className="w-4 h-4" /> Chats</h3>
          <div className="space-y-2">{chats.map(c => (
            <div key={c.id} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 flex justify-between hover:border-cyber-500/30 cursor-pointer"><div><p className="text-xs text-white">{c.with}</p><p className="text-[10px] font-mono text-gray-400 truncate max-w-[14rem]">{c.last_msg}</p></div>{Number(c.unread) > 0 && <span className="text-[10px] font-bold px-1.5 py-0.5 rounded-full text-white" style={{ background: brand }}>{c.unread}</span>}</div>
          ))}</div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><UsersIcon className="w-4 h-4" /> Contacts</h3>
          <div className="space-y-2 max-h-[320px] overflow-y-auto">{contacts.map(c => (
            <div key={c.id} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 flex items-center gap-2">
              <div className="w-8 h-8 rounded-full flex items-center justify-center font-mono text-[10px]" style={{ background: brand }}>{String(c.name).split(' ').map((s: string) => s[0]).join('').slice(0, 2)}</div>
              <div className="flex-1"><p className="text-xs text-white">{c.name}</p></div>
              <span className="text-[10px] font-mono text-gray-400">{c.status}</span>
            </div>
          ))}</div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><PhoneCall className="w-4 h-4" /> Recent calls</h3>
          <div className="space-y-2">{calls.map(c => {
            const Icn   = c.kind === 'missed' ? PhoneMissed : c.kind === 'video' ? PhoneCall : c.direction === 'incoming' ? Phone : PhoneOff;
            const color = c.kind === 'missed' ? 'text-red-400' : 'text-neon-green';
            return <div key={c.id} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 flex items-center gap-2"><Icn className={`w-4 h-4 ${color}`} /><div className="flex-1"><p className="text-xs text-white">{c.with}</p><p className="text-[10px] font-mono text-gray-500">{c.kind} · {c.direction} · {Math.floor((c.duration_sec ?? 0) / 60)}m</p></div><span className="text-[10px] font-mono text-gray-500">{c.minutes_ago}m</span></div>;
          })}</div>
        </div>
      </div>
      <SyncStamp ts={lastUpdate} />
    </div>
  );
}
