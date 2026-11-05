# 7. Next.js — Deep Dive

**What it is:** Next.js is the React framework used by the repository's `frontend/` to serve the dashboard: React 18 rendering (server + client), the App Router (file-based routes, layouts, loading/error states), API route handlers, and middleware. This chapter covers the App Router, Server vs Client Components, the project structure, data fetching, route handlers, middleware, and scaling to a bank-grade order workflow. The repository's frontend runs Next 14 with TypeScript (`frontend/package.json`), pages under `frontend/src/app/`, and a `next.config.js` rewrite that proxies `/api/*` to the FastAPI backend on `:8189`.

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide what must be interactive vs server-rendered | Page inventory, choose SSR/CSR/RSC per page, decide API surface | Route map, data-fetch plan | `frontend/src/app/*` (12 dashboard pages) | **MAS** decide what data each page exposes |
| Discover | Confirm backend + websocket contracts | Read `src/api/*` and `src/api/ws.py`; check rewrite target | API contract notes | `frontend/next.config.js` rewrite → `localhost:8189` | **IM8** classification; **PDPA-GDPR** PII minimisation |
| Design | Design routes, layouts, components, middleware | `layout.tsx`/`page.tsx` split, `'use client'` boundaries, error/loading files | Component + route design | `frontend/src/app/page.tsx`, `frontend/src/components/` | Code review; accessibility review |
| Build | Implement pages, hooks, charts | Typed TSX, recharts, useWebSocket, safe.ts | Pages + components | `frontend/src/lib/useWebSocket.ts`, `LiveChart.tsx` | **IM8** secure-coding; no secrets in client bundles |
| Validate | Prove build, hydration, data safety | `npm run build` (type + bundle), manual QA vs backend | Green build, QA notes | `frontend/package.json` scripts | **IM8** code review; XSS review |
| Release | Ship the frontend | `next build`/`next start` or static export | Deploy record | `frontend/next.config.js`, `docker/` | **IM8** change management |
| Operate | Keep the SPA fast and correct | RUM, reconnection, error boundaries, server monitoring | Metrics, alerts | `useWebSocket.ts` reconnect (`frontend/src/lib/useWebSocket.ts:74`), `src/observability/` | **MAS** operational resilience |
| Improve | Iterate on UX and feeds | A/B tests, reduce bundle, refine charts | Roadmap | `frontend/src/utils/safe.ts` hardening | **Model-risk** re-validate AI panels |

## 2. How It Really Works — Internals

```
 Browser ──GET /dashboard──▶ Next.js server
                              │
                              ▼
                     App Router matches file route
                     layout.tsx ──▶ (nested layouts) ──▶ page.tsx
                              │
                              ├── Server Components (async, fetch data) ──▶ HTML
                              ├── Client Components ('use client') ──▶ HTML + JS payload
                              │        └─ hydration: React re-renders on the client
                              └── API route handlers (/api/orders/route.ts) ──▶ JSON
                              ▲
 Middleware (src/middleware.ts) runs BEFORE routing: rate limit, headers, auth
```

Numbered flow of a request:

1. The browser requests `/dashboard`; `src/middleware.ts` runs first (matched by `config.matcher`), applying rate limiting and request-id headers before routing.
2. The App Router resolves the file route `src/app/dashboard/page.tsx` inside the root `layout.tsx`.
3. Server Components execute on the server (they may `await` data), emitting HTML. Client Components (`'use client'`) are rendered once on the server too, but ship their JS to hydrate.
4. The client hydrates the tree: React attaches event handlers and reuses the server-rendered DOM (no full re-render on first paint).
5. Later navigations via `<Link>` are client-side: Next fetches the RSC payload for the new route segment and swaps it in — no full page reload.
6. Data changes arrive over WebSocket (`/ws/prices/{symbol}`, connected directly to `:8189`) and update client state.

