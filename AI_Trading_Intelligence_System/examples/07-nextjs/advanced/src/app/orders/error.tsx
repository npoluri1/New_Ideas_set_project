'use client';

// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/advanced/src/app/orders/error.tsx
// Purpose: Client-side error boundary for the /orders segment — catches errors
//          thrown in the client tree and offers a reset action.
// Important: This must be a Client Component; it receives error + reset props.
export default function OrdersError({ error, reset }: { error: Error; reset: () => void }) {
  return (
    <main>
      <h1>Something went wrong in the order desk</h1>
      <pre style={{ whiteSpace: 'pre-wrap', background: '#fef2f2', padding: 12, borderRadius: 8 }}>
        {String(error?.message || error)}
      </pre>
      <button onClick={reset} style={{ padding: '8px 16px', borderRadius: 6, cursor: 'pointer' }}>
        Try again
      </button>
    </main>
  );
}
