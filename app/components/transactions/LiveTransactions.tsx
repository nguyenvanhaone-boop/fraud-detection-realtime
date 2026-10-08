"use client";

import { ScoreExplanation } from "./ScoreExplanation";
import { DecisionBadge, OverviewInsights } from "./OverviewInsights";
import { PageLink } from "@/components/ui/PageLink";
import { apiFetch } from "@/lib/api";

import { useState, type FormEvent } from "react";
import { useRealtimeData } from "@/components/hooks/useRealtimeData";
import { Card } from "@/components/ui/Card";
import { KPIRow } from "@/components/kpi/KPIRow";
import type { KPI } from "@/lib/types";
import type { ScoredTransaction } from "@/lib/live-types";

import { useUser } from "@/components/AuthGate";

const TYPES = ["TRANSFER", "PAYMENT", "CASH_OUT", "CASH_IN", "DEBIT"];
const fieldClass = "rounded-lg border border-border-default bg-bg-elevated px-3 py-2 text-sm text-text-primary w-full";

export function LiveTransactions({ overview = false }: { overview?: boolean }) {
  const user = useUser();
  const { snapshot, status, error, apiUrl, updatedAt } = useRealtimeData();
  const [search, setSearch] = useState("");
  const [type, setType] = useState("all");
  const [selected, setSelected] = useState<ScoredTransaction | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [submitMessage, setSubmitMessage] = useState("");
  const transactions = snapshot?.transactions ?? [];
  const filtered = transactions.filter(({ transaction: tx }) =>
    tx.transaction_id.toLowerCase().includes(search.toLowerCase()) && (type === "all" || tx.type === type));
  const visible = overview ? filtered.slice(0, 6) : filtered;
  const sameModel = new Set(transactions.map((row) => row.model_sha256)).size === 1;
  const average = transactions.length && sameModel ? transactions.reduce((sum, row) => sum + row.model_score, 0) / transactions.length : null;
  const kpis: KPI[] = [
    { label: "Đã lưu trong PostgreSQL", value: snapshot ? snapshot.total.toLocaleString("vi-VN") : "—", deltaLabel: "Tổng giao dịch", icon: "activity", tone: "default", delta: "", deltaDirection: "neutral" },
    { label: "Cửa sổ gần nhất", value: snapshot ? String(transactions.length) : "—", deltaLabel: "Tối đa 100 giao dịch", icon: "activity", tone: "info", delta: "", deltaDirection: "neutral" },
    { label: "Điểm cùng model trung bình", value: average === null ? "—" : average.toFixed(4), deltaLabel: transactions.length && !sameModel ? "Nhiều model · không gộp điểm" : "Trong cửa sổ · thang 0–1", icon: "zap", tone: "info", delta: "", deltaDirection: "neutral" },
    { label: "Cảnh báo trong cửa sổ", value: String(transactions.filter((row) => row.decision === "REVIEW" || row.decision === "BLOCK_SIMULATED").length), deltaLabel: "Quyết định mô phỏng đã lưu", icon: "flag", tone: "warning", delta: "", deltaDirection: "neutral" },
  ];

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

  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <span className="text-[11px] font-semibold text-primary">Dashboard realtime · Demo</span>
        <h1 className="text-2xl font-bold text-text-primary tracking-tight">{overview ? "Tổng quan" : "Giao dịch"}</h1>
        <div className="flex flex-wrap items-center gap-3 text-xs text-text-muted" role="status">
          <span className={error ? "text-warning" : "text-primary"}>{status}</span>
          <span>Cập nhật dữ liệu: {updatedAt || "Đang tải…"}</span>
        </div>
        {error && <p role="alert" className="text-sm text-warning">{error}</p>}
        <p className="text-xs text-text-muted">Dữ liệu mô phỏng được lưu qua API. Điểm mô hình dùng để xếp hạng; policy demo có thể tạo REVIEW/BLOCK_SIMULATED, không chặn tiền thật.</p>
      </div>

      {overview && <>
        <section className="relative overflow-hidden rounded-2xl border border-primary/20 bg-gradient-to-br from-primary/20 via-bg-surface to-info/10 p-5 sm:p-7 shadow-[var(--shadow-md)]">
          <div className="absolute -right-12 -top-16 size-48 rounded-full bg-primary/15 blur-3xl" aria-hidden="true" />
          <div className="relative flex flex-col lg:flex-row lg:items-end lg:justify-between gap-5">
            <div className="max-w-2xl"><div className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.2em] text-primary"><span className="size-2 rounded-full bg-success pulse-dot" />Live risk command center</div><h2 className="mt-3 text-2xl sm:text-3xl font-bold tracking-tight text-text-primary">Theo dõi dòng tiền đáng ngờ<br className="hidden sm:block" /> trước khi analyst quyết định.</h2><p className="mt-3 max-w-xl text-sm leading-6 text-text-secondary">Mỗi giao dịch đi qua API, được model xếp hạng, policy demo gắn nhãn và lưu lại để giải thích, phản hồi và audit.</p></div>
            <div className="flex flex-wrap gap-2"><PageLink href="/alerts" className="rounded-lg bg-primary px-4 py-2 text-xs font-semibold text-white hover:bg-primary-hover">Mở hàng đợi cảnh báo →</PageLink><PageLink href="/settings" className="rounded-lg border border-border-default bg-bg-surface/70 px-4 py-2 text-xs font-semibold text-text-primary hover:border-primary">Xem pipeline</PageLink></div>
          </div>
        </section>
        <KPIRow kpis={kpis} />
        <OverviewInsights transactions={transactions} loaded={snapshot !== null} />
      </>}

      <Card>
        <details open={overview ? undefined : true}>
        <summary className="text-sm font-semibold text-text-primary cursor-pointer">Gửi giao dịch mô phỏng</summary>
        <p className="text-xs text-text-muted my-3">Gửi một giao dịch qua mô hình và theo dõi kết quả trong danh sách.</p>
        <form onSubmit={submit} className="grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
          <label className="text-xs text-text-muted space-y-1">Loại giao dịch<select name="type" className={fieldClass}>{TYPES.map((value) => <option key={value}>{value}</option>)}</select></label>
          <label className="text-xs text-text-muted space-y-1">Số tiền (đơn vị PaySim)<input name="amount" type="number" min="0" max="99999999999999.99" step="0.01" defaultValue="1000.00" required className={fieldClass} /></label>
          <label className="text-xs text-text-muted space-y-1">Step<input name="step" type="number" min="1" max="2147483647" step="1" defaultValue="1" required className={fieldClass} /></label>
          <button disabled={user?.role !== "analyst" || submitting || !apiUrl} className="rounded-lg bg-primary text-white px-4 py-2 text-sm disabled:opacity-50">{user?.role !== "analyst" ? "Viewer chỉ được xem" : submitting ? "Đang gửi…" : "Gửi giao dịch demo"}</button>
        </form>
        {submitMessage && <p className="mt-3 text-xs text-text-secondary break-all" role="status">{submitMessage}</p>}
        </details>
      </Card>

      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div><h2 className="text-sm font-semibold text-text-primary">Giao dịch gần đây</h2><p className="text-xs text-text-muted mt-1">Hiển thị {visible.length} / {filtered.length} kết quả trong cửa sổ {transactions.length} giao dịch</p></div>
          {overview && <PageLink href="/transactions" className="text-xs text-primary hover:underline">Xem danh sách đầy đủ →</PageLink>}
          <div className="flex flex-wrap gap-2">
            <input aria-label="Tìm ID giao dịch" placeholder="Tìm ID trong cửa sổ…" value={search} onChange={(event) => setSearch(event.target.value)} className={fieldClass + " sm:!w-64"} />
            <select aria-label="Lọc loại giao dịch" value={type} onChange={(event) => setType(event.target.value)} className={fieldClass + " sm:!w-40"}><option value="all">Tất cả loại</option>{TYPES.map((value) => <option key={value}>{value}</option>)}</select>
          </div>
        </div>
        <div className="sm:hidden divide-y divide-border-default">
          {visible.map((row) => <button key={row.transaction.transaction_id} onClick={() => setSelected(row)} className="w-full py-4 text-left space-y-2">
            <span className="flex justify-between gap-2"><strong className="text-sm">{row.transaction.type}</strong><DecisionBadge decision={row.decision} /></span>
            <span className="block font-mono text-primary text-xs break-all">{row.transaction.transaction_id}</span>
            <span className="flex justify-between gap-2 text-xs"><span>{Number(row.transaction.amount).toLocaleString("vi-VN")} PaySim</span><span>Điểm: {row.model_score.toFixed(4)}</span></span>
            <span className="block text-[11px] text-text-muted">{new Date(row.received_at).toLocaleString("vi-VN")} · Xem chi tiết</span>
          </button>)}
        </div>
        <div className="hidden sm:block overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-bg-elevated text-text-muted"><tr>{["ID giao dịch", "Loại", "Số tiền PaySim", "Điểm mô hình (0–1)", "Quyết định", "Nhận lúc"].map((label) => <th key={label} className="px-3 py-3 whitespace-nowrap">{label}</th>)}</tr></thead>
            <tbody>{visible.map((row) => <tr key={row.transaction.transaction_id} className="border-b border-border-subtle hover:bg-bg-hover">
              <td className="px-3 py-3 font-mono"><button onClick={() => setSelected(row)} className="text-primary text-left hover:underline">{row.transaction.transaction_id}</button></td>
              <td className="px-3 py-3">{row.transaction.type}</td><td className="px-3 py-3 font-mono whitespace-nowrap">{row.transaction.amount}</td>
              <td className="px-3 py-3 font-mono text-info">{row.model_score.toFixed(4)}</td><td className="px-3 py-3"><DecisionBadge decision={row.decision} /></td>
              <td className="px-3 py-3 whitespace-nowrap text-text-muted">{new Date(row.received_at).toLocaleString("vi-VN")}</td>
            </tr>)}</tbody>
          </table>
        </div>
        {!filtered.length && <p className="py-10 text-center text-sm text-text-muted">{!snapshot ? (error ? "Chưa tải được dữ liệu." : "Đang tải giao dịch…") : transactions.length ? "Không tìm thấy ID hoặc loại giao dịch phù hợp." : "Chưa có giao dịch. Gửi một giao dịch demo để bắt đầu."}</p>}
      </Card>
      {selected && <Card>
        <div className="flex items-center justify-between gap-3"><h2 className="font-semibold text-sm">Chi tiết giao dịch đã lưu</h2><button onClick={() => setSelected(null)} className="text-primary text-sm">Đóng chi tiết</button></div>
        <dl className="grid sm:grid-cols-2 gap-3 mt-4 text-xs break-all">{[
          ["ID", selected.transaction.transaction_id], ["Step", String(selected.transaction.step)],
          ["Model", selected.model_version], ["SHA-256 model", selected.model_sha256],
          ["Điểm mô hình", String(selected.model_score)], ["Risk score", `${(selected.risk_score ?? selected.model_score * 100).toFixed(2)}/100`], ["Nhận lúc", selected.received_at],
        ].map(([label, value]) => <div key={label}><dt className="text-text-muted mb-1">{label}</dt><dd className="font-mono">{value}</dd></div>)}</dl>
        <ScoreExplanation transaction={selected} />
      </Card>}
    </div>
  );
}
