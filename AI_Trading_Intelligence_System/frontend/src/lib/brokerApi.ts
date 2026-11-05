// AUTO-DOCUMENTATION: logical comments: frontend/src/lib/brokerApi.ts
// Purpose: Typed client for the /api/v1/broker/* suite (moomoo / IBKR / Kite-style
// multi-market features). Next proxies /api/* to the FastAPI backend on :8189.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

export const BK_API = '/api/v1/broker';

// ---------------------------------------------------------------------------
// Types mirroring src/broker modules
// ---------------------------------------------------------------------------
export interface MarketRow {
  country: string;
  currencies: string[];
  symbols: number;
  exchanges: string[];
}

export interface Quote {
  symbol: string;
  name: string;
  exchange: string;
  country: string;
  currency: string;
  last: number;
  prev: number;
  open: number;
  high: number;
  low: number;
  change: number;
  changePct: number;
  volume: number;
  bid: number;
  ask: number;
}

export interface DepthLevel {
  level: number;
  bid: number;
  bidQty: number;
  ask: number;
  askQty: number;
}

export interface Depth {
  symbol: string;
  bidTotal: number;
  askTotal: number;
  spread: number;
  levels: DepthLevel[];
}

export interface AccountProfile {
  accountId: string;
  type: string;
  baseCurrency: string;
  kyc: { level: string; status: string; papDocumented: boolean };
  countryOfResidence: string;
  regions: string[];
  permissions: string[];
}

export interface FundRow {
  currency: string;
  balance: number;
  usdEquivalent: number;
  fx: number;
}

export interface Funds {
  balances: FundRow[];
  totalUsd: number;
}

export interface MarginSummary {
  cashUsd: number;
  marginUsed: number;
  maintenanceMargin: number;
  available: number;
  buyingPower: number;
  initialRate: number;
  maintenanceRate: number;
  leverage: number;
  portfolioValue: number;
  exposure: number;
}

export interface MarginCalc {
  symbol: string;
  name: string;
  assetType: string;
  currency: string;
  price: number;
  qty: number;
  side: string;
  segment: string;
  notionalUsd: number;
  marginRequired: number;
  leverage: number;
  shortable: boolean;
  borrowFee: number;
}

export interface ScreenRow extends Quote {
  pe: number;
  epsGrowth: number;
  dividendYield: number;
  marketCap: number;
  shortable: boolean;
  rsi: number;
  sector: string;
  region: string;
}

export interface Screen {
  id: string;
  name: string;
  filters: Record<string, unknown>;
}

export interface OptionLeg {
  bid: number;
  ask: number;
  last: number;
  iv: number;
  delta: number;
  gamma: number;
  theta: number;
  vega: number;
  oi: number;
  volume: number;
}

export interface OptionRow {
  strike: number;
  expiry: string;
  moneyness: string;
  call: OptionLeg;
  put: OptionLeg;
}

export interface Chain {
  symbol: string;
  name: string;
  underlying: number;
  currency: string;
  expiries: string[];
  contracts: OptionRow[];
}

export interface FutureContract {
  code: string;
  root: string;
  name: string;
  exchange: string;
  currency: string;
  lot: number;
  tick: number;
  expiry: string;
  last: number;
  changePct: number;
  oi: number;
  fx: number;
}

export interface OrderResult {
  id: string;
  symbol: string;
  qty: number;
  side: string;
  orderType: string;
  price: number;
  stopPrice: number;
  tif: string;
  segment: string;
  currency: string;
  marginRequired: number;
  status: string;
  fillPrice: number;
  filledAt: string;
  placedAt: string;
  message: string;
  relation?: string;
  oco?: string;
}

export interface PositionRow {
  symbol: string;
  name: string;
  qty: number;
  avgPrice: number;
  last: number;
  currency: string;
  fx: number;
  segment: string;
  mtm: number;
  pnl: number;
  pnlPct: number;
}

