import { useState } from 'react';
import { motion } from 'framer-motion';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts';
import { Wifi, Radio, Play, RotateCcw, Cpu, Battery, Thermometer, Signal } from 'lucide-react';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

const iotPresets = [
  { label: 'Temp Sensor', device: 'temperature_sensor', action: 'read', icon: <Thermometer className="w-4 h-4" /> },
  { label: 'Motion Detect', device: 'motion_detector', action: 'activate', icon: <Radio className="w-4 h-4" /> },
  { label: 'Camera Stream', device: 'ip_camera', action: 'stream', icon: <Wifi className="w-4 h-4" /> },
  { label: 'Door Lock', device: 'smart_lock', action: 'unlock', icon: <Battery className="w-4 h-4" /> },
  { label: 'Humidity', device: 'humidity_sensor', action: 'read', icon: <Thermometer className="w-4 h-4" /> },
  { label: 'Gateway Hub', device: 'iot_gateway', action: 'status', icon: <Signal className="w-4 h-4" /> },
];

const edgePresets = [
  { label: 'Tiny LLM', device: 'edge-npu-01', model: 'tiny_llm', desc: '250ms latency, INT8 quantized' },
  { label: 'Object Detect', device: 'edge-gpu-01', model: 'yolov8_nano', desc: '45ms latency, 30 FPS' },
  { label: 'Voice Assist', device: 'edge-cpu-01', model: 'whisper_tiny', desc: '200ms latency, streaming' },
  { label: 'Anomaly Det.', device: 'edge-npu-02', model: 'anomaly_cnn', desc: '15ms latency, real-time' },
];

const telemetryData = Array.from({ length: 30 }, (_, i) => ({
  t: i,
  temperature: 22 + Math.sin(i * 0.3) * 3 + Math.random() * 0.5,
  humidity: 55 + Math.sin(i * 0.2) * 10 + Math.random() * 2,
  battery: Math.max(10, 85 - i * 0.8 + Math.random() * 5),
  signal: 70 + Math.sin(i * 0.4) * 15 + Math.random() * 5,
}));

const deviceList = [
  { id: 'iot-001', name: 'Temp Sensor A1', type: 'temperature_sensor', status: 'active', battery: 92, signal: 85 },
  { id: 'iot-002', name: 'Motion Det. B3', type: 'motion_detector', status: 'active', battery: 78, signal: 90 },
  { id: 'iot-003', name: 'Camera Cam-07', type: 'ip_camera', status: 'active', battery: 0, signal: 72 },
  { id: 'iot-004', name: 'Humidity S. C2', type: 'humidity_sensor', status: 'idle', battery: 45, signal: 65 },
  { id: 'iot-005', name: 'Smart Lock D1', type: 'smart_lock', status: 'active', battery: 88, signal: 95 },
  { id: 'iot-006', name: 'Gateway Hub-01', type: 'iot_gateway', status: 'active', battery: 0, signal: 99 },
];

