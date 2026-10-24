"use client";

import { ArrowRight } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { PageLink } from "@/components/ui/PageLink";
import { DECISIONS, DecisionBadge, ScoreBar } from "@/components/ui/Decision";
import type { ScoredTransaction } from "@/lib/live-types";
import { formatAmount, formatRelative } from "@/lib/utils";

export { DecisionBadge } from "@/components/ui/Decision";

const TYPES = ["PAYMENT", "TRANSFER", "CASH_OUT", "CASH_IN", "DEBIT"];

/** Highest-risk open alerts first — analysts start where the model is most worried. */
export function PriorityQueue({ transactions, loaded }: { transactions: ScoredTransaction[]; loaded: boolean }) {
  const alerts = transactions
    .filter((row) => row.decision === "REVIEW" || row.decision === "BLOCK_SIMULATED")
    .sort((a, b) => b.model_score - a.model_score)
    .slice(0, 6);
  return <Card flush title="Cần xử lý trước" description="Cảnh báo trong cửa sổ, xếp theo điểm mô hình cao nhất"
    action={<PageLink href="/alerts" className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline">Mở hàng đợi <ArrowRight className="size-3.5" /></PageLink>}>
    {alerts.length ? <ul className="divide-y divide-border-subtle border-t border-border-default">
      {alerts.map((row) => <li key={row.transaction.transaction_id}>
        <PageLink href={`/alerts/${encodeURIComponent(row.transaction.transaction_id)}`} className="group flex items-center gap-4 px-5 py-3 hover:bg-bg-hover">
          <ScoreBar row={row} className="shrink-0" />
          <span className="min-w-0 flex-1">
            <span className="block truncate text-[13px] font-medium">{row.transaction.type} · <span className="font-mono">{formatAmount(row.transaction.amount)}</span></span>
            <span className="block truncate font-mono text-[11px] text-text-muted">{row.transaction.transaction_id}<span className="font-sans sm:hidden"> · {formatRelative(row.received_at)}</span></span>
          </span>
          <span className="hidden shrink-0 sm:block"><DecisionBadge decision={row.decision} /></span>
          <span className="hidden w-24 shrink-0 whitespace-nowrap text-right text-[11px] text-text-muted sm:block">{formatRelative(row.received_at)}<ArrowRight className="ml-1 inline size-3.5 opacity-0 transition-opacity group-hover:opacity-100" /></span>
        </PageLink>
      </li>)}
    </ul> : <p className="border-t border-border-default px-5 py-10 text-center text-sm text-text-muted">{!loaded ? "Đang tải cảnh báo…" : "Không có cảnh báo trong cửa sổ hiện tại."}</p>}
  </Card>;
}

export function OverviewInsights({ transactions, loaded }: { transactions: ScoredTransaction[]; loaded: boolean }) {
  const total = transactions.length;
  const distribution = DECISIONS.map((item) => ({ ...item, count: transactions.filter((row) => row.decision === item.key).length }));
  const types = TYPES.map((type) => ({ type, count: transactions.filter((row) => row.transaction.type === type).length }));
  const maximum = Math.max(1, ...types.map((item) => item.count));

  return <Card title="Bức tranh cửa sổ gần nhất" description={loaded ? `${total} giao dịch · tối đa 100` : "Đang tải dữ liệu…"}>
    <section aria-label="Phân bố quyết định" className="space-y-3">
      <h3 className="text-xs font-medium text-text-muted">Phân bố quyết định</h3>
      <div className="flex h-2.5 overflow-hidden rounded-full bg-bg-elevated" aria-hidden="true">
        {total > 0 && distribution.filter((item) => item.count).map((item) => <span key={item.label} style={{ width: `${item.count / total * 100}%`, background: item.color }} className="h-full border-r-2 border-bg-surface last:border-r-0" />)}
      </div>
      <ul className="grid grid-cols-2 gap-x-4 gap-y-2 text-xs">
        {distribution.map((item) => <li key={item.label} className="flex items-center justify-between gap-2">
          <span className="flex min-w-0 items-center gap-2 text-text-secondary"><span className="size-2 shrink-0 rounded-full" style={{ background: item.color }} /><span className="truncate">{item.label}</span></span>
          <span className="font-mono font-semibold tabular-nums">{loaded ? item.count : "—"}</span>
        </li>)}
      </ul>
    </section>
    <div className="my-5 h-px bg-border-subtle" />
    <section aria-label="Loại giao dịch" className="space-y-3">
      <h3 className="text-xs font-medium text-text-muted">Theo loại giao dịch</h3>
      <ul className="space-y-2.5">{types.map((item) => <li key={item.type} className="grid grid-cols-[5.25rem_minmax(0,1fr)_1.75rem] items-center gap-3 text-xs">
        <span className="font-mono text-[11px] text-text-secondary">{item.type}</span>
        <span className="h-1.5 overflow-hidden rounded-full bg-bg-elevated" aria-hidden="true"><span className="block h-full rounded-full bg-primary/75 motion-safe:transition-[width]" style={{ width: `${item.count / maximum * 100}%` }} /></span>
        <span className="text-right font-mono font-semibold tabular-nums">{loaded ? item.count : "—"}</span>
      </li>)}</ul>
    </section>
    <p className="mt-5 text-[11px] text-text-muted">Quyết định demo đã lưu trong cửa sổ, không phải tỷ lệ gian lận được xác nhận.</p>
  </Card>;
}
