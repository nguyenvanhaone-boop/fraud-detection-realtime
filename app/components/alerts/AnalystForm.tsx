"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { TextArea } from "@/components/ui/TextArea";
import { Select } from "@/components/ui/Select";
import { Card } from "@/components/ui/Card";
import type { AlertStatus, Conclusion } from "@/lib/types";
import { Send, CheckCircle, AlertCircle } from "lucide-react";

interface AnalystFormProps {
  alertId: string;
  currentStatus: AlertStatus;
  currentConclusion: Conclusion;
  currentNote: string | null;
  onUpdate: (data: { status: AlertStatus; conclusion: Conclusion; note: string }) => void;
}

export function AnalystForm({ alertId, currentStatus, currentConclusion, currentNote, onUpdate }: AnalystFormProps) {
  const [status, setStatus] = useState<AlertStatus>(currentStatus);
  const [conclusion, setConclusion] = useState<Conclusion>(currentConclusion);
  const [note, setNote] = useState(currentNote ?? "");
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async () => {
    setSubmitting(true);
    await new Promise((resolve) => setTimeout(resolve, 600));
    onUpdate({ status, conclusion, note });
    setSubmitting(false);
    setSubmitted(true);
    setTimeout(() => setSubmitted(false), 2000);
  };

  const canConclude = status === "INVESTIGATING";

  return (
    <Card className="space-y-3">
      <div className="flex items-center gap-2 pb-2 border-b border-border-subtle">
        <h3 className="text-sm font-semibold text-text-primary">Phản hồi Analyst</h3>
      </div>
      <div className="space-y-2.5">
        <div>
          <label htmlFor={`${alertId}-status`} className="block text-[11px] font-medium text-text-muted mb-1">Trạng thái</label>
          <Select id={`${alertId}-status`} value={status} onChange={(e) => setStatus(e.target.value as AlertStatus)} options={[
            { value: "NEW", label: "Mới" }, { value: "INVESTIGATING", label: "Đang điều tra" },
            { value: "FRAUD", label: "Gian lận" }, { value: "LEGITIMATE", label: "Hợp lệ" }, { value: "CLOSED", label: "Đã đóng" },
          ]} />
        </div>
        {canConclude && (
          <div>
            <label htmlFor={`${alertId}-conclusion`} className="block text-[11px] font-medium text-text-muted mb-1">Kết luận</label>
            <Select id={`${alertId}-conclusion`} value={conclusion ?? ""} onChange={(e) => setConclusion(e.target.value as Conclusion)} options={[
              { value: "", label: "Chưa kết luận" }, { value: "FRAUD", label: "Gian lận" }, { value: "LEGITIMATE", label: "Hợp lệ" },
            ]} />
          </div>
        )}
        <div>
          <label htmlFor={`${alertId}-note`} className="block text-[11px] font-medium text-text-muted mb-1">Ghi chú</label>
          <TextArea id={`${alertId}-note`} value={note} onChange={(e) => setNote(e.target.value)} placeholder="Nhập ghi chú, bằng chứng, hoặc lý do kết luận..." rows={3} />
        </div>
      </div>
      <div className="flex items-center gap-2 pt-2 border-t border-border-subtle">
        <Button variant="primary" size="sm" onClick={handleSubmit} loading={submitting} disabled={submitting} className="flex-1">
          {submitted ? (<><CheckCircle className="w-3.5 h-3.5" />Đã lưu</>) : (<><Send className="w-3.5 h-3.5" />Cập nhật</>)}
        </Button>
      </div>
      {note && (
        <div className="p-2.5 rounded-lg bg-info-soft">
          <div className="flex items-start gap-1.5">
            <AlertCircle className="w-3.5 h-3.5 text-info shrink-0 mt-0.5" />
            <p className="text-[11px] text-text-secondary">{note}</p>
          </div>
        </div>
      )}
    </Card>
  );
}
