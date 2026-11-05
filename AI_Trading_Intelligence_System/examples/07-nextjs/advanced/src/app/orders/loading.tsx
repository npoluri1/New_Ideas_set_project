// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/advanced/src/app/orders/loading.tsx
// Purpose: Segment-level Suspense fallback for /orders — rendered while the
//          client page below is loading. App Router shows this automatically.
export default function OrdersLoading() {
  return (
    <main>
      <h1>Order desk</h1>
      <p style={{ color: '#64748b' }}>Loading order desk...</p>
    </main>
  );
}