export interface HoldingRow {
  symbol: string;
  name: string;
  qty: number;
  avgCost: number;
  last: number;
  currency: string;
  marketValue: number;
  cost: number;
  pnl: number;
  pnlPct: number;
  assetClass: string;
  region: string;
}

export interface RebalanceRow {
  assetClass: string;
  current: number;
  target: number;
  drift: number;
  action: string;
  amountUsd: number;
}

export interface PortfolioAnalytics {
  totalValue: number;
  cashUsd: number;
  holdingsValue: number;
  allocations: Record<string, number>;
  assetClass: Record<string, number>;
  region: Record<string, number>;
  holdings: HoldingRow[];
  positions: PositionRow[];
  performance: { dayChangePct: number; totalReturn: number };
  rebalance: RebalanceRow[];
}

export interface WatchlistQuote {
  symbol: string;
  name: string;
  last: number;
  changePct: number;
  currency: string;
  exchange: string;
}

export interface Watchlists {
  [name: string]: { symbols: string[]; quotes: WatchlistQuote[] };
}

export interface Alert {
  id: string;
  symbol: string;
  condition: string;
  price: number;
  note: string;
  last: number;
  status: string;
  createdAt: string;
  triggeredAt: string | null;
}

export interface CalendarRow {
  symbol: string;
  name: string;
  exchange: string;
  currency: string;
  exDate?: string;
  recordDate?: string;
  payDate?: string;
  amount?: number;
  yieldPct?: number;
  date?: string;
  consensusEps?: number;
  revenueGrowth?: number;
  openDate?: string;
  closeDate?: string;
  listingDate?: string;
  range?: string;
  lot?: number;
  subscribers?: number;
  status?: string;
}

export interface FxRates {
  base: string;
  rates: Record<string, number>;
}

// ---------------------------------------------------------------------------
// HTTP helpers
// ---------------------------------------------------------------------------
const json = async <T,>(res: Response): Promise<T> => {
  if (!res.ok) throw new Error(`API ${res.status}`);
  return (await res.json()) as T;
};

const post = <T,>(url: string, body: unknown) =>
  fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then((r) => json<T>(r));

// ---------------------------------------------------------------------------
// Endpoint client
// ---------------------------------------------------------------------------
export interface ConvertResult {
  ok: boolean;
  from: string;
  to: string;
  amount: number;
  rate: number;
  result: number;
  balances: Funds;
}

export const apiGetAccount = () => fetch(`${BK_API}/account`).then((r) => json<AccountProfile>(r));
export const apiGetFunds = () => fetch(`${BK_API}/funds`).then((r) => json<Funds>(r));
export const apiGetFxCcy = () => fetch(`${BK_API}/currencies/rates`).then((r) => json<FxRates>(r));
export const apiConvert = (body: { amount: number; fromCurrency: string; toCurrency: string }) => post<ConvertResult>(`${BK_API}/funds/convert`, body);

export const apiGetMarkets = () => fetch(`${BK_API}/markets`).then((r) => json<{ markets: MarketRow[] }>(r));
export const apiGetQuote = (symbol: string) => fetch(`${BK_API}/quote/${encodeURIComponent(symbol)}`).then((r) => json<Quote>(r));
export const apiGetDepth = (symbol: string) => fetch(`${BK_API}/depth/${encodeURIComponent(symbol)}`).then((r) => json<Depth>(r));

export const apiGetScreens = () => fetch(`${BK_API}/screener`).then((r) => json<{ screens: Screen[] }>(r));
export const apiRunScreen = (filters: Record<string, unknown>) => post<{ total: number; rows: ScreenRow[] }>(`${BK_API}/screener/run`, { filters });

export const apiGetChain = (symbol: string) => fetch(`${BK_API}/options/chain/${encodeURIComponent(symbol)}`).then((r) => json<Chain>(r));
export const apiGetFutures = () => fetch(`${BK_API}/futures`).then((r) => json<{ futures: FutureContract[] }>(r));

