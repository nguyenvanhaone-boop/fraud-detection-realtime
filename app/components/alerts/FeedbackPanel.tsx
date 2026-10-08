"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { apiFetch, getApiUrl } from "@/lib/api";
import type { Feedback } from "@/lib/live-types";
import { Card } from "@/components/ui/Card";

import { useUser } from "@/components/AuthGate";

type Update = Omit<Feedback, "transaction_id" | "version" | "updated_at"> & { request_id: string; expected_version: number };
const field = "block w-full mt-1 rounded-lg border border-border-default bg-bg-elevated p-2 text-sm text-text-primary";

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

  return <Card accent="primary">
    <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-sm font-semibold">Phản hồi analyst</h2><button type="button" disabled={busy || !!pending || loading} onClick={loadLatest} className="text-xs text-primary disabled:opacity-50">Tải bản mới từ database</button></div>
    <p className="text-xs text-text-muted mt-2">Người thao tác được ghi theo tài khoản đăng nhập. Kết luận của analyst được lưu riêng với điểm mô hình.</p>
    {loading && <p role="status" className="text-xs mt-3">Đang tải phản hồi…</p>}
    {draft && <form onSubmit={save} className="mt-4 space-y-4">
      <fieldset disabled={readOnly || busy || !!pending || conflict || loading} className="grid sm:grid-cols-2 gap-4 disabled:opacity-70">
        <p className="text-xs text-text-muted">Người thao tác: {user?.username} · {user?.role}</p>
        <button type="button" onClick={assignToMe} className="rounded-lg border border-primary px-3 py-2 text-xs font-semibold text-primary text-left hover:bg-bg-hover">Nhận xử lý bằng tài khoản của tôi</button>
        <p className="text-xs text-text-muted sm:col-span-2">Chọn người xử lý và trạng thái, rồi bấm Lưu phản hồi để ghi vào lịch sử.</p>
        <label className="text-xs text-text-muted">Người xử lý<input maxLength={80} required={draft.status !== "NEW"} value={draft.assigned_to ?? ""} onChange={(e) => setDraft({ ...draft, assigned_to: e.target.value || null })} className={field} /></label>
        <label className="text-xs text-text-muted">Trạng thái<select value={draft.status} onChange={(e) => setDraft({ ...draft, status: e.target.value as Feedback["status"], conclusion: e.target.value === "RESOLVED" ? draft.conclusion : null })} className={field}><option value="NEW">Mới</option><option value="INVESTIGATING">Đang xử lý</option><option value="RESOLVED">Đã kết luận</option></select></label>
        {draft.status === "RESOLVED" && <label className="text-xs text-text-muted">Kết luận<select required value={draft.conclusion ?? ""} onChange={(e) => setDraft({ ...draft, conclusion: (e.target.value || null) as Feedback["conclusion"] })} className={field}><option value="">Chọn kết luận</option><option value="FRAUD">Gian lận (FRAUD)</option><option value="LEGITIMATE">Hợp lệ (LEGITIMATE)</option></select></label>}
        <label className="text-xs text-text-muted sm:col-span-2">Ghi chú<textarea required={draft.status === "RESOLVED"} maxLength={4000} rows={4} value={draft.note} onChange={(e) => setDraft({ ...draft, note: e.target.value })} className={field} /></label>
      </fieldset>
      <div className="flex flex-wrap items-center gap-3"><button disabled={readOnly || busy || conflict || loading} className="px-4 py-2 rounded-lg bg-primary text-white text-sm disabled:opacity-50">{readOnly ? "Viewer chỉ được xem" : busy ? "Đang lưu…" : pending ? "Thử lại yêu cầu vừa lưu" : "Lưu phản hồi"}</button><span className="text-xs text-text-muted">Phiên bản đang sửa: {draft.version}</span></div>
    </form>}
    {message && <p role="status" className="mt-3 text-sm text-text-secondary">{message}</p>}
  </Card>;
}
