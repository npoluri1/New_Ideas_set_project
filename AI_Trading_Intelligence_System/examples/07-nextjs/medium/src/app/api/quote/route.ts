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
