"use client";

import { Search, Bell, ChevronDown, Radio } from "lucide-react";
import { PulseDot } from "@/components/ui/PulseDot";
import { Input } from "@/components/ui/Input";
import { ThemeToggle } from "@/components/ui/ThemeToggle";
import { usePathname } from "next/navigation";
import { useState } from "react";

const PAGE_META: Record<string, { title: string; sub: string; session?: string }> = {
  "/": { title: "Trung tâm giám sát gian lận", sub: "Dashboard realtime", session: "Phiên demo #FD-0817" },
  "/transactions": { title: "Giao dịch", sub: "Lịch sử xử lý", session: "Phiên demo #FD-0817" },
  "/alerts": { title: "Cảnh báo gian lận", sub: "Bảng điều phối", session: "Phiên demo #FD-0817" },
  "/metrics": { title: "Đánh giá mô hình", sub: "Temporal split v1", session: "Artifact đã xác minh hash" },
};

export function Header() {
  const pathname = usePathname();
  const [connected] = useState(true);
  const meta = PAGE_META[pathname] ?? PAGE_META["/"];

  return (
    <header className="sticky top-0 z-30 h-16 bg-bg-surface/85 backdrop-blur-xl flex items-center gap-4 px-5 lg:px-6">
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

      <div className="flex-1 max-w-md mx-auto lg:ml-auto lg:mr-0">
        <Input
          placeholder="Tìm giao dịch, cảnh báo, tài khoản..."
          icon={<Search className="w-4 h-4" />}
        />
      </div>

      <div className="flex items-center gap-3">
        <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-success-soft">
          <PulseDot status={connected ? "live" : "offline"} />
          <span className="text-[11px] font-semibold text-success whitespace-nowrap">
            {connected ? "Đã kết nối" : "Mất kết nối"}
          </span>
        </div>

        <ThemeToggle />

        <button
          className="relative p-2 rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-hover transition-colors cursor-pointer"
          aria-label="Thông báo"
        >
          <Bell className="w-[18px] h-[18px]" strokeWidth={2} />
          <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-danger" />
        </button>

        <div className="flex items-center gap-2 pl-2 ml-1 border-l border-border-default cursor-pointer hover:bg-bg-hover rounded-lg pr-2 py-1 transition-colors">
          <div className="w-8 h-8 rounded-full gradient-primary flex items-center justify-center text-white text-xs font-bold shadow-sm">
            NNT
          </div>
          <ChevronDown className="w-4 h-4 text-text-muted" strokeWidth={2} />
        </div>
      </div>
    </header>
  );
}
