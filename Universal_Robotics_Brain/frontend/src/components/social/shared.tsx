import React from 'react';

export interface PlatformMeta {
  id: PlatformId;
  label: string;
  brand: string;
  icon: React.ReactNode;
  subtitle: string;
  badge?: string;
}

export type PlatformId =
  | 'messenger' | 'youtube' | 'facebook' | 'instagram' | 'tiktok' | 'twitter'
  | 'slack' | 'teams' | 'skype' | 'discord' | 'whatsapp' | 'telegram';

export function KPI({ label, value, color, icon }: { label: string; value: React.ReactNode; color: string; icon: React.ReactNode }) {
  return (
    <div className="glass-panel p-3 hover:border-cyber-500/40 transition-all">
      <div className="flex items-center gap-1.5 text-[10px] font-mono text-gray-500 uppercase">{icon}{label}</div>
      <div className="text-lg font-bold mt-1" style={{ color }}>{value}</div>
    </div>
  );
}

export function Stat({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="p-2 rounded bg-dark-700/40 border border-dark-500">
      <p className="text-[10px] font-mono text-gray-500">{label}</p>
      <p className="text-sm font-mono text-white">{value}</p>
    </div>
  );
}

export function SyncStamp({ ts, service = 'Universal_Robotics_Brain/social-v3' }: { ts: Date; service?: string }) {
  return <p className="text-[10px] font-mono text-gray-500 text-right mt-1">Last sync: {ts.toLocaleTimeString()} · {service}</p>;
}