**Core mechanism — what Next.js truly does.** Next.js builds on React: the **App Router** is a file-system router where `page.tsx` defines a route, `layout.tsx` wraps a segment (persistent across navigation), and special files `loading.tsx`/`error.tsx`/`not-found.tsx` define segment-level UI. Components are **Server Components by default** — they run only on the server, can `await` data directly, and never ship their JS; `'use client'` opts into a Client Component that hydrates in the browser. This lets the app fetch from the backend, the database, or internal services without exposing secrets. **Route handlers** (`route.ts`/`route.js`) are the API endpoints, replacing the old `pages/api`; they export `GET`/`POST`/… functions and return `NextResponse`. **Middleware** (`src/middleware.ts`) runs in a constrained runtime *before* routing on every request matching `config.matcher` — the right place for auth checks, rate limiting, and header injection. Data fetching in Server Components defaults to static (prerendered at build time); `export const dynamic = 'force-dynamic'` opts into per-request rendering. In the repository, the heavy lifting lives in FastAPI; Next is mostly a thin server-rendered shell + client dashboard that talks to `:8189` through the rewrite.

Failure modes:

| Failure | What happens | Mitigation |
|---|---|---|
| Backend down during SSR | Page fails to render | `error.tsx` boundary + `loading.tsx`; fallback data |
| Client bundle leaks secrets | Env vars exposed in browser | Only `NEXT_PUBLIC_*` is client-visible; server envs stay in Node |
| WebSocket not proxied | Real-time feeds never connect | Direct backend URL in `useWebSocket.ts:38` |
| Hydration mismatch (clock/dates) | Console warnings, flicker | Render date only after mount (`frontend/src/app/page.tsx:121`) |
| Slow server render | Empty screen during navigation | `loading.tsx` Suspense fallback; streaming |
| Infinite revalidation loop | Excessive backend load | `revalidate`/`force-dynamic` chosen deliberately per route |
| Error in a client page | Segment crashes | `error.tsx` (client boundary) with `reset` |

## 3. Repo Reference Implementation

- **`frontend/next.config.js`** — `async rewrites()` proxies `/api/:path*` → `http://localhost:8189/api/:path*` so pages can call `/api/v1/...` in the same origin. WebSockets are **not** proxied, so the hooks connect straight to `:8189` (documented in `frontend/src/lib/useWebSocket.ts:7-12`).
- **`frontend/src/app/page.tsx`** — `'use client'` main dashboard: `useFetch` (`page.tsx:18`), `arraySafe` (`page.tsx:37`), a nav `pages` array (`page.tsx:45`) switching SPA views, and `MarketClock` (`page.tsx:121`) that renders the time only after mount to avoid hydration mismatch.
- **`frontend/src/app/chat/page.tsx`, `frontend/src/app/rag/page.tsx`, `frontend/src/app/agents/page.tsx`, `frontend/src/app/domains/page.tsx`** — small client pages POSTing to `/api/v1/chat`, `/rag/*`, `/agents/*`, and a catalogue UI; each shows the fetch-and-render pattern.
- **`frontend/src/lib/useWebSocket.ts`** — `usePriceStream` (`:48`), `useWatchlistStream` (`:101`), `useAgentFeed` (`:161`); reconnection with exponential backoff 1s→30s (`:14`, `:74-81`).
- **`frontend/src/components/`** — `LiveChart.tsx`, `AgentLiveFeed.tsx`, `AgentNetwork3D.tsx`, `CorrelationHeatmap.tsx`, `RegimeCard.tsx`, `VolSurface3D.tsx`, `LiveAnalyticsBar.tsx` — the visual components the dashboard composes.
- **`frontend/src/utils/safe.ts`** — `safeArray` (`:10`), `safeNumber` (`:22`), `fetchJSON` (`:55`) make the UI immune to shape drift from the backend.
- **`frontend/tailwind.config.js` / `postcss.config.js`** — Tailwind scans `./src/**/*.{js,ts,jsx,tsx,mdx}`.
- **`frontend/package.json`** — Next `^14.1.0`, React 18.2, recharts `^2.10`; scripts `dev` (port 4567), `build`, `start`, `lint`.

## 4. Level 1 — Basic · Simple Project

**What:** A single server-rendered page with zero client JS: the classic "SSR table" demo.

