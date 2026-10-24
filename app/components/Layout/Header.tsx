"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { Search, Menu, LogOut, ChevronDown } from "lucide-react";
import { useSession } from "@/components/AuthGate";
import { ThemeToggle } from "@/components/ui/ThemeToggle";
import { usePathname } from "next/navigation";
import { PageLink } from "@/components/ui/PageLink";

const PAGE_META: Record<string, { section: string; title: string }> = {
  "/": { section: "Giám sát", title: "Tổng quan" },
  "/transactions": { section: "Giám sát", title: "Giao dịch" },
  "/alerts": { section: "Giám sát", title: "Hàng đợi cảnh báo" },
  "/metrics": { section: "Mô hình", title: "Đánh giá mô hình" },
  "/audit": { section: "Hệ thống", title: "Audit log" },
  "/settings": { section: "Hệ thống", title: "Pipeline & cấu hình demo" },
};

export function Header({ mobileOpen, onOpenMenu }: { mobileOpen: boolean; onOpenMenu: () => void }) {
  const session = useSession();
  const user = session?.user;
  const pathname = usePathname();
  const detail = pathname.startsWith("/alerts/");
  const meta = PAGE_META[pathname] ?? (detail ? { section: "Hàng đợi cảnh báo", title: "Điều tra giao dịch" } : PAGE_META["/"]);
  const searchRef = useRef<HTMLInputElement>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  // "/" focuses the global ID search, like most analyst consoles.
  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const target = event.target as HTMLElement | null;
      if (event.key === "/" && !event.metaKey && !event.ctrlKey && !(target && /input|textarea|select/i.test(target.tagName))) {
        event.preventDefault();
        searchRef.current?.focus();
      }
      if (event.key === "Escape") setMenuOpen(false);
    }
    function onClick(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) setMenuOpen(false);
    }
    window.addEventListener("keydown", onKey);
    window.addEventListener("mousedown", onClick);
    return () => { window.removeEventListener("keydown", onKey); window.removeEventListener("mousedown", onClick); };
  }, []);

  function openTransaction(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const id = String(new FormData(event.currentTarget).get("q") ?? "").trim();
    if (id) window.location.href = `/alerts/${encodeURIComponent(id)}`;
  }

  return (
    <header style={{ viewTransitionName: "app-header" }} className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b border-border-default bg-bg-surface/90 px-3 backdrop-blur-xl lg:px-8">
      <button type="button" className="shrink-0 rounded-lg p-2 text-text-primary hover:bg-bg-hover lg:hidden" onClick={onOpenMenu} aria-label="Mở menu" aria-expanded={mobileOpen} aria-controls="main-navigation">
        <Menu className="size-5" />
      </button>
      <nav aria-label="Vị trí trang" className="hidden min-w-0 items-center gap-1.5 text-[13px] md:flex">
        {detail ? <PageLink href="/alerts" className="text-text-muted hover:text-text-primary">{meta.section}</PageLink> : <span className="text-text-muted">{meta.section}</span>}
        <span className="text-text-disabled">/</span>
        <span className="truncate font-medium text-text-primary">{meta.title}</span>
      </nav>

      <form role="search" onSubmit={openTransaction} className="relative ml-auto min-w-0 flex-1 md:max-w-sm">
        <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-text-disabled" />
        <input ref={searchRef} name="q" aria-label="Mở giao dịch theo ID" placeholder="Mở giao dịch theo ID…" className="field !h-9 !rounded-lg !bg-bg-elevated !py-1.5 !pl-9 !pr-9 hover:!bg-bg-hover focus:!bg-bg-surface" />
        <span className="kbd pointer-events-none absolute right-2.5 top-1/2 hidden -translate-y-1/2 sm:inline-flex">/</span>
      </form>

      <div className="flex shrink-0 items-center gap-1 sm:gap-2">
        <span className="hidden items-center gap-1.5 rounded-full bg-warning-soft px-2.5 py-1 text-[11px] font-semibold text-warning sm:inline-flex" title="Dữ liệu PaySim mô phỏng, không chặn tiền thật">
          <span className="size-1.5 rounded-full bg-current" />Chế độ demo
        </span>
        <ThemeToggle />
        <div ref={menuRef} className="relative">
          <button type="button" onClick={() => setMenuOpen((open) => !open)} aria-haspopup="menu" aria-expanded={menuOpen} className="flex items-center gap-2 rounded-lg py-1 pl-1 pr-1.5 hover:bg-bg-hover">
            {user ? <span className="grid size-7 place-items-center rounded-full gradient-primary text-[11px] font-bold text-white">{user.username.slice(0, 2).toUpperCase()}</span> : <span className="shimmer size-7 rounded-full" />}
            <span className="hidden flex-col text-left leading-tight xl:flex">
              <span className="text-xs font-semibold text-text-primary">{user?.username}</span>
              <span className="text-[10px] text-text-muted">{!user ? "\u00a0" : user.role === "analyst" ? "Analyst" : "Viewer · chỉ xem"}</span>
            </span>
            <ChevronDown className="hidden size-3.5 text-text-muted xl:block" />
          </button>
          {menuOpen && <div role="menu" className="fade-slide-in absolute right-0 top-full mt-2 w-60 rounded-xl border border-border-default bg-bg-surface p-1.5 shadow-lg">
            <div className="px-2.5 py-2">
              <p className="truncate text-sm font-semibold">{user?.username}</p>
              <p className="text-xs text-text-muted">{user?.role === "analyst" ? "Analyst · gửi giao dịch demo, lưu kết luận" : "Viewer · chỉ xem dữ liệu"}</p>
            </div>
            <div className="my-1 h-px bg-border-subtle" />
            <button role="menuitem" type="button" disabled={session?.busy} onClick={() => { setMenuOpen(false); session?.logout(); }} className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-sm text-text-secondary hover:bg-bg-hover hover:text-danger disabled:opacity-50">
              <LogOut className="size-4" />Đăng xuất
            </button>
          </div>}
        </div>
      </div>
      {session?.error && <p role="alert" className="absolute left-0 right-0 top-full bg-warning-soft px-4 py-1.5 text-xs text-warning lg:px-8">{session.error}</p>}
    </header>
  );
}
