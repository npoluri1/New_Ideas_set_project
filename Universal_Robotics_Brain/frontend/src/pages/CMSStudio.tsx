import { motion } from 'framer-motion';
import { Newspaper, Calendar, Users, Megaphone, Globe, Search, TrendingUp, FileText, BarChart3 } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, AreaChart, Area } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function CMSStudio() {
  const { data, lastUpdate } = usePolling(() => API.cmsStudio({ topic: 'URB Robotics launch showcase', channels: ['web','social','newsletter','mobile'] }) as Promise<any>, 7000);
  const r = data?.result || {};
  const articles: any[] = r.articles_in_pipeline || [];
  const calendar: any[] = r.content_calendar || [];
  const audiences: any[] = r.audience_segments || [];
  const channelPerf: any[] = r.channel_performance || [];
  const seo = r.seo_performance || {};
  const personalization = r.personalization || {};

  const seoRadar = [
    { metric: 'Position', value: 100 - (seo.avg_position ?? 0) * 4 },
    { metric: 'CTR', value: (seo.ctr_pct ?? 0) * 10 },
    { metric: 'Speed (LCP)', value: 100 - (seo.core_web_vitals_lcp_s ?? 0) * 25 },
    { metric: 'Stability (CLS)', value: 100 - (seo.core_web_vitals_cls ?? 0) * 400 },
    { metric: 'Domain Authority', value: seo.domain_authority ?? 0 },
    { metric: 'Index Coverage', value: Math.min(100, ((seo.indexed_pages ?? 0) / 1000) * 30) },
  ];

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-purple/10 rounded-lg border border-neon-purple/30">
            <Newspaper className="w-6 h-6 text-neon-purple" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Content &amp; Publishing Studio</h1>
            <p className="text-xs font-mono text-gray-500">Topic: {r.topic} · Channels: {(r.channels || []).join(' · ')}</p>
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge status="active" />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">Reach {r.estimated_reach_m}M</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="Articles Live" value={articles.filter((a: any) => a.status === 'published').length} subtitle={`of ${articles.length} in pipeline`} icon={<FileText className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Audience Segments" value={audiences.length} subtitle={`${r.personalization?.experiments_running ?? 0} A/B tests`} icon={<Users className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="Avg SEO Position" value={seo.avg_position ?? '—'} subtitle={`DA ${seo.domain_authority ?? 0}`} icon={<Search className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="Indexed Pages" value={(seo.indexed_pages ?? 0).toLocaleString()} subtitle="core Sitemap" icon={<Globe className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="AI Actions 24h" value={r.ai_assist_actions_today ?? 0} subtitle="drafting · translate" icon={<BarChart3 className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Mod Flags" value={r.moderation_flags_today ?? 0} subtitle={`uplift ${personalization.uplift_pct ?? 0}%`} icon={<TrendingUp className="w-5 h-5 text-neon-pink" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 relative scanline">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Calendar className="w-4 h-4 text-neon-blue" /> Publishing Cadence (week view)</h3>
          <div className="grid grid-cols-7 gap-2">
            {calendar.map((c: any) => (
              <div key={c.day} className="p-3 rounded-lg bg-dark-700/40 border border-dark-500 text-center hover:border-cyber-500/40 transition-all cursor-pointer">
                <p className="text-[10px] font-mono text-gray-400 uppercase tracking-widest">{c.day}</p>
                <p className="text-2xl font-bold text-cyber-400 mt-2">{c.posts_planned}</p>
                <p className="text-[10px] font-mono text-gray-500 mt-1">{c.channel}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Megaphone className="w-4 h-4 text-neon-orange" /> Channel Performance · Today</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={channelPerf}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="channel" tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Bar dataKey="impressions_today" fill="#00d4ff" name="Impressions" />
              <Bar dataKey="engagements" fill="#00ff88" name="Engagements" />
            </BarChart>
          </ResponsiveContainer>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2 mt-3">
            {channelPerf.map((c: any) => (
              <div key={c.channel} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500">
                <p className="text-[10px] font-mono uppercase text-gray-400">{c.channel}</p>
                <p className="text-xs font-mono text-neon-green mt-1">CTR {(c.ctr_pct ?? 0).toFixed(2)}% · CPC ${c.cpc_usd}</p>
                <p className="text-[10px] font-mono text-cyber-400">Conv ${c.conversion_usd.toLocaleString()}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Search className="w-4 h-4 text-neon-blue" /> SEO Health · Core Vitals Radar</h3>
          <ResponsiveContainer width="100%" height={240}>
            <RadarChart data={seoRadar}>
              <PolarGrid stroke="#243050" />
              <PolarAngleAxis dataKey="metric" tick={{ fontSize: 9, fill: '#9ca3af' }} />
              <PolarRadiusAxis tick={{ fontSize: 9, fill: '#9ca3af' }} />
              <Radar name="SEO" dataKey="value" stroke="#00d4ff" fill="#00d4ff" fillOpacity={0.35} />
            </RadarChart>
          </ResponsiveContainer>
        </div>

        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><FileText className="w-4 h-4 text-neon-green" /> Article Pipeline</h3>
          <div className="space-y-2 max-h-[300px] overflow-y-auto pr-2">
            {articles.map((a: any) => (
              <div key={a.id} className="p-3 rounded-lg bg-dark-700/40 border border-dark-500 hover:border-cyber-500/30 transition-all">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex-1 min-w-0">
                    <p className="text-xs font-semibold text-white truncate">{a.title}</p>
                    <p className="text-[10px] font-mono text-gray-500 mt-1">{a.word_count.toLocaleString()} words · {a.readability_grade} · {a.translation_coverage} · {a.author}</p>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <span className={`text-[10px] font-mono px-2 py-0.5 rounded ${a.status === 'published' ? 'bg-neon-green/15 text-neon-green' : a.status === 'scheduled' ? 'bg-cyber-500/15 text-cyber-400' : a.status === 'review' ? 'bg-neon-orange/15 text-neon-orange' : 'bg-dark-600 text-gray-400'}`}>{a.status}</span>
                    <span className={`text-[10px] font-mono ${a.seo_score > 0.85 ? 'text-neon-green' : a.seo_score > 0.7 ? 'text-cyber-400' : 'text-neon-orange'}`}>SEO {(a.seo_score * 100).toFixed(0)}</span>
                  </div>
                </div>
                <div className="mt-2 h-1 bg-dark-600 rounded-full overflow-hidden">
                  <div className="h-full bg-gradient-to-r from-neon-green to-neon-blue" style={{ width: `${a.seo_score * 100}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Users className="w-4 h-4 text-neon-purple" /> Audience Segments · Engagement</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
          {audiences.map((a: any) => (
            <div key={a.name} className="p-4 rounded-lg bg-dark-700/40 border border-dark-500 hover:border-neon-purple/40 transition-all">
              <p className="text-sm font-semibold text-white">{a.name}</p>
              <p className="text-3xl font-bold text-neon-purple mt-2 font-mono">{(a.size / 1000).toFixed(0)}k</p>
              <div className="mt-2 flex justify-between text-[10px] font-mono">
                <span className="text-gray-500">Reach</span>
                <span className="text-cyber-400">{(a.engagement_rate * 100).toFixed(1)}%</span>
              </div>
              <div className="h-1.5 bg-dark-600 rounded-full overflow-hidden mt-1">
                <div className="h-full bg-gradient-to-r from-neon-purple to-cyber-400" style={{ width: `${a.engagement_rate * 100 * 5}%` }} />
              </div>
            </div>
          ))}
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-4 pt-4 border-t border-dark-500">
          <div className="text-center p-2"><p className="text-[10px] font-mono text-gray-500">Rules</p><p className="text-lg font-mono text-neon-blue">{personalization.rule_count ?? 0}</p></div>
          <div className="text-center p-2"><p className="text-[10px] font-mono text-gray-500">Experiments</p><p className="text-lg font-mono text-neon-orange">{personalization.experiments_running ?? 0}</p></div>
          <div className="text-center p-2"><p className="text-[10px] font-mono text-gray-500">Winners</p><p className="text-lg font-mono text-neon-green">{personalization.winner_experiments_30d ?? 0}</p></div>
          <div className="text-center p-2"><p className="text-[10px] font-mono text-gray-500">Uplift</p><p className="text-lg font-mono text-neon-pink">+{personalization.uplift_pct ?? 0}%</p></div>
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · Webhooks healthy · LCP {seo.core_web_vitals_lcp_s}s · CLS {seo.core_web_vitals_cls}</p>
    </div>
  );
}
