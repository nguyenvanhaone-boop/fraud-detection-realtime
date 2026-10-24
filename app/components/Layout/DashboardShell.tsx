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
      <div className="flex min-w-0 flex-1 flex-col">
        <Header mobileOpen={mobileOpen} onOpenMenu={openMenu} />
        <main className="flex-1 overflow-x-hidden px-4 py-5 lg:px-8 lg:py-7">
          <div className="mx-auto w-full max-w-[1440px]">{children}</div>
        </main>
      </div>
    </div></AuthGate></ErrorBoundary>
  );
}
