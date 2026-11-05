# 6. ReactJS — Deep Dive

**What it is:** React is the JavaScript library this repository uses to build the interactive trading dashboard frontend (in `frontend/`, inside a Next.js app — see chapter 07). React's model is a *component tree*: small functions that declare what the UI should look like given props and state; the library reconciles that declaration against the real DOM. This chapter explains components, props/state, hooks, the Virtual DOM and reconciliation, and event handling — then scales from a counter to a bank-grade order ticket with retry, idempotency, and a human-in-the-loop approval gate.

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide which screens and which real-time feeds the dashboard needs | User stories for trader workflow, define live vs on-demand data | Screen map, data-feed requirements | `frontend/src/app/page.tsx` (12 dashboard pages) | **MAS** fair-marketing: dashboards must not misrepresent risk |
| Discover | Understand available backend endpoints | Map `/api/v1/*` + `/ws/*` to UI needs | Endpoint-to-component map | `src/api/*.py`, `frontend/src/app/chat/page.tsx:35` | **IM8** data classification of what the UI renders |
| Design | Design components, state shape, and data flow | Component tree, lifted state, hooks, safe shape helpers | Component architecture | `frontend/src/components/*`, `frontend/src/lib/useWebSocket.ts`, `frontend/src/utils/safe.ts` | Design review; **PDPA-GDPR** minimised display of PII |
| Build | Implement components with the repo's conventions | `'use client'` markers, hooks, recharts charts, memo | Components, pages | `frontend/src/app/page.tsx:1`, `frontend/src/components/LiveChart.tsx` | **IM8** secure-coding; secrets never in client code |
| Validate | Prove the UI renders and behaves | `npm run build` (type + bundle check), manual flows, hydration checks | Green build, acceptance notes | `frontend/package.json` scripts, `tsconfig.json` | **IM8** code review; XSS review of rendered data |
| Release | Ship the frontend | Next build/export, static/CDN or server deploy | Bundle, deploy record | `frontend/next.config.js`, `docker/` | **IM8** change management |
| Operate | Keep it fast and correct | Performance budgets, error boundaries, websocket reconnection, monitoring | RUM metrics, alerts | `useWebSocket.ts` reconnection (`frontend/src/lib/useWebSocket.ts:74`), `src/observability/` | **MAS** operational resilience |
| Improve | Iterate on UX and feeds | A/B tests, reduce bundle, better real-time paths | Roadmap, perf reports | `frontend/src/utils/safe.ts` hardening, page re-works | **Model-risk** re-validate AI panels |

## 2. How It Really Works — Internals

```
 <React.StrictMode>
   └─ <App/>                       (root component)
        ├─ state hook             useState / useRef / useMemo / useEffect
        ├─ <Ticker/>              props-only (presentational)
        └─ <Watchlist/>           props + events (callbacks to parent)
                │
                ▼
   React element tree ──▶ Virtual DOM ──▶ diff (reconciliation) ──▶ real DOM
   (JSX compiles to createElement calls; render() builds a new tree each update)
```

Numbered flow of a UI update:

1. The user clicks a button; React attaches delegated event listeners at the root.
2. The event handler calls a state setter (`setSymbol(...)`); React schedules a re-render.
3. On render, the component function runs again and returns a new element tree; React builds a *Virtual DOM* (plain JS objects describing the tree).
4. React diffs the new tree against the previous one (**reconciliation**): components whose props/state are unchanged are skipped (`React.memo` helps here), and changed elements produce the minimal set of DOM mutations.
5. React commits those mutations to the real DOM and flushes effects (`useEffect`) afterwards.
6. Event handlers attached via `onX` in JSX are wired to the DOM through React's synthetic event system, which normalises behaviour across browsers.

