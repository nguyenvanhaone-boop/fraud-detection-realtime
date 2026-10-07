"use client";

import { cn, riskHex, formatCurrency } from "@/lib/utils";
import { Badge } from "@/components/ui/Badge";
import { X } from "lucide-react";
import type { Transaction } from "@/lib/types";
import { useEffect } from "react";

const DECISION_LABELS: Record<string, { label: string; variant: "success" | "warning" | "danger" }> = {
  APPROVE: { label: "Cho phép", variant: "success" },
  REVIEW: { label: "Cần xem xét", variant: "warning" },
  BLOCK_SIMULATED: { label: "Chặn mô phỏng", variant: "danger" },
};

export function TransactionDrawer({ tx, onClose }: { tx: Transaction | null; onClose: () => void }) {
  useEffect(() => {
    const handler = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [onClose]);

  if (!tx) return null;
  const decision = DECISION_LABELS[tx.decision];

  const detailRows = [
    { label: "ID giao dịch", value: tx.transaction_id, mono: true },
    { label: "Loại giao dịch", value: tx.type },
    { label: "Số tiền", value: formatCurrency(tx.amount), mono: true },
    { label: "Tài khoản nguồn", value: tx.nameOrig, mono: true },
    { label: "Số dư trước (nguồn)", value: formatCurrency(tx.oldbalanceOrig), mono: true },
    { label: "Số dư sau (nguồn)", value: formatCurrency(tx.newbalanceOrig), mono: true },
    { label: "Tài khoản đích", value: tx.nameDest, mono: true },
    { label: "Số dư trước (đích)", value: formatCurrency(tx.oldbalanceDest), mono: true },
    { label: "Số dư sau (đích)", value: formatCurrency(tx.newbalanceDest), mono: true },
  ];

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <button type="button" aria-label="Đóng chi tiết giao dịch" className="absolute inset-0 bg-black/30 backdrop-blur-sm fade-in" onClick={onClose} />
      <aside className="relative w-full max-w-md h-full bg-bg-surface border-l border-border-default slide-in-right overflow-y-auto shadow-xl">
        <div className="sticky top-0 flex items-center justify-between px-5 py-4 border-b border-border-default bg-bg-surface/95 backdrop-blur">
          <h2 className="text-base font-semibold text-text-primary">Chi tiết giao dịch</h2>
          <button onClick={onClose} className="p-1.5 rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-hover transition-colors cursor-pointer" aria-label="Đóng">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-5 space-y-5">
          <div className="flex flex-col items-center gap-3 py-6 rounded-xl bg-bg-elevated">
            <div className="w-20 h-20 rounded-full flex items-center justify-center" style={{ backgroundColor: `${riskHex(tx.risk_score)}15`, border: `2px solid ${riskHex(tx.risk_score)}40` }}>
              <span className="text-2xl font-bold tabular-nums font-mono" style={{ color: riskHex(tx.risk_score) }}>{tx.risk_score}</span>
            </div>
            <div className="flex flex-col items-center gap-1.5">
              <Badge variant={decision.variant}>{decision.label}</Badge>
              <span className="text-[11px] text-text-muted">Xác suất gian lận: {(tx.fraud_probability * 100).toFixed(1)}%</span>
            </div>
          </div>

          <div className="space-y-2.5">
            <h3 className="text-[11px] font-medium text-text-muted uppercase tracking-wider">Thông tin giao dịch</h3>
            {detailRows.map((row) => (
              <div key={row.label} className="flex items-center justify-between py-1.5 border-b border-border-subtle last:border-0">
                <span className="text-xs text-text-muted">{row.label}</span>
                <span className={cn("text-xs text-text-primary", row.mono && "font-mono")}>{row.value}</span>
              </div>
            ))}
          </div>

          <div className="p-3 rounded-lg bg-warning-soft">
            <p className="text-[11px] text-text-secondary">
              <span className="font-medium text-warning">Lưu ý:</span> Dữ liệu sinh bởi simulator PaySim. Tín hiệu IP, thiết bị, vị trí là dữ liệu mô phỏng.
            </p>
          </div>
        </div>
      </aside>
    </div>
  );
}
