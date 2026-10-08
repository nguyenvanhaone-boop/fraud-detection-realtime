"use client";

import { useState, type ReactNode } from "react";
import { Sidebar } from "./Sidebar";
import { Header } from "./Header";
import { AuthGate } from "../AuthGate";
import { ErrorBoundary } from "../ErrorBoundary";

export function DashboardShell({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const openMenu = () => setMobileOpen(true);
  const closeMenu = () => setMobileOpen(false);
  return (
    <ErrorBoundary><AuthGate><div className="flex min-h-screen bg-bg-base">
      <Sidebar mobileOpen={mobileOpen} onCloseMenu={closeMenu} />
      <div className="flex-1 flex flex-col min-w-0">
        <Header mobileOpen={mobileOpen} onOpenMenu={openMenu} />
        <div role="note" className="px-4 lg:px-6 py-3 bg-gradient-to-r from-primary/15 via-info/10 to-warning/10 border-b border-border-default">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-semibold text-text-primary">FraudShield command center</span>
            <span className="text-text-secondary">Dữ liệu PaySim mô phỏng · AI xếp hạng · analyst quyết định</span>
            <span className="rounded-full bg-bg-surface/70 px-2 py-1 font-mono text-[10px] text-warning">NO REAL-MONEY ACTIONS</span>
          </div>
        </div>
        <main className="flex-1 p-4 lg:p-6 overflow-x-hidden gradient-mesh">{children}</main>
      </div>
    </div></AuthGate></ErrorBoundary>
  );
}
