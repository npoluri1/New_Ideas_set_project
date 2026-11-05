// AUTO-DOCUMENTATION: logical comments: frontend/src/lib/brokerApi_futures.ts
// Purpose: Shared number formatters for the futures board — currency-aware price and
// change formatting reused by the /broker/futures page.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

export const fmtPrice = (n: number, currency: string) =>
  (currency === 'USD' ? '$' : `${currency} `) + n.toLocaleString(undefined, { maximumFractionDigits: 2 });

export const fmtPct = (n: number) => `${n >= 0 ? '+' : ''}${n.toFixed(2)}%`;

export const pnlColor = (n: number) => (n >= 0 ? '#22c55e' : '#ef4444');