"use client";

import { PageLink as Link } from "@/components/ui/PageLink";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import {
  LayoutDashboard,
  ArrowLeftRight,
  ShieldAlert,
  BarChart3,
  ShieldCheck,
  ScrollText,
  Workflow,
  X,
  PanelLeftClose,
  PanelLeftOpen,
  Share2,
} from "lucide-react";
import { useSyncExternalStore } from "react";

const NAV_SECTIONS = [
  {
    title: "Giám sát",
    items: [
      { href: "/", label: "Tổng quan", icon: LayoutDashboard },
      { href: "/alerts", label: "Hàng đợi cảnh báo", icon: ShieldAlert },
      { href: "/transactions", label: "Giao dịch", icon: ArrowLeftRight },
      { href: "/network", label: "Đồ thị mạng lưới", icon: Share2 },
    ],
  },
  {
    title: "Mô hình & hệ thống",
    items: [
      { href: "/metrics", label: "Đánh giá mô hình", icon: BarChart3 },
      { href: "/audit", label: "Audit log", icon: ScrollText },
      { href: "/settings", label: "Pipeline demo", icon: Workflow },
    ],
  },
];

// Remember the collapsed rail across page loads (every nav link is a full document load).
const COLLAPSE_KEY = "fraudshield-sidebar-collapsed";
function readCollapsed() {
  try { return localStorage.getItem(COLLAPSE_KEY) === "1"; } catch { return false; }
}
function subscribeCollapsed(notify: () => void) {
  window.addEventListener("storage", notify);
  window.addEventListener("sidebar-change", notify);
  return () => { window.removeEventListener("storage", notify); window.removeEventListener("sidebar-change", notify); };
}
function setCollapsedPreference(value: boolean) {
  try { localStorage.setItem(COLLAPSE_KEY, value ? "1" : "0"); } catch { /* keep default when storage is blocked */ }
  window.dispatchEvent(new Event("sidebar-change"));
}

export function Sidebar({ mobileOpen, onCloseMenu }: { mobileOpen: boolean; onCloseMenu: () => void }) {
  const pathname = usePathname();
  const collapsed = useSyncExternalStore(subscribeCollapsed, readCollapsed, () => false);
  const compact = collapsed && !mobileOpen;

  return (
    <>
      {mobileOpen && (
        <button
          aria-label="Đóng menu điều hướng"
          className="fade-in fixed inset-0 z-40 bg-black/50 backdrop-blur-sm lg:hidden"
          onClick={onCloseMenu}
        />
      )}

      <aside
        id="main-navigation"
        style={{ viewTransitionName: "app-sidebar" }}
        className={cn(
          "fixed inset-y-0 left-0 z-50 flex h-screen shrink-0 flex-col border-r border-border-default bg-bg-sidebar transition-[width,transform] duration-200 lg:sticky lg:top-0",
          compact ? "w-[64px]" : "w-[232px]",
          mobileOpen ? "visible translate-x-0" : "invisible -translate-x-full lg:visible lg:translate-x-0"
        )}
      >
        <div className={cn("flex h-14 items-center border-b border-border-default", compact ? "justify-center px-2" : "gap-3 px-4")}>
          <Link href="/" className="flex min-w-0 items-center gap-2.5" aria-label="FraudShield — Tổng quan">
            <span className="grid size-8 shrink-0 place-items-center rounded-lg gradient-primary text-white shadow-sm">
              <ShieldCheck className="size-[18px]" strokeWidth={2} />
            </span>
            {!compact && (
              <span className="flex min-w-0 flex-col leading-none">
                <span className="text-[14px] font-semibold tracking-tight text-text-primary">FraudShield</span>
                <span className="mt-1 text-[10px] font-medium text-text-muted">Analyst console</span>
              </span>
            )}
          </Link>
          <button
            className="ml-auto rounded-lg p-1.5 text-text-muted transition-colors hover:bg-bg-hover hover:text-text-primary lg:hidden"
            onClick={onCloseMenu}
            aria-label="Đóng menu"
          >
            <X className="size-5" strokeWidth={2} />
          </button>
        </div>

        <nav className="flex-1 space-y-6 overflow-y-auto px-2.5 py-4" aria-label="Điều hướng chính">
          {NAV_SECTIONS.map((section) => (
            <div key={section.title} className="space-y-0.5">
              {!compact && (
                <div className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-[0.08em] text-text-disabled">
                  {section.title}
                </div>
              )}
              {section.items.map((item) => {
                const Icon = item.icon;
                const active = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    className={cn(
                      "relative flex items-center gap-2.5 rounded-lg px-2.5 py-[7px] text-[13px] font-medium transition-colors",
                      compact && "justify-center",
                      active
                        ? "bg-bg-surface text-text-primary shadow-[var(--shadow-xs)] ring-1 ring-border-default"
                        : "text-text-secondary hover:bg-bg-hover hover:text-text-primary"
                    )}
                    title={compact ? item.label : undefined}
                  >
                    <Icon className={cn("size-[17px] shrink-0", active ? "text-primary" : "text-text-muted")} strokeWidth={2} />
                    {!compact && <span className="flex-1 truncate">{item.label}</span>}
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="space-y-2 border-t border-border-default p-2.5">
          {!compact && (
            <p className="rounded-lg bg-bg-elevated px-3 py-2.5 text-[11px] leading-snug text-text-muted">
              <span className="font-semibold text-text-secondary">Môi trường mô phỏng.</span> Dữ liệu PaySim, không kết nối hay chặn giao dịch thật.
            </p>
          )}
          <button
            type="button"
            className={cn("hidden w-full items-center gap-2 rounded-lg px-2.5 py-2 text-xs text-text-muted transition-colors hover:bg-bg-hover hover:text-text-primary lg:flex", compact && "justify-center")}
            onClick={() => setCollapsedPreference(!collapsed)}
            aria-label={collapsed ? "Mở rộng thanh điều hướng" : "Thu gọn thanh điều hướng"}
          >
            {collapsed ? <PanelLeftOpen className="size-4" /> : <><PanelLeftClose className="size-4" />Thu gọn</>}
          </button>
        </div>
      </aside>
    </>
  );
}
