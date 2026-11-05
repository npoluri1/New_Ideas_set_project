// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/layout.tsx
// Purpose: App-route layout for the Broker Suite — provides the shared section chrome.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import type { Metadata } from 'next';
import BrokerShell from '../../components/broker/BrokerShell';

export const metadata: Metadata = {
  title: 'Broker Suite — Multi-Market Paper Trading',
  description: 'moomoo / IBKR Mobile / Kite-style features: global markets, options & futures, advanced orders, margin, watchlists, alerts and portfolio analytics. Paper only.',
};

export default function BrokerLayout({ children }: { children: React.ReactNode }) {
  return <BrokerShell>{children}</BrokerShell>;
}