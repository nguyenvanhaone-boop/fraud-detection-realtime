"use client";

import { useEffect, useMemo, useState, type ReactNode } from "react";
import { useParams } from "next/navigation";
import { ArrowLeft, ChevronLeft, ChevronRight, Copy, Check } from "lucide-react";
import { PageLink as Link } from "@/components/ui/PageLink";
import { Card } from "@/components/ui/Card";
import { ApiStatus } from "@/components/ui/ApiStatus";
import { DecisionBadge, ScoreMeter, riskOf } from "@/components/ui/Decision";
import { useApiResource } from "@/components/hooks/useApiResource";
import type { Alerts, ScoredTransaction } from "@/lib/live-types";
import { FeedbackPanel } from "@/components/alerts/FeedbackPanel";
import { ScoreExplanation } from "@/components/transactions/ScoreExplanation";
import { AuditHistory } from "@/components/alerts/AuditHistory";
import { cn, formatAmount, formatDateTime } from "@/lib/utils";

function useQueueNeighbours(id: string) {
  const { data } = useApiResource<Alerts>("/api/alerts", 15000);
  const [byRecent] = useState(() => typeof window !== "undefined" && new URLSearchParams(window.location.search).get("sort") === "recent");
  return useMemo(() => {
    const rows = data?.items ?? [];
    const ordered = byRecent ? rows : [...rows].sort((a, b) => b.model_score - a.model_score);
    const index = ordered.findIndex((row) => row.transaction.transaction_id === id);
    const suffix = byRecent ? "?sort=recent" : "";
    const link = (row?: ScoredTransaction) => row ? `/alerts/${encodeURIComponent(row.transaction.transaction_id)}${suffix}` : null;
    return { index, total: ordered.length, prev: index > 0 ? link(ordered[index - 1]) : null, next: index >= 0 ? link(ordered[index + 1]) : null, backHref: `/alerts${suffix}` };
  }, [data, id, byRecent]);
}

