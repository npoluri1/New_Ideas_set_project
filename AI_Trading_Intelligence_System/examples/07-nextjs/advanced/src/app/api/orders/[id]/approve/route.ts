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
