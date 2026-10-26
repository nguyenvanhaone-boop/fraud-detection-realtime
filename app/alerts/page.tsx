"use client";

import { useMemo, useState } from "react";
import { ArrowRight, Search, ShieldAlert, ShieldX, Eye, SlidersHorizontal } from "lucide-react";
import { PageLink as Link } from "@/components/ui/PageLink";
import { Card } from "@/components/ui/Card";
import { PageHeader, Stat } from "@/components/ui/PageHeader";
import { ApiStatus } from "@/components/ui/ApiStatus";
import { DecisionBadge, ScoreBar } from "@/components/ui/Decision";
import { useApiResource } from "@/components/hooks/useApiResource";
import type { Alerts } from "@/lib/live-types";
import { cn, formatAmount, formatRelative } from "@/lib/utils";

const compact = (value: number | null) => value == null ? null : Number(value.toPrecision(4));

const TABS = [
  { value: "all", label: "Tất cả" },
  { value: "BLOCK_SIMULATED", label: "Chặn mô phỏng" },
  { value: "REVIEW", label: "Cần xem xét" },
] as const;

export default function AlertsPage() {
  const { data, error, updatedAt } = useApiResource<Alerts>("/api/alerts", 5000);
  const [search, setSearch] = useState("");
  const [decision, setDecision] = useState<string>("all");
  const [sort, setSort] = useState<"score" | "recent">("score");
  const all = useMemo(() => data?.items ?? [], [data]);
  const items = useMemo(() => {
    const rows = all.filter((row) => row.transaction.transaction_id.toLowerCase().includes(search.toLowerCase()) && (decision === "all" || row.decision === decision));
    return sort === "score" ? [...rows].sort((a, b) => b.model_score - a.model_score) : rows;
  }, [all, search, decision, sort]);
  const count = (value: string) => value === "all" ? all.length : all.filter((row) => row.decision === value).length;
  const blockTotal = count("BLOCK_SIMULATED");
  const reviewTotal = count("REVIEW");
  const policy = data?.policy;
  const href = (id: string) => `/alerts/${encodeURIComponent(id)}${sort === "recent" ? "?sort=recent" : ""}`;

  return <div className="space-y-5">
    <PageHeader title="Hàng đợi cảnh báo"
      description="100 cảnh báo mới nhất có quyết định Review hoặc Chặn mô phỏng. Mở một cảnh báo để xem lý do, nhận xử lý và ghi kết luận."
      meta={<ApiStatus error={error} updatedAt={updatedAt} />} />

    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      <Stat tone="primary" icon={<ShieldAlert className="size-4" />} label="Tổng cảnh báo trong hàng đợi" value={data ? all.length : "—"} hint="Tối đa 100 cảnh báo gần nhất" />
      <Stat tone="danger" icon={<ShieldX className="size-4" />} label="Chặn mô phỏng" value={data ? blockTotal : "—"} hint="Ưu tiên điều tra cao nhất" />
      <Stat tone="warning" icon={<Eye className="size-4" />} label="Cần xem xét (Review)" value={data ? reviewTotal : "—"} hint="Vượt ngưỡng review demo" />
      <Stat tone={policy?.mode === "demo" ? "warning" : "default"} icon={<SlidersHorizontal className="size-4" />} label="Chế độ Policy" value={<span className="font-sans text-base">{!data ? "—" : policy?.mode === "demo" ? "Demo đang bật" : "Đang tắt"}</span>} hint={policy?.mode === "demo" ? `Review ≥ ${compact(policy.review_threshold)} · Block ≥ ${compact(policy.block_threshold) ?? "tắt"}` : "Không chặn tiền thật"} />
    </div>

    <div className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-xl border border-border-default bg-bg-surface px-4 py-3 text-xs">
      <span className={cn("inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 font-semibold", policy?.mode === "demo" ? "bg-warning-soft text-warning" : "bg-bg-elevated text-text-muted")}>
        <span className="size-1.5 rounded-full bg-current" />{!data ? "Đang tải policy" : policy?.mode === "demo" ? "Policy demo đang bật" : "Policy đang tắt"}
      </span>
      {policy?.mode === "demo" && <span className="font-mono text-text-secondary" title={`review ≥ ${policy.review_threshold} · chặn ≥ ${policy.block_threshold ?? "tắt"}`}>review ≥ {compact(policy.review_threshold)} · chặn mô phỏng ≥ {compact(policy.block_threshold) ?? "tắt"}</span>}
      <span className="text-text-muted">{policy?.mode === "demo" ? "Không chặn tiền thật và không xác nhận gian lận. Kết luận analyst lưu riêng." : "Cảnh báo cũ vẫn được giữ lại."}</span>
    </div>

    <Card flush>
      <div className="flex flex-wrap items-center gap-2 border-b border-border-default px-4 pt-3">
        <div role="tablist" aria-label="Lọc theo quyết định" className="-mb-px flex gap-1 overflow-x-auto">
          {TABS.map((tab) => <button key={tab.value} role="tab" type="button" aria-selected={decision === tab.value} onClick={() => setDecision(tab.value)}
            className={cn("flex items-center gap-2 whitespace-nowrap border-b-2 px-2.5 pb-2.5 pt-1 text-[13px] font-medium transition-colors", decision === tab.value ? "border-primary text-text-primary" : "border-transparent text-text-muted hover:text-text-primary")}>
            {tab.label}<span className="rounded-full bg-bg-elevated px-1.5 py-px font-mono text-[11px] text-text-secondary">{data ? count(tab.value) : "—"}</span>
          </button>)}
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-2 px-4 py-3">
        <div className="relative min-w-[12rem] flex-1 sm:max-w-xs">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-text-disabled" />
          <input aria-label="Tìm ID trong danh sách" value={search} onChange={(event) => setSearch(event.target.value)} className="field !pl-9" placeholder="Tìm ID giao dịch…" />
        </div>
        <select aria-label="Sắp xếp" value={sort} onChange={(event) => setSort(event.target.value as "score" | "recent")} className="field !w-auto">
          <option value="score">Điểm cao nhất trước</option><option value="recent">Mới nhất trước</option>
        </select>
        <p className="ml-auto text-xs text-text-muted" role="status">{data ? `${items.length} kết quả` : error ? "Chưa tải được cảnh báo." : "Đang tải cảnh báo…"}</p>
      </div>

      {items.length > 0 && <>
        <ul className="divide-y divide-border-subtle border-t border-border-default md:hidden">
          {items.map((row) => <li key={row.transaction.transaction_id}>
            <Link href={href(row.transaction.transaction_id)} className="block space-y-2 px-4 py-3.5 hover:bg-bg-hover">
              <span className="flex items-center justify-between gap-2"><DecisionBadge decision={row.decision} /><span className="text-[11px] text-text-muted">{formatRelative(row.received_at)}</span></span>
              <span className="flex items-center justify-between gap-2"><strong className="text-sm">{row.transaction.type} · <span className="font-mono font-medium">{formatAmount(row.transaction.amount)}</span></strong><ScoreBar row={row} /></span>
              <span className="block truncate font-mono text-[11px] text-text-muted">{row.transaction.transaction_id}</span>
            </Link>
          </li>)}
        </ul>
        <div className="hidden overflow-x-auto md:block">
          <table className="w-full text-left text-[13px]">
            <thead>
              <tr className="border-y border-border-default bg-bg-elevated/60 text-[11px] uppercase tracking-wide text-text-muted">
                <th scope="col" className="px-5 py-2.5 font-medium">Điểm rủi ro</th>
                <th scope="col" className="px-3 py-2.5 font-medium">Quyết định</th>
                <th scope="col" className="px-3 py-2.5 font-medium">Giao dịch</th>
                <th scope="col" className="px-3 py-2.5 text-right font-medium">Số tiền PaySim</th>
                <th scope="col" className="px-3 py-2.5 font-medium">Step</th>
                <th scope="col" className="px-3 py-2.5 font-medium">Nhận</th>
                <th scope="col" className="px-5 py-2.5"><span className="sr-only">Hành động</span></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle">
              {items.map((row) => <tr key={row.transaction.transaction_id} className="group hover:bg-bg-hover">
                <td className="px-5 py-3"><ScoreBar row={row} /></td>
                <td className="px-3 py-3"><DecisionBadge decision={row.decision} /></td>
                <td className="max-w-[18rem] px-3 py-3">
                  <Link href={href(row.transaction.transaction_id)} className="block truncate font-medium text-text-primary hover:text-primary" title={row.transaction.transaction_id}>{row.transaction.type}</Link>
                  <span className="block truncate font-mono text-[11px] text-text-muted">{row.transaction.transaction_id}</span>
                </td>
                <td className="whitespace-nowrap px-3 py-3 text-right font-mono tabular-nums">{formatAmount(row.transaction.amount)}</td>
                <td className="px-3 py-3 font-mono text-xs text-text-secondary">{row.transaction.step}</td>
                <td className="whitespace-nowrap px-3 py-3 text-xs text-text-muted" title={new Date(row.received_at).toLocaleString("vi-VN")}>{formatRelative(row.received_at)}</td>
                <td className="px-5 py-3 text-right">
                  <Link href={href(row.transaction.transaction_id)} className="inline-flex items-center gap-1 rounded-lg border border-border-default px-2.5 py-1 text-xs font-medium text-text-secondary transition-colors group-hover:border-primary group-hover:text-primary">Điều tra <ArrowRight className="size-3.5" /></Link>
                </td>
              </tr>)}
            </tbody>
          </table>
        </div>
      </>}
      {data && !items.length && <p className="border-t border-border-default py-12 text-center text-sm text-text-muted">{all.length ? "Không có cảnh báo khớp bộ lọc." : "Chưa có cảnh báo đã lưu."}</p>}
    </Card>
  </div>;
}
