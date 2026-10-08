"use client";

import { useParams } from "next/navigation";
import { PageLink as Link } from "@/components/ui/PageLink";
import { Card } from "@/components/ui/Card";
import { ApiStatus } from "@/components/ui/ApiStatus";
import { useApiResource } from "@/components/hooks/useApiResource";
import type { ScoredTransaction } from "@/lib/live-types";
import { FeedbackPanel } from "@/components/alerts/FeedbackPanel";
import { ScoreExplanation } from "@/components/transactions/ScoreExplanation";
import { AuditHistory } from "@/components/alerts/AuditHistory";
import { DecisionBadge } from "@/components/transactions/OverviewInsights";

export default function AlertDetailPage() {
  const params = useParams<{ id: string }>();
  const { data, error, updatedAt } = useApiResource<ScoredTransaction>(`/api/transactions/${encodeURIComponent(params.id)}`);
  return <div className="space-y-6">
    <Link href="/alerts" className="text-sm text-primary hover:underline">← Danh sách xem xét</Link>
    <div className="flex flex-wrap items-end justify-between gap-3"><div><span className="text-[11px] font-semibold uppercase tracking-wider text-primary">Alert investigation</span><h1 className="text-2xl font-bold mt-1">Chi tiết giao dịch cần xem xét</h1></div>{data && <DecisionBadge decision={data.decision} />}</div>
    <ApiStatus error={error} updatedAt={updatedAt} />
    {data && <section className="grid gap-3 sm:grid-cols-3">
      <Card accent={data.decision === "BLOCK_SIMULATED" ? "danger" : "warning"}><p className="text-xs text-text-muted">Risk score hiển thị</p><p className="font-mono text-3xl font-bold mt-2">{(data.risk_score ?? data.model_score * 100).toFixed(1)}<span className="text-sm text-text-muted">/100</span></p><div className="h-2 rounded-full bg-bg-elevated mt-3 overflow-hidden"><div className="h-full rounded-full bg-danger" style={{ width: `${Math.min(100, data.risk_score ?? data.model_score * 100)}%` }} /></div><p className="text-[11px] text-text-muted mt-2">Điểm xếp hạng, chưa calibration</p></Card>
      <Card accent="info"><p className="text-xs text-text-muted">Giao dịch</p><p className="text-xl font-semibold mt-2">{data.transaction.type}</p><p className="font-mono text-lg mt-1">{Number(data.transaction.amount).toLocaleString("vi-VN")} <span className="text-xs text-text-muted">PaySim</span></p><p className="text-[11px] text-text-muted mt-2">Step {data.transaction.step} · {new Date(data.received_at).toLocaleString("vi-VN")}</p></Card>
      <Card accent="primary"><p className="text-xs text-text-muted">Hành động tiếp theo</p><p className="text-sm font-semibold mt-2">Xem lý do và nhận xử lý</p><p className="text-xs text-text-secondary mt-2">Ghi kết luận analyst riêng, không thay đổi điểm model.</p></Card>
    </section>}
    {data && <Card><dl className="grid sm:grid-cols-2 gap-5 text-xs">{[
      ["ID giao dịch", data.transaction.transaction_id], ["Loại", data.transaction.type],
      ["Số tiền PaySim", data.transaction.amount], ["Step", String(data.transaction.step)],
      ["Điểm mô hình", data.model_score.toFixed(6)], ["Risk score hiển thị", `${(data.risk_score ?? data.model_score * 100).toFixed(2)}/100`], ["Quyết định mô phỏng", data.decision ?? "Chưa áp dụng"],
      ["Ngưỡng đã dùng (review / block)", data.decision_policy?.mode === "demo" ? `${data.decision_policy.review_threshold} / ${data.decision_policy.block_threshold ?? "tắt"}` : "Không áp dụng"],
      ["Model", data.model_version], ["SHA-256", data.model_sha256], ["Nhận lúc", new Date(data.received_at).toLocaleString("vi-VN")],
    ].map(([label, value]) => <div key={label}><dt className="text-text-muted mb-1">{label}</dt><dd className="font-mono break-all">{value}</dd></div>)}</dl></Card>}
    {data && <Card><ScoreExplanation transaction={data} /></Card>}
    <Card accent="warning"><h2 className="text-sm font-semibold">Điểm mô hình và kết luận của người xử lý</h2><p className="text-xs text-text-secondary mt-2">Điểm xếp hạng chưa được hiệu chỉnh thành xác suất. Phản hồi bên dưới do analyst nhập, không làm thay đổi điểm hay tự động chặn giao dịch.</p></Card>
    {data && <><FeedbackPanel key={params.id} transactionId={params.id} /><AuditHistory key={`audit-${params.id}`} transactionId={params.id} /></>}
  </div>;
}
