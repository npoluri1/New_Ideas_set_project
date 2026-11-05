import { Instagram, Heart, Image as ImageIcon, Music as MusicIcon, Send, Globe, Sparkles, MessageSquare } from 'lucide-react';
import { usePolling } from '../../hooks/usePolling';
import { API } from '../../api/client';
import { SyncStamp } from './shared';

export default function InstagramView() {
  const { data, lastUpdate } = usePolling<any>(() => API.socialInstagram({}), 15000);
  const p = data?.result?.profile || {};
  const feed: any[] = p.feed || []; const reels: any[] = p.reels || []; const dms: any[] = p.dm_threads || []; const highlights: any[] = p.highlights || []; const countries: any[] = p.audience_top_countries || [];
  const brand = '#e1306c';

  return (
    <div className="space-y-5">
      <div className="glass-panel p-5" style={{ background: `linear-gradient(135deg, ${brand}30 0%, #fccc63 50%, #4f5bd5 100%)` }}>
        <div className="flex items-center gap-4">
          <div className="w-20 h-20 rounded-2xl flex items-center justify-center border-4 border-white/80" style={{ background: brand }}>
            <Instagram className="w-10 h-10 text-white" />
          </div>
          <div className="flex-1">
            <h2 className="text-xl font-bold text-white flex items-center gap-2">{p.handle} {p.verified && <span className="text-xs text-white bg-neon-blue px-1.5 py-0.5 rounded">✓</span>}</h2>
            <p className="text-sm text-white/80 mt-1">{p.bio}</p>
            <div className="flex gap-6 mt-3 text-sm">
              <div><b className="text-white text-lg">{Number(p.posts ?? 0).toLocaleString()}</b> <span className="text-white/70">posts</span></div>
              <div><b className="text-white text-lg">{p.followers}</b> <span className="text-white/70">followers</span></div>
              <div><b className="text-white text-lg">{p.following}</b> <span className="text-white/70">following</span></div>
            </div>
          </div>
          <div className="text-right"><p className="text-[10px] font-mono text-white/70">Story views</p><p className="text-2xl font-bold text-white">{Number(p.story_views ?? 0).toLocaleString()}</p></div>
        </div>
      </div>
      <div className="flex gap-4 overflow-x-auto pb-1">
        {highlights.map(h => (
          <div key={h.name} className="flex flex-col items-center gap-1 flex-shrink-0">
            <div className="w-16 h-16 rounded-full flex items-center justify-center border-2 border-white/30" style={{ background: h.cover }}>
              <Sparkles className="w-7 h-7 text-white/80" />
            </div>
            <span className="text-[10px] text-white">{h.name}</span>
            <span className="text-[9px] text-gray-500">{h.count}</span>
          </div>
        ))}
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-2">
        {feed.map(post => (
          <div key={post.post_id} className="relative aspect-square rounded-lg overflow-hidden group cursor-pointer" style={{ background: `linear-gradient(135deg, ${brand}20 0%, #1a1a2e 100%)` }}>
            <div className="absolute inset-0 grid-bg opacity-20" />
            <ImageIcon className="absolute inset-0 m-auto w-10 h-10 opacity-30 group-hover:opacity-60 transition-opacity text-white" />
            {post.is_reel && <div className="absolute top-1 right-1 px-1.5 py-0.5 rounded bg-black/70 text-[9px] font-mono text-white">REEL</div>}
            <div className="absolute inset-x-0 bottom-0 p-2 bg-gradient-to-t from-black/80 to-transparent">
              <div className="flex items-center justify-between text-[10px] font-mono text-white">
                <span className="flex items-center gap-0.5"><Heart className="w-3 h-3" /> {(Number(post.likes) / 1000).toFixed(1)}k</span>
                <span>💬 {post.comments}</span>
              </div>
            </div>
          </div>
        ))}
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><MusicIcon className="w-4 h-4" /> Reels</h3>
          <div className="space-y-2 max-h-[260px] overflow-y-auto pr-2">
            {reels.slice(0, 5).map(r => (
              <div key={r.post_id} className="p-3 rounded-lg bg-dark-700/40 border border-dark-500 hover:border-cyber-500/30">
                <p className="text-xs text-white line-clamp-1">{r.caption}</p>
                <div className="flex items-center gap-3 mt-1 text-[10px] font-mono">
                  <span className="text-neon-green">▶ {(Number(r.video_views) / 1000).toFixed(1)}k</span>
                  <span style={{ color: brand }}>♥ {Number(r.likes).toLocaleString()}</span>
                  <span className="text-gray-400">💬 {r.comments}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Send className="w-4 h-4" /> DMs</h3>
          <div className="space-y-2">
            {dms.map(d => (
              <div key={d.id} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 flex items-center justify-between hover:border-cyber-500/30 cursor-pointer">
                <p className="text-xs text-white">{d.with}</p>
                <div className="flex items-center gap-2"><span className="text-[10px] font-mono text-gray-400 max-w-[12rem] truncate">{d.last_msg}</span>{Number(d.unread) > 0 && <span className="text-[10px] font-bold px-1.5 py-0.5 rounded-full text-white" style={{ background: brand }}>{d.unread}</span>}</div>
              </div>
            ))}
          </div>
          <h4 className="text-xs font-bold text-white mt-4 mb-2 flex items-center gap-2"><Globe className="w-4 h-4 text-neon-blue" /> Top countries</h4>
          <div className="space-y-1">{countries.map((c, i) => (
            <div key={i} className="flex justify-between text-[11px] font-mono"><span className="text-white">{c.country}</span><span style={{ color: brand }}>{c.pct}%</span></div>
          ))}</div>
        </div>
      </div>
      <SyncStamp ts={lastUpdate} />
    </div>
  );
}