**Core mechanism — what React truly does.** JSX is sugar for `React.createElement(type, props, children)`, which returns a plain object — *nothing renders anything yet*. `createRoot(...).render(<App/>)` creates a root and runs `App()`, producing the element tree. When state changes, React *re-runs the function components whose state/hooks changed* and compares the output with the previous render using the element type + `key` as identity: same type → reconcile in place; different type → unmount and mount fresh; list items are matched by `key`. This is why keys must be stable (`examples/06-reactjs/simple` Watchlist). Hooks are functions that attach to the *currently rendering* component instance in call order — `useState` returns `[value, setter]`, `useEffect(fn, deps)` runs `fn` after paint (and the returned cleanup before the next effect / on unmount), `useMemo` caches a derived value between renders. Because render must be pure, side effects belong in effects or event handlers, never in the render body. React 18's StrictMode double-invokes effects in development to surface bugs. Class components still exist for one feature: **error boundaries** (`componentDidCatch`), because function components cannot catch render errors in their own subtree.

Failure modes:

| Failure | What happens | Mitigation |
|---|---|---|
| Component throws during render | Whole tree unmounts (blank screen) | Error boundary class component at root (`examples/06-reactjs/advanced`) |
| Effect without cleanup | Interval/websocket keeps running after unmount, memory leak | Cleanup function in `useEffect` (`useTicker.js`, `useWebSocket.ts:89`) |
| Backend returns wrong shape | `TypeError` reading `data.foo` | Defensive helpers `safe.ts` (`frontend/src/utils/safe.ts:10`) |
| Websocket drops | Stale prices, silent | Exponential-backoff reconnect (`frontend/src/lib/useWebSocket.ts:74-81`) |
| Large list re-renders fully | Janky UI | `React.memo` + stable keys + `useMemo` filtering |
| SSR/CSR clock mismatch | Hydration warnings | `useState(null)` until mount (`frontend/src/app/page.tsx:121`) |
| Double-submit on slow network | Duplicate orders | Idempotency key per submission (`useIdempotentSubmit.js`) |

## 3. Repo Reference Implementation

The repository's `frontend/` is a real Next.js app whose pages are React 18 client components:

