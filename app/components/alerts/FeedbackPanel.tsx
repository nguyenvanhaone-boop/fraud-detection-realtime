"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { RefreshCw, UserCheck, ShieldX, ShieldCheck } from "lucide-react";
import { apiFetch, getApiUrl } from "@/lib/api";
import type { Feedback } from "@/lib/live-types";
import { Card } from "@/components/ui/Card";
import { cn } from "@/lib/utils";

import { useUser } from "@/components/AuthGate";

type Update = Omit<Feedback, "transaction_id" | "version" | "updated_at"> & { request_id: string; expected_version: number };

const STATUSES: Array<{ value: Feedback["status"]; label: string }> = [
  { value: "NEW", label: "Mới" },
  { value: "INVESTIGATING", label: "Đang xử lý" },
  { value: "RESOLVED", label: "Đã kết luận" },
];

const QUICK_NOTES = [
  { label: "Gian lận (CASH_OUT lớn)", text: "Demo vấn đáp: giao dịch CASH_OUT giá trị lớn bất thường, xác nhận gian lận mô phỏng." },
  { label: "Hợp lệ (Đã đối chiếu)", text: "Đã kiểm tra loại giao dịch, step và ngưỡng; xác nhận giao dịch hợp lệ." },
  { label: "Đang xác minh", text: "Đang tiếp nhận điều tra và đối chiếu thêm các yếu tố đóng góp TreeSHAP." },
] as const;

