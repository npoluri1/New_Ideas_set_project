import { Twitter, ShieldCheck, AtSign, Heart, Eye, TrendingUp, Headphones, MessageSquare, Users as UsersIcon } from 'lucide-react';
import { usePolling } from '../../hooks/usePolling';
import { API } from '../../api/client';
import { KPI, SyncStamp } from './shared';

export default function TwitterView() {
  const { data, lastUpdate } = usePolling<any>(() => API.socialTwitter({}), 9000);
  const r = data?.result || {};
  const tweets: any[] = r.home_timeline || []; const trends: string[] = r.trending_worldwide || []; const spaces: any[] = r.spaces_live || []; const dms: any[] = r.dms || []; const analytics: any = r.analytics_28d || {}; const acc: any = r.account || {};
  const brand = '#ffffff';

  return (
    <div className="space-y-5">
      <div className="glass-panel p-5">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl flex items-center justify-center bg-white">
            <Twitter className="w-7 h-7 text-black" />
          </div>
          <div className="flex-1">
            <h2 className="text-lg font-bold text-white flex items-center gap-2">{acc.display_name} {acc.verified && <ShieldCheck className="w-4 h-4 text-neon-blue" />} {acc.blue_verified && <span className="text-xs bg-neon-blue/20 text-neon-blue px-1.5 py-0.5 rounded">★</span>}</h2>
            <p className="text-[10px] font-mono text-gray-400">{acc.handle} · {acc.location} · {acc.bio}</p>
          </div>
          <div className="text-right"><p className="text-[10px] font-mono text-gray-500">Followers</p><p className="text-lg font-bold text-white">{acc.followers}</p></div>
        </div>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <KPI label="Impressions 28d"  value={`${analytics.impressions_m ?? 0}M`}                                    color="#00d4ff"  icon={<Eye className="w-4 h-4" />} />
        <KPI label="Engagement"       value={`${(((analytics.engagement_rate ?? 0) * 100)).toFixed(1)}%`}        color="#00ff88"  icon={<Heart className="w-4 h-4" />} />
        <KPI label="+Followers 28d"   value={Number(analytics.followers_gained_28d ?? 0).toLocaleString()}        color={brand}    icon={<UsersIcon className="w-4 h-4" />} />
        <KPI label="Mentions 28d"     value={Number(analytics.mentions ?? 0).toLocaleString()}                    color="#ff8800"  icon={<AtSign className="w-4 h-4" />} />
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 space-y-3">
          {tweets.map(t => (
            <div key={t.tweet_id} className="p-4 rounded-xl bg-dark-700/40 border border-dark-500 hover:border-cyber-500/30 transition-all">
              <div className="flex items-start gap-3">
                <div className="w-10 h-10 rounded-full bg-white flex items-center justify-center flex-shrink-0"><Twitter className="w-5 h-5 text-black" /></div>
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-bold text-white">{t.author}</span>
                    <span className="text-xs text-gray-500">· {new Date(t.posted_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} ago</span>
                    {t.has_spaces && <span className="text-[9px] px-1.5 py-0.5 rounded bg-neon-purple/20 text-neon-purple font-mono">SPACE LIVE</span>}
                  </div>
                  <p className="text-sm text-white mt-2 leading-relaxed">{t.text}</p>
                  <div className="flex items-center gap-5 mt-2 text-[11px] font-mono text-gray-400">
                    <span>💬 {Number(t.replies).toLocaleString()}</span>
                    <span>🔁 {Number(t.retweets).toLocaleString()}</span>
                    <span className="text-pink-400">♥ {Number(t.likes).toLocaleString()}</span>
                    <span>📊 {Number(t.views).toLocaleString()}</span>
                    {t.is_thread_root && <span className="ml-auto text-[10px] px-1.5 py-0.5 rounded bg-cyber-600/30 text-cyber-400">🧵 Thread 1/{t.thread_length}</span>}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
        <div className="space-y-4">
          <div className="glass-panel p-5">
            <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3"><TrendingUp className="w-4 h-4 text-neon-pink" /> Trending</h3>
            <div className="space-y-2">{trends.map((t, i) => (
              <div key={i} className="p-2 rounded bg-dark-700/40 border border-dark-500">
                <p className="text-[10px] font-mono text-gray-500">#{i + 1} · Trending</p>
                <p className="text-xs font-bold text-neon-pink">{t}</p>
              </div>
            ))}</div>
          </div>
          {spaces.length > 0 && (
            <div className="glass-panel p-5">
              <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3"><Headphones className="w-4 h-4 text-neon-purple" /> Live Spaces</h3>
              <div className="space-y-2">{spaces.map(s => (
                <div key={s.space_id} className="p-3 rounded-lg bg-neon-purple/10 border border-neon-purple/30">
                  <p className="text-xs font-semibold text-white">{s.title}</p>
                  <p className="text-[10px] font-mono text-gray-400 mt-1">Host {s.host}</p>
                  <p className="text-[10px] font-mono text-neon-green">● {Number(s.listening ?? 0).toLocaleString()} listening</p>
                </div>
              ))}</div>
            </div>
          )}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3"><MessageSquare className="w-4 h-4 text-neon-blue" /> DMs</h3>
            <div className="space-y-1">{dms.map(d => (
              <div key={d.id} className="p-2 rounded bg-dark-700/40 border border-dark-500 flex items-center justify-between text-[11px] font-mono">
                <span className="text-white">{d.with}</span>
                <div className="flex items-center gap-2"><span className="text-gray-400 max-w-[10rem] truncate">{d.preview}</span>{Number(d.unread) > 0 && <span className="text-[10px] font-bold px-1.5 py-0.5 rounded-full text-neon-pink">{d.unread}</span>}</div>
              </div>
            ))}</div>
          </div>
        </div>
      </div>
      <SyncStamp ts={lastUpdate} />
    </div>
  );
}