**Full code:** `examples/07-nextjs/simple/` (Next 14 App Router + TypeScript). Main file `src/app/page.tsx`:

```tsx
// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/simple/src/app/page.tsx
// Purpose: A Server Component (no 'use client') — rendered into HTML on the
//          server at request time (SSR) with zero client-side JS for the page
//          shell. Also statically prerendered at build time by default.
// Important: This is RSC in action — the component never ships to the browser;
//            its output HTML does. Data fetching here runs on the server.

type Symbol = { symbol: string; price: number; changePct: number };

// Purpose: Simulated server-side data fetch (replace with DB/API call).
// Important: Because this runs on the server, secrets used inside it never
//            reach the client bundle.
async function getQuotes(): Promise<Symbol[]> {
  return [
    { symbol: 'AAPL', price: 192.4, changePct: 1.2 },
    { symbol: 'MSFT', price: 421.3, changePct: -0.4 },
    { symbol: 'NVDA', price: 128.9, changePct: 2.7 },
    { symbol: 'TSLA', price: 248.2, changePct: 0.8 },
  ];
}

// Purpose: Server component that renders the table directly to HTML.
export default async function HomePage() {
  const quotes = await getQuotes();
  return (
    <main>
      <h1>Market summary (SSR)</h1>
      <table style={{ borderCollapse: 'collapse', width: 420 }}>
        <thead>
          <tr style={{ textAlign: 'left' }}>
            <th style={th}>Symbol</th>
            <th style={th}>Price</th>
            <th style={th}>Change</th>
          </tr>
        </thead>
        <tbody>
          {quotes.map((q) => (
            <tr key={q.symbol}>
              <td style={td}>{q.symbol}</td>
              <td style={td}>${q.price.toFixed(2)}</td>
              <td style={{ ...td, color: q.changePct >= 0 ? '#16a34a' : '#dc2626' }}>
                {q.changePct >= 0 ? '+' : ''}{q.changePct.toFixed(2)}%
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p style={{ color: '#64748b', fontSize: 13 }}>Rendered as HTML on the server — no hydration JS needed.</p>
    </main>
  );
}

const th = { border: '1px solid #cbd5e1', padding: 8, background: '#f1f5f9' };
const td = { border: '1px solid #cbd5e1', padding: 8 };
```

(Full project: `package.json`, `next.config.js`, `src/app/layout.tsx`.)

**What it teaches:**
- The App Router: `app/page.tsx` + root `app/layout.tsx` (the `<html>`/`<body>` wrapper).
- Server Components run on the server and can `await` data; zero client JS for this page.
- `async` components and top-level `const th/td` styles (module scope, no re-render).
- This is exactly how the repo's real dashboard shell is served before hydration.

## 5. Level 2 — Medium · Medium Project

**What:** SSR landing page + interactive client page + a route handler (API endpoint). This matches the repo shape: a small number of server pages and heavier client views.

**Architecture:**

```
 src/app/
   layout.tsx            (root layout)
   page.tsx              (SSR landing page — shows server timestamp)
   quote/page.tsx        ('use client' — fetches the API route, interactive)
   api/quote/route.ts    (GET /api/quote?symbol=...  → JSON)
```

**Code:** `examples/07-nextjs/medium/` — key files:

```tsx
// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/medium/src/app/api/quote/route.ts
// Purpose: Route handler (API endpoint) under the App Router. Handles GET with
//          an optional ?symbol= query and returns JSON. Runs on the server.
// Important: Route handlers are the App Router replacement for pages/api
//            functions; they support streaming and can be colocated with the
//            pages that consume them.
import { NextRequest, NextResponse } from 'next/server';

export const dynamic = 'force-dynamic';

const QUOTES: Record<string, { price: number; changePct: number }> = {
  AAPL: { price: 192.4, changePct: 1.2 },
  MSFT: { price: 421.3, changePct: -0.4 },
  NVDA: { price: 128.9, changePct: 2.7 },
};

export async function GET(request: NextRequest) {
  const symbol = (request.nextUrl.searchParams.get('symbol') || 'AAPL').toUpperCase();
  const quote = QUOTES[symbol];
  if (!quote) {
    return NextResponse.json({ error: `unknown symbol ${symbol}` }, { status: 404 });
  }
  return NextResponse.json({ symbol, ...quote, ts: Date.now() });
}
```

