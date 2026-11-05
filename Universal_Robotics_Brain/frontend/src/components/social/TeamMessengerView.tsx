import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { Camera, Search, Pin, Star, Check, CheckCheck, Paperclip, Smile, Mic, Send, Plus, MoreVertical, Phone, Video as VideoIcon } from 'lucide-react';

interface ChatMessage {
  id: string; sender: string; senderAvatar: string; content: string;
  timestamp: Date; status: 'sent' | 'delivered' | 'read';
  type: 'text' | 'image' | 'voice' | 'file' | 'system' | 'status';
  reactions: { emoji: string; count: number }[]; replyTo?: string; isOwn: boolean; starred: boolean;
}
interface ChatChannel {
  id: string; name: string; type: 'direct' | 'group' | 'channel' | 'broadcast' | 'ai-assistant';
  icon: string; lastMessage: string; lastTime: Date; unread: number; members: number;
  isPinned: boolean; isMuted: boolean; isOnline: boolean;
}
interface StoryUpdate { id: string; user: string; avatar: string; timestamp: Date; viewed: boolean; content: string; type: 'photo' | 'text' | 'video'; }
interface Contact { id: string; name: string; avatar: string; status: 'online' | 'away' | 'busy' | 'offline'; lastSeen: Date; role: string; }

