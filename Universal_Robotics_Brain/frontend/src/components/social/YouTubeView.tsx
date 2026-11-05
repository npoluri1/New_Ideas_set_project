import { Youtube, Play, Eye, Clock, TrendingUp, BarChart3, Sparkles, Radio, Users as UsersIcon } from 'lucide-react';
import { usePolling } from '../../hooks/usePolling';
import { API } from '../../api/client';
import { KPI, SyncStamp } from './shared';

export default function YouTubeView() {
  const { data, lastUpdate } = usePolling<any>(() => API.socialYouTube({}), 15000);
  const r = data?.result?.channel_overview || {};
  const videos: any[] = r.videos || []; const shorts: any[] = r.shorts || [];
  const channels: any[] = r.channels || []; const analytics: any = r.analytics || {}; const live: any[] = r.live_streams || [];
  const brand = '#ff0033';

  return (
    <div className="space-y-5">
      <div className="flex gap-3 overflow-x-auto pb-1">
        {channels.map(c => (
          <div key={c.channel_id} className="flex-shrink-0 flex flex-col items-center gap-1">
            <div className="w-14 h-14 rounded-full flex items-center justify-center" style={{ background: `linear-gradient(135deg, ${brand} 0%, #ff4444 100%)` }}>
              <Youtube className="w-7 h-7 text-white" />
            </div>
            <span className="text-[10px] text-white truncate max-w-16 text-center">{c.name.split(' ').slice(0, 2).join(' ')}</span>
            <span className="text-[9px] text-gray-500">{c.subscribers}</span>
          </div>
        ))}
      </div>
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        <KPI label="Subscribers"     value="2.32M"                                       color={brand}     icon={<UsersIcon className="w-4 h-4" />} />
        <KPI label="Watch time 28d"  value={`${(analytics.watch_time_hours_28d ?? 0).toLocaleString()}h`} color="#00d4ff"  icon={<Clock className="w-4 h-4" />} />
        <KPI label="Impressions 28d" value={String((analytics.impressions_28d ?? 0).toLocaleString())}        color="#a855f7"  icon={<Eye className="w-4 h-4" />} />
        <KPI label="CTR"             value={`${analytics.ctr_pct ?? 0}%`}                                  color="#00ff88"  icon={<TrendingUp className="w-4 h-4" />} />
        <KPI label="Revenue 28d"     value={`$${Number(analytics.revenue_usd_28d ?? 0).toFixed(0)}`}        color="#ff8800"  icon={<BarChart3 className="w-4 h-4" />} />
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 glass-panel p-5">
          <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Play className="w-4 h-4" /> Latest videos</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {videos.slice(0, 6).map(v => (
              <div key={v.video_id} className="rounded-xl overflow-hidden bg-dark-700/40 border border-dark-500 hover:border-cyber-500/40 transition-all cursor-pointer group">
                <div className="relative aspect-video flex items-center justify-center" style={{ background: `linear-gradient(135deg, ${brand}30 0%, #1a1a2e 100%)` }}>
                  <Youtube className="w-12 h-12 text-white opacity-50 group-hover:opacity-80 transition-opacity" />
                  <div className="absolute bottom-2 right-2 px-1.5 py-0.5 rounded bg-black/80 text-[10px] font-mono text-white">{v.duration}</div>
                  {v.is_live && <div className="absolute top-2 left-2 px-1.5 py-0.5 rounded bg-red-600 text-[10px] font-bold text-white animate-pulse">LIVE</div>}
                </div>
                <div className="p-3">
                  <p className="text-xs font-semibold text-white line-clamp-2 leading-snug">{v.title}</p>
                  <p className="text-[10px] font-mono text-gray-500 mt-1">{v.channel}</p>
                  <div className="flex items-center gap-2 mt-2 text-[10px] font-mono">
                    <span className="text-gray-400">{v.views} views</span><span className="text-gray-600">·</span>
                    <span style={{ color: brand }}>{Number(v.likes).toLocaleString()} 👍</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="space-y-4">
          <div className="glass-panel p-5">
            <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-3" style={{ color: brand }}><Sparkles className="w-4 h-4" /> Shorts feed</h3>
            <div className="grid grid-cols-3 gap-2">
              {shorts.slice(0, 6).map(s => (
                <div key={s.video_id} className="aspect-[9/16] rounded-lg relative overflow-hidden flex items-center justify-center text-[10px] font-mono" style={{ background: `linear-gradient(180deg, ${brand}50 0%, #0f0f0f 100%)` }}>
                  <div className="absolute inset-0 grid-bg opacity-20" />
                  <Play className="w-6 h-6 text-white opacity-70" />
                  <div className="absolute bottom-1 left-1 right-1 text-white truncate font-mono text-[9px]">{String(s.title).split(' ').slice(0, 3).join(' ')}…</div>
                  <div className="absolute top-1 right-1 px-1 py-0.5 rounded bg-black/60 text-[8px] text-white font-mono">{s.duration}</div>
                </div>
              ))}
            </div>
          </div>
          {live.length > 0 && (
            <div className="glass-panel p-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-2"><Radio className="w-4 h-4 text-red-500" /> Live now</h3>
              {live.map((l, i) => (
                <div key={i} className="flex items-center justify-between p-2 rounded-lg bg-red-600/10 border border-red-500/30 mt-2">
                  <div><p className="text-xs font-semibold text-white">{l.title}</p><p className="text-[10px] font-mono text-red-300">{l.topic}</p></div>
                  <div className="text-[10px] font-mono text-white font-bold">{Number(l.watching).toLocaleString()} 👁</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
      <SyncStamp ts={lastUpdate} />
    </div>
  );
}