export const apiGetMargin = () => fetch(`${BK_API}/margin`).then((r) => json<MarginSummary>(r));
export const apiCalcMargin = (q: Record<string, string | number>) => fetch(`${BK_API}/margin/calculator?${new URLSearchParams(q as Record<string, string>)}`).then((r) => json<MarginCalc>(r));

export const apiPlaceOrder = (body: Record<string, unknown>) => post<{ ok: boolean; orderId: string; orders: OrderResult[] }>(`${BK_API}/orders`, body);
export const apiGetOrders = () => fetch(`${BK_API}/orders`).then((r) => json<{ orders: OrderResult[] }>(r));
export const apiGetPositions = () => fetch(`${BK_API}/positions`).then((r) => json<{ positions: PositionRow[] }>(r));
export const apiGetAnalytics = () => fetch(`${BK_API}/portfolio/analytics`).then((r) => json<PortfolioAnalytics>(r));

export const apiGetDividends = (status = 'upcoming') => fetch(`${BK_API}/calendar/dividends?status=${status}`).then((r) => json<{ calendar: CalendarRow[] }>(r));
export const apiGetEarnings = () => fetch(`${BK_API}/calendar/earnings`).then((r) => json<{ calendar: CalendarRow[] }>(r));
export const apiGetIpos = () => fetch(`${BK_API}/calendar/ipos`).then((r) => json<{ calendar: CalendarRow[] }>(r));

export const apiGetWatchlists = () => fetch(`${BK_API}/watchlists`).then((r) => json<{ watchlists: Watchlists }>(r));
export const apiCreateWatchlist = (name: string) => fetch(`${BK_API}/watchlists?name=${encodeURIComponent(name)}`, { method: 'POST' }).then((r) => json<{ name: string; symbols: string[] }>(r));
export const apiAddWatchSymbol = (name: string, symbol: string) => post(`${BK_API}/watchlists/${encodeURIComponent(name)}/symbols?symbol=${encodeURIComponent(symbol)}`, {});
export const apiGetAlerts = () => fetch(`${BK_API}/alerts`).then((r) => json<{ alerts: Alert[] }>(r));
export const apiCreateAlert = (body: { symbol: string; condition: string; price: number; note: string }) => post<Alert>(`${BK_API}/alerts`, body);
export const apiCheckAlerts = () => post<{ checked: number; triggered: Alert[] }>(`${BK_API}/alerts/check`, {});

// ---------------------------------------------------------------------------
// Broker AI & Analytics (v2.1): chat, news, strategies, risk, performance
// ---------------------------------------------------------------------------
export interface BrokerChatMessage {
  role: 'user' | 'assistant';
  content: string;
  ts?: number;
  toolUsed?: string | null;
  toolResult?: Record<string, unknown> | null;
}
export interface BrokerChatReply {
  reply: string;
  toolUsed: string | null;
  toolResult: Record<string, unknown> | null;
  sessionId: string;
  quickPrompts: { label: string; text: string }[];
  latencyMs?: number;
}
export interface NewsItem {
  id: string;
  headline: string;
  source: string;
  timestamp: string;
  sentiment: number;
  symbols: string[];
  category?: string;
  day?: string;
  country?: string;
}
// News archive fetch: date-range + country + company selection incl. OLD news.
export interface NewsArchive {
  range: { from: string; to: string; days: number };
  country: string;
  symbols: string[];
  category: string;
  count: number;
  items: NewsItem[];
  perCountry: Record<string, number>;
}
export interface NewsFilters {
  countries: string[];
  companies: { symbol: string; name: string; country: string }[];
  categories: string[];
  maxRangeDays: number;
}
// Autonomous AI agent trading desk — per-agent state and desk telemetry.
export interface AgentPosition {
  symbol: string; side: 'long' | 'short'; qty: number; avgPrice: number; last: number;
  pnl: number; entryReason?: string; openedTs?: number;
}
export interface AgentInfo {
  id: string; name: string; emoji: string; color: string; strategy: string;
  enabled: boolean; maxPositions: number; maxWeight: number;
  positions: AgentPosition[]; openPnl: number; realizedPnl: number; totalPnl: number;
  trades: number; decisions: number; lastAction?: { ts: number; symbol: string; act: string } | null;
  log: Array<{ ts: number; kind?: string; action?: string; symbol?: string; reason?: string; status?: string; side?: string; qty?: number; price?: number; pnl?: number }>
}
export interface AgentDeskState {
  agents: AgentInfo[]; cycle: number; lastCycleTs: number; lastCycleMs: number;
  totalTrades: number; globalRisk: number; portfolioValue: number;
  decisions: Array<{ ts: number; agent: string; agentName: string; action?: string; symbol?: string; reason?: string; status?: string }>;
  tradeLog: Array<{ ts: number; agent: string; agentName: string; color?: string; action?: string; symbol?: string; side?: string; qty?: number; price?: number; pnl?: number; reason?: string }>;
  paper: boolean;
}
export const apiGetAgentDesk = (): Promise<AgentDeskState> =>
  fetch(`${BK_API}/agents`).then((r) => json<AgentDeskState>(r));