export default function AlertDetailPage() {
  const params = useParams<{ id: string }>();
  const { data, error, updatedAt } = useApiResource<ScoredTransaction>(`/api/transactions/${encodeURIComponent(params.id)}`);
  const queue = useQueueNeighbours(params.id);
  const [copied, setCopied] = useState(false);

  // J / K move through the queue, like Stripe Radar's review view.
  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const target = event.target as HTMLElement | null;
      if (event.metaKey || event.ctrlKey || event.altKey || (target && /input|textarea|select/i.test(target.tagName))) return;
      if (event.key === "j" && queue.next) window.location.href = queue.next;
      if (event.key === "k" && queue.prev) window.location.href = queue.prev;
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [queue.next, queue.prev]);

  const policy = data?.decision_policy;
  const details: Array<[string, string]> = data ? [
    ["ID giao dịch", data.transaction.transaction_id], ["Loại", data.transaction.type],
    ["Số tiền PaySim", formatAmount(data.transaction.amount)], ["Step", String(data.transaction.step)],
    ["Điểm mô hình", data.model_score.toFixed(6)], ["Risk score hiển thị", `${riskOf(data).toFixed(2)}/100`],
    ["Quyết định mô phỏng", data.decision ?? "Chưa áp dụng"],
    ["Ngưỡng đã dùng (review / block)", policy?.mode === "demo" ? `${policy.review_threshold} / ${policy.block_threshold ?? "tắt"}` : "Không áp dụng"],
    ["Model", data.model_version], ["Nhận lúc", new Date(data.received_at).toLocaleString("vi-VN")],
    ["SHA-256 model", data.model_sha256],
  ] : [];

  const navButton = (href: string | null, label: string, hint: string, icon: ReactNode) => href
    ? <Link href={href} aria-label={label} title={`${label} (${hint})`} className="grid size-8 place-items-center rounded-lg border border-border-default bg-bg-surface text-text-secondary hover:bg-bg-hover hover:text-text-primary">{icon}</Link>
    : <span aria-hidden="true" className="grid size-8 place-items-center rounded-lg border border-border-subtle text-text-disabled">{icon}</span>;

  return <div className="space-y-5">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <Link href={queue.backHref} className="inline-flex items-center gap-1.5 text-[13px] font-medium text-text-muted hover:text-text-primary"><ArrowLeft className="size-4" />Hàng đợi cảnh báo</Link>
      <div className="flex items-center gap-2 text-xs text-text-muted">
        {queue.index >= 0 && <span className="hidden rounded-md bg-bg-elevated px-2 py-1 font-mono tabular-nums sm:inline">#{queue.index + 1} / {queue.total} trong hàng đợi</span>}
        <span className="hidden items-center gap-1 lg:inline-flex" title="Dùng phím K / J để chuyển nhanh giữa các cảnh báo"><span className="kbd">K</span><span className="kbd">J</span></span>
        {navButton(queue.prev, "Cảnh báo trước", "K", <ChevronLeft className="size-4" />)}
        {navButton(queue.next, "Cảnh báo tiếp theo", "J", <ChevronRight className="size-4" />)}
      </div>
    </div>

    <div className="flex flex-wrap items-start justify-between gap-3 border-b border-border-subtle pb-4">
      <div className="min-w-0 space-y-1.5">
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="text-xl font-semibold tracking-tight sm:text-[22px]">{data ? <>{data.transaction.type} · <span className="font-mono">{formatAmount(data.transaction.amount)}</span> <span className="text-sm font-normal text-text-muted">PaySim</span></> : "Điều tra giao dịch"}</h1>
          {data && <DecisionBadge decision={data.decision} />}
        </div>
        <button type="button" onClick={() => { void navigator.clipboard?.writeText(params.id); setCopied(true); setTimeout(() => setCopied(false), 1500); }}
          className="inline-flex max-w-full items-center gap-1.5 rounded-md bg-bg-elevated px-2 py-0.5 font-mono text-xs text-text-secondary ring-1 ring-inset ring-border-default hover:text-text-primary" title="Sao chép ID giao dịch">
          <span className="truncate">{params.id}</span>{copied ? <><Check className="size-3.5 shrink-0 text-success" /><span className="font-sans text-[11px] text-success">Đã chép</span></> : <Copy className="size-3.5 shrink-0 text-text-muted" />}
        </button>
      </div>
      <ApiStatus error={error} updatedAt={updatedAt} />
    </div>

    <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_380px]">
      <div className="min-w-0 space-y-5">
        {data && <Card title="Đánh giá rủi ro" description="Điểm xếp hạng chưa calibration — không phải xác suất gian lận.">
          <div className="grid gap-6 sm:grid-cols-[auto_minmax(0,1fr)] sm:items-center">
            <div>
              <p className={cn("font-mono text-4xl font-semibold tracking-tight tabular-nums", data.decision === "BLOCK_SIMULATED" ? "text-danger" : data.decision === "REVIEW" ? "text-warning" : "text-text-primary")}>
                {riskOf(data).toFixed(1)}<span className="text-base font-normal text-text-muted">/100</span>
              </p>
              <p className="mt-1 text-xs text-text-muted">Điểm mô hình {data.model_score.toFixed(4)}</p>
            </div>
            <ScoreMeter row={data} policy={policy} />
          </div>
          <div className="mt-5 grid gap-3 border-t border-border-subtle pt-4 text-xs sm:grid-cols-3">
            <div><p className="text-text-muted">Step · Nhận lúc</p><p className="mt-0.5 font-medium">{data.transaction.step} · {formatDateTime(data.received_at)}</p></div>
            <div><p className="text-text-muted">Policy</p><p className="mt-0.5 font-medium">{policy?.mode === "demo" ? `Demo ${policy.version ?? ""}`.trim() : "Không áp dụng"}</p></div>
            <div className="min-w-0"><p className="text-text-muted">Model</p><p className="mt-0.5 truncate font-mono font-medium" title={data.model_version}>{data.model_version}</p></div>
          </div>
        </Card>}
        {data && <Card><ScoreExplanation transaction={data} /></Card>}
        {data && <Card title="Thông tin giao dịch đã lưu">
          <dl className="grid gap-x-6 gap-y-4 text-xs sm:grid-cols-2">{details.map(([label, value]) =>
            <div key={label} className={cn("min-w-0", label === "SHA-256 model" && "sm:col-span-2")}><dt className="text-text-muted">{label}</dt><dd className="mt-0.5 break-all font-mono text-text-primary">{value}</dd></div>)}</dl>
        </Card>}
        {data && <AuditHistory key={`audit-${params.id}`} transactionId={params.id} />}
        {!data && error && <Card><p className="py-6 text-center text-sm text-text-muted">{error}</p></Card>}
      </div>
      {data && <div className="space-y-4 lg:sticky lg:top-20">
        <FeedbackPanel key={params.id} transactionId={params.id} />
        <p className="px-1 text-[11px] leading-relaxed text-text-muted">Kết luận của analyst được lưu riêng, không thay đổi điểm mô hình và không tự động chặn giao dịch.</p>
      </div>}
    </div>
  </div>;
}