```tsx
// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/medium/src/app/quote/page.tsx
// Purpose: Client Component ('use client') — interactive page that fetches the
//          /api/quote route handler and renders the result with client state.
// Important: The boundary is explicit: only this subtree is hydrated in the
//            browser; the surrounding layout/page stay server-rendered.
'use client';

import { useCallback, useEffect, useState } from 'react';

// Purpose: Define the wire contract matching the route handler response.
type Quote = { symbol: string; price: number; changePct: number; ts: number };

export default function QuotePage() {
  const [symbol, setSymbol] = useState('AAPL');
  const [quote, setQuote] = useState<Quote | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const res = await fetch(`/api/quote?symbol=${encodeURIComponent(symbol)}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
      setQuote(data);
    } catch (err) {
      setError(String(err));
    }
  }, [symbol]);

  // Purpose: Load on mount and whenever the symbol input changes.
  useEffect(() => {
    load();
  }, [load]);

  return (
    <main>
      <h1>Quote lookup</h1>
      <input
        value={symbol}
        onChange={(e) => setSymbol(e.target.value.toUpperCase())}
        style={{ padding: 8, border: '1px solid #cbd5e1', borderRadius: 6, marginRight: 8 }}
      />
      <button onClick={load} style={{ padding: '8px 16px', borderRadius: 6, cursor: 'pointer' }}>
        Fetch
      </button>
      {error && <p style={{ color: '#b91c1c' }}>{error}</p>}
      {quote && (
        <p>
          {quote.symbol} ${quote.price.toFixed(2)} ({quote.changePct >= 0 ? '+' : ''}{quote.changePct.toFixed(2)}%) —
          served at {new Date(quote.ts).toLocaleTimeString()}
        </p>
      )}
    </main>
  );
}
```

**What it teaches:**
- The `'use client'` boundary — which subtree hydrates vs stays server-rendered.
- Route handlers as typed API endpoints returning `NextResponse.json`.
- Client-side data fetching with `useEffect` + `useCallback` (same pattern as `frontend/src/app/page.tsx`).
- `export const dynamic = 'force-dynamic'` for per-request (non-cached) data.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A bank-grade order desk: edge middleware (rate limit + request id), an idempotent order submission route, a human-in-the-loop approval route with retry, and `loading.tsx`/`error.tsx` segment states. This is the Next.js analogue of the FastAPI advanced example (ch. 05) — the browser calls Next, Next calls the backend.

**Architecture:**

```
 Browser ──▶ src/middleware.ts (rate limit + x-request-id) ──▶ App Router
   src/app/orders/page.tsx            ('use client' order desk)
   src/app/api/orders/route.ts        (POST, Idempotency-Key → PENDING_APPROVAL)
   src/app/api/orders/[id]/approve/route.ts  (POST, x-approver → FILLED w/ retry)
   src/app/api/orders/store.ts        (shared in-process store — prod: DB)
   src/app/orders/loading.tsx         (segment Suspense fallback)
   src/app/orders/error.tsx           (client error boundary)
```

**Code:** `examples/07-nextjs/advanced/` — key files:

```tsx
// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/advanced/src/middleware.ts
// Purpose: Edge middleware that runs before every request: adds a request id
//          and enforces a per-IP token-bucket rate limit, returning 429 JSON
//          before the route handler allocates any work.
// Important: Middleware runs on the Edge runtime (or Node in Next 14 with
//            `runtime` set); it must be fast and side-effect-free. This is the
//            NextJS analogue of FastAPI middleware / a Web Application Firewall
//            in front of the bank API.
import { NextRequest, NextResponse } from 'next/server';

const RATE_LIMIT = 30; // requests per window
const WINDOW_MS = 60_000;
const hits = new Map<string, number[]>();