export const apiRunAgentCycle = (): Promise<{ ok: boolean; cycle: number; executed: number; ms: number }> =>
  post<{ ok: boolean; cycle: number; executed: number; ms: number }>(`${BK_API}/agents/run-cycle`, {});
export const apiToggleAgent = (id: string, enabled: boolean): Promise<{ agent: string; enabled: boolean }> =>
  post<{ agent: string; enabled: boolean }>(`${BK_API}/agents/${id}/toggle`, { enabled });
export const apiSetDeskRisk = (risk: number): Promise<{ globalRisk: number }> =>
  post<{ globalRisk: number }>(`${BK_API}/agents/risk`, { risk });
export const apiFlattenAgent = (id: string): Promise<{ agent: string; closed: number }> =>
  post<{ agent: string; closed: number }>(`${BK_API}/agents/${id}/flatten`, {});
export const apiResetAgentDesk = (): Promise<{ reset: boolean }> =>
  post<{ reset: boolean }>(`${BK_API}/agents/reset`, {});

export interface SentimentSummary {
  marketSentiment: number;
  bias: string;
  bullishCount: number;
  bearishCount: number;
  neutralCount: number;
  positivePct: number;
  count?: number;
  symbols?: Record<string, { symbol: string; name: string; sentiment: number }>;
}
export interface StrategyMeta { id: string; name: string; bias: string; risk: string; description: string; }
export interface StrategyAnalysis {
  strategy: string; name: string; risk: string; symbol: string; underlying: number;
  currency: string; expiry: string; maxProfit: number | null; maxProfitUnlimited: boolean;
  maxLoss: number; breakevenPoints: number[]; marginRequired: number; netPremium: number;
  riskRewardRatio: number | null; legs: { side: string; option: string; strike: number; premiumPerShare: number }[];
  pnlAtExpiry: { price: number; pnl: number }[]; status: string;
}
export interface RiskReport {
  generatedAt: string; riskScore: number; riskBand: string;
  var: { varAmount: number; varPct: number; confidence: number; horizonDays: number; [k: string]: unknown };
  expectedShortfall: Record<string, unknown>;
  beta: { beta: number; [k: string]: unknown };
  stress: { scenarios: { id: string; name: string; severity: string; impactPct: number; description: string; hedge?: string }[] };
  concentration: { classification: string; [k: string]: unknown };
}
export interface EquityCurve {
  accountId: string; currency: string; startValue: number; endValue: number;
  startDate: string; endDate: string; totalReturnPct: number; high: number; low: number;
  days: { date: string; value: number }[];
}

export const apiBrokerChat = (body: { message: string; sessionId?: string; useLLM?: boolean }) =>
  post<BrokerChatReply>(`${BK_API}/ai/chat`, body);
export const apiBrokerChatQuickPrompts = () =>
  fetch(`${BK_API}/ai/chat/quick-prompts`).then((r) => json<{ prompts: { label: string; prompt: string }[]; sessions: { id: string; messages: number }[] }>(r));
