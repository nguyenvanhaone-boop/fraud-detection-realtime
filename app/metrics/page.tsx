"use client";

import { useState } from "react";
import { BarChart3, Target, ShieldCheck, Activity } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { PageHeader, Stat } from "@/components/ui/PageHeader";
import { ApiStatus } from "@/components/ui/ApiStatus";
import { useApiResource } from "@/components/hooks/useApiResource";
import type { ModelEvaluation } from "@/lib/live-types";
import { cn } from "@/lib/utils";

export default function MetricsPage() {
  const { data, error, updatedAt } = useApiResource<ModelEvaluation>("/api/metrics", 30000);
  const [split, setSplit] = useState<"validation" | "test">("test");
  const metrics = data?.[split];
  const cm = metrics?.confusion_matrix;
  const n = (value: number) => value.toLocaleString("vi-VN");
  const pct = (value: number, total: number) => total > 0 ? `${((value / total) * 100).toFixed(2)}%` : "0.00%";

  const cells = cm && metrics ? [
    { label: "True positive (TP)", hint: "Bắt đúng giao dịch gian lận", value: cm.true_positive, share: pct(cm.true_positive, metrics.rows), good: true },
    { label: "False positive (FP)", hint: "Cảnh báo nhầm giao dịch hợp lệ", value: cm.false_positive, share: pct(cm.false_positive, metrics.rows), good: false },
    { label: "False negative (FN)", hint: "Bỏ sót giao dịch gian lận", value: cm.false_negative, share: pct(cm.false_negative, metrics.rows), good: false },
    { label: "True negative (TN)", hint: "Chấp thuận đúng giao dịch hợp lệ", value: cm.true_negative, share: pct(cm.true_negative, metrics.rows), good: true },
  ] : [];

  return <div className="space-y-5">
    <PageHeader title="Đánh giá mô hình"
      description="Kết quả đánh giá offline từ artifact của model đang được API sử dụng. Không dùng Accuracy làm chỉ số chính vì dữ liệu mất cân bằng."
      meta={<ApiStatus error={error} updatedAt={updatedAt} />}
      actions={<div role="group" aria-label="Tập đánh giá" className="flex rounded-lg border border-border-default bg-bg-elevated p-0.5">
        {(["test", "validation"] as const).map((value) => <button key={value} type="button" aria-pressed={split === value} onClick={() => setSplit(value)}
          className={cn("rounded-md px-3 py-1.5 text-xs font-medium transition-colors", split === value ? "bg-bg-surface text-text-primary shadow-[var(--shadow-xs)]" : "text-text-muted hover:text-text-primary")}>
          {value === "test" ? "Test · step 378–718" : "Validation · step 324–377"}
        </button>)}
      </div>} />

    {data && metrics && cm && <>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-xl border border-border-default bg-bg-surface px-4 py-3 text-xs">
        <span className="font-mono font-semibold text-primary">{data.model_version}</span>
        <span className="text-text-muted">Temporal split v1</span>
        <span className="text-text-secondary">Ngưỡng đánh giá <span className="font-mono">{data.threshold.toFixed(6)}</span> chọn trên validation theo recall ≥ {(data.target_recall * 100).toFixed(0)}%</span>
        <span className="rounded-full bg-warning-soft px-2.5 py-0.5 font-medium text-warning ring-1 ring-inset ring-warning/30">Policy demo: {data.decision_policy?.mode === "demo" ? `review ≥ ${data.decision_policy.review_threshold}, chặn ≥ ${data.decision_policy.block_threshold ?? "chưa bật"}` : "tắt"} · chưa hiệu chỉnh cho ngân hàng</span>
      </div>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat tone="primary" icon={<BarChart3 className="size-4" />} label="PR-AUC (Average Precision)" value={metrics.pr_auc.toFixed(4)} hint="Chỉ số chính cho dữ liệu mất cân bằng" />
        <Stat tone="warning" icon={<Target className="size-4" />} label="Precision" value={`${(metrics.precision * 100).toFixed(2)}%`} hint="Trong các cảnh báo, bao nhiêu là gian lận" />
        <Stat tone="success" icon={<ShieldCheck className="size-4" />} label="Recall" value={`${(metrics.recall * 100).toFixed(2)}%`} hint="Bắt được bao nhiêu % gian lận" />
        <Stat tone="default" icon={<Activity className="size-4" />} label="F1 · Tỷ lệ cảnh báo" value={metrics.f1.toFixed(4)} hint={`Tỷ lệ vượt ngưỡng ${(metrics.alert_rate * 100).toFixed(2)}%`} />
      </div>

      <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
        <Card title={`Confusion matrix · ${split === "test" ? "Test" : "Validation"}`} description={`${n(metrics.rows)} mẫu · ${n(metrics.fraud)} nhãn gian lận · tại ngưỡng đánh giá`}>
          <div className="grid grid-cols-[auto_1fr_1fr] gap-2.5 text-xs">
            <span />
            <span className="pb-1 text-center font-medium text-text-muted">Thực tế: Gian lận</span>
            <span className="pb-1 text-center font-medium text-text-muted">Thực tế: Hợp lệ</span>
            {[0, 1].map((rowIndex) => <div key={rowIndex} className="contents">
              <span className="flex w-14 items-center text-[11px] font-medium leading-tight text-text-muted sm:w-20">Dự đoán: {rowIndex === 0 ? "Gian lận" : "Hợp lệ"}</span>
              {cells.slice(rowIndex * 2, rowIndex * 2 + 2).map((cell) => <div key={cell.label} className={cn("rounded-lg border p-3 sm:p-4", cell.good ? "border-success/25 bg-success-soft" : "border-warning/25 bg-warning-soft")}>
                <div className="flex items-center justify-between gap-1">
                  <p className={cn("text-[11px] font-semibold uppercase tracking-wide", cell.good ? "text-success" : "text-warning")}>{cell.label}</p>
                  <span className="font-mono text-[10px] text-text-muted">{cell.share}</span>
                </div>
                <p className="mt-1 font-mono text-lg font-semibold tabular-nums sm:text-xl">{n(cell.value)}</p>
                <p className="mt-0.5 text-[11px] text-text-muted">{cell.hint}</p>
              </div>)}
            </div>)}
          </div>
        </Card>

        <div className="space-y-4">
          <Card title="Đọc nhanh chất lượng" description="Thanh chỉ để so sánh trực quan, không có mốc 100% kỳ vọng.">
            <div className="space-y-4">{([
              ["PR-AUC", metrics.pr_auc],
              ["Precision", metrics.precision],
              ["Recall", metrics.recall],
            ] as const).map(([label, value]) => <div key={label}>
              <div className="mb-1.5 flex justify-between text-xs"><span className="text-text-secondary">{label}</span><strong className="font-mono tabular-nums">{value.toFixed(4)}</strong></div>
              <div className="h-1.5 overflow-hidden rounded-full bg-bg-elevated"><div className="h-full rounded-full bg-primary/80" style={{ width: `${Math.min(100, value * 100)}%` }} /></div>
            </div>)}</div>
          </Card>
          <Card title="Giới hạn đánh giá">
            <ul className="list-disc space-y-2 pl-4 text-xs leading-relaxed text-text-secondary">
              <li>Precision validation chỉ {(data.validation.precision * 100).toFixed(4)}% tại recall {(data.validation.recall * 100).toFixed(2)}%. Cần cải thiện mô hình và chốt ngưỡng vận hành trước khi bật cảnh báo tự động.</li>
              <li>p95 ingest tại server: <span className="font-mono">{data.latency.p95_ms === null ? "chưa có mẫu" : `${data.latency.p95_ms.toFixed(2)} ms`}</span> · {data.latency.sample_count ?? 0} giao dịch mới. Cửa sổ tối đa 1.000 mẫu từ lần khởi động API, gồm xác thực, chấm điểm và lưu database; không gồm mạng hay độ trễ WebSocket.</li>
              <li>Stress slice step 719–743 không nằm trong số liệu này. Với LightGBM, test đã được mở trong quá trình phát triển, không phải holdout chưa từng xem.</li>
            </ul>
          </Card>
        </div>
      </div>
      <Card title="Nguồn số liệu" description={`${data.model_type} · SHA-256 model`}>
        <p className="break-all rounded-lg bg-bg-elevated px-3 py-2 font-mono text-xs">{data.model_sha256}</p>
      </Card>
    </>}
  </div>;
}
