// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/advanced/src/app/api/orders/store.ts
// Purpose: Shared in-process order + idempotency store used by the order and
//          approve route handlers. In production this is the shared database;
//          keeping it here lets both routes agree on state without wiring.
export type Order = {
  orderId: string;
  idempotencyKey: string;
  symbol: string;
  side: 'BUY' | 'SELL';
  quantity: number;
  price: number;
  status: 'PENDING_APPROVAL' | 'FILLED' | 'FAILED';
  createdAt: number;
  execRef?: string;
};

// Purpose: Maps store orderId -> Order. Serialized writes make the in-process
//          demo safe enough; a real bank uses a transactional DB.
export const orders = new Map<string, Order>();

// Purpose: Maps Idempotency-Key -> Order for exactly-once replay semantics.
export const idempotency = new Map<string, Order>();