export const apiBrokerChatHistory = (sessionId: string) =>
  fetch(`${BK_API}/ai/chat/history?sessionId=${encodeURIComponent(sessionId)}`).then((r) => json<{ sessionId: string; messages: BrokerChatMessage[] }>(r));

export const apiGetNews = (count = 20, symbols?: string) =>
  fetch(`${BK_API}/news?count=${count}${symbols ? `&symbols=${encodeURIComponent(symbols)}` : ''}`).then((r) => json<{ items: NewsItem[]; [k: string]: unknown }>(r));
export const apiGetSentiment = (symbols?: string) =>
  fetch(`${BK_API}/news/sentiment${symbols ? `?symbols=${encodeURIComponent(symbols)}` : ''}`).then((r) => json<SentimentSummary>(r));
export const apiGetSymbolSentiment = (symbol: string) =>
  fetch(`${BK_API}/news/sentiment/${encodeURIComponent(symbol)}`).then((r) => json<SentimentSummary>(r));

// Purpose: Fetch news with date-range / country / company filters — `days` reaches
// into the deterministic archive for OLD news; fromDate/toDate override the range.
export const apiGetNewsArchive = (opts: {
  count?: number; days?: number; country?: string; symbols?: string;
  fromDate?: string; toDate?: string; category?: string;
} = {}) => {
  const p = new URLSearchParams();
  if (opts.count) p.set('count', String(opts.count));
  if (opts.days) p.set('days', String(opts.days));
  if (opts.country) p.set('country', opts.country);
  if (opts.symbols) p.set('symbols', opts.symbols);
  if (opts.fromDate) p.set('fromDate', opts.fromDate);
  if (opts.toDate) p.set('toDate', opts.toDate);
  if (opts.category) p.set('category', opts.category);
  return fetch(`${BK_API}/news/archive?${p.toString()}`).then((r) => json<NewsArchive>(r));
};
export const apiGetNewsFilters = () =>
  fetch(`${BK_API}/news/filters`).then((r) => json<NewsFilters>(r));

export const apiGetStrategies = () =>
  fetch(`${BK_API}/strategies`).then((r) => json<{ count: number; strategies: StrategyMeta[] }>(r));
export const apiAnalyzeStrategy = (body: { strategy: string; symbol: string; strike1?: number; strike2?: number; expiry?: string }) =>
  post<StrategyAnalysis>(`${BK_API}/strategies/analyze`, body);
export const apiSuggestStrategy = (symbol: string, bias = 'neutral') =>
  fetch(`${BK_API}/strategies/suggest/${encodeURIComponent(symbol)}?bias=${encodeURIComponent(bias)}`).then((r) => json<Record<string, unknown>>(r));

export const apiGetRiskReport = () => fetch(`${BK_API}/risk/report`).then((r) => json<RiskReport>(r));
export const apiGetRiskVar = (confidence = 0.95, horizonDays = 1) =>
  fetch(`${BK_API}/risk/var?confidence=${confidence}&horizonDays=${horizonDays}`).then((r) => json<Record<string, unknown>>(r));
export const apiGetRiskStress = () =>
  fetch(`${BK_API}/risk/stress`).then((r) => json<{ scenarios: RiskReport['stress']['scenarios'] }>(r));
export const apiGetRiskConcentration = () =>
  fetch(`${BK_API}/risk/concentration`).then((r) => json<Record<string, unknown>>(r));

