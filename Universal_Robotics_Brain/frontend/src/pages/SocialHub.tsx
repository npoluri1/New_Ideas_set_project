import { useMemo, useState, lazy, Suspense } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  MessageSquare, Phone, Video as VideoIcon, Camera, Send,
  Hash, AtSign, Headphones, Music as MusicIcon,
} from 'lucide-react';
import { Youtube, Facebook, Instagram, Twitter, Slack as SlackIcon, MessageCircle } from 'lucide-react';
import { usePolling } from '../hooks/usePolling';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';
import type { PlatformId } from '../components/social/shared';

// Lazy-loaded per-platform views keep the initial JS bundle narrow
const TeamMessengerView = lazy(() => import('../components/social/TeamMessengerView'));
const YouTubeView       = lazy(() => import('../components/social/YouTubeView'));
const FacebookView      = lazy(() => import('../components/social/FacebookView'));
const InstagramView     = lazy(() => import('../components/social/InstagramView'));
const TikTokView        = lazy(() => import('../components/social/TikTokView'));
const TwitterView       = lazy(() => import('../components/social/TwitterView'));
const SlackView         = lazy(() => import('../components/social/SlackView'));
const TeamsView         = lazy(() => import('../components/social/TeamsView'));
const SkypeView         = lazy(() => import('../components/social/SkypeView'));
const DiscordView       = lazy(() => import('../components/social/DiscordView'));
const WhatsAppView      = lazy(() => import('../components/social/WhatsAppView'));
const TelegramView      = lazy(() => import('../components/social/TelegramView'));

interface PlatformMeta {
  id: PlatformId; label: string; brand: string; icon: React.ReactNode; subtitle: string; badge?: string;
}

const PLATFORMS: PlatformMeta[] = [
  { id: 'messenger', label: 'Team Messenger', brand: '#00d4ff', icon: <MessageSquare className="w-4 h-4" />, subtitle: 'Internal comms',     badge: 'Default' },
  { id: 'youtube',   label: 'YouTube',        brand: '#ff0033', icon: <Youtube     className="w-4 h-4" />, subtitle: 'Videos · Shorts · Live' },
  { id: 'facebook',  label: 'Facebook',       brand: '#1877f2', icon: <Facebook    className="w-4 h-4" />, subtitle: 'Page · Ads · Messenger' },
  { id: 'instagram', label: 'Instagram',      brand: '#e1306c', icon: <Instagram   className="w-4 h-4" />, subtitle: 'Feed · Reels · Stories' },
  { id: 'tiktok',    label: 'TikTok',         brand: '#ff0050', icon: <MusicIcon   className="w-4 h-4" />, subtitle: 'For You · Sounds · Trends' },
  { id: 'twitter',   label: 'X (Twitter)',    brand: '#ffffff', icon: <Twitter     className="w-4 h-4" />, subtitle: 'Timeline · Threads · Spaces' },
  { id: 'slack',     label: 'Slack',          brand: '#4a154b', icon: <SlackIcon   className="w-4 h-4" />, subtitle: 'Channels · Huddles · Canvases' },
  { id: 'teams',     label: 'MS Teams',       brand: '#5059c9', icon: <VideoIcon   className="w-4 h-4" />, subtitle: 'Channels · Meetings · Activity' },
  { id: 'skype',     label: 'Skype',          brand: '#00aff0', icon: <Phone       className="w-4 h-4" />, subtitle: 'Calls · Chats · Contacts' },
  { id: 'discord',   label: 'Discord',        brand: '#5865f2', icon: <Headphones  className="w-4 h-4" />, subtitle: 'Servers · Voice · Events' },
  { id: 'whatsapp',  label: 'WhatsApp',       brand: '#25d366', icon: <MessageCircle className="w-4 h-4" />, subtitle: 'Business · Broadcasts · Catalog' },
  { id: 'telegram',  label: 'Telegram',       brand: '#229ed9', icon: <Send        className="w-4 h-4" />, subtitle: 'Bots · Channels · Stats' },
];

