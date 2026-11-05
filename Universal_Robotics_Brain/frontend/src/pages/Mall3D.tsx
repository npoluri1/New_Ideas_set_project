import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { ShoppingBag, Users, TrendingUp, Star, Eye, DollarSign, MapPin, Package, Flame, Thermometer } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, RadialBarChart, RadialBar, Legend, AreaChart, Area } from 'recharts';
import MetricCard from '../components/MetricCard';
import StatusBadge from '../components/StatusBadge';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function Mall3D() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const heatRef = useRef<HTMLCanvasElement>(null);
  const { data, lastUpdate } = usePolling(() => API.mall3d({ mall_id: 'virtual-mall-aurora' }) as Promise<any>, 4000);
  const r = data?.result || {};
  const stores: any[] = r.stores || [];
  const shoppers: any[] = r.shoppers || [];
  const trending: any[] = r.trending_skus || [];
  const kpis = r.kpis || {};

  // 3D floorplan with animated shoppers
  useEffect(() => {
    const c = canvasRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    let t = 0;
    let raf = 0;
    const draw = () => {
      // Dark gradient floor
      const grad = ctx.createLinearGradient(0, 0, 0, H);
      grad.addColorStop(0, '#0f1524');
      grad.addColorStop(1, '#0a0e1a');
      ctx.fillStyle = grad; ctx.fillRect(0, 0, W, H);

      // Isometric floor grid (3D illusion)
      ctx.strokeStyle = 'rgba(0,212,255,0.10)'; ctx.lineWidth = 0.5;
      const rows = 12, cols = 22;
      const cellW = W / cols, cellH = H / rows;
      for (let i = 0; i < rows; i++) {
        for (let j = 0; j < cols; j++) {
          const x = j * cellW;
          const y = i * cellH;
          ctx.strokeRect(x + 1, y + 1, cellW - 2, cellH - 2);
        }
      }

      // Aisle labels (3D floorplan effect)
      ctx.fillStyle = 'rgba(168,85,247,0.05)';
      for (let i = 2; i < rows - 2; i += 3) {
        ctx.fillRect(W * 0.15, i * cellH - 4, W * 0.7, cellH * 2 + 8);
      }

      // Shops (colored blocks)
      const storesToShow = stores.slice(0, 18);
      storesToShow.forEach((store: any, idx: number) => {
        const cx = W * 0.2 + (idx % 6) * (W * 0.12);
        const cy = H * 0.18 + Math.floor(idx / 6) * (H * 0.24);
        const w = W * 0.1; const h = H * 0.16;
        const tColor = categoryColor(store.category);
        // shadow
        ctx.fillStyle = 'rgba(0,0,0,0.35)';
        ctx.fillRect(cx + 4, cy + 4, w, h);
        // store body
        ctx.fillStyle = `${tColor}15`;
        ctx.fillRect(cx, cy, w, h);
        ctx.strokeStyle = tColor;
        ctx.lineWidth = 1.5;
        ctx.strokeRect(cx, cy, w, h);
        // top bar
        ctx.fillStyle = tColor;
        ctx.fillRect(cx, cy, w, 6);
        // store name
        ctx.fillStyle = '#fff';
        ctx.font = 'bold 9px JetBrains Mono';
        ctx.fillText(store.name.split(' ')[0].slice(0, 8), cx + 4, cy + 22);
        ctx.fillStyle = tColor;
        ctx.font = '8px JetBrains Mono';
        ctx.fillText(store.category.replace(/_/g, ' '), cx + 4, cy + 33);
        // footfall bar
        const ff = Math.min(1, store.footfall_today / 2200);
        ctx.fillStyle = 'rgba(255,255,255,0.05)';
        ctx.fillRect(cx + 4, cy + h - 10, w - 8, 6);
        ctx.fillStyle = tColor;
        ctx.fillRect(cx + 4, cy + h - 10, (w - 8) * ff, 6);
        // pulse ring for hot stores
        if (store.thermal_score > 0.7) {
          ctx.strokeStyle = tColor;
          ctx.globalAlpha = 0.5 + Math.sin(t + idx) * 0.4;
          ctx.strokeRect(cx - 4, cy - 4, w + 8, h + 8);
          ctx.globalAlpha = 1;
        }
      });

      // Animated shoppers (moving dots)
      const shopperSet = shoppers;
      shopperSet.forEach((s: any, idx: number) => {
        const baseX = (s.position.x || idx * 10) * (W / 400);
        const baseY = (s.position.y || idx * 6) * (H / 250);
        const wobble = Math.sin(t * 1.5 + idx * 0.7) * 8;
        const x = baseX + wobble;
        const y = baseY + Math.cos(t * 1.2 + idx) * 4;
        if (x < 0 || x > W || y < 0 || y > H) return;
        const intentColor = s.engagement_state === 'checkout' ? '#00ff88' : s.engagement_state === 'cart' ? '#00d4ff' : s.engagement_state === 'compare' ? '#a855f7' : s.engagement_state === 'browsing' ? '#ff8800' : '#6b7280';
        ctx.fillStyle = intentColor;
        ctx.beginPath(); ctx.arc(x, y, 2 + s.intent_score * 2, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = intentColor;
        ctx.globalAlpha = 0.4;
        ctx.beginPath(); ctx.arc(x, y, 5 + s.intent_score * 4, 0, Math.PI * 2); ctx.stroke();
        ctx.globalAlpha = 1;
      });

      t += 0.02;
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [stores.length, shoppers.length]);

  // Footfall heatmap
  useEffect(() => {
    const c = heatRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
    const grid = 25;
    const cellW = W / grid, cellH = H / (grid * 0.6);
    for (let yi = 0; yi < grid * 0.6; yi++) {
      for (let xi = 0; xi < grid; xi++) {
        // simulate heat zones (concentrated near stores)
        const cx = xi * cellW;
        const cy = yi * cellH;
        const val = 0.4 + 0.6 * Math.abs(Math.sin(xi * 0.6) * Math.cos(yi * 0.8));
        const r = Math.round(255 * val);
        const g = Math.round(60 * (1 - val));
        const b = Math.round(20 * (1 - val));
        ctx.fillStyle = `rgba(${r},${g},${b},${val * 0.55})`;
        ctx.fillRect(cx, cy, cellW - 0.5, cellH - 0.5);
      }
    }
  }, []);

  const totalSales = kpis.total_sales_today_usd ?? 0;
  const foot = kpis.footfall_total ?? 0;
  const dwell = kpis.avg_dwell_min ?? 0;
  const conv = kpis.overall_conversion_pct ?? 0;

  const engagementRadial = [
    { name: 'Browsing', value: shoppers.filter((s: any) => s.engagement_state === 'browsing').length, fill: '#ff8800' },
    { name: 'Compare', value: shoppers.filter((s: any) => s.engagement_state === 'compare').length, fill: '#a855f7' },
    { name: 'Cart', value: shoppers.filter((s: any) => s.engagement_state === 'cart').length, fill: '#00d4ff' },
    { name: 'Checkout', value: shoppers.filter((s: any) => s.engagement_state === 'checkout').length, fill: '#00ff88' },
  ];

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-pink/10 rounded-lg border border-neon-pink/30">
            <ShoppingBag className="w-6 h-6 text-neon-pink" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">3D Mall Universe</h1>
            <p className="text-xs font-mono text-gray-500">{r.mall_id} · {stores.length} stores · {shoppers.length} active shoppers</p>
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge status="active" />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">{r.live_events_today ?? 0} events today</span>
        </div>
      </motion.div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard title="Sales today" value={`$${(totalSales / 1000).toFixed(0)}k`} subtitle="across all stores" icon={<DollarSign className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Footfall" value={foot.toLocaleString()} subtitle="live in-mall" icon={<Users className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="Avg Dwell" value={`${dwell}m`} subtitle={`conversion ${conv}%`} icon={<Eye className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="Active shoppers" value={shoppers.length} subtitle="real-time intent" icon={<MapPin className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="Thermal" value={`${((kpis.thermal_comfort_score ?? 0.85) * 100).toFixed(0)}`} subtitle="comfort index" icon={<Thermometer className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Trending SKUs" value={trending.length} subtitle="velocity rising" icon={<Flame className="w-5 h-5 text-neon-pink" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 relative scanline lg:col-span-2">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><MapPin className="w-4 h-4 text-neon-blue" /> Live 3D Floorplan · Animated Shopper Heat</h3>
          <canvas ref={canvasRef} className="w-full h-[380px] rounded-lg" />
          <div className="flex gap-3 mt-2 text-[10px] font-mono flex-wrap">
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-orange mr-1" />Browsing</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-purple mr-1" />Compare</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-cyber-400 mr-1" />Cart</span>
            <span><span className="inline-block w-2 h-2 rounded-full bg-neon-green mr-1" />Checkout</span>
            <span>store outlines pulse when thermal score &gt; 0.7</span>
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Thermometer className="w-4 h-4 text-neon-orange" /> Engagement Radial</h3>
          <ResponsiveContainer width="100%" height={220}>
            <RadialBarChart innerRadius="20%" outerRadius="95%" data={engagementRadial} startAngle={90} endAngle={-270}>
              <RadialBar dataKey="value" background cornerRadius={4} />
              <Legend wrapperStyle={{ fontSize: 10 }} iconSize={8} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            </RadialBarChart>
          </ResponsiveContainer>
          <div className="grid grid-cols-2 gap-2 mt-2 text-[10px] font-mono">
            <div className="p-2 rounded bg-dark-700/40 border border-dark-500 text-center">
              <p className="text-gray-500">Cart abandon</p>
              <p className="text-neon-orange text-sm">18.2%</p>
            </div>
            <div className="p-2 rounded bg-dark-700/40 border border-dark-500 text-center">
              <p className="text-gray-500">VIP visits</p>
              <p className="text-cyber-400 text-sm">{stores.reduce((s: number, st: any) => s + (st.vip_customers_visiting ?? 0), 0)}</p>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><ShoppingBag className="w-4 h-4 text-neon-green" /> Store Performance · Live</h3>
          <div className="overflow-x-auto max-h-[320px] overflow-y-auto">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-dark-800">
                <tr className="text-[10px] font-mono text-gray-500 uppercase">
                  <th className="text-left pb-2">Store</th>
                  <th className="text-left pb-2">Category</th>
                  <th className="text-right pb-2">Footfall</th>
                  <th className="text-right pb-2">Conv. %</th>
                  <th className="text-right pb-2">Basket $</th>
                  <th className="text-right pb-2">Sales $</th>
                  <th className="text-center pb-2">Thermal</th>
                  <th className="text-right pb-2">Staff</th>
                </tr>
              </thead>
              <tbody>
                {stores.map((s: any) => (
                  <tr key={s.store_id} className="border-t border-dark-500/40 hover:bg-dark-700/40">
                    <td className="py-2 font-mono text-cyber-400 truncate max-w-[160px]">{s.name}</td>
                    <td className="py-2 text-gray-300">{s.category.replace(/_/g, ' ')}</td>
                    <td className="py-2 text-right font-mono text-white">{s.footfall_today.toLocaleString()}</td>
                    <td className={`py-2 text-right font-mono ${s.conversion_pct > 15 ? 'text-neon-green' : s.conversion_pct > 8 ? 'text-cyber-400' : 'text-neon-orange'}`}>{s.conversion_pct.toFixed(1)}%</td>
                    <td className="py-2 text-right font-mono text-white">${s.avg_basket_usd}</td>
                    <td className="py-2 text-right font-mono text-neon-green">${(s.sales_today_usd / 1000).toFixed(1)}k</td>
                    <td className="py-2 text-center">
                      <div className="w-12 h-1.5 bg-dark-600 rounded-full overflow-hidden mx-auto">
                        <div className="h-full" style={{ width: `${s.thermal_score * 100}%`, background: s.thermal_score > 0.7 ? '#ff006e' : s.thermal_score > 0.4 ? '#ff8800' : '#00ff88' }} />
                      </div>
                    </td>
                    <td className="py-2 text-right font-mono text-gray-400">{s.staff_count}{s.ai_recommender_active && <span className="text-neon-blue ml-1">+AI</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Flame className="w-4 h-4 text-neon-pink" /> Footfall Heatmap</h3>
          <canvas ref={heatRef} className="w-full h-[240px] rounded-lg" />
          <div className="grid grid-cols-2 gap-2 mt-3 text-[10px] font-mono">
            <div className="p-2 rounded bg-dark-700/40 border border-dark-500 text-center">
              <p className="text-gray-500">Hot zones</p>
              <p className="text-neon-pink text-sm">7</p>
            </div>
            <div className="p-2 rounded bg-dark-700/40 border border-dark-500 text-center">
              <p className="text-gray-500">Cold aisles</p>
              <p className="text-cyber-400 text-sm">3</p>
            </div>
          </div>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><TrendingUp className="w-4 h-4 text-neon-orange" /> Trending SKUs · Velocity 7d</h3>
        <ResponsiveContainer width="100%" height={180}>
          <BarChart data={trending} layout="vertical" margin={{ left: 90 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
            <XAxis type="number" tick={{ fontSize: 10, fill: '#9ca3af' }} />
            <YAxis dataKey="sku" type="category" tick={{ fontSize: 10, fill: '#9ca3af' }} width={150} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Bar dataKey="velocity_7d" fill="#ff006e" radius={[0, 4, 4, 0]} name="Sold this week" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · Aura visual recommender live · {trending.length} trending SKUs · Real-time intent signal hooked to CRM</p>
    </div>
  );
}

function categoryColor(category: string): string {
  const map: Record<string, string> = {
    luxury_fashion: '#00d4ff',
    electronics: '#00ff88',
    grocery: '#34d399',
    home_goods: '#fbbf24',
    sports: '#a855f7',
    jewelry: '#ff006e',
    beauty: '#f472b6',
    books: '#60a5fa',
    food_court: '#ff8800',
  };
  return map[category] ?? '#00d4ff';
}
