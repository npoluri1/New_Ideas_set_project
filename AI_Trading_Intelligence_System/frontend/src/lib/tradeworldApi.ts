// AUTO-DOCUMENTATION: logical comments: frontend/src/lib/tradeworldApi.ts
// Purpose: Typed client for the /api/v1/tradeworld/* paper-trading + advisor
// surface. Consumed by the TradeWorld section of the dashboard (Next proxies
// /api/* to the FastAPI backend on :8189).
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

export const TW_API = '/api/v1/tradeworld';

export interface CountryRegime {
  iso2: string;
  iso3: string;
  name: string;
  region: string;
  languages: string[];
  currency: string;
  rails: string[];
  eu: boolean;
  cryptoAllowed: boolean;
  educationOnly: boolean;
  sanctionsRisk: 'low' | 'elevated' | 'high';
  tzDefault: string;
  regulator?: string;
  launch?: boolean;
  flag: string;
}

export interface Instrument {
  symbol: string;
  name: string;
  exchange: string;
  currency: string;
  type: 'stock' | 'etf' | 'crypto' | 'forex' | 'commodity';
  lot: number;
  tick: number;
  base: number;
}

export interface Quote {
  symbol: string;
  price: number;
  bid: number;
  ask: number;
  currency: string;
  exchange: string;
  ts: number;
  delayed: boolean;
}

export interface PositionRow {
  symbol: string;
  name: string;
  qty: number;
  price: number;
  currency: string;
  marketValueUsd: number;
  costUsd: number;
  pnlUsd: number;
  pnlPct: number;
}

export interface Portfolio {
  cashUsd: number;
  equityUsd: number;
  totalUsd: number;
  unrealizedUsd: number;
  positions: PositionRow[];
  asOf: number;
}

export interface OrderResult {
  id: string;
  symbol: string;
  side: 'buy' | 'sell';
  qty: number;
  type: 'market' | 'limit';
  fillPrice: number;
  currency: string;
  feesUsd: number;
  totalUsd: number;
  status: 'filled' | 'rejected';
  error?: string;
  ts: number;
  ok: boolean;
}

export interface AdvisorCard {
  refused: boolean;
  reasons?: string[];
  symbol: string;
  recommendation: string;
  confidence: string;
  thesis: string;
  bull: string[];
  bear: string[];
  metrics: { label: string; value: string }[];
  sizing: { suggestedPct: string; stopSuggestion: string; maxLossPct: string };
  risks: string[];
  sources: { title: string; publisher: string }[];
  disclaimer: string;
  demo: string;
}

const json = async <T,>(res: Response): Promise<T> => {
  if (!res.ok) throw new Error(`API ${res.status}`);
  return (await res.json()) as T;
};

export const apiGetCountries = () => fetch(`${TW_API}/countries`).then((r) => json<CountryRegime[]>(r));
export const apiGetInstruments = () => fetch(`${TW_API}/instruments`).then((r) => json<Instrument[]>(r));
export const apiGetQuote = (symbol: string) => fetch(`${TW_API}/quote/${encodeURIComponent(symbol)}`).then((r) => json<Quote>(r));
export const apiGetPortfolio = () => fetch(`${TW_API}/portfolio`).then((r) => json<Portfolio>(r));

export const apiPlaceOrder = (body: { symbol: string; side: string; qty: number; type: string; limitPrice?: number }) =>
  fetch(`${TW_API}/orders`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }).then((r) => json<OrderResult>(r));

export const apiAdvisor = (body: { symbol: string; question?: string; style?: string }) =>
  fetch(`${TW_API}/advisor`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }).then((r) => json<AdvisorCard>(r));

export const fmtMoney = (n: number, digits = 2) =>
  `$${n.toLocaleString(undefined, { minimumFractionDigits: digits, maximumFractionDigits: digits })}`;
export const fmtPct = (n: number) => `${n >= 0 ? '+' : ''}${n.toFixed(2)}%`;
export const pnlColor = (n: number) => (n >= 0 ? '#22c55e' : '#ef4444');