const CHANNELS: ChatChannel[] = [
  { id: 'ch-1', name: 'Mission Control',  type: 'group',     icon: '🎯',  lastMessage: 'All systems nominal',         lastTime: new Date(Date.now() - 60_000),    unread: 3, members: 12, isPinned: true,  isMuted: false, isOnline: true  },
  { id: 'ch-2', name: 'Drone Fleet Alpha', type: 'group',    icon: '🛸',  lastMessage: 'Battery handoff complete',    lastTime: new Date(Date.now() - 300_000),   unread: 0, members: 8,  isPinned: true,  isMuted: false, isOnline: true  },
  { id: 'ch-3', name: 'Robot Assistant', type: 'ai-assistant', icon: '🤖', lastMessage: 'Ready for commands',           lastTime: new Date(Date.now() - 120_000),   unread: 1, members: 1,  isPinned: false, isMuted: false, isOnline: true  },
  { id: 'ch-4', name: 'Space Station',   type: 'group',     icon: '🛰️', lastMessage: 'Module 07 status OK',          lastTime: new Date(Date.now() - 600_000),   unread: 0, members: 6,  isPinned: false, isMuted: false, isOnline: true  },
  { id: 'ch-5', name: 'Engineering Team', type: 'group',    icon: '⚙️',  lastMessage: 'New firmware deployed',        lastTime: new Date(Date.now() - 900_000),   unread: 5, members: 15, isPinned: false, isMuted: true,  isOnline: true  },
  { id: 'ch-6', name: 'Alex Chen',       type: 'direct',    icon: '👨‍💻',  lastMessage: 'Check the telemetry logs',     lastTime: new Date(Date.now() - 180_000),   unread: 2, members: 2,  isPinned: false, isMuted: false, isOnline: true  },
  { id: 'ch-7', name: 'Sarah Kim',       type: 'direct',    icon: '👩‍🔬',  lastMessage: 'Lab results are in',          lastTime: new Date(Date.now() - 3_600_000),  unread: 0, members: 2,  isPinned: false, isMuted: false, isOnline: false },
  { id: 'ch-8', name: 'System Alerts',   type: 'broadcast', icon: '🔔',  lastMessage: '[ALERT] Temperature anomaly',   lastTime: new Date(Date.now() - 120_000),   unread: 8, members: 50, isPinned: false, isMuted: false, isOnline: true  },
];
const STORIES: StoryUpdate[] = [
  { id: 's-1', user: 'Dr. Patel',       avatar: '👩‍🔬', timestamp: new Date(Date.now() - 3_600_000),   viewed: false, content: 'New quantum computing breakthrough!', type: 'text' },
  { id: 's-2', user: 'Mission Control', avatar: '🎯', timestamp: new Date(Date.now() - 7_200_000),   viewed: false, content: 'Mars rover selfie from Olympus Mons', type: 'photo' },
  { id: 's-3', user: 'Fleet Alpha',     avatar: '🛸', timestamp: new Date(Date.now() - 10_800_000),  viewed: true,  content: 'Formation flight at sunset',          type: 'video' },
  { id: 's-4', user: 'AI Core',         avatar: '🤖', timestamp: new Date(Date.now() - 14_400_000),  viewed: false, content: 'New model deployed: Phi-4',           type: 'text' },
];
const CONTACTS: Contact[] = [
  { id: 'c-1', name: 'Dr. Patel',     avatar: '👩‍🔬', status: 'online',  lastSeen: new Date(),                          role: 'Quantum Research Lead' },
  { id: 'c-2', name: 'Alex Chen',     avatar: '👨‍💻', status: 'online',  lastSeen: new Date(),                          role: 'AI Systems Engineer'  },
  { id: 'c-3', name: 'Sarah Kim',     avatar: '👩‍🔬', status: 'away',    lastSeen: new Date(Date.now() - 1_800_000),    role: 'Robotics Engineer'    },
  { id: 'c-4', name: 'James Wright',  avatar: '👨‍🚀', status: 'online',  lastSeen: new Date(),                          role: 'Mission Commander'    },
  { id: 'c-5', name: 'Maria Santos',  avatar: '👩‍💼', status: 'busy',    lastSeen: new Date(Date.now() - 600_000),      role: 'Operations Manager'   },
  { id: 'c-6', name: 'Dr. Nakamura',  avatar: '👨‍🔬', status: 'offline', lastSeen: new Date(Date.now() - 86_400_000),   role: 'Physics Lead'         },
];
const INITIAL_MESSAGES: ChatMessage[] = [
  { id: 'm-1',  sender: 'Mission Control', senderAvatar: '🎯',  content: 'All systems nominal. Beginning orbital insertion sequence.', timestamp: new Date(Date.now() - 600_000), status: 'read', type: 'text', reactions: [{ emoji: '👍', count: 4 }], isOwn: false, starred: false },
  { id: 'm-2',  sender: 'You',             senderAvatar: '🧑‍💻',  content: 'Copy that. Telemetry data streaming to ground station.',       timestamp: new Date(Date.now() - 540_000), status: 'read', type: 'text', reactions: [{ emoji: '✅', count: 2 }], isOwn: true,  starred: false },
  { id: 'm-3',  sender: 'Dr. Patel',       senderAvatar: '👩‍🔬',  content: 'Quantum entanglement experiment #47 completed successfully. Data suggests 99.7% fidelity.', timestamp: new Date(Date.now() - 480_000), status: 'read', type: 'text', reactions: [{ emoji: '🎉', count: 6 }, { emoji: '🧪', count: 2 }], isOwn: false, starred: true  },
  { id: 'm-4',  sender: 'You',             senderAvatar: '🧑‍💻',  content: 'Outstanding results! Can you share the full dataset?',          timestamp: new Date(Date.now() - 420_000), status: 'read', type: 'text', reactions: [], isOwn: true,  starred: false },
  { id: 'm-5',  sender: 'Dr. Patel',       senderAvatar: '👩‍🔬',  content: 'Uploading now. Check the shared drive.',                      timestamp: new Date(Date.now() - 360_000), status: 'read', type: 'text', reactions: [{ emoji: '👍', count: 1 }], isOwn: false, starred: false, replyTo: 'm-4' },
  { id: 'm-6',  sender: 'AI Assistant',    senderAvatar: '🤖',  content: 'Analysis complete. Quantum fidelity of 99.7% exceeds the threshold for practical quantum computing.', timestamp: new Date(Date.now() - 300_000), status: 'read', type: 'text', reactions: [{ emoji: '🧠', count: 3 }], isOwn: false, starred: false },
  { id: 'm-7',  sender: 'You',             senderAvatar: '🧑‍💻',  content: 'Deploy the upgrade. All teams standby for configuration update.', timestamp: new Date(Date.now() - 240_000), status: 'delivered', type: 'text', reactions: [{ emoji: '🚀', count: 5 }], isOwn: true, starred: false },
  { id: 'm-8',  sender: 'James Wright',    senderAvatar: '👨‍🚀',  content: 'Station orbit stable at 408km. All modules reporting green.',    timestamp: new Date(Date.now() - 180_000), status: 'delivered', type: 'text', reactions: [], isOwn: false, starred: false },
  { id: 'm-9',  sender: 'System',          senderAvatar: '🔔',  content: '[SYSTEM] Firmware v4.2.1 deployed to all robotic units. Update successful across 247 devices.', timestamp: new Date(Date.now() - 120_000), status: 'read', type: 'system', reactions: [], isOwn: false, starred: false },
  { id: 'm-10', sender: 'You',             senderAvatar: '🧑‍💻',  content: 'Great work team! 🎉 Mission status: GREEN. All objectives on track.', timestamp: new Date(Date.now() - 60_000), status: 'sent', type: 'text', reactions: [{ emoji: '🎉', count: 8 }, { emoji: '💪', count: 4 }], isOwn: true, starred: false },
];
const STATUS_PRESETS = [
  { emoji: '🟢', text: 'All Systems Nominal',   color: 'text-neon-green' },
  { emoji: '🟡', text: 'Monitoring Anomaly',    color: 'text-yellow-400' },
  { emoji: '🔴', text: 'Critical Alert',        color: 'text-red-400'   },
  { emoji: '🔵', text: 'In Maintenance',        color: 'text-neon-blue' },
  { emoji: '⚫', text: 'Offline',               color: 'text-gray-400'  },
];