// ---------------------------------------------------------------------------
// Live signals: consensus BUY/SELL/HOLD + Go tick engine status (v2.2)
// ---------------------------------------------------------------------------
export interface AnalystVote { broker: string; style: string; side: string; conviction: number; note: string; }
export interface TradeSignal {
  symbol: string; name: string; country?: string; currency: string;
  side: 'BUY' | 'SELL' | 'HOLD'; score: number; strength: number;
  price: number; changePct: number; target: number | null; stop: number | null;
  reasons: string[];
  analystConsensus: { buys: number; sells: number; holds: number; label: string };
  analysts: AnalystVote[];
  fundamentals?: { pe?: number; epsGrowth?: number; divYield?: number; rsi?: number };
  sources: string[]; source: string; paper: boolean; ts: number;
}
export interface SignalsResponse {
  generatedAt: string; latencyMs: number; scanned: number;
  counts: { buy: number; sell: number; hold: number };
  sourcesActive: string[]; disclaimer: string;
  signals: TradeSignal[]; all: TradeSignal[];
}
export interface TickEngineStatus {
  ok: boolean; engine: string; symbols?: number; subscribers?: number;
  ticksPushed?: number; uptimeSec?: number; version?: string;
  sideCounts?: { BUY: number; SELL: number; HOLD: number };
  note?: string;
}

export const apiGetSignals = (limit = 12, side?: string, includeLive = true) =>
  fetch(`${BK_API}/signals?limit=${limit}${side ? `&side=${side}` : ''}&includeLive=${includeLive}`).then((r) => json<SignalsResponse>(r));
export const apiGetSymbolSignal = (symbol: string) =>
  fetch(`${BK_API}/signals/${encodeURIComponent(symbol)}`).then((r) => json<TradeSignal>(r));
export const apiGetTickEngineStatus = () =>
  fetch(`${BK_API}/tickengine/status`).then((r) => json<TickEngineStatus>(r));

// ---------------------------------------------------------------------------
// Advanced risk (Monte Carlo / Kelly), stat-arb pairs, NL orders, prompt library
// ---------------------------------------------------------------------------
export interface MonteCarloResult {
  generatedAt: string; engine?: string; latencyMs?: number; paths: number; horizonDays: number;
  portfolio: { marketValueUsd: number; cashUsd: number; accountUsd: number; positions: number; topHoldings: { symbol: string; valueUsd: number; beta: number }[] };
  marginCallLevel: number;
  scenarios: Record<string, {
    var95: number; var95Pct: number; var99: number; cvar95: number; cvar95Pct?: number;
    expectedReturnPct: number; maxDrawdownMedian: number; maxDrawdownP95: number;
    marginCallProb: number; p5Equity: number; portfolioVolDailyPct?: number; diversificationRatio?: number;
  }>;
  tailRiskContributions?: { symbol: string; valueUsd: number; cvarContributionUsd: number; cvarContributionPct: number }[];
  note: string;
}
export interface KellyResult {
  winRate: number; payoffRatio: number; kellyFraction: number; recommendedFraction: number;
  fractions: { optimal: number; half: number; quarter: number };
  positionSizesUsd: { optimal: number; half: number; quarter: number };
  accountEquityUsd: number; verdict: string;
}
export interface PairProfile {
  pair: string; symbolA: string; symbolB: string; sector?: string;
  correlation: number; beta: number; zScore: number; halfLifeDays: number;
  entryZ: number; exitZ: number; signal: string; quality: number; tradable: boolean;
}
export interface NLRule {
  id: string; side: string; qty: number; symbol: string; metric: string;
  direction: string; level: number; ttlDays: number; armed?: boolean;
}
export interface PromptEntry { id: string; category: string; icon: string; title: string; template: string; tool: string; defaults: Record<string, string>; }

export const apiGetMonteCarlo = (paths = 5000, horizonDays = 10) =>
  fetch(`${BK_API}/risk/montecarlo?paths=${paths}&horizonDays=${horizonDays}`).then((r) => json<MonteCarloResult>(r));
export const apiGetKelly = (winRate = 0.55, avgWin = 1.8, avgLoss = 1.0) =>
  fetch(`${BK_API}/risk/kelly?winRate=${winRate}&avgWin=${avgWin}&avgLoss=${avgLoss}`).then((r) => json<KellyResult>(r));
export const apiGetPairs = (maxPairs = 10) =>
  fetch(`${BK_API}/statarb/pairs?maxPairs=${maxPairs}`).then((r) => json<{ scannedPairs: number; tradableCount: number; pairs: PairProfile[] }>(r));
