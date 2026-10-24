"use client";

import { useCallback, useMemo, useState, type FormEvent } from "react";
import { ArrowRight, Plus, Search, Send, X } from "lucide-react";
import { OverviewInsights, PriorityQueue } from "./OverviewInsights";
import { TransactionList } from "./TransactionList";
import { TransactionSheet } from "./TransactionSheet";
import { PageLink } from "@/components/ui/PageLink";
import { PageHeader, Stat } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { apiFetch } from "@/lib/api";
import { useRealtimeData } from "@/components/hooks/useRealtimeData";
import { useUser } from "@/components/AuthGate";
import type { ScoredTransaction } from "@/lib/live-types";
import { cn } from "@/lib/utils";

const TYPES = ["TRANSFER", "PAYMENT", "CASH_OUT", "CASH_IN", "DEBIT"];
const DECISION_FILTERS = [
  { value: "all", label: "Tất cả" },
  { value: "REVIEW", label: "Cần xem xét" },
  { value: "BLOCK_SIMULATED", label: "Chặn mô phỏng" },
  { value: "APPROVE", label: "Chấp thuận" },
] as const;

export function LiveStatus({ status, error, updatedAt }: { status: string; error: string; updatedAt: string }) {
  const live = !error && status.startsWith("Realtime");
  return <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs" role="status">
    <span className={cn("inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 font-medium", live ? "bg-success-soft text-success" : error ? "bg-warning-soft text-warning" : "bg-bg-elevated text-text-secondary")}>
      <span className="relative flex size-1.5">
        {live && <span className="pulse-ring absolute inset-0 rounded-full bg-current" />}
        <span className="relative size-1.5 rounded-full bg-current" />
      </span>
      {status}
    </span>
    <span className="text-text-muted">Cập nhật {updatedAt || "…"}</span>
  </div>;
}

