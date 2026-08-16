"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";
import {
  LayoutDashboard,
  ArrowLeftRight,
  Bell,
  BarChart3,
  ShieldCheck,
  ScrollText,
  Settings,
  X,
  ChevronLeft,
} from "lucide-react";
import { useState } from "react";

const NAV_SECTIONS = [
  {
    title: "Giám sát",
    items: [
      { href: "/", label: "Tổng quan", icon: LayoutDashboard },
      { href: "/transactions", label: "Giao dịch", icon: ArrowLeftRight },
      { href: "/alerts", label: "Cảnh báo", icon: Bell, badge: 7 },
      { href: "/metrics", label: "Hiệu năng mô hình", icon: BarChart3 },
    ],
  },
  {
    title: "Hệ thống",
    items: [
      { href: "/audit", label: "Audit log", icon: ScrollText },
      { href: "/settings", label: "Cấu hình demo", icon: Settings },
    ],
  },
];

export function Sidebar() {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);

  return (
    <>
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 backdrop-blur-sm lg:hidden fade-in"
          onClick={() => setMobileOpen(false)}
        />
      )}

      <aside
        className={cn(
          "fixed lg:sticky inset-y-0 left-0 top-0 z-50 h-screen shrink-0 bg-bg-surface flex flex-col transition-all duration-200",
          collapsed ? "w-[68px]" : "w-[240px]",
          mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        )}
      >
        {/* Brand */}
        <div className={cn(
          "flex items-center h-16",
          collapsed ? "justify-center px-2" : "px-4 gap-3"
        )}>
          <Link href="/" className="flex items-center gap-3 group overflow-hidden">
            <div className="w-9 h-9 rounded-xl gradient-primary flex items-center justify-center shadow-sm shrink-0">
              <ShieldCheck className="w-5 h-5 text-white" strokeWidth={2} />
            </div>
            {!collapsed && (
              <div className="flex flex-col leading-none min-w-0">
                <span className="font-bold text-text-primary text-[15px] tracking-tight">FraudShield</span>
                <span className="text-[9px] text-text-muted uppercase tracking-[0.14em] font-medium mt-0.5">Realtime AI</span>
              </div>
            )}
          </Link>
          {!collapsed && (
            <button
              className="hidden lg:flex ml-auto p-1.5 rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-hover transition-colors cursor-pointer"
              onClick={() => setCollapsed(true)}
              aria-label="Thu gọn"
            >
              <ChevronLeft className="w-4 h-4" strokeWidth={2} />
            </button>
          )}
          <button
            className="lg:hidden p-1.5 rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-hover transition-colors"
            onClick={() => setMobileOpen(false)}
            aria-label="Đóng menu"
          >
            <X className="w-5 h-5" strokeWidth={2} />
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
          {NAV_SECTIONS.map((section) => (
            <div key={section.title} className="space-y-1">
              {!collapsed && (
                <div className="px-3 mb-1.5 text-[9px] font-semibold text-text-disabled uppercase tracking-[0.16em]">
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
                    className={cn(
                      "flex items-center gap-3 px-3 py-2 rounded-lg text-[13px] font-medium transition-all duration-150 cursor-pointer relative group",
                      active
                        ? "bg-primary-soft text-primary"
                        : "text-text-muted hover:text-text-primary hover:bg-bg-hover"
                    )}
                    title={collapsed ? item.label : undefined}
                  >
                    {active && (
                      <span className="absolute left-0 top-1/2 -translate-y-1/2 h-5 w-1 rounded-r-full gradient-primary" />
                    )}
                    <Icon className={cn("w-[18px] h-[18px] shrink-0", active && "text-primary")} strokeWidth={2} />
                    {!collapsed && <span className="flex-1 truncate">{item.label}</span>}
                    {!collapsed && item.badge && (
                      <span className={cn(
                        "px-1.5 py-0.5 text-[10px] font-bold rounded-full tabular-nums",
                        active
                          ? "bg-danger/20 text-danger"
                          : "bg-bg-muted text-text-muted"
                      )}>
                        {item.badge}
                      </span>
                    )}
                    {collapsed && item.badge && (
                      <span className="absolute top-1 right-1 w-2 h-2 rounded-full bg-danger" />
                    )}
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>

        {/* Footer */}
        <div className="p-3 space-y-3">
          {!collapsed ? (
            <div className="p-2.5 rounded-lg bg-warning-soft">
              <div className="flex items-center gap-1.5 mb-1">
                <span className="px-1.5 py-0.5 rounded text-[9px] font-bold tracking-wider uppercase bg-warning/20 text-warning">
                  Mô phỏng
                </span>
              </div>
              <p className="text-[10px] text-text-secondary leading-snug">
                Dữ liệu PaySim. Không kết nối giao dịch thật.
              </p>
            </div>
          ) : (
            <div className="flex justify-center">
              <span className="w-1.5 h-1.5 rounded-full bg-warning" title="Dữ liệu mô phỏng" />
            </div>
          )}

          {!collapsed ? (
            <div className="flex items-center gap-2.5 px-2 py-1.5 rounded-lg hover:bg-bg-hover transition-colors cursor-pointer">
              <div className="w-8 h-8 rounded-full gradient-primary flex items-center justify-center text-white text-xs font-bold shadow-sm shrink-0">
                NNT
              </div>
              <div className="flex flex-col leading-tight min-w-0 flex-1">
                <span className="text-xs font-semibold text-text-primary truncate">Nguyễn Ngọc Thái</span>
                <span className="text-[10px] text-text-muted">Analyst · Web/System</span>
              </div>
            </div>
          ) : (
            <div className="flex justify-center">
              <div className="w-8 h-8 rounded-full gradient-primary flex items-center justify-center text-white text-xs font-bold shadow-sm">
                NNT
              </div>
            </div>
          )}
        </div>
      </aside>

      {collapsed && (
        <button
          className="hidden lg:flex fixed top-4 left-[68px] z-40 p-1.5 rounded-lg bg-bg-surface shadow-md text-text-muted hover:text-text-primary hover:bg-bg-hover cursor-pointer"
          onClick={() => setCollapsed(false)}
          aria-label="Mở rộng"
        >
          <ChevronLeft className="w-3.5 h-3.5 rotate-180" strokeWidth={2} />
        </button>
      )}

      <button
        className="lg:hidden fixed top-3 left-3 z-30 p-2 rounded-lg bg-bg-surface/90 backdrop-blur shadow-md text-text-primary"
        onClick={() => setMobileOpen(true)}
        aria-label="Mở menu"
      >
        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" strokeWidth={1.8}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M3.75 6.75h16.5M3.75 12h16.5m-16.5 5.25h16.5" />
        </svg>
      </button>
    </>
  );
}
