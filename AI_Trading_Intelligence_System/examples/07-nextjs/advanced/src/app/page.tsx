// AUTO-DOCUMENTATION: logical comments: examples/07-nextjs/advanced/src/app/page.tsx
// Purpose: Server-rendered landing page linking into the order workflow.
import Link from 'next/link';

export default function HomePage() {
  return (
    <main>
      <h1>NextJS Advanced — bank-grade order workflow</h1>
      <p>
        Stack: Edge middleware (rate limit + request id) → route handlers
        (idempotent submit, HITL approve) → client page with loading/error states.
      </p>
      <Link href="/orders" style={{ color: '#2563eb' }}>
        Open order desk
      </Link>
    </main>
  );
}