export function LiveTransactions({ overview = false }: { overview?: boolean }) {
  const user = useUser();
  const { snapshot, status, error, apiUrl, updatedAt } = useRealtimeData();
  const [search, setSearch] = useState("");
  const [type, setType] = useState("all");
  const [decision, setDecision] = useState("all");
  const [sort, setSort] = useState<"recent" | "score">("recent");
  const [selected, setSelected] = useState<ScoredTransaction | null>(null);
  const [showForm, setShowForm] = useState(false);
  const transactions = useMemo(() => snapshot?.transactions ?? [], [snapshot]);
  const closeSheet = useCallback(() => setSelected(null), []);

  const filtered = useMemo(() => {
    const rows = transactions.filter(({ transaction: tx, decision: value }) =>
      tx.transaction_id.toLowerCase().includes(search.toLowerCase())
      && (type === "all" || tx.type === type)
      && (decision === "all" || value === decision));
    return sort === "score" ? [...rows].sort((a, b) => b.model_score - a.model_score) : rows;
  }, [transactions, search, type, decision, sort]);

  const alertCount = transactions.filter((row) => row.decision === "REVIEW" || row.decision === "BLOCK_SIMULATED").length;
  const blockCount = transactions.filter((row) => row.decision === "BLOCK_SIMULATED").length;
  const sameModel = new Set(transactions.map((row) => row.model_sha256)).size === 1;
  const average = transactions.length && sameModel ? transactions.reduce((sum, row) => sum + row.model_score, 0) / transactions.length : null;
  const loaded = snapshot !== null;
  const emptyText = !snapshot ? (error ? "Chưa tải được dữ liệu." : "Đang tải giao dịch…") : transactions.length ? "Không có giao dịch khớp bộ lọc." : "Chưa có giao dịch. Gửi một giao dịch demo để bắt đầu.";
  const canSubmit = user?.role === "analyst";

  const statusLine = <>
    <LiveStatus status={status} error={error} updatedAt={updatedAt} />
    {error && <p role="alert" className="mt-2 rounded-lg bg-warning-soft px-3 py-2 text-xs text-warning">{error}</p>}
  </>;

  if (overview) return <div className="space-y-6">
    <PageHeader title="Tổng quan" meta={statusLine}
      description="Giao dịch mô phỏng đi qua API, được mô hình xếp hạng và policy demo gắn nhãn. Analyst là người ra kết luận."
      actions={<>
        <button type="button" onClick={() => setShowForm((value) => !value)} className="inline-flex items-center gap-1.5 rounded-lg border border-border-default bg-bg-surface px-3 py-2 text-[13px] font-medium text-text-primary hover:bg-bg-hover"><Plus className="size-4" />Giao dịch demo</button>
        <PageLink href="/alerts" className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-2 text-[13px] font-semibold text-white shadow-sm hover:bg-primary-hover">Mở hàng đợi cảnh báo <ArrowRight className="size-4" /></PageLink>
      </>} />
    {showForm && <DemoSubmitForm apiUrl={apiUrl} canSubmit={canSubmit} onClose={() => setShowForm(false)} />}
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      <Stat label="Đã lưu trong PostgreSQL" value={snapshot ? snapshot.total.toLocaleString("vi-VN") : "—"} hint="Tổng giao dịch đã chấm điểm" />
      <Stat label="Cảnh báo trong cửa sổ" tone="warning" value={loaded ? alertCount : "—"} hint={loaded ? `${blockCount} chặn mô phỏng · ${alertCount - blockCount} cần xem xét` : "Review + chặn mô phỏng"} />
      <Stat label="Tỷ lệ cảnh báo" value={loaded && transactions.length ? `${(alertCount / transactions.length * 100).toFixed(1)}%` : "—"} hint={`Trên ${transactions.length} giao dịch gần nhất`} />
      <Stat label="Điểm TB (cùng model)" value={average === null ? "—" : average.toFixed(4)} hint={transactions.length && !sameModel ? "Nhiều model · không gộp điểm" : "Thang 0–1 · chưa calibration"} />
    </div>
    <div className="grid gap-4 xl:grid-cols-[minmax(0,1.65fr)_minmax(0,1fr)]">
      <PriorityQueue transactions={transactions} loaded={loaded} />
      <OverviewInsights transactions={transactions} loaded={loaded} />
    </div>
    <Card flush title="Giao dịch mới nhất" description="Bấm một dòng để xem điểm, giải thích và thông tin đã lưu"
      action={<PageLink href="/transactions" className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline">Xem tất cả <ArrowRight className="size-3.5" /></PageLink>}>
      <TransactionList rows={transactions.slice(0, 8)} onSelect={setSelected} selectedId={selected?.transaction.transaction_id} empty={emptyText} />
    </Card>
    {selected && <TransactionSheet row={selected} onClose={closeSheet} />}
  </div>;

  return <div className="space-y-5">
    <PageHeader title="Giao dịch" meta={statusLine}
      description="Cửa sổ 100 giao dịch mới nhất, cập nhật qua WebSocket. Điểm dùng để xếp hạng; policy demo không chặn tiền thật."
      actions={<button type="button" onClick={() => setShowForm((value) => !value)} className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-2 text-[13px] font-semibold text-white shadow-sm hover:bg-primary-hover"><Plus className="size-4" />Gửi giao dịch demo</button>} />
    {showForm && <DemoSubmitForm apiUrl={apiUrl} canSubmit={canSubmit} onClose={() => setShowForm(false)} />}
    <Card flush>
      <div className="flex flex-wrap items-center gap-2 px-4 py-3">
        <div className="relative min-w-[12rem] flex-1 sm:max-w-xs">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-text-disabled" />
          <input aria-label="Tìm ID giao dịch" placeholder="Tìm ID trong cửa sổ…" value={search} onChange={(event) => setSearch(event.target.value)} className="field !pl-9" />
        </div>
        <div role="group" aria-label="Lọc theo quyết định" className="flex overflow-x-auto rounded-lg border border-border-default bg-bg-elevated p-0.5">
          {DECISION_FILTERS.map((item) => <button key={item.value} type="button" aria-pressed={decision === item.value} onClick={() => setDecision(item.value)}
            className={cn("whitespace-nowrap rounded-md px-2.5 py-1 text-xs font-medium transition-colors", decision === item.value ? "bg-bg-surface text-text-primary shadow-[var(--shadow-xs)]" : "text-text-muted hover:text-text-primary")}>{item.label}</button>)}
        </div>
        <select aria-label="Lọc loại giao dịch" value={type} onChange={(event) => setType(event.target.value)} className="field !w-auto"><option value="all">Mọi loại</option>{TYPES.map((value) => <option key={value}>{value}</option>)}</select>
        <select aria-label="Sắp xếp" value={sort} onChange={(event) => setSort(event.target.value as "recent" | "score")} className="field !w-auto"><option value="recent">Mới nhất trước</option><option value="score">Điểm cao nhất trước</option></select>
        <span className="ml-auto text-xs text-text-muted tabular-nums">{filtered.length} / {transactions.length} giao dịch</span>
      </div>
      <TransactionList rows={filtered} onSelect={setSelected} selectedId={selected?.transaction.transaction_id} empty={emptyText} />
    </Card>
    {selected && <TransactionSheet row={selected} onClose={closeSheet} />}
  </div>;
}

function DemoSubmitForm({ apiUrl, canSubmit, onClose }: { apiUrl: string; canSubmit: boolean; onClose: () => void }) {
  const [submitting, setSubmitting] = useState(false);
  const [submitMessage, setSubmitMessage] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    setSubmitting(true);
    setSubmitMessage("");
    try {
      const response = await apiFetch(`${apiUrl}/api/transactions`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ transaction_id: `demo-${crypto.randomUUID()}`, step: Number(fields.get("step")), type: fields.get("type"), amount: fields.get("amount") }),
        signal: AbortSignal.timeout(15000),
      });
      if (!response.ok) throw new Error(`API từ chối giao dịch (HTTP ${response.status}). Kiểm tra số tiền và step.`);
      const saved: ScoredTransaction = await response.json();
      setSubmitMessage(`Đã lưu ${saved.transaction.transaction_id}. Điểm mô hình: ${saved.model_score.toFixed(4)}.`);
    } catch (cause) {
      setSubmitMessage(cause instanceof Error ? cause.message : "Gửi giao dịch thất bại");
    } finally { setSubmitting(false); }
  }

  return <Card title="Gửi giao dịch mô phỏng" description="Giao dịch đi qua mô hình như simulator, rồi xuất hiện trong danh sách realtime."
    action={<button type="button" onClick={onClose} aria-label="Đóng biểu mẫu" className="rounded-lg p-1.5 text-text-muted hover:bg-bg-hover hover:text-text-primary"><X className="size-4" /></button>}
    className="fade-slide-in">
    <form onSubmit={submit} className="grid grid-cols-1 items-end gap-3 sm:grid-cols-[repeat(3,minmax(0,1fr))_auto]">
      <label className="space-y-1.5 text-xs font-medium text-text-secondary">Loại giao dịch<select name="type" className="field">{TYPES.map((value) => <option key={value}>{value}</option>)}</select></label>
      <label className="space-y-1.5 text-xs font-medium text-text-secondary">Số tiền (đơn vị PaySim)<input name="amount" type="number" min="0" max="99999999999999.99" step="0.01" defaultValue="1000.00" required className="field font-mono" /></label>
      <label className="space-y-1.5 text-xs font-medium text-text-secondary">Step<input name="step" type="number" min="1" max="2147483647" step="1" defaultValue="1" required className="field font-mono" /></label>
      <button disabled={!canSubmit || submitting || !apiUrl} className="inline-flex h-9 items-center justify-center gap-1.5 rounded-lg bg-primary px-4 text-[13px] font-semibold text-white hover:bg-primary-hover disabled:opacity-50">
        <Send className="size-3.5" />{!canSubmit ? "Viewer chỉ được xem" : submitting ? "Đang gửi…" : "Gửi giao dịch"}
      </button>
    </form>
    {submitMessage && <p className="mt-3 break-all rounded-lg bg-bg-elevated px-3 py-2 text-xs text-text-secondary" role="status">{submitMessage}</p>}
  </Card>;
}
