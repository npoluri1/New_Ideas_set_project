// AUTO-DOCUMENTATION: logical comments: frontend/src/utils/safe.ts
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
// Defensive shape helpers — prevent TypeErrors when the backend returns an unexpected shape
// (e.g. dict instead of array, missing fields, NaN-bearing numbers).

export const API = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8189/api/v1";
export const WS = process.env.NEXT_PUBLIC_WS_BASE_URL || "ws://localhost:8189/ws";

export function safeArray<T = any>(val: any): T[] {
  if (Array.isArray(val)) return val;
  if (val && typeof val === "object") return Object.values(val) as T[];
  if (typeof val === "string") return [val as unknown as T];
  return [];
}

export function safeDict(val: any): Record<string, any> {
  if (val && typeof val === "object" && !Array.isArray(val)) return val as Record<string, any>;
  return {};
}

export function safeNumber(val: any, fallback = 0, decimals?: number): number {
  let n: number;
  if (typeof val === "number") n = val;
  else if (typeof val === "string") n = parseFloat(val);
  else return fallback;
  if (!Number.isFinite(n)) return fallback;
  return decimals != null ? Number(n.toFixed(decimals)) : n;
}

export function safePct(val: any, fallback = 0): number {
  return safeNumber(val, fallback, 2);
}

export function fmt(n: number, decimals = 2): string {
  return Number.isFinite(n) ? n.toFixed(decimals) : "0.00";
}

export function fmtPct(n: number): string {
  return `${n >= 0 ? "+" : ""}${fmt(n)}%`;
}

export function fmtMoney(n: number): string {
  if (!Number.isFinite(n)) return "$0";
  if (n >= 1e9) return `$${fmt(n / 1e9)}B`;
  if (n >= 1e6) return `$${fmt(n / 1e6)}M`;
  if (n >= 1e3) return `$${fmt(n / 1e3)}K`;
  return `$${fmt(n)}`;
}

export function pnlColor(n: number): string {
  return n > 0 ? "#22c55e" : n < 0 ? "#ef4444" : "#9ca3af";
}

export async function fetchJSON(url: string, init?: RequestInit): Promise<any> {
  const r = await fetch(url, init);
  let d: any = null;
  try {
    d = await r.json();
  } catch {
    d = { error: `non-JSON response (status=${r.status})`, status: r.status };
  }
  if (!r.ok && d && typeof d === "object" && !d.status) {
    d = { ...d, status: "error", http_status: r.status };
  }
  return d;
}
