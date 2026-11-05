import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Atom, FlaskConical, Microscope, Pill, Target, Award, Activity, Zap } from 'lucide-react';
import { RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer, Tooltip } from 'recharts';
import MetricCard from '../components/MetricCard';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

export default function BioSimulation() {
  const molRef = useRef<HTMLCanvasElement>(null);

  const { data, lastUpdate } = usePolling(() => API.bioFold({ target_protein: 'spike_protein_sars', modality: 'small_molecule' }) as Promise<any>, 9000);
  const r = data?.result || {};
  const atoms: any[] = r.structure_viewer?.atoms || [];
  const bonds: any[] = r.structure_viewer?.bonds || [];
  const heat: any[] = r.binding_affinity_heatmap || [];
  const radar: any[] = r.toxicity_radar || [];
  const smiles: any[] = r.generated_smiles || [];
  const fold = r.folding_prediction || {};

  // Minimal 3D molecular projection
  useEffect(() => {
    const c = molRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    let angle = 0;
    const colors: any = { C: '#94a3b8', N: '#3b82f6', O: '#ef4444', S: '#f59e0b', H: '#cbd5e1' };
    const radii: any = { C: 6, N: 6, O: 6, S: 7, H: 4 };

    let raf = 0;
    const draw = () => {
      ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
      // Grid sphere
      ctx.strokeStyle = 'rgba(0,212,255,0.06)'; ctx.lineWidth = 1;
      const cx = W / 2, cy = H / 2, rad = 220;
      for (let r = 40; r <= rad; r += 40) { ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke(); }
      const proj = atoms.map((a: any) => {
        const x = a.x; const y = a.y; const z = a.z;
        const rx = x * Math.cos(angle) - z * Math.sin(angle);
        const rz = x * Math.sin(angle) + z * Math.cos(angle);
        const ry = y;
        const scale = 280 / (280 + rz);
        return { ...a, sx: cx + rx * scale, sy: cy + ry * scale, depth: rz };
      });
      proj.sort((a, b) => a.depth - b.depth);
      // Bonds
      bonds.forEach((b: any) => {
        const a1 = proj[b.a]; const a2 = proj[b.b];
        if (!a1 || !a2) return;
        ctx.strokeStyle = `rgba(168,85,247,${0.3 + (a1.depth + 50) / 200})`;
        ctx.lineWidth = b.type === 'hydrogen' ? 0.6 : 1.4;
        ctx.beginPath(); ctx.moveTo(a1.sx, a1.sy); ctx.lineTo(a2.sx, a2.sy); ctx.stroke();
      });
      // Atoms
      proj.forEach((a: any) => {
        ctx.fillStyle = colors[a.element] || '#94a3b8';
        ctx.globalAlpha = 0.65 + (a.depth + 50) / 200;
        ctx.beginPath(); ctx.arc(a.sx, a.sy, radii[a.element] || 5, 0, Math.PI * 2); ctx.fill();
        ctx.globalAlpha = 1;
      });
      angle += 0.008;
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [atoms, bonds]);

  // Build heatmap matrix
  const receptors = Array.from(new Set(heat.map((h: any) => h.receptor)));
  const ligands = Array.from(new Set(heat.map((h: any) => h.ligand)));
  const heatCell = (rec: string, lig: string) => heat.find((h: any) => h.receptor === rec && h.ligand === lig);

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-purple/10 rounded-lg border border-neon-purple/30">
            <Microscope className="w-6 h-6 text-neon-purple" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Bio Foundry · Protein Folding + Drug Gen</h1>
            <p className="text-xs font-mono text-gray-500">Target: {r.target} · Method: {fold.method} · Modality: {r.modality}</p>
          </div>
        </div>
        <span className="text-[10px] font-mono px-3 py-1.5 rounded-lg border border-dark-500 text-cyber-400">PHASE · {r.clinical_phase?.replace('_', ' ').toUpperCase()}</span>
      </motion.div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard title="pLDDT" value={fold.pLDDT_score ?? 0} subtitle={`Confidence · ${fold.confidence?.replace('_',' ')}`} icon={<Atom className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="RMSD" value={`${fold.rmsd_angstroms ?? 0} Å`} subtitle="Structural accuracy" icon={<Target className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="ΔG binding" value={`${r.binding_affinity_kcal_mol ?? 0}`} subtitle="kcal/mol" icon={<Zap className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Time to discovery" value={`${r.time_to_discovery_months ?? 0} mo`} subtitle={`~$${(r.estimated_cost_usd ?? 0).toLocaleString()} saved`} icon={<Award className="w-5 h-5 text-neon-pink" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-panel p-5 lg:col-span-2 relative scanline">
          <div className="hud-corner hud-corner-tl" /><div className="hud-corner hud-corner-tr" /><div className="hud-corner hud-corner-bl" /><div className="hud-corner hud-corner-br" />
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Atom className="w-4 h-4 text-neon-purple" /> Molecular Viewer · {fold.predicted_residues ?? 0} residues</h3>
          <canvas ref={molRef} className="w-full h-[400px] rounded-lg" />
          <div className="mt-3 flex gap-4 text-[10px] font-mono text-gray-500">
            {['C', 'N', 'O', 'S', 'H'].map((e, i) => (
              <span key={e}><span className="inline-block w-2 h-2 rounded-full mr-1 align-middle" style={{ background: ['#94a3b8','#3b82f6','#ef4444','#f59e0b','#cbd5e1'][i] }} />{e}</span>
            ))}
          </div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Activity className="w-4 h-4 text-neon-pink" /> Predicted Toxicity</h3>
          <ResponsiveContainer width="100%" height={300}>
            <RadarChart data={radar}>
              <PolarGrid stroke="#243050" />
              <PolarAngleAxis dataKey="metric" tick={{ fontSize: 9, fill: '#9ca3af' }} />
              <Radar name="Risk" dataKey="value" stroke="#ff006e" fill="#ff006e" fillOpacity={0.3} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2"><FlaskConical className="w-4 h-4 text-neon-blue" /> Receptor × Ligand Binding Affinity (kcal/mol)</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-xs font-mono">
            <thead>
              <tr className="text-gray-500">
                <th className="text-left p-2">Receptor \ Ligand</th>
                {ligands.map((l: any) => <th key={l} className="p-2 text-center">{l}</th>)}
              </tr>
            </thead>
            <tbody>
              {receptors.map((rec: any) => (
                <tr key={rec} className="border-t border-dark-500">
                  <td className="p-2 text-cyber-400 font-semibold">{rec}</td>
                  {ligands.map((lig: any) => {
                    const cell = heatCell(rec, lig);
                    const a = cell?.affinity ?? -9;
                    const intn = Math.max(0, Math.min(1, (a + 12) / 7));
                    return (
                      <td key={lig} className="p-1 text-center">
                        <div className="px-2 py-3 rounded text-[11px]" style={{
                          background: `rgba(0,${Math.round(255 * intn)},${Math.round(120 * (1 - intn))},${0.3 + intn * 0.5})`,
                          color: intn > 0.5 ? '#0a0e1a' : '#e2e8f0'
                        }}>
                          {a.toFixed(1)}
                        </div>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><Pill className="w-4 h-4 text-neon-green" /> Generated Drug Candidates</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {smiles.map((s: any) => (
            <div key={s.id} className="p-3 rounded-lg bg-dark-700/50 border border-dark-500 hover:border-cyber-500 transition-all">
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-mono text-white">{s.id}</span>
                <span className="text-[10px] font-mono text-cyber-400">MW {s.mol_weight} · logP {s.logP}</span>
              </div>
              <p className="text-[10px] font-mono text-gray-400 break-all leading-relaxed">{s.smiles}</p>
            </div>
          ))}
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">Last sync: {lastUpdate.toLocaleTimeString()} · {data?.service || 'URB BioFoundry'}</p>
    </div>
  );
}
