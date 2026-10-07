"use client";

import { PageLink as Link } from "@/components/ui/PageLink";
import { useState } from "react";
import { Card } from "@/components/ui/Card";
import { ApiStatus } from "@/components/ui/ApiStatus";
import { useApiResource } from "@/components/hooks/useApiResource";
import type { Alerts } from "@/lib/live-types";

export default function AlertsPage() {
  const { data, error, updatedAt } = useApiResource<Alerts>("/api/alerts", 5000);
  const [search, setSearch] = useState("");
  const items = data?.items.filter((row) => row.transaction.transaction_id.toLowerCase().includes(search.toLowerCase())) ?? [];
  return <div className="space-y-6">
    <div className="space-y-2"><span className="text-[11px] font-semibold text-primary">Giám sát · Demo</span><h1 className="text-2xl font-bold">Cảnh báo giao dịch</h1><p className="text-xs text-text-muted">100 cảnh báo mới nhất từ quyết định REVIEW hoặc BLOCK_SIMULATED đã lưu. Mở giao dịch để nhận xử lý, xem giải thích và kết luận.</p><ApiStatus error={error} updatedAt={updatedAt} /></div>
    <Card accent="warning"><h2 className="text-sm font-semibold">{data?.policy.mode === "demo" ? "Policy mô phỏng đang bật" : "Policy cho giao dịch mới đang tắt"}</h2><p className="text-xs text-text-secondary mt-2">{data?.policy.mode === "demo" ? `Ngưỡng xem xét: ${data.policy.review_threshold}; chặn mô phỏng: ${data.policy.block_threshold ?? "không bật"}. ` : "Cảnh báo cũ vẫn được giữ lại. "}Đây là kịch bản demo, không chặn tiền thật và không xác nhận giao dịch gian lận. Kết luận của analyst được lưu riêng.</p></Card>
    <Card>
      <label className="block text-xs text-text-muted mb-4">Tìm ID trong danh sách<input value={search} onChange={(event) => setSearch(event.target.value)} className="block w-full sm:max-w-md mt-2 rounded-lg border border-border-default bg-bg-elevated p-2 text-text-primary" placeholder="Nhập ID giao dịch…" /></label>
      <div className="overflow-x-auto"><table className="w-full text-left text-xs"><thead><tr className="bg-bg-elevated">{["ID giao dịch", "Loại", "Số tiền PaySim", "Điểm mô hình (0–1)", "Nhận lúc"].map((label) => <th key={label} className="p-3 whitespace-nowrap">{label}</th>)}</tr></thead><tbody>{items.map((row) => <tr key={row.transaction.transaction_id} className="border-b border-border-subtle">
        <td className="p-3 font-mono"><Link className="text-primary hover:underline" href={`/alerts/${encodeURIComponent(row.transaction.transaction_id)}`}>{row.transaction.transaction_id}</Link></td><td className="p-3">{row.transaction.type}</td><td className="p-3 font-mono">{row.transaction.amount}</td><td className="p-3 font-mono text-info">{row.model_score.toFixed(4)}</td><td className="p-3 whitespace-nowrap">{new Date(row.received_at).toLocaleString("vi-VN")}</td>
      </tr>)}</tbody></table></div>
      {data && !items.length && <p className="text-sm text-text-muted py-8 text-center">{data.items.length ? "Không tìm thấy ID phù hợp." : "Chưa có cảnh báo đã lưu."}</p>}
    </Card>
  </div>;
}