export function FeedbackPanel({ transactionId }: { transactionId: string }) {
  const [draft, setDraft] = useState<Feedback | null>(null);
  const user = useUser();
  const readOnly = user?.role !== "analyst";
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [reload, setReload] = useState(0);
  const [pending, setPending] = useState<Update | null>(null);
  const [conflict, setConflict] = useState(false);
  const [loading, setLoading] = useState(true);
  const controllerRef = useRef<AbortController | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    controllerRef.current = controller;
    async function load() {
      try {
        const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(10000)]);
        const base = await getApiUrl(signal);
        const response = await apiFetch(`${base}/api/transactions/${encodeURIComponent(transactionId)}/feedback`, { signal });
        if (!response.ok) throw new Error(`Không tải được phản hồi (HTTP ${response.status}).`);
        const data: Feedback = await response.json();
        if (!controller.signal.aborted) { setDraft(data); setConflict(false); setMessage(""); }
      } catch (cause) {
        if (!controller.signal.aborted) setMessage(cause instanceof Error ? cause.message : "Không tải được phản hồi.");
      } finally { if (!controller.signal.aborted) setLoading(false); }
    }
    void load();
    return () => controller.abort();
  }, [transactionId, reload]);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!draft || readOnly) return;
    if (!pending && draft.status === "RESOLVED" && !draft.conclusion) {
      setMessage("Chọn kết luận Gian lận hoặc Hợp lệ trước khi lưu trạng thái Đã kết luận.");
      return;
    }
    const request = pending ?? {
      request_id: crypto.randomUUID(), expected_version: draft.version,
      assigned_to: draft.assigned_to?.trim() || null, status: draft.status,
      conclusion: draft.conclusion, note: draft.note,
    };
    setPending(request);
    setBusy(true);
    setMessage("");
    const controller = controllerRef.current!;
    try {
      const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(15000)]);
      const base = await getApiUrl(signal);
      const response = await apiFetch(`${base}/api/transactions/${encodeURIComponent(transactionId)}/feedback`, {
        method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(request), signal,
      });
      if (controller.signal.aborted) return;
      if (response.status === 401 || response.status === 403) {
        setPending(null); setMessage("Phiên đăng nhập hoặc quyền analyst không còn hợp lệ."); return;
      }
      if (response.status === 409) {
        setPending(null); setConflict(true);
        setMessage("Phản hồi đã thay đổi ở nơi khác. Bản bạn đang nhập được giữ lại; sao chép ghi chú cần giữ rồi bấm tải bản mới trước khi sửa tiếp.");
        return;
      }
      if (response.status === 422 || response.status === 404) {
        setPending(null);
        setMessage(response.status === 404 ? "Giao dịch không còn tồn tại." : "Người xử lý phải là tài khoản analyst đang hoạt động; khi hoàn tất phải có kết luận và ghi chú.");
        return;
      }
      if (!response.ok) throw new Error(`Lưu thất bại (HTTP ${response.status}).`);
      const saved: Feedback = await response.json();
      if (!controller.signal.aborted) {
        setDraft(saved); setPending(null); setMessage(`Đã lưu phản hồi phiên bản ${saved.version} và lịch sử thay đổi.`);
      }
    } catch {
      if (!controller.signal.aborted) setMessage("Chưa xác nhận được kết quả lưu. Bấm Thử lại để gửi đúng yêu cầu cũ, tránh tạo bản ghi trùng.");
    } finally { if (!controller.signal.aborted) setBusy(false); }
  }

  function loadLatest() {
    if (draft && !window.confirm("Tải bản mới sẽ thay nội dung đang nhập. Bạn đã giữ lại ghi chú cần thiết chưa?")) return;
    setLoading(true); setReload((value) => value + 1);
  }

  function assignToMe() {
    if (draft && user?.role === "analyst") setDraft({ ...draft, assigned_to: user.username, status: "INVESTIGATING", conclusion: null });
  }

  const success = message.startsWith("Đã lưu");
  const mine = draft?.assigned_to === user?.username;

  return <Card title="Xử lý cảnh báo" description={draft ? `Phiên bản ${draft.version} · ${user?.username} · ${user?.role}` : "Người thao tác ghi theo tài khoản đăng nhập"}
    action={<button type="button" disabled={busy || !!pending || loading} onClick={loadLatest} title="Tải bản mới từ database" aria-label="Tải bản mới từ database" className="rounded-lg p-1.5 text-text-muted hover:bg-bg-hover hover:text-text-primary disabled:opacity-40"><RefreshCw className={cn("size-4", loading && "animate-spin")} /></button>}>
    {loading && !draft && <p role="status" className="text-xs text-text-muted">Đang tải phản hồi…</p>}
    {draft && <form onSubmit={save} className="space-y-4">
      <fieldset disabled={readOnly || busy || !!pending || conflict || loading} className="space-y-4 disabled:opacity-70">
        <div className="space-y-1.5">
          <label htmlFor="feedback-assignee" className="text-xs font-medium text-text-secondary">Người xử lý</label>
          <div className="flex gap-2">
            <input id="feedback-assignee" maxLength={80} required={draft.status !== "NEW"} value={draft.assigned_to ?? ""} placeholder="Chưa có người nhận" onChange={(e) => setDraft({ ...draft, assigned_to: e.target.value || null })} className="field min-w-0 flex-1" />
            <button type="button" onClick={assignToMe} disabled={mine && draft.status === "INVESTIGATING"} className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-primary/40 bg-primary-soft px-2.5 text-xs font-semibold text-primary hover:border-primary disabled:opacity-50">
              <UserCheck className="size-3.5" />Nhận xử lý
            </button>
          </div>
        </div>

        <div className="space-y-1.5">
          <span id="feedback-status" className="text-xs font-medium text-text-secondary">Trạng thái</span>
          <div role="radiogroup" aria-labelledby="feedback-status" className="grid grid-cols-3 gap-1 rounded-lg border border-border-default bg-bg-elevated p-0.5">
            {STATUSES.map((item) => <button key={item.value} type="button" role="radio" aria-checked={draft.status === item.value}
              onClick={() => setDraft({ ...draft, status: item.value, conclusion: item.value === "RESOLVED" ? draft.conclusion : null })}
              className={cn("rounded-md px-2 py-1.5 text-xs font-medium transition-colors", draft.status === item.value ? "bg-bg-surface text-text-primary shadow-[var(--shadow-xs)]" : "text-text-muted hover:text-text-primary")}>{item.label}</button>)}
          </div>
        </div>

        {draft.status === "RESOLVED" && <div className="fade-slide-in space-y-1.5">
          <span id="feedback-conclusion" className="text-xs font-medium text-text-secondary">Kết luận</span>
          <div role="radiogroup" aria-labelledby="feedback-conclusion" className="grid grid-cols-2 gap-2">
            <button type="button" role="radio" aria-checked={draft.conclusion === "FRAUD"} onClick={() => setDraft({ ...draft, conclusion: "FRAUD" })}
              className={cn("flex items-center justify-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-semibold transition-colors", draft.conclusion === "FRAUD" ? "border-danger bg-danger-soft text-danger" : "border-border-default text-text-secondary hover:border-danger/60")}>
              <ShieldX className="size-4" />Gian lận
            </button>
            <button type="button" role="radio" aria-checked={draft.conclusion === "LEGITIMATE"} onClick={() => setDraft({ ...draft, conclusion: "LEGITIMATE" })}
              className={cn("flex items-center justify-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-semibold transition-colors", draft.conclusion === "LEGITIMATE" ? "border-success bg-success-soft text-success" : "border-border-default text-text-secondary hover:border-success/60")}>
              <ShieldCheck className="size-4" />Hợp lệ
            </button>
          </div>
        </div>}

        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center justify-between gap-1">
            <label htmlFor="feedback-note" className="text-xs font-medium text-text-secondary">
              Ghi chú điều tra{draft.status === "RESOLVED" && <span className="text-danger"> *</span>}
            </label>
            <span className="text-[10px] text-text-muted">Mẫu điền nhanh:</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {QUICK_NOTES.map((item) => (
              <button
                key={item.label}
                type="button"
                onClick={() => setDraft({ ...draft, note: item.text })}
                className="rounded-md border border-border-default bg-bg-elevated px-2 py-0.5 text-[11px] font-medium text-text-secondary transition-colors hover:border-primary/50 hover:text-primary"
              >
                + {item.label}
              </button>
            ))}
          </div>
          <textarea id="feedback-note" required={draft.status === "RESOLVED"} maxLength={4000} rows={4} value={draft.note} placeholder="Bằng chứng, lý do kết luận…" onChange={(e) => setDraft({ ...draft, note: e.target.value })} className="field font-normal" />
        </div>
      </fieldset>
      <button disabled={readOnly || busy || conflict || loading} className="w-full rounded-lg bg-primary px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-primary-hover disabled:opacity-50">
        {readOnly ? "Viewer chỉ được xem" : busy ? "Đang lưu…" : pending ? "Thử lại yêu cầu vừa lưu" : "Lưu phản hồi"}
      </button>
    </form>}
    {message && <p role="status" className={cn("mt-3 rounded-lg px-3 py-2 text-xs", success ? "bg-success-soft text-success" : "bg-warning-soft text-warning")}>{message}</p>}
  </Card>;
}