export const apiArmNLRule = (text: string) =>
  post<{ armed: boolean; rule: NLRule }>(`${BK_API}/nl-orders`, { text });
export const apiGetNLRules = () =>
  fetch(`${BK_API}/nl-orders`).then((r) => json<{ rules: NLRule[] }>(r));
export const apiEvaluateNLRules = () =>
  post<{ checked: number; fired: { id: string; outcome: { ok: boolean; detail: string } }[] }>(`${BK_API}/nl-orders/evaluate`, {});
export const apiGetPromptLibrary = () =>
  fetch(`${BK_API}/ai/prompts`).then((r) => json<{ count: number; categories: { name: string; prompts: PromptEntry[] }[] }>(r));

export const apiGetEquityCurve = (days = 90) =>
  fetch(`${BK_API}/performance/equity-curve?days=${days}`).then((r) => json<EquityCurve>(r));
export const apiGetDrawdown = () => fetch(`${BK_API}/performance/drawdown`).then((r) => json<Record<string, unknown>>(r));
export const apiGetDailyPnl = (days = 30) =>
  fetch(`${BK_API}/performance/daily-pnl?days=${days}`).then((r) => json<Record<string, unknown>>(r));
export const apiGetPerformanceMetrics = () => fetch(`${BK_API}/performance/metrics`).then((r) => json<Record<string, unknown>>(r));
export const apiGetMonthlyReturns = () => fetch(`${BK_API}/performance/monthly-returns`).then((r) => json<Record<string, unknown>>(r));

export const fmtMoney = (n: number, digits = 2) =>
  `$${n.toLocaleString(undefined, { minimumFractionDigits: digits, maximumFractionDigits: digits })}`;
export const fmtNum = (n: number, digits = 2) =>
  n.toLocaleString(undefined, { minimumFractionDigits: digits, maximumFractionDigits: digits });
export const fmtPct = (n: number) => `${n >= 0 ? '+' : ''}${n.toFixed(2)}%`;
export const pnlColor = (n: number) => (n >= 0 ? '#22c55e' : '#ef4444');
// ---------------------------------------------------------------------------
// MarketPulse — the dynamic real-time backbone (1s WS frames, zero polling)
// ---------------------------------------------------------------------------

export interface PulseFlow {
  symbol: string;
  last: number;
  imbalance: number;
  spreadBps: number;
  toxicity: number;
  vwapMid: number;
  edgeBps: number;
  flags: { kind: string; side: string; detail: string }[];
  bidVol: number;
  askVol: number;
}

export interface PulseArb {
  symbol: string;
  venues: number;
  bestBid: { venue: string; price: number };
  bestAsk: { venue: string; price: number };
  grossBps: number;
  netBps: number;
  executableSize: number;
  confidence: number;
  profitable: boolean;
}

export interface PulseFrame {
  type: string;
  ts: number;
  seq: number;
  computeMs: number | null;
  flows: PulseFlow[];
  arbitrage: PulseArb[];
  risk: { riskScore: number | null; riskBand: string; var95: number | null; breaches: { kind: string; level: string; detail: string }[] };
  alerts: { ts: number; kind: string; symbol: string; level: string; detail: string }[];
  tape: { ts: number; symbol: string; last: number; imbalance: number }[];
  headline: { mostToxic: { symbol: string; toxicity: number } | null; bestArb: { symbol: string; netBps: number; route: string } | null };
}

// Purpose: PulseTerminal's single WS connection — host-root /ws/market-pulse,
// aligned with the /ws/prices + /ws/agent-feed family (bypasses the Next proxy).
export function pulseWsUrl(): string {
  if (typeof window === 'undefined') return '/ws/market-pulse';
  if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
    return 'ws://localhost:8189/ws/market-pulse';
  }
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${window.location.host}/ws/market-pulse`;
}

export const apiGetPulseSnapshot = () =>
  fetch(`${BK_API}/pulse`).then((r) => json<PulseFrame>(r));
