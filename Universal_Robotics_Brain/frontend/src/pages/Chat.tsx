import { useState, useRef, useEffect } from 'react';
import { motion } from 'framer-motion';
import { MessageSquare, Send, RotateCcw, Zap, Brain, Cpu } from 'lucide-react';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  model?: string;
  provider?: string;
  effort?: string;
  timestamp: Date;
}

export default function Chat() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'welcome',
      role: 'assistant',
      content: 'Welcome to Universal Robotics Brain AI Chat. I can help with robotics control, motion planning, perception, task decomposition, swarm coordination, and more. Ask me anything!',
      model: 'Phi-3 Mini',
      provider: 'free',
      timestamp: new Date(),
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [effort, setEffort] = useState('high');
  const [mode, setMode] = useState<'llm' | 'claude' | 'agent'>('llm');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const send = async () => {
    if (!input.trim() || loading) return;
    const userMsg: ChatMessage = { id: Date.now().toString(), role: 'user', content: input, timestamp: new Date() };
    setMessages(prev => [...prev, userMsg]);
    const query = input;
    setInput('');
    setLoading(true);

    try {
      let res: any;
      if (mode === 'claude') {
        res = await API.claudeComplete({ prompt: query, effort });
      } else if (mode === 'agent') {
        res = await API.executeAgent({ task: query, effort });
      } else {
        res = await API.llmComplete({ prompt: query, effort });
      }

      const assistantMsg: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: res.completion || res.output || res.orchestrator_output || JSON.stringify(res, null, 2),
        model: res.model,
        provider: res.provider,
        effort: res.effort,
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, assistantMsg]);
    } catch (e: any) {
      setMessages(prev => [...prev, {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `Error: ${e.message}`,
        timestamp: new Date(),
      }]);
    }
    setLoading(false);
  };

  return (
    <div className="space-y-4 h-[calc(100vh-8rem)] flex flex-col">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">LLM Chat</h1>
          <p className="text-sm text-gray-500 mt-1">Chat with Claude Opus 4.8, Phi-3, or AI Agents</p>
        </div>
        <div className="flex gap-2">
          {[
            { key: 'llm' as const, label: 'LLM', icon: <Cpu className="w-3.5 h-3.5" /> },
            { key: 'claude' as const, label: 'Claude', icon: <Brain className="w-3.5 h-3.5" /> },
            { key: 'agent' as const, label: 'Agent', icon: <Zap className="w-3.5 h-3.5" /> },
          ].map((m) => (
            <button key={m.key} onClick={() => setMode(m.key)} className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${mode === m.key ? 'bg-cyber-600 text-white' : 'bg-dark-700 text-gray-400 hover:text-white'}`}>
              {m.icon}{m.label}
            </button>
          ))}
        </div>
      </motion.div>

      <div className="flex-1 overflow-y-auto glass-panel p-4 space-y-4">
        {messages.map((msg) => (
          <motion.div key={msg.id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[80%] rounded-xl p-4 ${msg.role === 'user' ? 'bg-cyber-600/20 border border-cyber-500/30' : 'bg-dark-700 border border-dark-500'}`}>
              <p className="text-sm text-gray-200 whitespace-pre-wrap">{msg.content}</p>
              {msg.model && (
                <div className="flex items-center gap-2 mt-2 pt-2 border-t border-dark-500">
                  <span className="text-[10px] font-mono text-gray-500">{msg.model}</span>
                  {msg.provider && <StatusBadge status={msg.provider} size="sm" />}
                  {msg.effort && <span className="text-[10px] font-mono text-gray-500">effort: {msg.effort}</span>}
                  <span className="text-[10px] font-mono text-gray-500 ml-auto">{msg.timestamp.toLocaleTimeString()}</span>
                </div>
              )}
            </div>
          </motion.div>
        ))}
        {loading && (
          <div className="flex justify-start">
            <div className="bg-dark-700 border border-dark-500 rounded-xl p-4">
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 rounded-full bg-neon-green animate-pulse" />
                <span className="text-xs text-gray-400">Thinking...</span>
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="glass-panel p-3">
        <div className="flex gap-2 items-center">
          <select value={effort} onChange={(e) => setEffort(e.target.value)} className="bg-dark-700 border border-dark-500 rounded-lg px-2 py-2 text-xs text-white">
            {['low', 'medium', 'high', 'xhigh', 'max'].map(e => <option key={e} value={e}>{e}</option>)}
          </select>
          <input value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && send()} placeholder="Type your message..." className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-4 py-2.5 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" disabled={loading} />
          <button onClick={send} disabled={loading || !input.trim()} className="p-2.5 bg-cyber-600 hover:bg-cyber-500 rounded-lg text-white disabled:opacity-50 transition-colors">
            <Send className="w-4 h-4" />
          </button>
          <button onClick={() => { setMessages([messages[0]]); }} className="p-2.5 bg-dark-700 hover:bg-dark-600 rounded-lg text-gray-400 transition-colors">
            <RotateCcw className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
