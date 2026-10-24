"use client";

import { useState, type ReactNode } from "react";
import { Sidebar } from "./Sidebar";
import { Header } from "./Header";
import { AuthGate } from "../AuthGate";
import { ErrorBoundary } from "../ErrorBoundary";

function Frame({ children, mobileOpen, onOpenMenu, onCloseMenu }: { children: ReactNode; mobileOpen: boolean; onOpenMenu: () => void; onCloseMenu: () => void }) {
  return <div className="flex min-h-screen bg-bg-base">
    <Sidebar mobileOpen={mobileOpen} onCloseMenu={onCloseMenu} />
    <div className="flex min-w-0 flex-1 flex-col">
      <Header mobileOpen={mobileOpen} onOpenMenu={onOpenMenu} />
      <main className="flex-1 overflow-x-hidden px-4 py-5 lg:px-8 lg:py-7" style={{ viewTransitionName: "page" }}>
        <div className="mx-auto w-full max-w-[1440px]">{children}</div>
      </main>
    </div>
  </div>;
}

/** Placeholder shown while the session is checked: same frame, so navigation never flashes a blank screen. */
function PageSkeleton() {
  return <div className="space-y-5" aria-hidden="true">
    <div className="space-y-2"><div className="shimmer h-7 w-56 rounded-lg" /><div className="shimmer h-4 w-96 max-w-full rounded-md" /></div>
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">{[0, 1, 2, 3].map((key) => <div key={key} className="shimmer h-[92px] rounded-xl" />)}</div>
    <div className="shimmer h-80 rounded-xl" />
  </div>;
}

export function DashboardShell({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const openMenu = () => setMobileOpen(true);
  const closeMenu = () => setMobileOpen(false);
  return (
    <ErrorBoundary>
      <AuthGate fallback={<Frame mobileOpen={mobileOpen} onOpenMenu={openMenu} onCloseMenu={closeMenu}><PageSkeleton /></Frame>}>
        <Frame mobileOpen={mobileOpen} onOpenMenu={openMenu} onCloseMenu={closeMenu}>{children}</Frame>
      </AuthGate>
    </ErrorBoundary>
  );
}
