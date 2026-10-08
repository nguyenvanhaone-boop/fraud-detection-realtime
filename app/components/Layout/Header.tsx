"use client";

import { Search, Bell, Menu } from "lucide-react";
import { useUser } from "@/components/AuthGate";
import { PulseDot } from "@/components/ui/PulseDot";
import { Input } from "@/components/ui/Input";
import { ThemeToggle } from "@/components/ui/ThemeToggle";
import { usePathname } from "next/navigation";

const PAGE_META: Record<string, { title: string; sub: string; session?: string }> = {
  "/": { title: "Trung tâm giám sát gian lận", sub: "Dashboard realtime", session: "Dữ liệu mô phỏng" },
  "/transactions": { title: "Giao dịch", sub: "Lịch sử xử lý", session: "Dữ liệu mô phỏng" },
  "/alerts": { title: "Cảnh báo giao dịch", sub: "Review và block mô phỏng", session: "Policy demo" },
  "/metrics": { title: "Đánh giá mô hình", sub: "Temporal split v1", session: "Kết quả offline" },
  "/audit": { title: "Lịch sử xử lý", sub: "Phản hồi analyst", session: "Tài khoản xác thực" },
};

export function Header({ mobileOpen, onOpenMenu }: { mobileOpen: boolean; onOpenMenu: () => void }) {
  const user = useUser();
  const pathname = usePathname();
  const meta = PAGE_META[pathname] ?? (pathname.startsWith("/alerts/") ? PAGE_META["/alerts"] : PAGE_META["/"]);

  return (
    <header className="sticky top-0 z-30 h-16 bg-bg-surface/85 backdrop-blur-xl flex items-center gap-2 px-3 lg:gap-4 lg:px-6">
      <button type="button" className="lg:hidden shrink-0 p-2 rounded-lg text-text-primary hover:bg-bg-hover" onClick={onOpenMenu} aria-label="Mở menu" aria-expanded={mobileOpen} aria-controls="main-navigation">
        <Menu className="w-5 h-5" />
      </button>
      <div className="hidden lg:flex flex-col leading-tight min-w-0">
        <div className="flex items-center gap-2.5">
          <h1 className="text-[15px] font-bold text-text-primary tracking-tight truncate">{meta.title}</h1>
          {meta.session && (
            <span className="text-[10px] text-text-muted font-mono px-1.5 py-0.5 rounded bg-bg-muted hidden xl:inline">
              {meta.session}
            </span>
          )}
        </div>
        <span className="text-[11px] text-text-muted mt-0.5">{meta.sub}</span>
      </div>

      <div className="flex-1 min-w-0 max-w-md mx-auto lg:ml-auto lg:mr-0">
        <Input
          placeholder="Tìm giao dịch, cảnh báo, tài khoản..."
          icon={<Search className="w-4 h-4" />}
        />
      </div>

      <div className="flex items-center gap-1 sm:gap-3 shrink-0">
        <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-warning-soft">
          <PulseDot status="warning" />
          <span className="text-[11px] font-semibold text-warning whitespace-nowrap">
            Chế độ demo
          </span>
        </div>

        <ThemeToggle />

        <button
          className="relative p-2 rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-hover transition-colors cursor-pointer"
          aria-label="Thông báo"
        >
          <Bell className="w-[18px] h-[18px]" strokeWidth={2} />
        </button>

        <div className="flex items-center gap-2 pl-2 ml-1 border-l border-border-default cursor-pointer hover:bg-bg-hover rounded-lg pr-2 py-1 transition-colors">
          <div className="w-8 h-8 rounded-full gradient-primary flex items-center justify-center text-white text-xs font-bold shadow-sm">
            {user?.username.slice(0, 2).toUpperCase()}
          </div>
          <span className="sr-only">{user?.username}</span>
        </div>
      </div>
    </header>
  );
}
