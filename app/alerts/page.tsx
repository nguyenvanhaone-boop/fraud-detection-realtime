"use client";

import { PageLink as Link } from "@/components/ui/PageLink";
import { useState } from "react";
import { Card } from "@/components/ui/Card";
import { ApiStatus } from "@/components/ui/ApiStatus";
import { useApiResource } from "@/components/hooks/useApiResource";
import type { Alerts } from "@/lib/live-types";
import { DecisionBadge } from "@/components/transactions/OverviewInsights";

export default function AlertsPage() {
  const { data, error, updatedAt } = useApiResource<Alerts>("/api/alerts", 5000);
  const [search, setSearch] = useState("");
  const [decision, setDecision] = useState("all");
  const items = data?.items.filter((row) => row.transaction.transaction_id.toLowerCase().includes(search.toLowerCase()) && (decision === "all" || row.decision === decision)) ?? [];
  return <div className="space-y-6">
    <div className="space-y-2"><span className="text-[11px] font-semibold text-primary">Giám sát · Demo</span><h1 className="text-2xl font-bold">Cảnh báo giao dịch</h1><p className="text-xs text-text-muted">100 cảnh báo mới nhất từ quyết định REVIEW hoặc BLOCK_SIMULATED đã lưu. Mở giao dịch để nhận xử lý, xem giải thích và kết luận.</p><ApiStatus error={error} updatedAt={updatedAt} /></div>
    <div className="grid gap-3 sm:grid-cols-3">{[
      ["Cảnh báo đã tải", data?.items.length, "primary"],
      ["Cần xem xét", data?.items.filter((row) => row.decision === "REVIEW").length, "warning"],
      ["Chặn mô phỏng", data?.items.filter((row) => row.decision === "BLOCK_SIMULATED").length, "danger"],
    ].map(([label, count, tone]) => <Card key={label} accent={tone as "primary" | "warning" | "danger"}><p className="text-xs text-text-muted">{label}</p><p className="font-mono text-3xl font-bold mt-2">{count ?? "—"}</p><p className="text-xs text-text-muted mt-2">Trong 100 cảnh báo mới nhất</p></Card>)}</div>
    <Card accent="warning"><h2 className="text-sm font-semibold">{!data ? "Chưa có thông tin policy" : data.policy.mode === "demo" ? "Policy mô phỏng đang bật" : "Policy cho giao dịch mới đang tắt"}</h2><p className="text-xs text-text-secondary mt-2">{data?.policy.mode === "demo" ? `Ngưỡng xem xét: ${data.policy.review_threshold}; chặn mô phỏng: ${data.policy.block_threshold ?? "không bật"}. ` : "Cảnh báo cũ vẫn được giữ lại. "}Đây là kịch bản demo, không chặn tiền thật và không xác nhận giao dịch gian lận. Kết luận của analyst được lưu riêng.</p></Card>
    <Card>
      <div className="flex flex-wrap gap-3 mb-4">
        <label className="flex-1 min-w-0 text-xs text-text-muted">Tìm ID trong danh sách<input value={search} onChange={(event) => setSearch(event.target.value)} className="block w-full mt-2 rounded-lg border border-border-default bg-bg-elevated p-2 text-text-primary" placeholder="Nhập ID giao dịch…" /></label>
        <label className="text-xs text-text-muted">Quyết định<select value={decision} onChange={(event) => setDecision(event.target.value)} className="block w-full mt-2 rounded-lg border border-border-default bg-bg-elevated p-2 text-text-primary"><option value="all">Tất cả quyết định</option><option value="REVIEW">Cần xem xét</option><option value="BLOCK_SIMULATED">Chặn mô phỏng</option></select></label>
      </div>
      <p className="text-xs text-text-muted mb-4" role="status">{data ? `${items.length} kết quả · Mới nhất trước` : error ? "Chưa tải được cảnh báo." : "Đang tải cảnh báo…"}</p>
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">{items.map((row) => <Link key={row.transaction.transaction_id} href={`/alerts/${encodeURIComponent(row.transaction.transaction_id)}`} className="min-w-0 rounded-xl border border-border-default bg-bg-elevated p-4 hover:border-primary focus-visible:outline-2 focus-visible:outline-primary">
        <DecisionBadge decision={row.decision} />
        <h2 className="text-base font-semibold mt-3">{row.transaction.type} <span className="text-xs text-text-muted font-normal">· step {row.transaction.step}</span></h2>
        <p className="font-mono text-lg mt-1 break-words">{Number(row.transaction.amount).toLocaleString("vi-VN")} <span className="text-xs text-text-muted">PaySim</span></p>
        <p className="font-mono text-xs text-text-muted break-all my-3">{row.transaction.transaction_id}</p>
        <div className="flex justify-between gap-2 text-xs"><span>Điểm xếp hạng <strong>{row.model_score.toFixed(4)}</strong></span><span className="text-primary">Xem chi tiết →</span></div>
        <p className="text-[11px] text-text-muted mt-2">{new Date(row.received_at).toLocaleString("vi-VN")}</p>
      </Link>)}</div>
      {data && !items.length && <p className="text-sm text-text-muted py-8 text-center">{data.items.length ? "Không có cảnh báo khớp bộ lọc." : "Chưa có cảnh báo đã lưu."}</p>}
    </Card>
  </div>;
}