export default function IoTEdgeAI() {
  const [iotResult, setIotResult] = useState<any>(null);
  const [edgeResult, setEdgeResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const runIoT = async (preset: typeof iotPresets[0]) => {
    setLoading(true);
    try {
      const res = await API.iotCommand({ device_type: preset.device, action: preset.action });
      setIotResult(res);
    } catch (e: any) { setIotResult({ error: e.message }); }
    setLoading(false);
  };

  const runEdge = async (preset: typeof edgePresets[0]) => {
    setLoading(true);
    try {
      const res = await API.edgeInfer({ device_id: preset.device, model: preset.model });
      setEdgeResult(res);
    } catch (e: any) { setEdgeResult({ error: e.message }); }
    setLoading(false);
  };

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">IoT & Edge AI</h1>
        <p className="text-sm text-gray-500 mt-1">MQTT device telemetry, edge inference, NPU/GPU acceleration</p>
      </motion.div>

      {/* Device Fleet */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        {deviceList.map((d) => (
          <div key={d.id} className="glass-panel p-3">
            <div className="flex items-center gap-1.5 mb-2">
              <div className={`w-2 h-2 rounded-full ${d.status === 'active' ? 'bg-neon-green' : 'bg-yellow-400'}`} />
              <span className="text-[10px] font-mono text-gray-500">{d.id}</span>
            </div>
            <p className="text-xs font-medium text-white truncate">{d.name}</p>
            <p className="text-[10px] text-gray-500">{d.type}</p>
            {d.battery > 0 && (
              <div className="mt-2"><div className="h-1 bg-dark-600 rounded-full"><div className="h-full bg-neon-green rounded-full" style={{ width: `${d.battery}%` }} /></div></div>
            )}
            <p className="text-[10px] text-gray-500 mt-1">Signal: {d.signal}%</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Telemetry */}
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Live Telemetry</h3>
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={telemetryData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="t" tick={{ fontSize: 10, fill: '#6b7280' }} />
              <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
              <Line type="monotone" dataKey="temperature" stroke="#ff8800" strokeWidth={2} dot={false} name="Temp" />
              <Line type="monotone" dataKey="humidity" stroke="#00d4ff" strokeWidth={2} dot={false} name="Humidity" />
              <Line type="monotone" dataKey="signal" stroke="#00ff88" strokeWidth={2} dot={false} name="Signal" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Battery */}
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Battery Levels</h3>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={deviceList.filter(d => d.battery > 0)}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="name" tick={{ fontSize: 8, fill: '#6b7280' }} />
              <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
              <Bar dataKey="battery" fill="#00ff88" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* IoT Commands */}
      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
          <Wifi className="w-4 h-4 text-neon-blue" /> IoT Device Commands
        </h3>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-2 mb-3">
          {iotPresets.map((p) => (
            <button key={p.label} onClick={() => runIoT(p)} disabled={loading}
              className="flex items-center gap-2 px-3 py-2.5 bg-dark-700 hover:bg-dark-600 border border-dark-500 hover:border-neon-blue/30 rounded-lg text-xs font-medium text-gray-300 hover:text-white transition-all disabled:opacity-50">
              <span className="text-neon-blue">{p.icon}</span><span>{p.label}</span>
            </button>
          ))}
        </div>
        {iotResult && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="p-3 bg-dark-700 rounded border border-dark-500">
            <div className="flex items-center gap-2 mb-2">
              <StatusBadge status={iotResult.status} size="sm" />
              <span className="text-xs font-mono text-gray-500">{iotResult.device_id}</span>
            </div>
            {iotResult.telemetry && (
              <div className="flex gap-4">
                {Object.entries(iotResult.telemetry).map(([k, v]: [string, any]) => (
                  <div key={k} className="text-xs"><span className="text-gray-500">{k}:</span> <span className="text-white font-mono">{v}</span></div>
                ))}
              </div>
            )}
            {iotResult.protocols && <p className="text-[10px] text-gray-500 mt-1">Protocols: {iotResult.protocols.join(', ')}</p>}
          </motion.div>
        )}
      </div>

      {/* Edge AI */}
      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
          <Cpu className="w-4 h-4 text-neon-green" /> Edge AI Inference
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3 mb-3">
          {edgePresets.map((p) => (
            <button key={p.label} onClick={() => runEdge(p)} disabled={loading}
              className="text-left p-4 bg-dark-700 hover:bg-dark-600 border border-dark-500 hover:border-neon-green/30 rounded-lg transition-all disabled:opacity-50">
              <span className="text-sm font-medium text-white">{p.label}</span>
              <p className="text-[10px] text-gray-500 font-mono mt-1">{p.model} on {p.device}</p>
              <p className="text-[10px] text-neon-green mt-1">{p.desc}</p>
            </button>
          ))}
        </div>
        {edgeResult && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="p-3 bg-dark-700 rounded border border-dark-500">
            <div className="flex items-center gap-2 mb-2">
              <StatusBadge status={edgeResult.status} size="sm" />
              <span className="text-xs font-mono text-gray-500">{edgeResult.device}</span>
            </div>
            {edgeResult.inference && (
              <div className="grid grid-cols-3 gap-3">
                <div className="p-2 bg-dark-600 rounded"><p className="text-[10px] text-gray-500">Latency</p><p className="text-sm text-neon-green font-mono">{edgeResult.inference.latency_ms}ms</p></div>
                <div className="p-2 bg-dark-600 rounded"><p className="text-[10px] text-gray-500">Throughput</p><p className="text-sm text-neon-blue font-mono">{edgeResult.inference.throughput}</p></div>
                <div className="p-2 bg-dark-600 rounded"><p className="text-[10px] text-gray-500">Memory</p><p className="text-sm text-neon-purple font-mono">{edgeResult.inference.memory_mb}MB</p></div>
              </div>
            )}
            {edgeResult.optimizations && <p className="text-[10px] text-gray-500 mt-2">Optimizations: {edgeResult.optimizations.join(', ')}</p>}
          </motion.div>
        )}
      </div>
    </div>
  );
}
