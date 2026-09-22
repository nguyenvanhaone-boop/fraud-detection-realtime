import type { ReactNode } from "react";
import { Sidebar } from "./Sidebar";
import { Header } from "./Header";

export function DashboardShell({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-screen bg-bg-base">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <Header />
        <div role="note" className="px-4 py-2 text-xs text-text-secondary bg-warning-soft">Dữ liệu và chỉ số minh họa. Chưa kết nối dịch vụ chấm điểm hoặc giám sát máy chủ.</div>
        <main className="flex-1 p-4 lg:p-6 overflow-x-hidden">{children}</main>
      </div>
    </div>
  );
}