function platformMeta(id: PlatformId): PlatformMeta {
  return PLATFORMS.find(p => p.id === id)!;
}

function ViewFallback() {
  return (
    <div className="space-y-3 animate-pulse">
      <div className="h-24 rounded-2xl bg-dark-700/40 border border-dark-500" />
      <div className="grid grid-cols-4 gap-3">{[0,1,2,3].map(i => <div key={i} className="h-20 rounded-xl bg-dark-700/40 border border-dark-500" />)}</div>
      <div className="h-64 rounded-2xl bg-dark-700/40 border border-dark-500" />
    </div>
  );
}

export default function SocialHub() {
  const [active, setActive] = useState<PlatformId>('messenger');
  const meta = useMemo(() => platformMeta(active), [active]);
  const { data: hp } = usePolling(() => API.health(), 30000);

  return (
    <div className="space-y-4">
      {/* Page header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-3">
            <span className="inline-block p-2 rounded-lg border" style={{ background: meta.brand + '22', borderColor: meta.brand + '60' }}>{meta.icon}</span>
            Social &amp; Communication Hub
            <span className="text-[10px] font-mono px-2 py-0.5 rounded text-white" style={{ background: meta.brand, color: meta.brand === '#ffffff' ? '#000' : '#fff' }}>{meta.label}</span>
          </h1>
          <p className="text-xs font-mono text-gray-500 mt-1">12 connected surfaces · YouTube · Facebook · Instagram · TikTok · X · Slack · Teams · Skype · Discord · WhatsApp · Telegram · Internal Messenger</p>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge status={(hp as any)?.status === 'healthy' ? 'active' : 'idle'} size="sm" />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">{meta.subtitle}</span>
        </div>
      </div>

      {/* Platform tile strip */}
      <div className="glass-panel p-3">
        <div className="flex gap-2 overflow-x-auto pb-1">
          {PLATFORMS.map(p => {
            const isActive = active === p.id;
            return (
              <button key={p.id} onClick={() => setActive(p.id)}
                className={'flex flex-col items-center gap-1 flex-shrink-0 px-3 py-2 rounded-xl border transition-all min-w-[88px] ' + (isActive ? 'shadow-[0_0_18px_rgba(255,255,255,0.08)]' : 'border-dark-500 hover:border-cyber-500/40 hover:bg-dark-700/50')}
                style={isActive ? { background: p.brand + '22', borderColor: p.brand } : undefined}>
                <div className="w-9 h-9 rounded-xl flex items-center justify-center" style={{ background: p.brand, color: p.brand === '#ffffff' ? '#000' : '#fff' }}>{p.icon}</div>
                <span className="text-[10px] font-semibold text-white truncate max-w-[80px]">{p.label}</span>
                <span className="text-[9px] font-mono text-gray-500 truncate max-w-[80px]">{p.subtitle}</span>
                {p.badge && <span className="text-[8px] font-mono px-1 py-0.5 rounded bg-cyber-600/30 text-cyber-400">{p.badge}</span>}
              </button>
            );
          })}
        </div>
      </div>

      {/* Active platform view (lazy) */}
      <AnimatePresence mode="wait">
        <motion.div key={active} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.25 }}>
          <Suspense fallback={<ViewFallback />}>
            {active === 'messenger' && <TeamMessengerView />}
            {active === 'youtube'   && <YouTubeView />}
            {active === 'facebook'  && <FacebookView />}
            {active === 'instagram' && <InstagramView />}
            {active === 'tiktok'    && <TikTokView />}
            {active === 'twitter'   && <TwitterView />}
            {active === 'slack'     && <SlackView />}
            {active === 'teams'     && <TeamsView />}
            {active === 'skype'     && <SkypeView />}
            {active === 'discord'   && <DiscordView />}
            {active === 'whatsapp'  && <WhatsAppView />}
            {active === 'telegram'  && <TelegramView />}
          </Suspense>
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
