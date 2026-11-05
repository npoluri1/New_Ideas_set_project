import { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Database, Brain, Search, Plus, Trash2 } from 'lucide-react';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

interface KGNode { id: string; label: string; x: number; y: number; type: string; }
interface KGEdge { from: string; to: string; label: string; }

export default function KnowledgeGraph() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [nodes, setNodes] = useState<KGNode[]>([]);
  const [edges, setEdges] = useState<KGEdge[]>([]);
  const [query, setQuery] = useState('');
  const [kgResult, setKgResult] = useState<any>(null);
  const [memoryQuery, setMemoryQuery] = useState('');
  const [memoryResult, setMemoryResult] = useState<any>(null);
  const [memoryContent, setMemoryContent] = useState('');
  const [memoryType, setMemoryType] = useState('episodic');
  const [memStoreResult, setMemStoreResult] = useState<any>(null);
  const [vectorQuery, setVectorQuery] = useState('');
  const [vectorResult, setVectorResult] = useState<any>(null);
  const [ragQuery, setRagQuery] = useState('');
  const [ragResult, setRagResult] = useState<any>(null);

  useEffect(() => {
    const baseNodes: KGNode[] = [
      { id: 'universe', label: 'Universe', x: 400, y: 200, type: 'root' },
      { id: 'ai', label: 'AI', x: 250, y: 120, type: 'concept' },
      { id: 'ml', label: 'ML', x: 150, y: 200, type: 'concept' },
      { id: 'robotics', label: 'Robotics', x: 550, y: 120, type: 'domain' },
      { id: 'nlp', label: 'NLP', x: 150, y: 300, type: 'concept' },
      { id: 'vision', label: 'Computer Vision', x: 300, y: 320, type: 'concept' },
      { id: 'deep_learning', label: 'Deep Learning', x: 100, y: 140, type: 'concept' },
      { id: 'rl', label: 'Reinforcement Learning', x: 200, y: 50, type: 'concept' },
      { id: 'swarm', label: 'Swarm Intelligence', x: 550, y: 280, type: 'domain' },
      { id: 'quantum', label: 'Quantum Computing', x: 650, y: 200, type: 'tech' },
      { id: 'knowledge_graph', label: 'Knowledge Graph', x: 500, y: 350, type: 'tech' },
      { id: 'rag', label: 'RAG', x: 350, y: 80, type: 'tech' },
    ];
    const baseEdges: KGEdge[] = [
      { from: 'universe', to: 'ai', label: 'contains' },
      { from: 'universe', to: 'robotics', label: 'contains' },
      { from: 'ai', to: 'ml', label: 'subset' },
      { from: 'ml', to: 'deep_learning', label: 'uses' },
      { from: 'ml', to: 'rl', label: 'includes' },
      { from: 'ai', to: 'nlp', label: 'includes' },
      { from: 'ai', to: 'vision', label: 'includes' },
      { from: 'robotics', to: 'swarm', label: 'uses' },
      { from: 'robotics', to: 'quantum', label: 'explores' },
      { from: 'knowledge_graph', to: 'rag', label: 'enables' },
      { from: 'ai', to: 'knowledge_graph', label: 'uses' },
      { from: 'vision', to: 'robotics', label: 'applied_in' },
    ];
    setNodes(baseNodes);
    setEdges(baseEdges);
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || nodes.length === 0) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    canvas.width = canvas.offsetWidth * 2;
    canvas.height = canvas.offsetHeight * 2;
    ctx.scale(2, 2);
    const w = canvas.offsetWidth;
    const h = canvas.offsetHeight;

    let time = 0;
    const animate = () => {
      time += 0.01;
      ctx.clearRect(0, 0, w, h);

      edges.forEach((e) => {
        const from = nodes.find(n => n.id === e.from);
        const to = nodes.find(n => n.id === e.to);
        if (!from || !to) return;
        ctx.beginPath();
        ctx.moveTo(from.x, from.y);
        ctx.lineTo(to.x, to.y);
        ctx.strokeStyle = 'rgba(0, 212, 255, 0.2)';
        ctx.lineWidth = 1;
        ctx.stroke();

        const mx = (from.x + to.x) / 2;
        const my = (from.y + to.y) / 2;
        ctx.fillStyle = 'rgba(156, 163, 175, 0.5)';
        ctx.font = '8px Inter';
        ctx.fillText(e.label, mx - 15, my - 5);
      });

      nodes.forEach((n) => {
        const pulse = Math.sin(time * 2 + nodes.indexOf(n)) * 2;
        const r = n.type === 'root' ? 20 : n.type === 'domain' ? 16 : 12;

        ctx.beginPath();
        ctx.arc(n.x, n.y, r + pulse, 0, Math.PI * 2);
        const color = n.type === 'root' ? '#a855f7' : n.type === 'domain' ? '#00ff88' : n.type === 'tech' ? '#ff8800' : '#00d4ff';
        ctx.fillStyle = color + '30';
        ctx.fill();
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.5;
        ctx.stroke();

        ctx.fillStyle = '#e2e8f0';
        ctx.font = n.type === 'root' ? 'bold 11px Inter' : '10px Inter';
        ctx.textAlign = 'center';
        ctx.fillText(n.label, n.x, n.y + r + 14);
        ctx.textAlign = 'start';
      });

      requestAnimationFrame(animate);
    };
    const id = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(id);
  }, [nodes, edges]);

  const queryKG = async () => {
    if (!query.trim()) return;
    try {
      const res: any = await API.knowledgeGraph(query);
      setKgResult(res);
      if (res.relationships) {
        const newNodes = res.relationships.map((r: any, i: number) => ({
          id: r.target, label: r.target, x: 300 + Math.cos(i) * 150, y: 200 + Math.sin(i) * 150, type: 'concept'
        }));
        setNodes(prev => [...prev, ...newNodes.filter((n: KGNode) => !prev.find(p => p.id === n.id))]);
        setEdges(prev => [...prev, ...res.relationships.map((r: any) => ({ from: r.source, to: r.target, label: r.relation }))]);
      }
    } catch (e: any) { setKgResult({ error: e.message }); }
  };

  const recallMemory = async () => {
    if (!memoryQuery.trim()) return;
    try {
      const res = await API.memoryRecall(memoryQuery);
      setMemoryResult(res);
    } catch (e: any) { setMemoryResult({ error: e.message }); }
  };

  const storeMemory = async () => {
    if (!memoryContent.trim()) return;
    try {
      const res = await API.memoryStore({ content: memoryContent, memory_type: memoryType, importance: 0.7 });
      setMemStoreResult(res);
      setMemoryContent('');
    } catch (e: any) { setMemStoreResult({ error: e.message }); }
  };

  const queryVector = async () => {
    if (!vectorQuery.trim()) return;
    try {
      const res = await API.vectorQuery({ query: vectorQuery, top_k: 5 });
      setVectorResult(res);
    } catch (e: any) { setVectorResult({ error: e.message }); }
  };

  const queryRAG = async () => {
    if (!ragQuery.trim()) return;
    try {
      const res = await API.ragQuery({ query: ragQuery });
      setRagResult(res);
    } catch (e: any) { setRagResult({ error: e.message }); }
  };

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">Knowledge Graph & Memory</h1>
        <p className="text-sm text-gray-500 mt-1">Vector DB, RAG, episodic/semantic/procedural memory</p>
      </motion.div>

      <div className="glass-panel p-5">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Brain className="w-4 h-4 text-neon-purple" /> Knowledge Graph Visualization
          </h3>
          <div className="flex gap-2">
            <input value={query} onChange={(e) => setQuery(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && queryKG()} placeholder="Query graph..." className="bg-dark-700 border border-dark-500 rounded-lg px-3 py-1.5 text-xs text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none w-48" />
            <button onClick={queryKG} className="px-3 py-1.5 bg-cyber-600 hover:bg-cyber-500 rounded-lg text-xs text-white">
              <Search className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
        <canvas ref={canvasRef} className="w-full h-[350px] bg-dark-900 rounded-lg" />
        {kgResult && (
          <div className="mt-3 p-3 bg-dark-700 rounded-lg">
            <p className="text-xs text-gray-400 font-mono">Nodes: {kgResult.graph_stats?.nodes || kgResult.nodes_found} | Edges: {kgResult.graph_stats?.edges || 'N/A'}</p>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <Database className="w-4 h-4 text-neon-blue" /> Long-Term Memory
          </h3>
          <div className="space-y-3">
            <div className="flex gap-2">
              <select value={memoryType} onChange={(e) => setMemoryType(e.target.value)} className="bg-dark-700 border border-dark-500 rounded-lg px-2 py-1.5 text-xs text-white">
                {['episodic', 'semantic', 'procedural'].map(t => <option key={t} value={t}>{t}</option>)}
              </select>
              <input value={memoryContent} onChange={(e) => setMemoryContent(e.target.value)} placeholder="Store a memory..." className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-3 py-1.5 text-xs text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
              <button onClick={storeMemory} className="px-3 py-1.5 bg-neon-green/20 text-neon-green border border-neon-green/30 rounded-lg text-xs hover:bg-neon-green/30">
                <Plus className="w-3.5 h-3.5" />
              </button>
            </div>
            {memStoreResult && <StatusBadge status={memStoreResult.status} size="sm" />}

            <div className="border-t border-dark-500 pt-3">
              <p className="text-xs text-gray-500 mb-2">Recall Memory</p>
              <div className="flex gap-2">
                <input value={memoryQuery} onChange={(e) => setMemoryQuery(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && recallMemory()} placeholder="Search memories..." className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-3 py-1.5 text-xs text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
                <button onClick={recallMemory} className="px-3 py-1.5 bg-cyber-600 rounded-lg text-xs text-white">Recall</button>
              </div>
            </div>

            {memoryResult?.recalled && (
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {memoryResult.recalled.map((m: any) => (
                  <div key={m.id} className="p-2 bg-dark-700 rounded border border-dark-500">
                    <div className="flex items-center gap-2 mb-1">
                      <StatusBadge status={m.type} size="sm" />
                      <span className="text-[10px] text-gray-500 font-mono">sim: {m.similarity}</span>
                    </div>
                    <p className="text-xs text-gray-300">{m.content}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <Search className="w-4 h-4 text-neon-orange" /> Vector DB & RAG
          </h3>
          <div className="space-y-4">
            <div>
              <p className="text-xs text-gray-500 mb-2">Vector Search (all-MiniLM-L6-v2)</p>
              <div className="flex gap-2">
                <input value={vectorQuery} onChange={(e) => setVectorQuery(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && queryVector()} placeholder="Semantic search..." className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-3 py-1.5 text-xs text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
                <button onClick={queryVector} className="px-3 py-1.5 bg-cyber-600 rounded-lg text-xs text-white">Search</button>
              </div>
              {vectorResult?.results && (
                <div className="mt-2 space-y-1 max-h-32 overflow-y-auto">
                  {vectorResult.results.map((r: any) => (
                    <div key={r.id} className="flex items-center gap-2 text-[10px] font-mono p-1.5 bg-dark-700 rounded">
                      <span className="text-cyber-400">{r.id}</span>
                      <span className="text-gray-500">score: {r.score}</span>
                      <span className="text-gray-400 truncate">{r.content}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="border-t border-dark-500 pt-3">
              <p className="text-xs text-gray-500 mb-2">RAG Pipeline</p>
              <div className="flex gap-2">
                <input value={ragQuery} onChange={(e) => setRagQuery(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && queryRAG()} placeholder="RAG query..." className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-3 py-1.5 text-xs text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
                <button onClick={queryRAG} className="px-3 py-1.5 bg-neon-purple/20 text-neon-purple border border-neon-purple/30 rounded-lg text-xs hover:bg-neon-purple/30">RAG</button>
              </div>
              {ragResult && (
                <div className="mt-2 p-3 bg-dark-700 rounded border border-dark-500">
                  <div className="flex items-center gap-2 mb-2">
                    <StatusBadge status={ragResult.status} size="sm" />
                    <span className="text-[10px] text-gray-500 font-mono">Model: {ragResult.model}</span>
                  </div>
                  <p className="text-xs text-gray-300 whitespace-pre-wrap">{ragResult.generated_answer}</p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
