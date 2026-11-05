// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/advanced/src/components/AuditTrail.jsx
// Purpose: Chronological evidence trail rendered from parent-emitted events.
//          Each event records who, what, and when — the client mirror of the
//          server-side audit log required for MAS/IM8 evidence.
// Important: The list is append-only; nothing is mutated or removed.
export default function AuditTrail({ events }) {
  return (
    <div style={{ border: '1px solid #e2e8f0', borderRadius: 10, padding: 12, marginTop: 16 }}>
      <h3 style={{ marginTop: 0, fontSize: 15 }}>Audit trail</h3>
      {events.length === 0 ? (
        <p style={{ color: '#64748b', fontSize: 13 }}>No events yet.</p>
      ) : (
        <ul style={{ listStyle: 'none', padding: 0, margin: 0, fontSize: 13 }}>
          {events.map((e, i) => (
            <li key={i} style={{ padding: '4px 0', borderBottom: '1px dashed #e2e8f0' }}>
              <span style={{ color: '#64748b' }}>{e.when}</span>{' '}
              <b>{e.actor}</b> · {e.event}{' '}
              <span style={{ color: '#64748b' }}>{JSON.stringify(e.detail)}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
