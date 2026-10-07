import type { ReactNode } from "react";
import { Sidebar } from "./Sidebar";
import { Header } from "./Header";
import { AuthGate } from "../AuthGate";
import { ErrorBoundary } from "../ErrorBoundary";

export function DashboardShell({ children }: { children: ReactNode }) {
  return (
    <ErrorBoundary><AuthGate><div className="flex min-h-screen bg-bg-base">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <Header />
        <div role="note" className="px-4 py-2 text-xs text-text-secondary bg-warning-soft">Dữ liệu mô phỏng qua API. Điểm mô hình dùng để xếp hạng; đánh giá chất lượng là kết quả offline. Cảnh báo và quyết định, khi được bật, chỉ phục vụ demo, không chặn tiền thật.</div>
        <main className="flex-1 p-4 lg:p-6 overflow-x-hidden">{children}</main>
      </div>
    </div></AuthGate></ErrorBoundary>
  );
}