- **`frontend/src/app/page.tsx`** — the main dashboard is one big `'use client'` component. `useFetch(url, deps)` (`page.tsx:18`) wraps `fetch` + `useState`/`useEffect` into a tiny data hook; `arraySafe()` (`page.tsx:37`) flattens backend dict-vs-array shapes; the nav (`pages` array at `page.tsx:45`) switches SPA views with `useState` (`activePage` at `page.tsx:42`). `MarketClock` (`page.tsx:121`) shows the hydration-safe "render only after mount" pattern.
- **`frontend/src/components/LiveChart.tsx`** — a `'use client'` recharts `ComposedChart` (`LiveChart.tsx:7`) that merges REST history (`/api/v1/trading/market/historical/{symbol}`) with the live websocket tick via `usePriceStream` (`LiveChart.tsx:16`), mutating the last candle or opening a new one.
- **`frontend/src/components/AgentLiveFeed.tsx`** — `useAgentFeed` (`AgentLiveFeed.tsx:6`) renders the `/ws/agent-feed` stream; `tone()` and `describe()` (`AgentLiveFeed.tsx:10,31`) map event types to colours/labels. The other visual components — `AgentNetwork3D`, `CorrelationHeatmap`, `RegimeCard`, `VolSurface3D`, `LiveAnalyticsBar` — are similarly props-driven, self-contained visualisations.
- **`frontend/src/lib/useWebSocket.ts`** — the hook layer that makes live data "just work": `wsUrl()` (`useWebSocket.ts:38`) points straight at backend `:8189` (Next dev proxy doesn't proxy WS, per the header comment at lines 7–12); `usePriceStream` (`useWebSocket.ts:48`), `useWatchlistStream` (`useWebSocket.ts:101`), and `useAgentFeed` (`useWebSocket.ts:161`) each implement the same reconnect-with-exponential-backoff lifecycle and cancel on unmount.
- **`frontend/src/utils/safe.ts`** — pure defensive helpers: `safeArray` (`safe.ts:10`), `safeNumber` (`safe.ts:22`), `fetchJSON` (`safe.ts:55`). This is the "never trust the wire" layer.
- **`frontend/tailwind.config.js`** — `content: ['./src/**/*.{js,ts,jsx,tsx,mdx}']` lets Tailwind tree-shake styles.
- **`frontend/package.json`** — React 18.2 + Next 14 + recharts 2.10; scripts `dev`/`build`/`start`/`lint`.
- **`frontend/src/app/chat/page.tsx`, `rag/page.tsx`, `agents/page.tsx`** — small `'use client'` pages that POST to `/api/v1/chat`, `/rag/*`, `/agents/*` and render results; `domains/page.tsx` is a filterable catalogue UI.

## 4. Level 1 — Basic · Simple Project

**What:** A tiny Vite + React app showing the component tree, props, state, hooks, event handling, and list rendering.

**Full code:** `examples/06-reactjs/simple/` (Vite project). Main source:

```jsx
// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/simple/src/App.jsx
// Purpose: Top-level component that composes the header, a props-driven ticker,
//          and an interactive watchlist — the classic component tree + props +
//          state + hooks + events + reconciliation demo.
// Execution guide: render <App/> from main.jsx; state changes below drive
//          React's re-render and Virtual DOM diffing.
import { useState } from 'react';
import Ticker from './components/Ticker.jsx';
import Watchlist from './components/Watchlist.jsx';

const STYLE = {
  fontFamily: 'Inter, system-ui, sans-serif',
  maxWidth: 560,
  margin: '40px auto',
  color: '#0f172a',
};

export default function App() {
  // Purpose: Lift shared state to App so Watchlist can update the ticker.
  // Important: When `symbol` changes, only components whose props changed
  //            re-render — reconciliation makes the update cheap.
  const [symbol, setSymbol] = useState('AAPL');

  return (
    <div style={STYLE}>
      <h1>React Simple — component tree</h1>
      <Ticker symbol={symbol} price={192.4} changePct={1.2} />
      <Watchlist onSelect={setSymbol} active={symbol} />
    </div>
  );
}
```

```jsx
// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/simple/src/components/Ticker.jsx
// Purpose: Pure presentational component — renders whatever props it is given.
// Important: No state here, so React can skip re-rendering it when unrelated
//            parts of the tree change (props unchanged => same output).
export default function Ticker({ symbol, price, changePct }) {
  const color = changePct >= 0 ? '#16a34a' : '#dc2626';
  return (
    <div style={{ border: '1px solid #cbd5e1', borderRadius: 10, padding: 16, marginBottom: 16 }}>
      <div style={{ fontSize: 20, fontWeight: 700 }}>{symbol}</div>
      <div style={{ fontSize: 28 }}>${price.toFixed(2)}</div>
      <div style={{ color }}>{changePct >= 0 ? '+' : ''}{changePct.toFixed(2)}% today</div>
    </div>
  );
}
```

```jsx
// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/simple/src/components/Watchlist.jsx
// Purpose: Interactive list component — owns its own selection state, renders
//          with .map(), and notifies the parent through an event-prop callback.
// Important: Keys must be stable so React can match list items across
//            re-renders instead of rebuilding them.
import { useState } from 'react';

const SYMBOLS = ['AAPL', 'MSFT', 'NVDA', 'TSLA'];

export default function Watchlist({ onSelect, active }) {
  // Local UI state; the *selected* symbol is lifted to App.
  const [hover, setHover] = useState(null);

  return (
    <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
      {SYMBOLS.map((s) => (
        <li key={s}>
          <button
            onMouseEnter={() => setHover(s)}
            onMouseLeave={() => setHover(null)}
            onClick={() => onSelect(s)}
            style={{
              width: '100%',
              padding: 10,
              marginBottom: 8,
              border: active === s ? '2px solid #2563eb' : '1px solid #cbd5e1',
              borderRadius: 8,
              background: hover === s ? '#eff6ff' : '#fff',
              cursor: 'pointer',
              textAlign: 'left',
            }}
          >
            {s}
          </button>
        </li>
      ))}
    </ul>
  );
}
```

(Full project: `main.jsx`, `vite.config.js`, `index.html`, `package.json` in the same folder.)

**What it teaches:**
- Unidirectional data flow: state lives up, events flow down (`onSelect`).
- Props are read-only; re-rendering is driven by state changes and reconciliation.
- `.map()` list rendering with stable `key`s — the identity React uses to diff.
- Local vs lifted state, and `onMouseEnter/Leave` as hover events.
- A presentational (stateless) component vs a stateful one.

## 5. Level 2 — Medium · Medium Project

**What:** A live-ticker product slice: a custom hook with a `setInterval` feed, a controlled search input, `useMemo` filtering, and `React.memo` row components.

**Architecture:**

```
 App
  ├─ useTicker(running)      -> { rows, status }   [setInterval effect + cleanup]
  ├─ useState(query)         -> controlled <input>
  ├─ useMemo(rows, query)    -> filtered list
  └─ <PriceRow row/>  × N    -> React.memo, key={symbol}
```

Module list: `hooks/useTicker.js`, `components/PriceRow.jsx`, `App.jsx`, `main.jsx`.

**Code:** `examples/06-reactjs/medium/src/App.jsx` plus the hook:

```jsx
// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/medium/src/hooks/useTicker.js
// Purpose: Custom hook that simulates a live price feed with setInterval and
//          returns { rows, status }. The hook encapsulates the timer lifecycle:
//          start on mount, cleanup on unmount, pause when `running` is false.
// Important: useEffect cleanup is mandatory — without it the interval leaks and
//            keeps updating state on an unmounted tree.
import { useEffect, useState } from 'react';

const BASE_PRICES = { AAPL: 192.4, MSFT: 421.3, NVDA: 128.9, TSLA: 248.2, META: 502.1 };

export default function useTicker(running = true, intervalMs = 500) {
  const [rows, setRows] = useState(() =>
    Object.entries(BASE_PRICES).map(([symbol, price]) => ({ symbol, price, change: 0 }))
  );
  const [status, setStatus] = useState('running');

  useEffect(() => {
    if (!running) {
      setStatus('paused');
      return undefined;
    }
    setStatus('running');
    // Purpose: Simulate a quote push every `intervalMs`.
    const id = setInterval(() => {
      setRows((prev) =>
        prev.map((row) => {
          // Random walk: keep each series roughly stable around its base.
          const drift = (Math.random() - 0.5) * 2;
          const next = Number((row.price + drift).toFixed(2));
          return { ...row, price: next, change: ((next - BASE_PRICES[row.symbol]) / BASE_PRICES[row.symbol]) * 100 };
        })
      );
    }, intervalMs);
    // Purpose: The returned function runs on unmount or when deps change.
    return () => clearInterval(id);
  }, [running, intervalMs]);

  return { rows, status };
}
```

```jsx
// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/medium/src/App.jsx
// Purpose: Live-ticker product slice: a custom hook feeds prices, a controlled
//          search input filters them, and memoised rows render the list —
//          demonstrating hooks, effects, controlled components, and memo.
// Important: The search input is *controlled* (value + onChange), so React is
//            the single source of truth for the text box.
import { useMemo, useState } from 'react';
import useTicker from './hooks/useTicker.js';
import PriceRow from './components/PriceRow.jsx';

const STYLE = {
  fontFamily: 'Inter, system-ui, sans-serif',
  maxWidth: 480,
  margin: '40px auto',
  color: '#0f172a',
};

export default function App() {
  const [running, setRunning] = useState(true);
  const [query, setQuery] = useState('');
  const { rows, status } = useTicker(running, 500);

  // Purpose: Derive the filtered list; useMemo keeps it stable unless the
  //          inputs change, so memoised PriceRows do not re-render for free.
  const visible = useMemo(
    () => rows.filter((r) => r.symbol.toLowerCase().includes(query.trim().toLowerCase())),
    [rows, query]
  );

  return (
    <div style={STYLE}>
      <h1>React Medium — live ticker</h1>
      <div style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Filter symbols..."
          style={{ flex: 1, padding: 8, border: '1px solid #cbd5e1', borderRadius: 6 }}
        />
        <button
          onClick={() => setRunning((v) => !v)}
          style={{ padding: '8px 16px', borderRadius: 6, cursor: 'pointer' }}
        >
          {running ? 'Pause' : 'Resume'}
        </button>
      </div>
      <div style={{ fontSize: 12, color: '#64748b', marginBottom: 8 }}>
        feed {status} · {visible.length} rows
      </div>
      <div style={{ border: '1px solid #e2e8f0', borderRadius: 8, overflow: 'hidden' }}>
        {visible.map((row) => (
          <PriceRow key={row.symbol} row={row} />
        ))}
      </div>
    </div>
  );
}
```

(`PriceRow.jsx` is `React.memo`-wrapped so unchanged rows skip re-render.)

**What it teaches:**
- Custom hooks encapsulate lifecycle logic and can be reused across screens.
- `useEffect` cleanup prevents timer/stream leaks — the same discipline as `useWebSocket.ts:89`.
- Controlled inputs: `value` + `onChange` make React the source of truth.
- `useMemo` + `React.memo` = skip work only when inputs actually change.
- Conditional rendering (`running ? 'Pause' : 'Resume'`).

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A bank-grade order ticket in the browser: rate-limited, idempotent submission, retry-with-backoff over a flaky venue, error boundary, a human-in-the-loop approval gate, and a live audit trail.

**Architecture:**

```
 ErrorBoundary (class, top of tree)
   └─ App
        ├─ onAudit callback ──▶ AuditTrail (events list)
        └─ OrderTicket
             ├─ useRetryWithBackoff  -> retry.run(job)      [backoff + jitter]
             ├─ useIdempotentSubmit  -> submit(key, job)    [replay guard]
             ├─ token-bucket rate check
             └─ HITL: submit → PENDING_APPROVAL → Approve → FILLED (execRef)
```

Components/hooks: `hooks/useRetryWithBackoff.js`, `hooks/useIdempotentSubmit.js`, `components/ErrorBoundary.jsx`, `components/OrderTicket.jsx`, `components/AuditTrail.jsx`, `App.jsx`.

**Key code:** `examples/06-reactjs/advanced/src/components/OrderTicket.jsx`

```jsx
// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/advanced/src/components/OrderTicket.jsx
// Purpose: Bank-grade order entry UI: rate-limited, idempotent submission,
//          retry with backoff over a flaky venue, and a human-in-the-loop
//          approval gate before execution. Emits audit events to the parent.
// Important: The HITL gate mirrors the backend pattern — the venue is only
//            contacted after a human clicks Approve.
import { useRef, useState } from 'react';
import useRetryWithBackoff from '../hooks/useRetryWithBackoff.js';
import useIdempotentSubmit from '../hooks/useIdempotentSubmit.js';

const RATE_LIMIT_PER_WINDOW = 5;
const RATE_WINDOW_MS = 20000;

export default function OrderTicket({ onAudit }) {
  const [symbol, setSymbol] = useState('AAPL');
  const [side, setSide] = useState('BUY');
  const [qty, setQty] = useState(100);
  const [price, setPrice] = useState(190.0);

  const [order, setOrder] = useState(null);       // { orderId, status, execRef }
  const [rateMsg, setRateMsg] = useState('');
  const keyRef = useRef(null);
  const stampRef = useRef([]);

  const retry = useRetryWithBackoff({ maxAttempts: 4 });
  const idem = useIdempotentSubmit(async (payload) => {
    // Purpose: The "submit to venue" job — flaky on the first attempt so the
    //          retry/backoff path is actually exercised.
    const result = await retry.run(async (attempt) => {
      if (attempt === 1 && Math.random() < 0.45) {
        const err = new Error('venue timeout (transient)');
        err.transient = true;
        throw err;
      }
      return { orderId: `ord-${Date.now().toString(36)}`, status: 'PENDING_APPROVAL' };
    });
    if (!result.ok) throw result.error;
    return result.value;
  });

  // Purpose: Client-side token-bucket rate limit mirroring the backend 429.
  const allowThrough = () => {
    const now = Date.now();
    stampRef.current = stampRef.current.filter((t) => now - t < RATE_WINDOW_MS);
    if (stampRef.current.length >= RATE_LIMIT_PER_WINDOW) {
      setRateMsg(`Rate limited — max ${RATE_LIMIT_PER_WINDOW} submissions / ${RATE_WINDOW_MS / 1000}s`);
      return false;
    }
    stampRef.current.push(now);
    setRateMsg('');
    return true;
  };

  const submit = async () => {
    if (!allowThrough()) return;
    // A stable key per submission makes retries safe and replay cheap.
    keyRef.current = keyRef.current || `key-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
    onAudit('system', 'ORDER_SUBMITTED', { key: keyRef.current, symbol, side, qty });

    const res = await idem.submit(keyRef.current, { symbol, side, qty, price });
    if (!res.ok) {
      onAudit('system', 'ORDER_FAILED', { key: keyRef.current, reason: String(res.error?.message || res.error) });
      return;
    }
    setOrder(res.value);
    onAudit('system', 'ORDER_PENDING', res.value);
  };

  const approve = async () => {
    if (!order) return;
    onAudit('trader.jane@bank.example', 'APPROVAL_GRANTED', { orderId: order.orderId });
    const fill = await retry.run(async (attempt) => {
      if (attempt <= 2 && Math.random() < 0.5) {
        const err = new Error('venue timeout (transient)');
        err.transient = true;
        throw err;
      }
      return { ...order, status: 'FILLED', execRef: `exec-${Math.random().toString(36).slice(2, 10)}` };
    });
    if (fill.ok) {
      setOrder(fill.value);
      onAudit('system', 'ORDER_FILLED', { orderId: order.orderId, execRef: fill.value.execRef });
    } else {
      onAudit('system', 'ORDER_FAILED', { orderId: order.orderId, reason: String(fill.error?.message || fill.error) });
    }
  };

  const inputStyle = {
    width: '100%', boxSizing: 'border-box', padding: 8, marginBottom: 8,
    border: '1px solid #cbd5e1', borderRadius: 6,
  };

  return (
    <div style={{ border: '1px solid #cbd5e1', borderRadius: 10, padding: 16 }}>
      <h2 style={{ marginTop: 0 }}>Order ticket</h2>
      <select value={symbol} onChange={(e) => { setSymbol(e.target.value); keyRef.current = null; }} style={inputStyle}>
        <option>AAPL</option><option>MSFT</option><option>NVDA</option><option>TSLA</option>
      </select>
      <select value={side} onChange={(e) => { setSide(e.target.value); keyRef.current = null; }} style={inputStyle}>
        <option>BUY</option><option>SELL</option>
      </select>
      <input type="number" value={qty} onChange={(e) => setQty(Number(e.target.value))} style={inputStyle} />
      <input type="number" step="0.01" value={price} onChange={(e) => setPrice(Number(e.target.value))} style={inputStyle} />

      <button onClick={submit} disabled={idem.pending} style={{ width: '100%', padding: 10, background: '#2563eb', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer' }}>
        {idem.pending ? 'Submitting...' : `Submit ${side} ${qty} ${symbol}`}
      </button>

      {retry.attempt > 0 && retry.attempt < 4 && (
        <p style={{ color: '#b45309', fontSize: 13 }}>retry attempt {retry.attempt}/4 (backoff)</p>
      )}
      {rateMsg && <p style={{ color: '#b91c1c', fontSize: 13 }}>{rateMsg}</p>}

      {order && (
        <div style={{ marginTop: 12, padding: 10, background: '#f8fafc', borderRadius: 6 }}>
          <div><b>Order</b> {order.orderId} · {order.status}</div>
          {order.status === 'PENDING_APPROVAL' && (
            <button onClick={approve} style={{ marginTop: 8, padding: '8px 16px', background: '#16a34a', color: '#fff', border: 'none', borderRadius: 6, cursor: 'pointer' }}>
              Approve &amp; execute (HITL)
            </button>
          )}
          {order.execRef && <div style={{ marginTop: 6, color: '#166534' }}>Filled via {order.execRef}</div>}
        </div>
      )}
    </div>
  );
}
```

(The supporting hooks and components are in `examples/06-reactjs/advanced/`.)

**Compliance, cost & SLO:**
- **MAS/IM8:** every user action emits an audit event (submit/pending/approval/fill/failure) into one chronological trail rendered by `AuditTrail`; approvals are attributed to a named approver — matching the server-side audit in chapter 05.
- **PDPA-GDPR:** the ticket only handles trade data (no PII); audit details are minimised.
- **PCI-DSS:** the order form schema never touches card data; a `select`/numeric-only surface keeps the attack area small.
- **Model-risk:** the HITL gate ensures no execution reaches the venue without human approval — the UI equivalent of the backend gate.
- **Cost controls:** client rate limiting bounds server load; retries cap at 4 with jittered backoff; idempotent replay avoids duplicate venue calls.
- **SLO targets:** submit round-trip p95 < 300 ms locally (retries excluded); 100% of user actions audited; zero double-executions under retry (idempotency key); graceful degradation when the venue is down (visible failure state instead of a hang).

**What it teaches:**
- Composing three resilience hooks (retry, idempotency, rate limit) with a class-based error boundary.
- The HITL state machine `PENDING_APPROVAL → APPROVED → FILLED` rendered as UI state.
- Client-side audit as a mirror of the server-side evidence trail.
- Why `useRef` (mutable, does not re-render) is right for keys/timestamps while `useState` is right for visible state.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | One screen | One live-ticker screen | Multi-pane order flow |
| Architecture | 2 components + lifted state | Custom hook + memoised rows | Error boundary + 4 hooks + HITL + audit |
| Dependencies | react + react-dom | + none (Vite tooling) | + none (all stdlib JS) |
| Latency | Instant | 500 ms feed ticks | p95 submit < 300 ms |
| Reliability | Best-effort | Cleanup on unmount | Retry/backoff, idempotency, error boundary |
| Compliance | None | None | MAS/IM8 audit trail, HITL gate |
| Cost | ~0 | ~0 | Rate limiting bounds server cost |
| Team size | 1 | 1–2 | 3–8 |
| Observability | console.log | Feed status indicator | Audit trail + failure states |

## 8. Verification

```powershell
cd examples/06-reactjs/simple      && npm install && npm run dev   # http://localhost:5173
cd examples/06-reactjs/medium      && npm install && npm run dev   # http://localhost:5174
cd examples/06-reactjs/advanced    && npm install && npm run dev   # http://localhost:5175
```

(Note: Windows PowerShell has no `&&`; run `npm install` then `npm run dev` as two commands.)

Expected behaviour:
- **simple** — clicking a symbol in the watchlist updates the ticker (lifted state); hovering highlights rows.
- **medium** — prices tick every 500 ms; `Pause` stops the feed; the search box filters rows; only changed rows re-render (open devtools > React Profiler to see memoised rows skip).
- **advanced** — submit shows retry attempts (the venue fails ~45% on first try), the order lands `PENDING_APPROVAL`, `Approve & execute` fills it after its own retries, and the audit trail logs every step. Submitting more than 5 times in 20 s shows the rate-limit message. Re-submitting the same order key replays (the hook never re-executes a cached key).

These examples require Node.js 18+; they were authored to run as-is with Vite and are not executed in this repository's CI (no `node_modules` committed).
