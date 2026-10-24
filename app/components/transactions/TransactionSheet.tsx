"use client";

import { useEffect, useRef } from "react";
import { X, ArrowUpRight, Copy } from "lucide-react";
import type { ScoredTransaction } from "@/lib/live-types";
import { DecisionBadge, ScoreMeter, riskOf } from "@/components/ui/Decision";
import { ScoreExplanation } from "./ScoreExplanation";
import { PageLink } from "@/components/ui/PageLink";
import { formatAmount, formatDateTime } from "@/lib/utils";

/** Right-hand detail sheet: keeps the list in view while inspecting one transaction. */
export function TransactionSheet({ row, onClose }: { row: ScoredTransaction; onClose: () => void }) {
  const closeRef = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    closeRef.current?.focus();
    const onKey = (event: KeyboardEvent) => { if (event.key === "Escape") onClose(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  const tx = row.transaction;
  const details: Array<[string, string]> = [
    ["ID giao dịch", tx.transaction_id], ["Step", String(tx.step)],
    ["Điểm mô hình", row.model_score.toFixed(6)], ["Nhận lúc", formatDateTime(row.received_at)],
    ["Model", row.model_version], ["SHA-256 model", row.model_sha256],
  ];
  return <>
    <button type="button" aria-label="Đóng chi tiết" onClick={onClose} className="fade-in fixed inset-0 z-40 bg-black/30 backdrop-blur-[1px]" />
    <aside role="dialog" aria-modal="true" aria-label="Chi tiết giao dịch" className="slide-in-right fixed inset-y-0 right-0 z-50 flex w-full max-w-[460px] flex-col border-l border-border-default bg-bg-surface shadow-xl">
      <div className="flex items-start justify-between gap-3 border-b border-border-default px-5 py-4">
        <div className="min-w-0 space-y-1.5">
          <DecisionBadge decision={row.decision} />
          <p className="text-lg font-semibold">{tx.type} · <span className="font-mono">{formatAmount(tx.amount)}</span> <span className="text-xs font-normal text-text-muted">PaySim</span></p>
        </div>
        <button ref={closeRef} type="button" onClick={onClose} aria-label="Đóng" className="rounded-lg p-1.5 text-text-muted hover:bg-bg-hover hover:text-text-primary"><X className="size-5" /></button>
      </div>
      <div className="flex-1 space-y-6 overflow-y-auto px-5 py-5">
        <section className="space-y-3">
          <div className="flex items-baseline justify-between">
            <h3 className="text-[13px] font-semibold">Điểm rủi ro hiển thị</h3>
            <p className="font-mono text-2xl font-semibold tabular-nums">{riskOf(row).toFixed(1)}<span className="text-sm text-text-muted">/100</span></p>
          </div>
          <ScoreMeter row={row} policy={row.decision_policy} />
          <p className="text-[11px] text-text-muted">Điểm xếp hạng chưa calibration, không phải xác suất gian lận.</p>
        </section>
        <ScoreExplanation transaction={row} />
        <section className="space-y-2">
          <h3 className="text-[13px] font-semibold">Thông tin đã lưu</h3>
          <dl className="divide-y divide-border-subtle rounded-lg border border-border-default text-xs">
            {details.map(([label, value]) => <div key={label} className="grid grid-cols-[7.5rem_minmax(0,1fr)] gap-3 px-3 py-2.5">
              <dt className="text-text-muted">{label}</dt><dd className="break-all font-mono text-text-primary">{value}</dd>
            </div>)}
          </dl>
        </section>
      </div>
      <div className="flex items-center gap-2 border-t border-border-default px-5 py-3.5">
        <PageLink href={`/alerts/${encodeURIComponent(tx.transaction_id)}`} className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-hover">
          Mở trang điều tra <ArrowUpRight className="size-4" />
        </PageLink>
        <button type="button" onClick={() => void navigator.clipboard?.writeText(tx.transaction_id)} className="inline-flex items-center gap-1.5 rounded-lg border border-border-default px-3 py-2 text-sm text-text-secondary hover:bg-bg-hover" title="Sao chép ID giao dịch">
          <Copy className="size-4" />ID
        </button>
      </div>
    </aside>
  </>;
}
