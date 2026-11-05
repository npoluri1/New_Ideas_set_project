import { MessageSquare, ShieldCheck, Megaphone, Send, Briefcase } from 'lucide-react';
import { usePolling } from '../../hooks/usePolling';
import { API } from '../../api/client';
import { SyncStamp } from './shared';

export default function WhatsAppView() {
  const { data, lastUpdate } = usePolling<any>(() => API.socialWhatsapp({}), 9000);
  const r = data?.result || {};
  const chats: any[]            = r.chats             || [];
  const broadcasts: any[]       = r.broadcast_lists   || [];
  const inbox: any              = r.business_inbox_24h || {};
  const catalog: any[]          = r.catalog_items     || [];
  const brand = '#25d366';

  return (
    <div className="space-y-5">
      <div className="glass-panel p-5" style={{ background: `linear-gradient(135deg, ${brand}30 0%, #128c7e30 100%)` }}>
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl flex items-center justify-center" style={{ background: brand }}><MessageSquare className="w-6 h-6 text-white" /></div>
            <div>
              <h2 className="text-lg font-bold text-white flex items-center gap-2">{r.business_account} {r.verified_green_tick && <ShieldCheck className="w-4 h-4 text-neon-green" />}</h2>
              <p className="text-xs font-mono text-gray-400">{r.status_business_text}</p>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3 text-right">
            <div><p className="text-[10px] font-mono text-gray-500">Inbox 24h</p><p className="text-lg font-bold text-white">{inbox.received ?? 0}</p></div>
            <div><p className="text-[10px] font-mono text-gray-500">Resolved</p><p className="text-lg font-bold text-neon-green">{inbox.resolved ?? 0}</p></div>
            <div><p className="text-[10px] font-mono text-gray-500">First reply</p><p className="text-lg font-bold text-neon-blue">{inbox.avg_first_reply_min ?? 0}m</p></div>
          </div>
        </div>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><MessageSquare className="w-4 h-4" /> Chats</h3>
          <div className="space-y-2">{chats.map(c => (
            <div key={c.id} className="p-3 rounded-lg bg-dark-700/40 border border-dark-500 hover:border-cyber-500/30 cursor-pointer flex justify-between"><div className="min-w-0">
              <p className="text-sm font-semibold text-white truncate">{c.with}</p>
              <p className="text-[10px] font-mono text-gray-400 truncate">{c.last_msg}{c.kind === 'group' && <span className="ml-2 text-neon-purple">· group</span>}</p>
            </div>
              <div className="text-right">
                <p className="text-[10px] font-mono text-gray-500">{c.minutes_ago}m</p>
                {Number(c.unread) > 0 && <span className="text-[10px] font-bold px-2 py-0.5 rounded-full text-white" style={{ background: brand }}>{c.unread}</span>}
              </div>
            </div>
          ))}</div>
        </div>
        <div className="space-y-4">
          <div className="glass-panel p-5">
            <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Megaphone className="w-4 h-4" /> Broadcast lists</h3>
            <div className="space-y-2">{broadcasts.map(b => (
              <div key={b.id} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 flex justify-between"><span className="text-xs text-white">{b.name}</span><span className="text-[10px] font-mono text-neon-green">{Number(b.subscribers).toLocaleString()}</span></div>
            ))}</div>
          </div>
          <div className="glass-panel p-5">
            <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Briefcase className="w-4 h-4" /> Catalog</h3>
            <div className="space-y-2">{catalog.map(p => (
              <div key={p.id} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 flex justify-between"><div><p className="text-xs text-white">{p.name}</p><p className="text-[10px] font-mono text-gray-500">{p.category}</p></div><span className="text-xs font-mono text-neon-green">${p.price_usd}</span></div>
            ))}</div>
          </div>
        </div>
      </div>
      <SyncStamp ts={lastUpdate} />
    </div>
  );
}
