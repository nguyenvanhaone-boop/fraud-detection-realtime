"use client";

import { useState } from "react";
import { useApiResource } from "@/components/hooks/useApiResource";
import { ApiStatus } from "@/components/ui/ApiStatus";
import { Card } from "@/components/ui/Card";
import { PageLink } from "@/components/ui/PageLink";
import type { AuditEntry, Feedback } from "@/lib/live-types";

function describe(state: Feedback) {
  return `v${state.version} · ${state.status} · Người xử lý: ${state.assigned_to ?? "Chưa nhận"} · Kết luận: ${state.conclusion ?? "Chưa có"}`;
}

export function AuditHistory({ transactionId }: { transactionId?: string }) {
  const [cursor, setCursor] = useState<string | null>(null);
  const query = new URLSearchParams({ limit: "20" });
  if (transactionId) query.set("transaction_id", transactionId);
  if (cursor) query.set("before_id", cursor);
  const { data, error, updatedAt } = useApiResource<AuditEntry[]>(`/api/audit?${query}`, 5000);
  return <Card>
    <h2 className="text-sm font-semibold mb-2">Lịch sử thay đổi (audit log)</h2>
    <p className="text-xs text-text-muted mb-3">Bản ghi mới xác định người thao tác từ phiên đăng nhập; lịch sử cũ ghi rõ tên tự khai. Mỗi bản ghi lưu nội dung trước/sau; API không có chức năng sửa hoặc xóa lịch sử.</p>
    <ApiStatus error={error} updatedAt={updatedAt} />
    <div className="space-y-4 mt-4">{data?.map((entry) => <article key={entry.id} className="rounded-lg border border-border-default p-3 space-y-2 text-xs">
      <p className="break-words"><strong>{entry.actor}</strong> ({entry.actor_verified ? "tài khoản xác thực" : "tên tự khai trước đăng nhập"}) · {new Date(entry.created_at).toLocaleString("vi-VN")} · #{entry.id}</p>
      <PageLink href={`/alerts/${encodeURIComponent(entry.transaction_id)}`} className="text-primary break-all">{entry.transaction_id}</PageLink>
      <div className="grid sm:grid-cols-2 gap-3"><div className="min-w-0"><h3 className="font-semibold mb-1">Trước</h3><p className="break-words">{describe(entry.before_state)}</p><p className="whitespace-pre-wrap break-words mt-2 text-text-muted">{entry.before_state.note || "Không có ghi chú"}</p></div><div className="min-w-0"><h3 className="font-semibold mb-1">Sau</h3><p className="break-words">{describe(entry.after_state)}</p><p className="whitespace-pre-wrap break-words mt-2">{entry.after_state.note || "Không có ghi chú"}</p></div></div>
    </article>)}</div>
    {data?.length === 0 && <p className="text-sm text-text-muted py-4">Chưa có lịch sử thay đổi.</p>}
    <div className="flex gap-4 mt-4 text-xs text-primary">{cursor && <button onClick={() => setCursor(null)}>Về mới nhất</button>}{data?.length === 20 && <button onClick={() => setCursor(data[data.length - 1].id)}>Xem cũ hơn</button>}</div>
  </Card>;
}