export function middleware(request: NextRequest) {
  const requestId = request.headers.get('x-request-id') || crypto.randomUUID();
  const ip = request.headers.get('x-forwarded-for')?.split(',')[0]?.trim() || 'local';

  const now = Date.now();
  const stamps = (hits.get(ip) || []).filter((t) => now - t < WINDOW_MS);
  stamps.push(now);
  hits.set(ip, stamps);

  if (stamps.length > RATE_LIMIT) {
    return NextResponse.json(
      { error: 'rate limit exceeded', retry_after_s: WINDOW_MS / 1000 },
      { status: 429, headers: { 'x-request-id': requestId } }
    );
  }

  const response = NextResponse.next();
  response.headers.set('x-request-id', requestId);
  return response;
}

export const config = {
  // Purpose: Only protect API routes; static assets and pages stay fast.
  matcher: ['/api/:path*'],
};
```

```tsx
// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/advanced/src/app/api/orders/route.ts
// Purpose: POST /api/orders — idempotent order submission. A repeated
//          Idempotency-Key header replays the original order instead of
//          creating a duplicate (exactly-once semantics for retries).
// Important: Store lives in ./store.ts shared with the approve route; in a
//            real deployment the store is the shared database.
import { NextRequest, NextResponse } from 'next/server';
import { idempotency, orders, type Order } from './store';

export const dynamic = 'force-dynamic';

export async function POST(request: NextRequest) {
  const key = request.headers.get('Idempotency-Key');
  if (!key) {
    return NextResponse.json({ error: 'Idempotency-Key header required' }, { status: 400 });
  }

  // Purpose: Replay guard — same key returns the stored order untouched.
  const existing = idempotency.get(key);
  if (existing) {
    return NextResponse.json({ replayed: true, order: existing }, { status: 200 });
  }

  const body = await request.json().catch(() => null);
  const { symbol, side, quantity, price } = body || {};
  if (!symbol || !['BUY', 'SELL'].includes(side) || !Number.isFinite(quantity) || quantity <= 0) {
    return NextResponse.json({ error: 'invalid order payload' }, { status: 422 });
  }

  const order: Order = {
    orderId: `ord-${crypto.randomUUID().slice(0, 8)}`,
    idempotencyKey: key,
    symbol,
    side,
    quantity,
    price: Number(price),
    status: 'PENDING_APPROVAL',
    createdAt: Date.now(),
  };
  orders.set(order.orderId, order);
  idempotency.set(key, order);
  return NextResponse.json({ order }, { status: 201 });
}
```

```tsx
// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/advanced/src/app/api/orders/[id]/approve/route.ts
// Purpose: POST /api/orders/{id}/approve — the human-in-the-loop gate.
//          Requires an authenticated x-approver header; only then does the
//          order transition PENDING_APPROVAL -> FILLED with an execution ref.
//          A small retry loop absorbs transient venue failures.
import { NextRequest, NextResponse } from 'next/server';
import { orders, type Order } from '../../store';

export const dynamic = 'force-dynamic';

// Purpose: Simulated flaky venue with an in-process retry loop (max 3).
async function executeAtVenue(order: Order): Promise<string> {
  for (let attempt = 1; attempt <= 3; attempt += 1) {
    try {
      if (Math.random() < 0.5) throw new Error('venue timeout');
      return `exec-${crypto.randomUUID().slice(0, 8)}`;
    } catch (err) {
      if (attempt === 3) throw err;
      await new Promise((resolve) => setTimeout(resolve, attempt * 50));
    }
  }
  throw new Error('unreachable');
}

