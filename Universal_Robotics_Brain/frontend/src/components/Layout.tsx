import { ReactNode } from 'react';
import Sidebar from './Sidebar';
import LiveAgentRail from './LiveAgentRail';

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <div className="flex h-screen bg-dark-900 grid-bg relative">
      <Sidebar />
      <main className="flex-1 overflow-y-auto p-6 pr-[296px] transition-all">
        <div className="max-w-[1600px] mx-auto">
          {children}
        </div>
      </main>
      <LiveAgentRail />
    </div>
  );
}
