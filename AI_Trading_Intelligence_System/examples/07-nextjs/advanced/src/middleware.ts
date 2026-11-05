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