export async function POST(request: NextRequest, { params }: { params: { id: string } }) {
  const approver = request.headers.get('x-approver');
  if (!approver) {
    return NextResponse.json({ error: 'x-approver header required' }, { status: 401 });
  }

  const order = orders.get(params.id);
  if (!order) {
    return NextResponse.json({ error: 'order not found' }, { status: 404 });
  }
  if (order.status !== 'PENDING_APPROVAL') {
    return NextResponse.json({ error: `order already ${order.status}` }, { status: 409 });
  }

  try {
    const execRef = await executeAtVenue(order);
    order.status = 'FILLED';
    order.execRef = execRef;
    return NextResponse.json({ order, approvedBy: approver });
  } catch (err) {
    order.status = 'FAILED';
    return NextResponse.json({ error: 'venue unavailable', reason: String(err) }, { status: 503 });
  }
}
```

(The client `orders/page.tsx`, `loading.tsx`, `error.tsx`, and shared `store.ts` are in the example folder.)

**Compliance, cost & SLO:**
- **MAS/IM8:** middleware injects `x-request-id` for traceability; the approve route requires an authenticated approver header (in production: full authN/authZ); the state machine `PENDING_APPROVAL → FILLED` enforces the HITL gate server-side.
- **PDPA-GDPR:** only trade data is handled; error responses never echo the request body or headers.
- **PCI-DSS:** the route validates `side ∈ {BUY, SELL}` and numeric quantity before storage; no card data anywhere in this slice.
- **Cost controls:** middleware rate limiting (429) bounds server load before handlers run; idempotency keys prevent duplicate venue calls; retries capped at 3.
- **SLO targets:** order submit p95 < 200 ms (local); approval p95 < 500 ms including one retry; zero duplicate fills under retry (idempotency); 100% of approvals attributed to a named approver; graceful 503 + FAILED state when the venue is down.

**What it teaches:**
- Edge middleware as the first defense layer (rate limiting, request tracing).
- Idempotency keys for exactly-once submission semantics.
- HITL approval as a route-level gate with a state machine and retry.
- `loading.tsx`/`error.tsx` as segment-level UX states.
- Dynamic route params (`[id]`) and route colocation.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 1 SSR page | 2 pages + 1 API route | Order desk + 2 API routes + middleware |
| Architecture | RSC only | RSC + client page + route handler | Middleware + shared store + HITL + segments |
| Dependencies | next, react | next, react | next, react |
| Latency | Build-time (static) | Per-request SSR | p95 submit < 200 ms |
| Reliability | Static | Client error handling | Idempotency + retry + rate limit + error boundary |
| Compliance | None | None | MAS/IM8 HITL, approver attribution |
| Cost | ~0 | ~0 | Rate limiting bounds load |
| Team size | 1 | 1–2 | 3–8 |
| Observability | — | Client fetch status | x-request-id tracing, 429/5xx states |

## 8. Verification

```powershell
cd examples/07-nextjs/simple      ; npm install ; npm run build ; npm run start
cd examples/07-nextjs/medium      ; npm install ; npm run build ; npm run start
cd examples/07-nextjs/advanced    ; npm install ; npm run build ; npm run start
```

Then:
- **simple:** `http://localhost:3000` shows the SSR quote table; view-source proves the rows are in the initial HTML (no client fetch).
- **medium:** `/` shows a per-request server timestamp; `/quote` fetches `/api/quote?symbol=MSFT` and updates on input change; an unknown symbol returns 404 → error message.
- **advanced:** `/orders` submits with a fixed `Idempotency-Key` (shown on screen) → `PENDING_APPROVAL`; Approve fills it (venue is flaky, so you may see the retry path); replaying the same key returns the original order (`replayed: true`); hitting `/api/orders` >30 times in 60 s returns 429 from middleware. Curl examples:

```powershell
curl.exe -s -X POST http://localhost:3000/api/orders -H "Content-Type: application/json" -H "Idempotency-Key: demo-1" -d '{"symbol":"AAPL","side":"BUY","quantity":100,"price":190}'
curl.exe -s -X POST http://localhost:3000/api/orders -H "Content-Type: application/json" -H "Idempotency-Key: demo-1" -d '{"symbol":"AAPL","side":"BUY","quantity":100,"price":190}'   # replay → replayed:true
curl.exe -s -X POST http://localhost:3000/api/orders/ord-xxxxxxxx/approve -H "x-approver: trader.jane@bank.example"
```

These examples require Node 18+; they were authored to build with Next 14 and are not executed in this repository's CI.
