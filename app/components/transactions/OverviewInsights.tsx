"use client";

import { Card } from "@/components/ui/Card";
import { PageLink } from "@/components/ui/PageLink";
import type { ScoredTransaction } from "@/lib/live-types";

const decisions = [
  { key: "APPROVE", label: "Chấp thuận", color: "var(--success)" },
  { key: "REVIEW", label: "Cần xem xét", color: "var(--warning)" },
  { key: "BLOCK_SIMULATED", label: "Chặn mô phỏng", color: "var(--danger)" },
  { key: null, label: "Chưa áp dụng policy", color: "var(--text-muted)" },
] as const;

export function DecisionBadge({ decision }: { decision: ScoredTransaction["decision"] }) {
  const item = decisions.find((entry) => entry.key === decision) ?? decisions[3];
  return <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold whitespace-nowrap" style={{ color: item.color }}>
    <span className="size-1.5 rounded-full bg-current" aria-hidden="true" />{item.label}
  </span>;
}

export function OverviewInsights({ transactions, loaded }: { transactions: ScoredTransaction[]; loaded: boolean }) {
  const distribution = decisions.map((item) => ({ ...item, count: transactions.filter((row) => row.decision === item.key).length }));
  let offset = 0;
  const gradient = distribution.map((item) => {
    const start = offset;
    offset += transactions.length ? item.count / transactions.length * 100 : 0;
    return `${item.color} ${start}% ${offset}%`;
  }).join(", ");
  const types = ["PAYMENT", "TRANSFER", "CASH_OUT", "CASH_IN", "DEBIT"].map((type) => ({
    type, count: transactions.filter((row) => row.transaction.type === type).length,
  }));
  const maximum = Math.max(1, ...types.map((item) => item.count));
  // Snapshot is newest-first; decisions stay as stored, without rescoring old models.
  const alerts = transactions.filter((row) => row.decision === "REVIEW" || row.decision === "BLOCK_SIMULATED").slice(0, 3);

  return <section aria-label="Phân tích giao dịch gần nhất" className="space-y-4">
    <div className="flex flex-wrap items-baseline justify-between gap-2">
      <h2 className="text-lg font-semibold">Bức tranh giao dịch</h2>
      <p className="text-xs text-text-muted">{loaded ? `${transactions.length} giao dịch trong cửa sổ gần nhất` : "Đang tải dữ liệu…"} · tối đa 100</p>
    </div>
    <div className="grid gap-4 xl:grid-cols-2">
      <Card>
        <h3 className="text-sm font-semibold mb-5">Phân bố quyết định</h3>
        <div className="flex flex-wrap items-center gap-6">
          <div className="relative size-36 shrink-0 rounded-full" aria-hidden="true" style={{ background: transactions.length ? `conic-gradient(${gradient})` : "var(--bg-elevated)" }}>
            <div className="absolute inset-4 rounded-full bg-bg-surface flex flex-col items-center justify-center">
              <strong className="font-mono text-3xl">{loaded ? transactions.length : "—"}</strong>
              <span className="text-[11px] text-text-muted">giao dịch</span>
            </div>
          </div>
          <ul className="flex-1 min-w-40 space-y-3 text-xs">{distribution.map((item) => <li key={item.label} className="flex items-center justify-between gap-3">
            <span className="flex items-center gap-2 text-text-secondary"><span className="size-2 rounded-full" style={{ background: item.color }} />{item.label}</span>
            <strong className="font-mono">{loaded ? item.count : "—"}</strong>
          </li>)}</ul>
        </div>
        <p className="text-xs text-text-muted mt-5">Quyết định demo đã lưu; không phải tỷ lệ gian lận được xác nhận.</p>
      </Card>
      <Card>
        <h3 className="text-sm font-semibold mb-5">Loại giao dịch</h3>
        <ul className="space-y-4">{types.map((item) => <li key={item.type} className="grid grid-cols-[5.5rem_1fr_2rem] items-center gap-3 text-xs">
          <span className="text-text-secondary">{item.type}</span>
          <div className="h-2 rounded-full bg-bg-elevated overflow-hidden" aria-hidden="true"><div className="h-full rounded-full bg-primary motion-safe:transition-[width]" style={{ width: `${item.count / maximum * 100}%` }} /></div>
          <strong className="text-right font-mono">{loaded ? item.count : "—"}</strong>
        </li>)}</ul>
        <p className="text-xs text-text-muted mt-5">Số lượng trong cửa sổ, không phải tổng theo ngày.</p>
      </Card>
    </div>
    <Card>
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
        <div><h3 className="text-sm font-semibold">Cảnh báo mới nhất</h3><p className="text-xs text-text-muted mt-1">Mở giao dịch để xem lý do và lịch sử xử lý.</p></div>
        <PageLink href="/alerts" className="text-xs text-primary hover:underline">Tất cả cảnh báo →</PageLink>
      </div>
      <div className="grid gap-3 lg:grid-cols-3">{alerts.map((row) => <PageLink key={row.transaction.transaction_id} href={`/alerts/${encodeURIComponent(row.transaction.transaction_id)}`} className="min-w-0 rounded-xl border border-border-default bg-bg-elevated/60 p-4 hover:border-primary focus-visible:outline-2 focus-visible:outline-primary">
        <DecisionBadge decision={row.decision} />
        <div className="flex justify-between gap-2 mt-3"><strong className="text-sm">{row.transaction.type}</strong><span className="font-mono text-sm">{Number(row.transaction.amount).toLocaleString("vi-VN")} <span className="text-[10px] text-text-muted">PaySim</span></span></div>
        <p className="text-xs text-text-muted font-mono truncate mt-2" title={row.transaction.transaction_id}>{row.transaction.transaction_id}</p>
        <p className="text-xs text-text-secondary mt-3">Điểm xếp hạng <strong>{row.model_score.toFixed(4)}</strong> · Xem chi tiết →</p>
      </PageLink>)}</div>
      {!alerts.length && <p className="py-5 text-sm text-text-muted">{!loaded ? "Đang tải cảnh báo…" : "Không có quyết định cảnh báo trong cửa sổ này. Bạn có thể xem lịch sử ở trang Cảnh báo."}</p>}
    </Card>
  </section>;
}