function formatTime(d: Date): string {
  const diff = Date.now() - d.getTime();
  if (diff < 60_000)        return 'now';
  if (diff < 3_600_000)     return `${Math.floor(diff / 60_000)}m`;
  if (diff < 86_400_000)    return `${Math.floor(diff / 3_600_000)}h`;
  return `${Math.floor(diff / 86_400_000)}d`;
}

export default function TeamMessengerView() {
  const [channels, setChannels] = useState<ChatChannel[]>(CHANNELS);
  const [activeChannel, setActiveChannel] = useState<ChatChannel>(CHANNELS[0]);
  const [messages, setMessages] = useState<ChatMessage[]>(INITIAL_MESSAGES);
  const [newMessage, setNewMessage] = useState('');
  const [showSidebar, setShowSidebar] = useState<'chats' | 'contacts' | 'stories'>('chats');
  const [searchQuery, setSearchQuery] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => { messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);
  useEffect(() => {
    const id = setInterval(() => { if (Math.random() > 0.7) { setIsTyping(true); setTimeout(() => setIsTyping(false), 2000); } }, 5000);
    return () => clearInterval(id);
  }, []);

  const sendMessage = () => {
    if (!newMessage.trim()) return;
    const msg: ChatMessage = { id: `m-${Date.now()}`, sender: 'You', senderAvatar: '🧑‍💻', content: newMessage, timestamp: new Date(), status: 'sent', type: 'text', reactions: [], isOwn: true, starred: false };
    setMessages(p => [...p, msg]);
    setNewMessage('');
    setTimeout(() => setMessages(p => p.map(m => m.id === msg.id ? { ...m, status: 'delivered' } : m)), 1000);
    setTimeout(() => setMessages(p => p.map(m => m.id === msg.id ? { ...m, status: 'read' } : m)), 2000);
    setTimeout(() => {
      const replies = [
        { sender: 'AI Assistant',    avatar: '🤖', content: `Acknowledged. Processing your request: "${newMessage}"` },
        { sender: 'Mission Control', avatar: '🎯', content: 'Roger that. Updating mission parameters.' },
        { sender: 'Dr. Patel',       avatar: '👩‍🔬', content: 'Noted. Will review and get back to you.' },
      ];
      const reply = replies[Math.floor(Math.random() * replies.length)];
      setMessages(p => [...p, { id: `m-${Date.now()}-reply`, sender: reply.sender, senderAvatar: reply.avatar, content: reply.content, timestamp: new Date(), status: 'read', type: 'text', reactions: [], isOwn: false, starred: false }]);
    }, 4000);
  };
  const addReaction = (msgId: string, emoji: string) => setMessages(p => p.map(m => m.id !== msgId ? m : (() => {
    const ex = m.reactions.find(r => r.emoji === emoji);
    return ex ? { ...m, reactions: m.reactions.map(r => r.emoji === emoji ? { ...r, count: r.count + 1 } : r) } : { ...m, reactions: [...m.reactions, { emoji, count: 1 }] };
  })()));
  const toggleStar = (msgId: string) => setMessages(p => p.map(m => m.id === msgId ? { ...m, starred: !m.starred } : m));
  const filteredChannels = channels.filter(ch => ch.name.toLowerCase().includes(searchQuery.toLowerCase()));

  return (
    <div className="h-[calc(100vh-15rem)] flex gap-0 overflow-hidden rounded-lg border border-dark-600">
      <div className="w-80 bg-dark-800 border-r border-dark-600 flex flex-col">
        <div className="p-4 border-b border-dark-600">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-bold text-white">Messages</h2>
            <div className="flex gap-2">
              <button className="p-1.5 rounded hover:bg-dark-700 text-gray-400 hover:text-white"><Camera className="w-4 h-4" /></button>
              <button className="p-1.5 rounded hover:bg-dark-700 text-gray-400 hover:text-white"><Plus className="w-4 h-4" /></button>
              <button className="p-1.5 rounded hover:bg-dark-700 text-gray-400 hover:text-white"><MoreVertical className="w-4 h-4" /></button>
            </div>
          </div>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500" />
            <input value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} placeholder="Search chats…"
              className="w-full bg-dark-700 border border-dark-500 rounded-lg pl-9 pr-3 py-2 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
          </div>
        </div>
        <div className="px-4 py-3 border-b border-dark-600">
          <div className="flex gap-3 overflow-x-auto pb-1">
            {STORIES.map(s => (
              <button key={s.id} className="flex flex-col items-center gap-1 flex-shrink-0">
                <div className={`w-12 h-12 rounded-full flex items-center justify-center text-xl border-2 ${s.viewed ? 'border-dark-500' : 'border-neon-blue'}`}>{s.avatar}</div>
                <span className="text-[10px] text-gray-400 truncate w-14 text-center">{s.user.split(' ')[0]}</span>
              </button>
            ))}
          </div>
        </div>
        <div className="flex border-b border-dark-600">
          {(['chats', 'contacts', 'stories'] as const).map(t => (
            <button key={t} onClick={() => setShowSidebar(t)}
              className={`flex-1 py-2.5 text-xs font-semibold uppercase tracking-wider transition-all ${showSidebar === t ? 'text-neon-blue border-b-2 border-neon-blue' : 'text-gray-500 hover:text-gray-300'}`}>{t}</button>
          ))}
        </div>
        <div className="flex-1 overflow-y-auto">
          {showSidebar === 'chats' && filteredChannels.map(ch => (
            <button key={ch.id} onClick={() => setActiveChannel(ch)}
              className={`w-full flex items-center gap-3 px-4 py-3 hover:bg-dark-700 transition-all text-left ${activeChannel.id === ch.id ? 'bg-dark-700 border-l-2 border-neon-blue' : 'border-l-2 border-transparent'}`}>
              <div className="relative flex-shrink-0">
                <div className="w-10 h-10 rounded-full bg-dark-600 flex items-center justify-center text-lg">{ch.icon}</div>
                {ch.isOnline && <div className="absolute bottom-0 right-0 w-3 h-3 bg-neon-green rounded-full border-2 border-dark-800" />}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium text-white truncate">{ch.name}</span>
                  <span className="text-[10px] text-gray-500">{formatTime(ch.lastTime)}</span>
                </div>
                <div className="flex items-center justify-between mt-0.5">
                  <span className="text-xs text-gray-400 truncate">{ch.lastMessage}</span>
                  <div className="flex items-center gap-1">
                    {ch.isMuted && <span className="text-gray-600">🔇</span>}
                    {ch.isPinned && <Pin className="w-3 h-3 text-gray-500" />}
                    {ch.unread > 0 && <span className="min-w-5 h-5 flex items-center justify-center bg-neon-blue rounded-full text-[10px] font-bold text-white px-1.5">{ch.unread}</span>}
                  </div>
                </div>
              </div>
            </button>
          ))}
          {showSidebar === 'contacts' && CONTACTS.map(c => (
            <button key={c.id} className="w-full flex items-center gap-3 px-4 py-3 hover:bg-dark-700 transition-all text-left">
              <div className="relative flex-shrink-0">
                <div className="w-10 h-10 rounded-full bg-dark-600 flex items-center justify-center text-lg">{c.avatar}</div>
                <div className={`absolute bottom-0 right-0 w-3 h-3 rounded-full border-2 border-dark-800 ${c.status === 'online' ? 'bg-neon-green' : c.status === 'away' ? 'bg-yellow-400' : c.status === 'busy' ? 'bg-red-400' : 'bg-gray-500'}`} />
              </div>
              <div className="flex-1 min-w-0">
                <div className="text-sm font-medium text-white truncate">{c.name}</div>
                <div className="text-xs text-gray-400 truncate">{c.role}</div>
              </div>
            </button>
          ))}
          {showSidebar === 'stories' && STORIES.map(s => (
            <div key={s.id} className="px-4 py-3 hover:bg-dark-700 transition-all">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-dark-600 flex items-center justify-center text-lg">{s.avatar}</div>
                <div className="flex-1">
                  <div className="text-sm font-medium text-white">{s.user}</div>
                  <div className="text-xs text-gray-400">{formatTime(s.timestamp)} ago • {s.type}</div>
                </div>
                <div className={`text-xs ${s.viewed ? 'text-gray-500' : 'text-neon-blue'}`}>{s.viewed ? 'Viewed' : 'New'}</div>
              </div>
            </div>
          ))}
        </div>
      </div>
      <div className="flex-1 flex flex-col bg-dark-900">
        <div className="flex items-center justify-between px-6 py-3 border-b border-dark-600 bg-dark-800">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-dark-600 flex items-center justify-center text-lg">{activeChannel.icon}</div>
            <div>
              <h3 className="text-sm font-semibold text-white">{activeChannel.name}</h3>
              <div className="flex items-center gap-2">
                <span className={`text-[10px] ${activeChannel.isOnline ? 'text-neon-green' : 'text-gray-500'}`}>{activeChannel.isOnline ? 'Online' : 'Last seen recently'}</span>
                {activeChannel.members > 1 && <span className="text-[10px] text-gray-500">• {activeChannel.members} members</span>}
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button className="p-2 rounded hover:bg-dark-700 text-gray-400 hover:text-white"><Phone className="w-4 h-4" /></button>
            <button className="p-2 rounded hover:bg-dark-700 text-gray-400 hover:text-white"><VideoIcon className="w-4 h-4" /></button>
            <button className="p-2 rounded hover:bg-dark-700 text-gray-400 hover:text-white"><Search className="w-4 h-4" /></button>
            <button className="p-2 rounded hover:bg-dark-700 text-gray-400 hover:text-white"><MoreVertical className="w-4 h-4" /></button>
          </div>
        </div>
        <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
          <div className="flex items-center gap-3"><div className="flex-1 h-px bg-dark-600" /><span className="text-[10px] text-gray-500 uppercase">Today</span><div className="flex-1 h-px bg-dark-600" /></div>
          {messages.map(msg => (
            <motion.div key={msg.id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className={`flex ${msg.isOwn ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[70%] ${msg.type === 'system' ? 'w-full' : ''}`}>
                {msg.type === 'system' ? (
                  <div className="bg-dark-700/50 border border-dark-500 rounded-lg px-4 py-2 text-center"><p className="text-xs text-gray-400 font-mono">{msg.content}</p></div>
                ) : (
                  <div className={`rounded-2xl px-4 py-2.5 ${msg.isOwn ? 'bg-cyber-600 rounded-br-sm' : 'bg-dark-700 rounded-bl-sm'}`}>
                    {!msg.isOwn && <div className="flex items-center gap-2 mb-1"><span className="text-sm">{msg.senderAvatar}</span><span className="text-xs font-semibold text-neon-blue">{msg.sender}</span></div>}
                    <p className="text-sm text-white leading-relaxed">{msg.content}</p>
                    <div className="flex items-center justify-between mt-1.5">
                      <span className="text-[10px] text-gray-400">{msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                      <div className="flex items-center gap-1">
                        {msg.starred && <Star className="w-3 h-3 text-yellow-400 fill-yellow-400" />}
                        {msg.isOwn && (msg.status === 'read' ? <CheckCheck className="w-3 h-3 text-neon-blue" /> : msg.status === 'delivered' ? <CheckCheck className="w-3 h-3 text-gray-400" /> : <Check className="w-3 h-3 text-gray-400" />)}
                      </div>
                    </div>
                    {msg.reactions.length > 0 && (
                      <div className="flex gap-1 mt-1.5">
                        {msg.reactions.map((r, i) => (
                          <button key={i} onClick={() => addReaction(msg.id, r.emoji)} className="flex items-center gap-0.5 px-1.5 py-0.5 rounded-full bg-dark-600 hover:bg-dark-500 text-[10px]"><span>{r.emoji}</span><span className="text-gray-400">{r.count}</span></button>
                        ))}
                        <button onClick={() => addReaction(msg.id, '👍')} className="flex items-center px-1.5 py-0.5 rounded-full bg-dark-600 hover:bg-dark-500 text-[10px] text-gray-400">+</button>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </motion.div>
          ))}
          {isTyping && (
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-full bg-dark-600 flex items-center justify-center text-sm">🤖</div>
              <div className="bg-dark-700 rounded-2xl rounded-bl-sm px-4 py-3"><div className="flex gap-1">
                <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" /><div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }} /><div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }} />
              </div></div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>
        <div className="px-6 py-4 border-t border-dark-600 bg-dark-800">
          <div className="flex gap-2 mb-3">
            {STATUS_PRESETS.map(p => (
              <button key={p.text} onClick={() => setNewMessage(`${p.emoji} ${p.text}`)} className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] bg-dark-700 hover:bg-dark-600 border border-dark-500 transition-all ${p.color}`}>
                <span>{p.emoji}</span><span className="hidden sm:inline">{p.text}</span>
              </button>
            ))}
          </div>
          <div className="flex items-center gap-3">
            <button className="p-2 rounded hover:bg-dark-700 text-gray-400 hover:text-white"><Paperclip className="w-5 h-5" /></button>
            <div className="flex-1 relative">
              <input ref={inputRef} value={newMessage} onChange={(e) => setNewMessage(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && sendMessage()} placeholder="Type a message…"
                className="w-full bg-dark-700 border border-dark-500 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
            </div>
            <button className="p-2 rounded hover:bg-dark-700 text-gray-400 hover:text-white"><Smile className="w-5 h-5" /></button>
            <button className="p-2 rounded hover:bg-dark-700 text-gray-400 hover:text-white"><Mic className="w-5 h-5" /></button>
            <button onClick={sendMessage} className="p-2.5 rounded-xl bg-cyber-600 hover:bg-cyber-500 text-white transition-all"><Send className="w-5 h-5" /></button>
          </div>
        </div>
      </div>
    </div>
  );
}
