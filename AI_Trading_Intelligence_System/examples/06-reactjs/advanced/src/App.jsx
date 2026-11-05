// AUTO-DOCUMENTATION: logical comments: examples/06-reactjs/advanced/src/App.jsx
// Purpose: Composes the ErrorBoundary, OrderTicket, and AuditTrail into the
//          bank-grade order-desk screen. Audit events flow up from the ticket.
import { useState } from 'react';
import ErrorBoundary from './components/ErrorBoundary.jsx';
import OrderTicket from './components/OrderTicket.jsx';
import AuditTrail from './components/AuditTrail.jsx';

export default function App() {
  const [events, setEvents] = useState([]);

  // Purpose: Append an audit event with a timestamp; trail is chronological.
  const onAudit = (actor, event, detail) => {
    setEvents((prev) => [...prev, { when: new Date().toISOString().slice(11, 19), actor, event, detail }]);
  };

  return (
    <ErrorBoundary>
      <div style={{ fontFamily: 'Inter, system-ui, sans-serif', maxWidth: 520, margin: '40px auto', color: '#0f172a' }}>
        <h1 style={{ fontSize: 20 }}>Bank-grade order desk</h1>
        <OrderTicket onAudit={onAudit} />
        <AuditTrail events={events} />
      </div>
    </ErrorBoundary>
  );
}
