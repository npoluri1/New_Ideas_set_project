import { useState, useRef, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Zap, Play } from 'lucide-react';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

export default function QuantumComputing() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [algorithm, setAlgorithm] = useState('qaoa');
  const [qubits, setQubits] = useState(8);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    canvas.width = canvas.offsetWidth * 2;
    canvas.height = canvas.offsetHeight * 2;
    ctx.scale(2, 2);
    const w = canvas.offsetWidth;
    const h = canvas.offsetHeight;
    let time = 0;

    const animate = () => {
      time += 0.02;
      ctx.clearRect(0, 0, w, h);

      const cx = w / 2;
      const cy = h / 2;

      // Quantum circuit visualization
      const numQubits = qubits;
      const lineSpacing = Math.min(30, (h - 60) / numQubits);
      const startY = cy - (numQubits * lineSpacing) / 2;
      const gateWidth = Math.min(40, (w - 80) / 12);

      // Qubit lines
      for (let i = 0; i < numQubits; i++) {
        const y = startY + i * lineSpacing;
        ctx.beginPath();
        ctx.moveTo(40, y);
        ctx.lineTo(w - 40, y);
        ctx.strokeStyle = 'rgba(0, 212, 255, 0.3)';
        ctx.lineWidth = 1;
        ctx.stroke();

        ctx.fillStyle = '#6b7280';
        ctx.font = '9px JetBrains Mono';
        ctx.fillText(`|q${i}⟩`, 10, y + 3);
      }

      // Gates
      const gates = ['H', 'X', 'CNOT', 'Rz', 'H', 'T', 'CNOT', 'S', 'H', 'Ry', 'X', 'H'];
      const gateColors: Record<string, string> = {
        'H': '#00d4ff', 'X': '#ff006e', 'CNOT': '#a855f7',
        'Rz': '#00ff88', 'T': '#ff8800', 'S': '#fbbf24', 'Ry': '#34d399'
      };

      for (let g = 0; g < Math.min(12, Math.floor((w - 80) / gateWidth)); g++) {
        const x = 60 + g * gateWidth;
        const targetQubit = g % numQubits;
        const y = startY + targetQubit * lineSpacing;
        const gate = gates[g % gates.length];

        if (gate === 'CNOT') {
          const controlQubit = (targetQubit + 1) % numQubits;
          const cy2 = startY + controlQubit * lineSpacing;
          ctx.beginPath();
          ctx.moveTo(x, y);
          ctx.lineTo(x, cy2);
          ctx.strokeStyle = gateColors['CNOT'];
          ctx.lineWidth = 1.5;
          ctx.stroke();
          ctx.beginPath();
          ctx.arc(x, cy2, 3, 0, Math.PI * 2);
          ctx.fillStyle = gateColors['CNOT'];
          ctx.fill();
          ctx.beginPath();
          ctx.arc(x, y, 6, 0, Math.PI * 2);
          ctx.strokeStyle = gateColors['CNOT'];
          ctx.lineWidth = 1.5;
          ctx.stroke();
          ctx.beginPath();
          ctx.moveTo(x - 6, y); ctx.lineTo(x + 6, y);
          ctx.moveTo(x, y - 6); ctx.lineTo(x, y + 6);
          ctx.stroke();
        } else {
          const pulse = Math.sin(time * 3 + g) * 0.2 + 0.8;
          ctx.fillStyle = (gateColors[gate] || '#00d4ff') + '30';
          ctx.strokeStyle = gateColors[gate] || '#00d4ff';
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.roundRect(x - 10, y - 10, 20, 20, 3);
          ctx.fill();
          ctx.stroke();
          ctx.fillStyle = gateColors[gate] || '#00d4ff';
          ctx.font = 'bold 9px JetBrains Mono';
          ctx.textAlign = 'center';
          ctx.globalAlpha = pulse;
          ctx.fillText(gate, x, y + 3);
          ctx.globalAlpha = 1;
          ctx.textAlign = 'start';
        }
      }

      // Measurement symbols
      for (let i = 0; i < numQubits; i++) {
        const y = startY + i * lineSpacing;
        const x = w - 55;
        ctx.strokeStyle = '#ff8800';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.roundRect(x - 8, y - 8, 16, 16, 2);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(x, y + 2, 4, Math.PI, 0);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(x, y + 2);
        ctx.lineTo(x + 3, y - 5);
        ctx.stroke();
      }

      // Title
      ctx.fillStyle = '#9ca3af';
      ctx.font = '10px JetBrains Mono';
      ctx.fillText(`Quantum Circuit — ${algorithm.toUpperCase()} — ${qubits} qubits`, 10, h - 10);

      requestAnimationFrame(animate);
    };
    const id = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(id);
  }, [algorithm, qubits]);

  const compute = async () => {
    setLoading(true);
    try {
      const res = await API.quantumCompute({ problem_type: 'optimization', qubits, algorithm });
      setResult(res);
    } catch (e: any) { setResult({ error: e.message }); }
    setLoading(false);
  };

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">Quantum Computing</h1>
        <p className="text-sm text-gray-500 mt-1">Qiskit-style circuit simulation with QAOA, Grover, VQE</p>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 glass-panel p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Zap className="w-4 h-4 text-neon-orange" /> Quantum Circuit
            </h3>
            <div className="flex gap-2 items-center">
              <select value={algorithm} onChange={(e) => setAlgorithm(e.target.value)} className="bg-dark-700 border border-dark-500 rounded-lg px-2 py-1 text-xs text-white">
                {['qaoa', 'grover', 'vqe', 'shor', 'qpe'].map(a => <option key={a} value={a}>{a.toUpperCase()}</option>)}
              </select>
              <select value={qubits} onChange={(e) => setQubits(Number(e.target.value))} className="bg-dark-700 border border-dark-500 rounded-lg px-2 py-1 text-xs text-white">
                {[4, 8, 12, 16, 24, 32].map(q => <option key={q} value={q}>{q} qubits</option>)}
              </select>
              <button onClick={compute} disabled={loading} className="p-1.5 bg-neon-orange/20 text-neon-orange border border-neon-orange/30 rounded-lg disabled:opacity-50">
                <Play className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
          <canvas ref={canvasRef} className="w-full h-[350px] bg-dark-900 rounded-lg" />
        </div>

        <div className="space-y-4">
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3">Circuit Info</h3>
            <div className="space-y-2">
              {[
                { label: 'Algorithm', value: algorithm.toUpperCase() },
                { label: 'Qubits', value: qubits.toString() },
                { label: 'Depth', value: `${Math.floor(qubits * 3.5)}` },
                { label: 'Gates', value: `${Math.floor(qubits * 8)}` },
                { label: 'Shots', value: '1024' },
                { label: 'Simulator', value: 'qasm_simulator' },
              ].map((s) => (
                <div key={s.label} className="flex justify-between text-xs">
                  <span className="text-gray-500">{s.label}</span>
                  <span className="font-mono text-white">{s.value}</span>
                </div>
              ))}
            </div>
          </div>

          {result && (
            <div className="glass-panel p-5">
              <h3 className="text-sm font-semibold text-white mb-3">Measurement Results</h3>
              <div className="space-y-2">
                {Object.entries(result.measurements || {}).map(([state, prob]: [string, any]) => (
                  <div key={state} className="flex items-center gap-2">
                    <span className="text-xs font-mono text-gray-400 w-16">{state}</span>
                    <div className="flex-1 h-3 bg-dark-600 rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-neon-orange to-neon-pink rounded-full transition-all" style={{ width: `${prob}%` }} />
                    </div>
                    <span className="text-xs font-mono text-white w-12 text-right">{prob}%</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
