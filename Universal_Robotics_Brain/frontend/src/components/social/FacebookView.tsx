import { Facebook, MessageSquare, ThumbsUp, Megaphone, BarChart3, TrendingUp, ShieldCheck } from 'lucide-react';
import { usePolling } from '../../hooks/usePolling';
import { API } from '../../api/client';
import { Stat, SyncStamp } from './shared';

export default function FacebookView() {
  const { data, lastUpdate } = usePolling<any>(() => API.socialFacebook({}), 12000);
  const page = data?.result?.page || {};
  const posts: any[] = page.posts || [];
  const messenger: any[] = page.messenger_threads || [];
  const ads: any[] = page.ads_running || [];
  const insights: any = page.page_insights_28d || {};
  const brand = '#1877f2';

  return (
    <div className="space-y-5">
      <div className="glass-panel p-5" style={{ background: `linear-gradient(180deg, ${brand}22 0%, transparent 100%)` }}>
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div className="flex items-center gap-3">
            <div className="w-14 h-14 rounded-xl flex items-center justify-center" style={{ background: brand }}>
              <Facebook className="w-8 h-8 text-white" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-white flex items-center gap-2">{page.name} {page.verified && <ShieldCheck className="w-4 h-4 text-neon-blue" />}</h2>
              <p className="text-[10px] font-mono text-gray-400">{page.handle} · {page.category}</p>
            </div>
          </div>
          <div className="flex gap-4 text-right">
            <div><p className="text-[10px] font-mono text-gray-500">Followers</p><p className="text-lg font-bold text-white">{page.followers}</p></div>
            <div><p className="text-[10px] font-mono text-gray-500">Likes</p><p className="text-lg font-bold text-white">{page.likes}</p></div>
            <div><p className="text-[10px] font-mono text-gray-500">Rating</p><p className="text-lg font-bold" style={{ color: brand }}>★ {page.rating}</p></div>
          </div>
        </div>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Megaphone className="w-4 h-4" /> Page feed</h3>
          <div className="space-y-3 max-h-[600px] overflow-y-auto pr-2">
            {posts.map(p => (
              <div key={p.post_id} className="p-4 rounded-xl bg-dark-700/40 border border-dark-500 hover:border-cyber-500/30 transition-all">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <div className="w-9 h-9 rounded-full flex items-center justify-center" style={{ background: brand }}><Facebook className="w-5 h-5 text-white" /></div>
                    <div>
                      <p className="text-xs font-semibold text-white">{p.author}</p>
                      <p className="text-[10px] font-mono text-gray-500">{new Date(p.posted_at).toLocaleString()}</p>
                    </div>
                  </div>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-dark-700 text-gray-400 uppercase">{p.kind}</span>
                </div>
                <p className="text-sm text-gray-200 mb-3 leading-relaxed">{p.text}</p>
                <div className="flex items-center gap-3 text-[11px] font-mono">
                  <span style={{ color: brand }} className="flex items-center gap-1"><ThumbsUp className="w-3 h-3" /> {Number(p.likes).toLocaleString()}</span>
                  <span className="text-gray-400 flex items-center gap-1">💬 {Number(p.comments_count).toLocaleString()}</span>
                  <span className="text-gray-400 flex items-center gap-1">↗ {Number(p.shares).toLocaleString()}</span>
                  <span className="text-neon-green ml-auto">Reach {Number(p.reach).toLocaleString()}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="space-y-4">
          <div className="glass-panel p-5">
            <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><MessageSquare className="w-4 h-4" /> Messenger</h3>
            <div className="space-y-2">
              {messenger.map(m => (
                <div key={m.id} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 flex items-center justify-between hover:border-cyber-500/30 cursor-pointer">
                  <div><p className="text-xs font-semibold text-white">{m.with}</p><p className="text-[10px] font-mono text-gray-400 truncate max-w-[14rem]">{m.last_msg}</p></div>
                  <div className="text-right"><p className="text-[10px] font-mono text-gray-500">{m.minutes_ago}m</p>{Number(m.unread) > 0 && <span className="text-[10px] font-bold px-1.5 py-0.5 rounded-full text-white" style={{ background: brand }}>{m.unread}</span>}</div>
                </div>
              ))}
            </div>
          </div>
          <div className="glass-panel p-5">
            <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><BarChart3 className="w-4 h-4" /> Page insights 28d</h3>
            <div className="grid grid-cols-2 gap-2 text-[11px] font-mono">
              <Stat label="Reach"           value={Number(insights.reach_unique ?? 0).toLocaleString()} />
              <Stat label="Page views"      value={Number(insights.page_views ?? 0).toLocaleString()} />
              <Stat label="Post engagement" value={Number(insights.post_engagement ?? 0).toLocaleString()} />
              <Stat label="Video views 3s"  value={Number(insights.video_views_3s ?? 0).toLocaleString()} />
            </div>
          </div>
          <div className="glass-panel p-5">
            <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><TrendingUp className="w-4 h-4" /> Ads running</h3>
            <div className="space-y-2">
              {ads.map(ad => (
                <div key={ad.ad_id} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500">
                  <div className="flex justify-between"><span className="text-[10px] font-mono text-gray-400 uppercase">{ad.objective}</span><span className="text-[10px] font-mono text-neon-green">CTR {ad.ctr_pct}%</span></div>
                  <p className="text-xs font-mono text-white">${Number(ad.spend_24h_usd).toFixed(2)} · {Number(ad.impressions).toLocaleString()} imps</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
      <SyncStamp ts={lastUpdate} />
    </div>
  );
}
