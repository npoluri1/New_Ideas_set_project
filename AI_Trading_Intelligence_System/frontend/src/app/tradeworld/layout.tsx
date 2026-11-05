// AUTO-DOCUMENTATION: logical comments: frontend/src/app/tradeworld/layout.tsx
// Purpose: App-route layout for the TradeWorld section — provides the shared
// locale provider and section chrome (header nav, locale switcher, footer).
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import { LocaleProvider } from '../../components/tradeworld/locale';
import TradeWorldShell from '../../components/tradeworld/TradeWorldShell';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'TradeWorld — Paper Trading & Education',
  description: 'Trade ideas, learn markets, and simulate in 196 countries. Education-first, guardrails-first.',
};

export default function TradeWorldLayout({ children }: { children: React.ReactNode }) {
  return (
    <LocaleProvider>
      <TradeWorldShell>{children}</TradeWorldShell>
    </LocaleProvider>
  );
}