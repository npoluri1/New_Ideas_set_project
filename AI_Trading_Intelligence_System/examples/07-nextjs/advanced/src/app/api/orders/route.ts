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
