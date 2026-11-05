import { Music as MusicIcon, Play, Clock, TrendingUp, Heart, Bookmark, Flame } from 'lucide-react';
import { usePolling } from '../../hooks/usePolling';
import { API } from '../../api/client';
import { KPI, SyncStamp } from './shared';

export default function TikTokView() {
  const { data, lastUpdate } = usePolling<any>(() => API.socialTikTok({}), 12000);
  const r = data?.result || {};
  const videos: any[] = r.for_you_feed || []; const trends: any[] = r.trending_hashtags || []; const analytics: any = r.creator_analytics || {};
  const acc: any = r.account || {};
  const brand = '#ff0050';

  return (
    <div className="space-y-5">
      <div className="glass-panel p-5" style={{ background: `linear-gradient(135deg, ${brand}30 0%, #00f2ea30 100%)` }}>
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl flex items-center justify-center" style={{ background: brand }}><MusicIcon className="w-6 h-6 text-white" /></div>
            <div>
              <h2 className="text-xl font-bold text-white">{acc.handle} {acc.verified && <span className="text-xs text-neon-blue ml-1">✓</span>}</h2>
              <p className="text-xs text-gray-400">{acc.bio}</p>
            </div>
          </div>
          <div className="flex gap-6 text-right">
            <div><p className="text-[10px] font-mono text-gray-500">Followers</p><p className="text-lg font-bold text-white">{acc.followers}</p></div>
            <div><p className="text-[10px] font-mono text-gray-500">VPM Score</p><p className="text-lg font-bold" style={{ color: brand }}>{analytics.vpm_area_score}</p></div>
            <div><p className="text-[10px] font-mono text-gray-500">Live</p><p className="text-lg font-bold text-cyan-300">{Number(analytics.live_followers ?? 0).toLocaleString()}</p></div>
          </div>
        </div>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <KPI label="Avg watch time"   value={`${analytics.avg_watch_time_s ?? 0}s`}                                  color={brand}     icon={<Clock className="w-4 h-4" />} />
        <KPI label="Completion rate"  value={`${(((analytics.completion_rate ?? 0) * 100) | 0)}%`}                  color="#00ff88"   icon={<TrendingUp className="w-4 h-4" />} />
        <KPI label="Engagement"       value={`${(((analytics.trailing_engagement ?? 0) * 100)).toFixed(1)}%`}      color="#00d4ff"   icon={<Heart className="w-4 h-4" />} />
        <KPI label="Sounds rising"    value={`${r.sounds_rising?.[0]?.length ?? 0}`}                                 color="#ff8800"   icon={<MusicIcon className="w-4 h-4" />} />
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Flame className="w-4 h-4" /> For You feed</h3>
          <div className="grid grid-cols-3 gap-3">
            {videos.map(v => (
              <div key={v.video_id} className="rounded-xl overflow-hidden bg-dark-700/40 border border-dark-500 hover:border-cyber-500/30 cursor-pointer group">
                <div className="relative aspect-[9/12] flex items-end p-2" style={{ background: `linear-gradient(180deg, ${brand}40 0%, #1a1a2e 100%)` }}>
                  <div className="absolute inset-0 grid-bg opacity-20" />
                  <Play className="w-9 h-9 absolute inset-0 m-auto opacity-70 group-hover:opacity-100 transition-opacity text-white" />
                  {v.is_viral && <div className="absolute top-1 left-1 px-1.5 py-0.5 rounded bg-yellow-500/90 text-[9px] font-bold text-black animate-pulse">VIRAL</div>}
                  <div className="text-[10px] font-mono text-white relative z-10 line-clamp-2">{String(v.caption).split(' ').slice(0, 4).join(' ')}…</div>
                </div>
                <div className="p-2">
                  <div className="flex items-center justify-between text-[10px] font-mono">
                    <span style={{ color: brand }}>♥ {(Number(v.likes) / 1000).toFixed(1)}k</span>
                    <span className="text-neon-green">▶ {(Number(v.plays) / 1000).toFixed(0)}k</span>
                  </div>
                  <div className="flex flex-wrap gap-1 mt-1">{(v.hashtags ?? []).map((h: string) => <span key={h} className="text-[9px] font-mono text-cyan-300">{h}</span>)}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="space-y-4">
          <div className="glass-panel p-5">
            <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><TrendingUp className="w-4 h-4" /> Trending hashtags</h3>
            <div className="space-y-2">
              {trends.map((t, i) => (
                <div key={i} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 flex items-center justify-between">
                  <span className="text-xs font-mono" style={{ color: brand }}>{t.tag}</span>
                  <span className="text-[10px] font-mono text-neon-green">{t.views}</span>
                </div>
              ))}
            </div>
          </div>
          <div className="glass-panel p-5">
            <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Bookmark className="w-4 h-4" /> Sounds rising</h3>
            <div className="space-y-1 text-[11px] font-mono">
              {(r.sounds_rising?.[0] ?? []).map((s: string, i: number) => <div key={i} className="p-1.5 rounded bg-dark-700/40 text-gray-300">{s} <span className="text-gray-500">↗</span></div>)}
            </div>
          </div>
        </div>
      </div>
      <SyncStamp ts={lastUpdate} />
    </div>
  );
}
