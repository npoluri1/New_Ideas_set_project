import { useState, useEffect, useRef, useMemo } from 'react';
import { motion } from 'framer-motion';
import { Brain, Zap, Activity, Eye, Layers, GitBranch, ArrowRight, Play, Pause, RotateCcw } from 'lucide-react';

interface Neuron {
  id: string;
  layer: number;
  index: number;
  x: number;
  y: number;
  activation: number;
  bias: number;
}

interface Connection {
  from: string;
  to: string;
  weight: number;
  active: boolean;
}

interface Layer {
  name: string;
  neurons: number;
  type: 'input' | 'hidden' | 'output';
}

const LAYERS: Layer[] = [
  { name: 'Input', neurons: 6, type: 'input' },
  { name: 'Hidden 1', neurons: 8, type: 'hidden' },
  { name: 'Hidden 2', neurons: 8, type: 'hidden' },
  { name: 'Hidden 3', neurons: 6, type: 'hidden' },
  { name: 'Output', neurons: 4, type: 'output' },
];

export default function NeuralNetworkViz() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [neurons, setNeurons] = useState<Neuron[]>([]);
  const [connections, setConnections] = useState<Connection[]>([]);
  const [isRunning, setIsRunning] = useState(true);
  const [selectedNeuron, setSelectedNeuron] = useState<Neuron | null>(null);
  const [showWeights, setShowWeights] = useState(true);
  const [showActivations, setShowActivations] = useState(true);
  const [inputValues, setInputValues] = useState<number[]>([0.5, 0.3, 0.8, 0.2, 0.6, 0.4]);
  const [inferenceSpeed, setInferenceSpeed] = useState(1);
  const animRef = useRef<number>(0);
  const timeRef = useRef(0);

  useEffect(() => {
    // Initialize neurons
    const newNeurons: Neuron[] = [];
    const newConnections: Connection[] = [];

    LAYERS.forEach((layer, layerIndex) => {
      const layerWidth = 600;
      const startX = (layerIndex / (LAYERS.length - 1)) * layerWidth + 100;

      for (let i = 0; i < layer.neurons; i++) {
        const y = ((i + 1) / (layer.neurons + 1)) * 400 + 50;
        newNeurons.push({
          id: `${layerIndex}-${i}`,
          layer: layerIndex,
          index: i,
          x: startX,
          y,
          activation: layer.type === 'input' ? inputValues[i] || 0 : Math.random(),
          bias: (Math.random() - 0.5) * 0.5,
        });

        // Connect to previous layer
        if (layerIndex > 0) {
          const prevLayer = LAYERS[layerIndex - 1];
          for (let j = 0; j < prevLayer.neurons; j++) {
            newConnections.push({
              from: `${layerIndex - 1}-${j}`,
              to: `${layerIndex}-${i}`,
              weight: (Math.random() - 0.5) * 2,
              active: Math.random() > 0.3,
            });
          }
        }
      }
    });

    setNeurons(newNeurons);
    setConnections(newConnections);
  }, []);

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

    const animate = () => {
      timeRef.current += 0.02 * inferenceSpeed;
      ctx.clearRect(0, 0, w, h);

      // Scale factor
      const scaleX = w / 800;
      const scaleY = h / 500;

      // Draw connections
      if (showWeights) {
        connections.forEach(conn => {
          const fromNeuron = neurons.find(n => n.id === conn.from);
          const toNeuron = neurons.find(n => n.id === conn.to);
          if (!fromNeuron || !toNeuron) return;

          const fromX = fromNeuron.x * scaleX;
          const fromY = fromNeuron.y * scaleY;
          const toX = toNeuron.x * scaleX;
          const toY = toNeuron.y * scaleY;

          const weight = conn.weight;
          const alpha = Math.abs(weight) * 0.5;
          const color = weight > 0 ? `rgba(0, 255, 136, ${alpha})` : `rgba(255, 0, 110, ${alpha})`;
          const width = Math.abs(weight) * 2;

          ctx.beginPath();
          ctx.moveTo(fromX, fromY);
          ctx.lineTo(toX, toY);
          ctx.strokeStyle = color;
          ctx.lineWidth = width;
          ctx.stroke();

          // Active signal animation
          if (conn.active && isRunning) {
            const progress = (timeRef.current * 2) % 1;
            const signalX = fromX + (toX - fromX) * progress;
            const signalY = fromY + (toY - fromY) * progress;
            ctx.beginPath();
            ctx.arc(signalX, signalY, 2, 0, Math.PI * 2);
            ctx.fillStyle = '#00d4ff';
            ctx.fill();
          }
        });
      }

      // Draw neurons
      neurons.forEach(neuron => {
        const x = neuron.x * scaleX;
        const y = neuron.y * scaleY;
        const radius = 12;

        // Neuron body
        const gradient = ctx.createRadialGradient(x, y, 0, x, y, radius);
        const activation = neuron.activation;
        const color = neuron.layer === 0 ? `rgba(0, 212, 255, ${0.3 + activation * 0.7})` :
          neuron.layer === LAYERS.length - 1 ? `rgba(255, 0, 110, ${0.3 + activation * 0.7})` :
            `rgba(168, 85, 247, ${0.3 + activation * 0.7})`;

        gradient.addColorStop(0, color);
        gradient.addColorStop(1, 'rgba(0, 0, 0, 0.1)');

        ctx.beginPath();
        ctx.arc(x, y, radius, 0, Math.PI * 2);
        ctx.fillStyle = gradient;
        ctx.fill();

        // Activation ring
        if (showActivations) {
          ctx.beginPath();
          ctx.arc(x, y, radius + 2, -Math.PI / 2, -Math.PI / 2 + activation * Math.PI * 2);
          ctx.strokeStyle = color;
          ctx.lineWidth = 2;
          ctx.stroke();
        }

        // Selected indicator
        if (selectedNeuron?.id === neuron.id) {
          ctx.beginPath();
          ctx.arc(x, y, radius + 5, 0, Math.PI * 2);
          ctx.strokeStyle = '#00d4ff';
          ctx.lineWidth = 2;
          ctx.setLineDash([3, 3]);
          ctx.stroke();
          ctx.setLineDash([]);
        }
      });

      // Draw layer labels
      LAYERS.forEach((layer, i) => {
        const x = (i / (LAYERS.length - 1)) * 600 * scaleX + 100 * scaleX;
        ctx.fillStyle = '#6b7280';
        ctx.font = '10px JetBrains Mono';
        ctx.textAlign = 'center';
        ctx.fillText(layer.name, x, h - 20);
      });

      // Draw signal flow
      if (isRunning) {
        const signalY = 25 * scaleY;
        const signalProgress = (timeRef.current * 0.5) % 1;
        const signalX = 100 * scaleX + signalProgress * 600 * scaleX;

        ctx.beginPath();
        ctx.arc(signalX, signalY, 4, 0, Math.PI * 2);
        ctx.fillStyle = '#00ff88';
        ctx.fill();

        ctx.beginPath();
        ctx.moveTo(100 * scaleX, signalY);
        ctx.lineTo(700 * scaleX, signalY);
        ctx.strokeStyle = 'rgba(0, 255, 136, 0.2)';
        ctx.lineWidth = 1;
        ctx.stroke();
      }

      animRef.current = requestAnimationFrame(animate);
    };

    animate();
    return () => cancelAnimationFrame(animRef.current);
  }, [neurons, connections, showWeights, showActivations, isRunning, selectedNeuron, inferenceSpeed]);

  // Forward pass simulation
  useEffect(() => {
    if (!isRunning) return;

    const interval = setInterval(() => {
      setNeurons(prev => {
        const newNeurons = [...prev];

        // Input layer
        for (let i = 0; i < LAYERS[0].neurons; i++) {
          const idx = newNeurons.findIndex(n => n.layer === 0 && n.index === i);
          if (idx >= 0) {
            newNeurons[idx] = {
              ...newNeurons[idx],
              activation: inputValues[i] + Math.sin(timeRef.current + i) * 0.1,
            };
          }
        }

        // Hidden and output layers
        for (let l = 1; l < LAYERS.length; l++) {
          for (let i = 0; i < LAYERS[l].neurons; i++) {
            const idx = newNeurons.findIndex(n => n.layer === l && n.index === i);
            if (idx >= 0) {
              const prevLayerNeurons = newNeurons.filter(n => n.layer === l - 1);
              const weightedSum = prevLayerNeurons.reduce((sum, n) => {
                const conn = connections.find(c => c.from === n.id && c.to === newNeurons[idx].id);
                return sum + n.activation * (conn?.weight || 0);
              }, 0);
              const activation = 1 / (1 + Math.exp(-(weightedSum + newNeurons[idx].bias)));
              newNeurons[idx] = { ...newNeurons[idx], activation };
            }
          }
        }

        return newNeurons;
      });
    }, 1000 / inferenceSpeed);

    return () => clearInterval(interval);
  }, [isRunning, inputValues, connections, inferenceSpeed]);

  const handleCanvasClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const scaleX = canvas.offsetWidth / 800;
    const scaleY = canvas.offsetHeight / 500;

    // Find clicked neuron
    const clickedNeuron = neurons.find(n => {
      const nx = n.x * scaleX;
      const ny = n.y * scaleY;
      return Math.hypot(x - nx, y - ny) < 15;
    });

    setSelectedNeuron(clickedNeuron || null);
  };

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">Neural Network Visualization</h1>
        <p className="text-sm text-gray-500 mt-1">Real-time AI model inference and decision pathways</p>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        {/* Main Canvas */}
        <div className="lg:col-span-3 glass-panel p-4 rounded-lg">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Brain className="w-4 h-4 text-neon-purple" /> Network Architecture
            </h3>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setIsRunning(!isRunning)}
                className={`p-1.5 rounded ${isRunning ? 'bg-neon-green/20 text-neon-green' : 'bg-red-500/20 text-red-400'}`}
              >
                {isRunning ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
              </button>
              <button
                onClick={() => setShowWeights(!showWeights)}
                className={`p-1.5 rounded ${showWeights ? 'bg-neon-blue/20 text-neon-blue' : 'bg-dark-700 text-gray-400'}`}
              >
                <GitBranch className="w-3 h-3" />
              </button>
              <button
                onClick={() => setShowActivations(!showActivations)}
                className={`p-1.5 rounded ${showActivations ? 'bg-neon-purple/20 text-neon-purple' : 'bg-dark-700 text-gray-400'}`}
              >
                <Zap className="w-3 h-3" />
              </button>
            </div>
          </div>
          <canvas
            ref={canvasRef}
            className="w-full h-[500px] bg-dark-900 rounded-lg cursor-crosshair"
            onClick={handleCanvasClick}
          />
        </div>

        {/* Right Panel */}
        <div className="space-y-4">
          {/* Input Controls */}
          <div className="glass-panel p-4 rounded-lg">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Activity className="w-4 h-4 text-neon-blue" /> Input Values
            </h3>
            <div className="space-y-3">
              {inputValues.map((value, i) => (
                <div key={i} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-gray-500">Input {i + 1}</span>
                    <span className="text-white font-mono">{value.toFixed(2)}</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={1}
                    step={0.01}
                    value={value}
                    onChange={(e) => {
                      const newValues = [...inputValues];
                      newValues[i] = parseFloat(e.target.value);
                      setInputValues(newValues);
                    }}
                    className="w-full h-1 bg-dark-600 rounded-full appearance-none cursor-pointer"
                  />
                </div>
              ))}
            </div>
          </div>

          {/* Inference Speed */}
          <div className="glass-panel p-4 rounded-lg">
            <h3 className="text-sm font-semibold text-white mb-3">Inference Speed</h3>
            <div className="flex items-center gap-3">
              <input
                type="range"
                min={0.1}
                max={3}
                step={0.1}
                value={inferenceSpeed}
                onChange={(e) => setInferenceSpeed(parseFloat(e.target.value))}
                className="flex-1 h-1 bg-dark-600 rounded-full appearance-none cursor-pointer"
              />
              <span className="text-xs font-mono text-white">{inferenceSpeed.toFixed(1)}x</span>
            </div>
          </div>

          {/* Selected Neuron Info */}
          {selectedNeuron && (
            <div className="glass-panel p-4 rounded-lg">
              <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                <Eye className="w-4 h-4 text-neon-orange" /> Neuron Details
              </h3>
              <div className="space-y-2 text-xs">
                <div className="flex justify-between">
                  <span className="text-gray-500">ID</span>
                  <span className="text-white font-mono">{selectedNeuron.id}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Layer</span>
                  <span className="text-white">{LAYERS[selectedNeuron.layer].name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Activation</span>
                  <span className="text-neon-green font-mono">{selectedNeuron.activation.toFixed(4)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Bias</span>
                  <span className="text-white font-mono">{selectedNeuron.bias.toFixed(4)}</span>
                </div>
              </div>
            </div>
          )}

          {/* Network Stats */}
          <div className="glass-panel p-4 rounded-lg">
            <h3 className="text-sm font-semibold text-white mb-3">Network Stats</h3>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between">
                <span className="text-gray-500">Total Neurons</span>
                <span className="text-white">{neurons.length}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Total Connections</span>
                <span className="text-white">{connections.length}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Active Connections</span>
                <span className="text-neon-green">{connections.filter(c => c.active).length}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Avg Activation</span>
                <span className="text-white">
                  {(neurons.reduce((s, n) => s + n.activation, 0) / neurons.length).toFixed(3)}
                </span>
              </div>
            </div>
          </div>

          {/* Legend */}
          <div className="glass-panel p-4 rounded-lg">
            <h3 className="text-sm font-semibold text-white mb-3">Legend</h3>
            <div className="space-y-2 text-xs">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-neon-blue" />
                <span className="text-gray-400">Input Layer</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-neon-purple" />
                <span className="text-gray-400">Hidden Layers</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-neon-pink" />
                <span className="text-gray-400">Output Layer</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded bg-neon-green" />
                <span className="text-gray-400">Positive Weight</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded bg-neon-pink" />
                <span className="text-gray-400">Negative Weight</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
