import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Globe, Boxes, Activity, Fuel, Link2, Shield, Coins, Network } from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, BarChart, Bar, PieChart, Pie, Cell, Legend } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function BlockchainNode() {
  const globeRef = useRef<HTMLCanvasElement>(null);
  const { data, lastUpdate } = usePolling(() => API.blockchainNode({ chain: 'ethereum', account: '0xURB' }) as Promise<any>, 4500);
  const r = data?.result || {};
  const blocks: any[] = r.latest_blocks || [];
  const mempool: any[] = r.mempool_pending || [];
  const bridges: any[] = r.bridge_liquidity || [];
  const metrics = r.network_metrics || {};

  useEffect(() => {
    const c = globeRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    const cx = W / 2, cy = H / 2;
    let t = 0; let raf = 0;
    const seedNodes: any[] = [];
    for (let i = 0; i < 28; i++) {
      seedNodes.push({ lat: random(-80, 80), lng: random(-180, 180), label: `Validator-${i}`, intensity: random(0.4, 1) });
    }
    const draw = () => {
      ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
      // grid rings
      for (let r = 1; r <= 5; r++) {
        ctx.strokeStyle = `rgba(0,212,255,${0.18 - r * 0.025})`;
        ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(cx, cy, 30 * r, 0, Math.PI * 2); ctx.stroke();
      }
      for (let i = 0; i < 18; i++) {
        const a = (i / 18) * Math.PI * 2;
        ctx.strokeStyle = 'rgba(0,212,255,0.06)';
        ctx.beginPath(); ctx.moveTo(cx + Math.cos(a) * 30, cy + Math.sin(a) * 30);
        ctx.lineTo(cx + Math.cos(a) * 150, cy + Math.sin(a) * 150); ctx.stroke();
      }
      // globe core
      const g = ctx.createRadialGradient(cx - 20, cy - 20, 8, cx, cy, 30);
      g.addColorStop(0, '#298bff'); g.addColorStop(1, '#0a3d8f');
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(cx, cy, 30, 0, Math.PI * 2); ctx.fill();

      // 3D-projected validator nodes rotating
      seedNodes.forEach((n, idx) => {
        const rotY = t * 0.005 + idx * 0.3;
        const x3 = Math.cos(n.lat / 90 * Math.PI / 2) * Math.cos(rotY + n.lng / 180 * Math.PI) * 150;
        const y3 = Math.sin(n.lat / 90 * Math.PI / 2) * 150;
        const z3 = Math.cos(n.lat / 90 * Math.PI / 2) * Math.sin(rotY + n.lng / 180 * Math.PI) * 150;
        const px = cx + x3; const py = cy + y3;
        const front = z3 > 0;
        ctx.fillStyle = front ? `rgba(0,255,136,${0.7 * n.intensity})` : `rgba(0,212,255,${0.4 * n.intensity})`;
        ctx.beginPath(); ctx.arc(px, py, 2 + n.intensity * 3, 0, Math.PI * 2); ctx.fill();
        if (front) {
          ctx.strokeStyle = `rgba(0,255,136,${0.3 * n.intensity})`;
          ctx.beginPath(); ctx.arc(px, py, 8, 0, Math.PI * 2); ctx.stroke();
        }
      });
      // Consensus arc connecting trusted validators
      for (let i = 0; i < 6; i++) {
        const a = (t * 0.012 + i) % seedNodes.length;
        const b = (a + Math.floor(seedNodes.length / 2)) % seedNodes.length;
        const na = seedNodes[Math.floor(a)];
        const nb = seedNodes[b];
        if (!na || !nb) continue;
        const angA = t * 0.005 + na.lng / 180 * Math.PI;
        const angB = t * 0.005 + nb.lng / 180 * Math.PI;
        const xA = cx + Math.cos(angA) * 150; const yA = cy + Math.sin(na.lat / 90 * Math.PI) * 150;
        const xB = cx + Math.cos(angB) * 150; const yB = cy + Math.sin(nb.lat / 90 * Math.PI) * 150;
        ctx.strokeStyle = `rgba(255,136,0,${0.3 + Math.sin(t + i) * 0.2})`;
        ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(xA, yA); ctx.lineTo(xB, yB); ctx.stroke();
      }
      t++; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  const gasBars = blocks.slice(0, 12).map((b) => ({
    block: b.block_number, gas_pct: (b.gas_used / 30_000_000) * 100, base_fee: b.base_fee_gwei
  }));
  const bridgeData = bridges.map(b => ({ name: b.bridge.split(' ')[0], value: b.tvl_m }));
  const bridgeColors = ['#00d4ff', '#00ff88', '#a855f7', '#ff8800'];

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-blue/10 rounded-lg border border-neon-blue/30">
            <Coins className="w-6 h-6 text-neon-blue" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Web3 Chain Node Console</h1>
            <p className="text-xs font-mono text-gray-500">{r.chain} · {r.consensus} · Account {r.account}</p>
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge status="active" />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">Validator set size {metrics.validator_count?.toLocaleString()}</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="TPS" value={metrics.tps?.toFixed(1) ?? '—'} subtitle="throughput" icon={<Activity className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Finality" value={`${metrics.finality_s ?? '—'} s`} subtitle="1 epoch PoS" icon={<Shield className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="Staked" value={`${metrics.total_staked_m_eth ?? '—'}M ETH`} subtitle={`${metrics.issuance_eth_per_day ?? '—'} ETH/day`} icon={<Coins className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="Hashrate" value={`${blocks[0]?.hash_rate_ph ?? '—'} PH/s`} subtitle="network power" icon={<Fuel className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="DEX vol 24h" value={`$${r.dex_volume_24h_usd_m ?? '—'}M`} subtitle={`NFT $${r.nft_volume_24h_usd_m ?? '—'}M`} icon={<Network className="w-5 h-5 text-neon-pink" />} />
        <MetricCard title="Stablecoin TVL" value={`$${r.stablecoin_supply_b ?? '—'}B`} subtitle="supply" icon={<Boxes className="w-5 h-5 text-neon-blue" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 relative scanline lg:col-span-2">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Globe className="w-4 h-4 text-neon-blue" /> 3D Consensus Globe · Live Validator Rotation</h3>
          <canvas ref={globeRef} className="w-full h-[320px] rounded-lg" />
          <div className="text-[10px] font-mono text-gray-500 mt-2 flex gap-3">
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-green mr-1" />front-facing (consensus)</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-cyber-400 mr-1" />back-rotating</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-orange mr-1" />tracer arcs (finality proof)</span>
          </div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Link2 className="w-4 h-4 text-neon-purple" /> Bridge Liquidity · Cross-chain TVL</h3>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={bridgeData} dataKey="value" nameKey="name" outerRadius={80} innerRadius={42}>
                {bridgeData.map((_, i) => <Cell key={i} fill={bridgeColors[i % bridgeColors.length]} />)}
              </Pie>
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Legend wrapperStyle={{ fontSize: 10 }} />
            </PieChart>
          </ResponsiveContainer>
          <div className="grid grid-cols-2 gap-2 mt-2 text-[10px] font-mono">
            {bridges.map(b => (
              <div key={b.bridge} className="p-1.5 rounded bg-dark-700/40 border border-dark-500">
                <p className="text-gray-500">{b.bridge}</p>
                <p className="text-neon-blue">${b.tvl_m}M</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3">Latest Blocks · Gas Used · Base Fee</h3>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={gasBars}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="block" tick={{ fontSize: 9, fill: '#9ca3af' }} />
              <YAxis yAxisId="left" tick={{ fontSize: 9, fill: '#9ca3af' }} />
              <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 9, fill: '#ff8800' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Bar yAxisId="left" dataKey="gas_pct" fill="#00d4ff" name="Gas %" />
              <Bar yAxisId="right" dataKey="base_fee" fill="#ff8800" name="Base Fee (gwei)" />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Mempool · Pending Transactions</h3>
          <div className="space-y-1.5 max-h-[280px] overflow-y-auto pr-2 font-mono text-[10px]">
            {mempool.slice(0, 10).map((t: any, i: number) => (
              <div key={i} className="p-1.5 rounded bg-dark-700/40 border border-dark-500">
                <div className="flex justify-between">
                  <span className="text-cyber-400">{t.tx_hash.slice(0, 12)}…</span>
                  <span className="text-neon-green">{(t.gas_price_gwei >= 100) ? '⚡' : ''} {t.gas_price_gwei}gwei</span>
                </div>
                <p className="text-gray-400">{t.from} → {t.to} · {t.value_eth}ETH · n={t.nonce}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Fuel className="w-4 h-4 text-neon-orange" /> Block Stream · Live</h3>
        <div className="space-y-2 max-h-[200px] overflow-y-auto pr-2 font-mono text-[11px]">
          {blocks.slice(0, 6).map((b: any, i: number) => (
            <div key={b.block_number} className="p-2 rounded-lg bg-dark-700/40 border border-dark-500 hover:border-cyber-500/30 transition">
              <div className="flex items-center justify-between">
                <span className="text-cyber-400 font-bold">#{b.block_number.toLocaleString()}</span>
                <span className="text-[10px] text-gray-500">{new Date(b.timestamp).toUTCString().slice(17, 25)}Z</span>
              </div>
              <div className="grid grid-cols-4 gap-2 mt-1 text-[10px]">
                <span><span className="text-gray-500">txs:</span> <span className="text-white">{b.tx_count}</span></span>
                <span><span className="text-gray-500">gas:</span> <span className={b.gas_used / b.gas_limit > 0.85 ? 'text-neon-pink' : 'text-neon-green'}>{(b.gas_used / b.gas_limit * 100).toFixed(0)}%</span></span>
                <span><span className="text-gray-500">fee:</span> <span className="text-neon-orange">{b.base_fee_gwei}gwei</span></span>
                <span><span className="text-gray-500">miner:</span> <span className="text-white">{b.miner.slice(0, 14)}</span></span>
              </div>
            </div>
          ))}
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · {metrics.validator_count?.toLocaleString()} active validators · Stables TVL ${r.stablecoin_supply_b}B</p>
    </div>
  );
}

function random(min: number, max: number) { return min + Math.random() * (max - min); }
