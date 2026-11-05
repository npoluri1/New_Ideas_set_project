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
