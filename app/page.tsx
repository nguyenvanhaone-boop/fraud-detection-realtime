"use client";

import { useRealtimeData } from "@/components/hooks/useRealtimeData";
import { KPIRow } from "@/components/kpi/KPIRow";
import { RealtimeChart } from "@/components/charts/RealtimeChart";
import { Card } from "@/components/ui/Card";
import { TransactionTable } from "@/components/transactions/TransactionTable";
import { TransactionDrawer } from "@/components/transactions/TransactionDrawer";
import { MOCK_KPIS, MOCK_METRICS, generateRealtimePoints } from "@/lib/mock-data";
import { useState, useEffect } from "react";
import { Activity, TrendingUp } from "lucide-react";
import type { Transaction } from "@/lib/types";

export default function DashboardPage() {
  const { transactions, tps, totalProcessed, mounted } = useRealtimeData(true);
  const [selectedTx, setSelectedTx] = useState<Transaction | null>(null);
  const [chartData, setChartData] = useState<ReturnType<typeof generateRealtimePoints>>([]);
  const [currentTime, setCurrentTime] = useState("");

  useEffect(() => { setChartData(generateRealtimePoints(30)); }, []);
  useEffect(() => {
    setCurrentTime(new Date().toLocaleTimeString("vi-VN"));
    const interval = setInterval(() => setCurrentTime(new Date().toLocaleTimeString("vi-VN")), 1000);
    return () => clearInterval(interval);
  }, []);

  const kpis = [...MOCK_KPIS];
  kpis[0] = { ...kpis[0], value: totalProcessed.toLocaleString("en-US"), delta: `+${tps}`, deltaDirection: "up" as const };
  kpis[3] = { ...kpis[3], value: `${(MOCK_METRICS.p95_latency_ms / 1000).toFixed(2)}s` };

  if (!mounted) {
    return (
      <div className="space-y-6">
        <div className="space-y-2">
          <div className="h-4 w-48 shimmer rounded" />
          <div className="h-8 w-96 shimmer rounded" />
        </div>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          {Array.from({ length: 4 }).map((_, i) => <div key={i} className="h-28 rounded-xl shimmer" />)}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <span className="text-[11px] font-semibold text-primary">Dashboard realtime</span>
        <div className="flex items-end justify-between flex-wrap gap-3">
          <h1 className="text-2xl font-bold text-text-primary tracking-tight">Tổng quan</h1>
          <span className="text-[11px] text-text-muted font-mono">Cập nhật: {currentTime || "--:--:--"}</span>
        </div>
      </div>

      <KPIRow kpis={kpis} />

      <div className="grid grid-cols-1 lg:grid-cols-[1.32fr_0.84fr] gap-4">
        <div className="space-y-4">
          <Card>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <Activity className="w-4 h-4 text-info" />
                <h2 className="text-sm font-semibold text-text-primary">Luồng giao dịch & cảnh báo</h2>
              </div>
              <div className="flex items-center gap-3 text-[11px]">
                <div className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-primary" /><span className="text-text-muted">Giao dịch</span></div>
                <div className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-danger" /><span className="text-text-muted">Cảnh báo</span></div>
              </div>
            </div>
            <RealtimeChart data={chartData} />
          </Card>

          <Card>
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-semibold text-text-primary">Giao dịch gần đây</h2>
              <span className="text-[11px] text-text-muted">{transactions.length} hiển thị</span>
            </div>
            <TransactionTable transactions={transactions.slice(0, 15)} onRowClick={setSelectedTx} showFilters={false} />
          </Card>
        </div>

        <div className="space-y-4">
          <Card className="h-full">
            <div className="flex items-center justify-between mb-3 pb-3 border-b border-border-subtle">
              <div className="flex items-center gap-2">
                <TrendingUp className="w-4 h-4 text-danger" />
                <h2 className="text-sm font-semibold text-text-primary">Cảnh báo ưu tiên</h2>
              </div>
              <span className="text-[11px] text-text-muted">Sắp xếp theo risk</span>
            </div>
            <div className="space-y-2">
              {transactions.filter((tx) => tx.risk_score >= 60).slice(0, 4).map((tx) => (
                <div key={tx.transaction_id} onClick={() => setSelectedTx(tx)} className="flex items-center gap-3 p-3 rounded-lg bg-bg-elevated hover:bg-bg-hover transition-colors cursor-pointer">
                  <div className="w-10 h-10 rounded-full flex items-center justify-center text-xs font-bold tabular-nums shrink-0" style={{ backgroundColor: tx.risk_score >= 70 ? "var(--danger-soft)" : "var(--warning-soft)", color: tx.risk_score >= 70 ? "var(--danger)" : "var(--warning)" }}>
                    {tx.risk_score}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="text-[11px] font-semibold text-text-primary truncate">{tx.transaction_id} · {tx.type}</div>
                    <div className="text-[10px] text-text-muted mt-0.5 truncate">{tx.risk_score >= 70 ? "Số tiền lớn · loại rủi ro" : "Lệch mạnh vs lịch sử"}</div>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="text-[11px] font-semibold text-text-primary tabular-nums">{(tx.amount / 1000000).toFixed(1)} tr</div>
                    <div className="text-[10px] text-text-muted">{new Date(tx.created_at).toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit" })}</div>
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-3 pt-3 border-t border-border-subtle">
              <button className="text-[11px] font-medium text-primary hover:text-primary-hover transition-colors">Xem toàn bộ cảnh báo →</button>
            </div>
          </Card>
        </div>
      </div>

      <TransactionDrawer tx={selectedTx} onClose={() => setSelectedTx(null)} />
    </div>
  );
}
