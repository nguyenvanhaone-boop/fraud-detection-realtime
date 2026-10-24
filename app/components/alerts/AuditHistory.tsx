"use client";

import { useState } from "react";
import { BadgeCheck, Search } from "lucide-react";
import { useApiResource } from "@/components/hooks/useApiResource";
import { ApiStatus } from "@/components/ui/ApiStatus";
import { Card } from "@/components/ui/Card";
import { PageLink } from "@/components/ui/PageLink";
import type { AuditEntry, Feedback } from "@/lib/live-types";
import { cn, formatDateTime } from "@/lib/utils";

const STATUS_LABEL: Record<Feedback["status"], string> = { NEW: "Mới", INVESTIGATING: "Đang xử lý", RESOLVED: "Đã kết luận" };
const CONCLUSION_LABEL = { FRAUD: "Gian lận", LEGITIMATE: "Hợp lệ" } as const;

function changes(before: Feedback, after: Feedback) {
  const rows: Array<{ label: string; from: string; to: string; tone?: string }> = [];
  if (before.status !== after.status) rows.push({ label: "Trạng thái", from: STATUS_LABEL[before.status], to: STATUS_LABEL[after.status] });
  if (before.assigned_to !== after.assigned_to) rows.push({ label: "Người xử lý", from: before.assigned_to ?? "Chưa nhận", to: after.assigned_to ?? "Chưa nhận" });
  if (before.conclusion !== after.conclusion) rows.push({
    label: "Kết luận", from: before.conclusion ? CONCLUSION_LABEL[before.conclusion] : "Chưa có", to: after.conclusion ? CONCLUSION_LABEL[after.conclusion] : "Chưa có",
    tone: after.conclusion === "FRAUD" ? "text-danger" : after.conclusion === "LEGITIMATE" ? "text-success" : undefined,
  });
  return rows;
}

export function AuditHistory({ transactionId }: { transactionId?: string }) {
  const [cursor, setCursor] = useState<string | null>(null);
  const [filter, setFilter] = useState("");
  const query = new URLSearchParams({ limit: "20" });
  const activeTransactionId = transactionId || filter.trim();
  if (activeTransactionId) query.set("transaction_id", activeTransactionId);
  if (cursor) query.set("before_id", cursor);
  const { data, error, updatedAt } = useApiResource<AuditEntry[]>(`/api/audit?${query}`, 5000);
  const verified = data?.filter((entry) => entry.actor_verified).length ?? 0;
  const transactions = data ? new Set(data.map((entry) => entry.transaction_id)).size : 0;

  return <Card title="Lịch sử thay đổi (audit log)"
    description="Mỗi bản ghi lưu nội dung trước/sau và người thao tác; API không có chức năng sửa hoặc xóa lịch sử."
    action={!transactionId && <div className="relative w-full sm:w-64">
      <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-text-disabled" />
      <input aria-label="Lọc theo ID giao dịch" value={filter} onChange={(event) => { setFilter(event.target.value); setCursor(null); }} className="field !pl-9" placeholder="Lọc theo ID giao dịch…" />
    </div>}>
    <div className="flex flex-wrap items-center justify-between gap-3">
      <ApiStatus error={error} updatedAt={updatedAt} />
      <dl className="flex flex-wrap gap-2 text-xs">
        {[["Bản ghi", data?.length], ["Tài khoản xác thực", data ? `${verified}/${data.length}` : undefined], ["Giao dịch", data ? transactions : undefined]].map(([label, value]) =>
          <div key={label} className="flex items-center gap-1.5 rounded-full bg-bg-elevated px-2.5 py-1"><dt className="text-text-muted">{label}</dt><dd className="font-mono font-semibold">{value ?? "—"}</dd></div>)}
      </dl>
    </div>

    {!!data?.length && <ol className="relative mt-5 space-y-5 before:absolute before:bottom-2 before:left-[7px] before:top-2 before:w-px before:bg-border-default">
      {data.map((entry) => {
        const diff = changes(entry.before_state, entry.after_state);
        const noteChanged = entry.before_state.note !== entry.after_state.note;
        return <li key={entry.id} className="relative pl-7">
          <span className={cn("absolute left-0 top-1 grid size-[15px] place-items-center rounded-full border-2 border-bg-surface", entry.after_state.status === "RESOLVED" ? "bg-primary" : "bg-text-disabled")} aria-hidden="true" />
          <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
            <strong className="text-[13px] font-semibold">{entry.actor}</strong>
            {entry.actor_verified
              ? <span className="inline-flex items-center gap-1 text-success"><BadgeCheck className="size-3.5" />tài khoản xác thực</span>
              : <span className="text-text-muted">tên tự khai trước đăng nhập</span>}
            <span className="text-text-disabled">·</span>
            <time className="text-text-muted" dateTime={entry.created_at}>{formatDateTime(entry.created_at)}</time>
            <span className="font-mono text-[11px] text-text-disabled">#{entry.id} · v{entry.after_state.version}</span>
          </div>
          {!transactionId && <PageLink href={`/alerts/${encodeURIComponent(entry.transaction_id)}`} className="mt-1 block truncate font-mono text-xs text-primary hover:underline">{entry.transaction_id}</PageLink>}
          <div className="mt-2 space-y-2 rounded-lg border border-border-default bg-bg-elevated/50 p-3 text-xs">
            {diff.length ? <ul className="space-y-1">{diff.map((row) => <li key={row.label} className="flex flex-wrap items-center gap-1.5">
              <span className="w-24 shrink-0 text-text-muted">{row.label}</span>
              <span className="text-text-muted line-through decoration-text-disabled">{row.from}</span>
              <span className="text-text-disabled">→</span>
              <span className={cn("font-semibold", row.tone)}>{row.to}</span>
            </li>)}</ul> : !noteChanged && <p className="text-text-muted">Không thay đổi trường nào (lưu lại cùng nội dung).</p>}
            {(entry.after_state.note || noteChanged) && <div className={cn(diff.length > 0 && "border-t border-border-subtle pt-2")}>
              <p className="mb-0.5 text-text-muted">Ghi chú{noteChanged ? (entry.before_state.note ? " (đã sửa)" : " (mới)") : ""}</p>
              <p className="whitespace-pre-wrap break-words text-text-primary">{entry.after_state.note || "Không có ghi chú"}</p>
              {noteChanged && entry.before_state.note && <details className="mt-1.5 text-text-muted"><summary className="cursor-pointer select-none">Ghi chú trước</summary><p className="mt-1 whitespace-pre-wrap break-words">{entry.before_state.note}</p></details>}
            </div>}
          </div>
        </li>;
      })}
    </ol>}
    {data?.length === 0 && <p className="py-8 text-center text-sm text-text-muted">Chưa có lịch sử thay đổi.</p>}
    {(cursor || data?.length === 20) && <div className="mt-5 flex gap-2 text-xs">
      {cursor && <button type="button" onClick={() => setCursor(null)} className="rounded-lg border border-border-default px-3 py-1.5 font-medium hover:bg-bg-hover">Về mới nhất</button>}
      {data?.length === 20 && <button type="button" onClick={() => setCursor(data[data.length - 1].id)} className="rounded-lg border border-border-default px-3 py-1.5 font-medium hover:bg-bg-hover">Xem cũ hơn</button>}
    </div>}
  </Card>;
}
