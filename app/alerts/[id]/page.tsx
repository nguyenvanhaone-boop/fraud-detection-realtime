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

export default function AlertDetailPage() {
  const params = useParams<{ id: string }>();
  const { data, error, updatedAt } = useApiResource<ScoredTransaction>(`/api/transactions/${encodeURIComponent(params.id)}`);
  return <div className="space-y-6">
    <Link href="/alerts" className="text-sm text-primary hover:underline">← Danh sách xem xét</Link>
    <h1 className="text-2xl font-bold">Chi tiết giao dịch cần xem xét</h1>
    <ApiStatus error={error} updatedAt={updatedAt} />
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
