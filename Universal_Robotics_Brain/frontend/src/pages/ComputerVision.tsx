import { useState } from 'react';
import { motion } from 'framer-motion';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts';
import { Eye, Play, Camera, Scan, Target, Layers } from 'lucide-react';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

const visionPresets = [
  { label: 'Object Detect', task: 'detect', desc: 'YOLOv8 nano — detect objects in camera feed', icon: <Target className="w-4 h-4" /> },
  { label: 'Scene Seg.', task: 'segment', desc: 'SAM — semantic segmentation of entire scene', icon: <Layers className="w-4 h-4" /> },
  { label: 'Face Detect', task: 'face', desc: 'Face detection and counting in frame', icon: <Eye className="w-4 h-4" /> },
  { label: 'Barcode Scan', task: 'barcode', desc: 'Read barcodes and QR codes from image', icon: <Scan className="w-4 h-4" /> },
  { label: 'Depth Est.', task: 'depth', desc: 'MiDaS — monocular depth estimation', icon: <Camera className="w-4 h-4" /> },
  { label: 'Pose Detect', task: 'pose', desc: 'Human pose estimation with keypoints', icon: <Eye className="w-4 h-4" /> },
];

const detectionHistory = Array.from({ length: 20 }, (_, i) => ({
  t: i, objects: Math.floor(2 + Math.random() * 8), confidence: +(0.7 + Math.random() * 0.25).toFixed(2), fps: Math.floor(25 + Math.random() * 10)
}));

export default function ComputerVision() {
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const runVision = async (preset: typeof visionPresets[0]) => {
    setLoading(true);
    try {
      const res = await API.visionAnalyze({ task: preset.task });
      setResult(res);
    } catch (e: any) { setResult({ error: e.message }); }
    setLoading(false);
  };

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">Computer Vision</h1>
        <p className="text-sm text-gray-500 mt-1">YOLO, Florence-2, SAM, MiDaS — real-time visual perception</p>
      </motion.div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
          <Eye className="w-4 h-4 text-neon-blue" /> Vision Tasks
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {visionPresets.map((p) => (
            <button key={p.label} onClick={() => runVision(p)} disabled={loading}
              className="text-left p-4 bg-dark-700 hover:bg-dark-600 border border-dark-500 hover:border-neon-blue/30 rounded-lg transition-all disabled:opacity-50 group">
              <div className="flex items-center gap-2 mb-2">
                <span className="text-neon-blue group-hover:text-neon-green transition-colors">{p.icon}</span>
                <span className="text-sm font-medium text-white">{p.label}</span>
              </div>
              <p className="text-xs text-gray-500">{p.desc}</p>
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Detection Rate</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={detectionHistory.slice(-12)}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="t" tick={{ fontSize: 10, fill: '#6b7280' }} />
              <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="objects" fill="#00d4ff" radius={[4, 4, 0, 0]} name="Objects" />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">FPS & Confidence</h3>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={detectionHistory}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="t" tick={{ fontSize: 10, fill: '#6b7280' }} />
              <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
              <Line type="monotone" dataKey="fps" stroke="#00ff88" strokeWidth={2} dot={false} name="FPS" />
              <Line type="monotone" dataKey="confidence" stroke="#a855f7" strokeWidth={2} dot={false} name="Confidence" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {result && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
            <StatusBadge status={result.status} size="sm" />
            Vision Analysis Result
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <p className="text-xs text-gray-500 mb-2">Model: <span className="text-white font-mono">{result.model}</span></p>
              <p className="text-xs text-gray-500 mb-2">Task: <span className="text-cyber-400">{result.task}</span></p>
              <p className="text-xs text-gray-500">OpenCV: <span className="text-white font-mono">{result.opencv}</span></p>
            </div>
            <div className="space-y-1">
              <p className="text-xs text-gray-500 mb-1">Detections ({result.detections?.length || 0})</p>
              {result.detections?.map((d: any, i: number) => (
                <div key={i} className="flex items-center gap-2 p-2 bg-dark-700 rounded text-xs">
                  <span className="text-neon-green font-mono w-20">{d.object}</span>
                  <div className="flex-1 h-1.5 bg-dark-600 rounded-full"><div className="h-full bg-neon-green rounded-full" style={{ width: `${d.confidence * 100}%` }} /></div>
                  <span className="text-white font-mono w-10 text-right">{(d.confidence * 100).toFixed(0)}%</span>
                </div>
              ))}
            </div>
          </div>
          {result.models_available && (
            <p className="text-[10px] text-gray-500 mt-3">Available models: {result.models_available.join(', ')}</p>
          )}
        </motion.div>
      )}
    </div>
  );
}
