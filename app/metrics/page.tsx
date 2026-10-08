"use client";

import { useState } from "react";
import { Card } from "@/components/ui/Card";
import { ApiStatus } from "@/components/ui/ApiStatus";
import { useApiResource } from "@/components/hooks/useApiResource";
import type { ModelEvaluation } from "@/lib/live-types";

export default function MetricsPage() {
  const { data, error, updatedAt } = useApiResource<ModelEvaluation>("/api/metrics", 30000);
  const [split, setSplit] = useState<"validation" | "test">("test");
  const metrics = data?.[split];
  const cm = metrics?.confusion_matrix;
  return <div className="space-y-6">
    <div className="space-y-2">
      <span className="text-[11px] font-semibold text-primary">Model evaluation</span>
      <h1 className="text-2xl font-bold text-text-primary">Đánh giá mô hình</h1>
      <p className="text-xs text-text-muted">Kết quả đánh giá offline từ artifact của model đang được API sử dụng.</p>
      <ApiStatus error={error} updatedAt={updatedAt} />
    </div>
    {data && metrics && cm && <>
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="min-w-0"><p className="text-sm font-semibold break-all">{data.model_version}</p><p className="text-xs text-text-muted mt-1">Temporal split v1 · {split === "test" ? "Step 378–718" : "Step 324–377"}</p></div>
          <label className="text-xs text-text-muted">Tập đánh giá <select aria-label="Tập đánh giá" value={split} onChange={(event) => setSplit(event.target.value as "validation" | "test")} className="ml-2 p-2 rounded-lg bg-bg-elevated border border-border-default text-text-primary"><option value="test">Test</option><option value="validation">Validation</option></select></label>
        </div>
        <p className="mt-3 text-xs text-warning">Ngưỡng đánh giá {data.threshold.toFixed(6)} chọn trên validation theo recall ≥ {(data.target_recall * 100).toFixed(0)}%. Policy demo hiện tại: {data.decision_policy?.mode === "demo" ? `review ≥ ${data.decision_policy.review_threshold}, block mô phỏng ≥ ${data.decision_policy.block_threshold ?? "chưa bật"}` : "tắt"}. Ngưỡng demo không phải policy ngân hàng đã hiệu chỉnh.</p>
      </Card>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">{[
        ["PR-AUC (Average Precision)", metrics.pr_auc.toFixed(6)],
        ["Precision", `${(metrics.precision * 100).toFixed(4)}%`],
        ["Recall", `${(metrics.recall * 100).toFixed(4)}%`],
        ["F1", metrics.f1.toFixed(6)],
      ].map(([label, value]) => <Card key={label}><p className="text-xs text-text-muted">{label}</p><p className="font-mono text-xl font-bold mt-3">{value}</p></Card>)}</div>
      <Card>
        <div className="flex flex-wrap items-end justify-between gap-3 mb-5"><div><h2 className="text-sm font-semibold">Đọc nhanh chất lượng model</h2><p className="text-xs text-text-muted mt-1">Các chỉ số đang chọn của tập {split}; thanh chỉ để so sánh trực quan.</p></div><span className="text-xs text-warning">Điểm chưa calibration</span></div>
        <div className="grid gap-4 sm:grid-cols-3">{[
          ["PR-AUC", metrics.pr_auc, "Không có mốc 100% kỳ vọng"],
          ["Precision", metrics.precision, "Tỷ lệ dự đoán fraud đúng"],
          ["Recall", metrics.recall, "Tỷ lệ fraud được bắt được"],
        ].map(([label, value, hint]) => <div key={label}>
          <div className="flex justify-between text-xs mb-2"><span className="text-text-secondary">{label}</span><strong className="font-mono">{typeof value === "number" ? value.toFixed(4) : value}</strong></div>
          <div className="h-2 rounded-full bg-bg-elevated overflow-hidden"><div className="h-full rounded-full bg-primary" style={{ width: `${Math.min(100, Number(value) * 100)}%` }} /></div>
          <p className="text-[11px] text-text-muted mt-2">{hint}</p>
        </div>)}</div>
      </Card>
      <div className="grid lg:grid-cols-2 gap-4">
        <Card>
          <h2 className="text-sm font-semibold mb-3">Confusion matrix · {split}</h2>
          <div className="overflow-x-auto"><table className="w-full text-xs text-center"><thead><tr><th scope="col" className="p-3">Dự đoán / Thực tế</th><th scope="col">Gian lận</th><th scope="col">Hợp lệ</th></tr></thead><tbody>
            <tr className="border-t border-border-subtle"><th scope="row" className="p-3">Gian lận</th><td className="font-mono">{cm.true_positive.toLocaleString("vi-VN")}</td><td className="font-mono">{cm.false_positive.toLocaleString("vi-VN")}</td></tr>
            <tr className="border-t border-border-subtle"><th scope="row" className="p-3">Hợp lệ</th><td className="font-mono">{cm.false_negative.toLocaleString("vi-VN")}</td><td className="font-mono">{cm.true_negative.toLocaleString("vi-VN")}</td></tr>
          </tbody></table></div>
          <p className="text-xs text-text-muted mt-4">{metrics.rows.toLocaleString("vi-VN")} mẫu · {metrics.fraud.toLocaleString("vi-VN")} nhãn fraud. Tỷ lệ vượt ngưỡng offline: {(metrics.alert_rate * 100).toFixed(2)}%.</p>
        </Card>
        <Card>
          <h2 className="text-sm font-semibold mb-3">Giới hạn đánh giá</h2>
          <p className="text-sm text-text-secondary">Precision validation chỉ {(data.validation.precision * 100).toFixed(4)}% tại recall {(data.validation.recall * 100).toFixed(2)}%. Cần cải thiện mô hình và chốt ngưỡng vận hành trước khi bật cảnh báo tự động.</p>
          <p className="text-xs text-text-muted mt-4">p95 ingest tại server: {data.latency.p95_ms === null ? "Chưa có mẫu" : `${data.latency.p95_ms.toFixed(2)} ms`} · {data.latency.sample_count ?? 0} giao dịch mới. Cửa sổ tối đa 1.000 mẫu từ lần khởi động API, gồm xác thực, chấm điểm và lưu database; không gồm mạng hay độ trễ WebSocket.</p>
          <p className="text-xs text-text-muted mt-4">Stress slice step 719–743 không nằm trong số liệu validation/test này. Với LightGBM, test đã được mở trong quá trình phát triển, không phải holdout chưa từng xem.</p>
        </Card>
      </div>
      <Card><h2 className="text-sm font-semibold">Nguồn số liệu</h2><p className="text-xs text-text-muted mt-2">{data.model_type} · SHA-256 model</p><p className="text-xs font-mono break-all mt-2">{data.model_sha256}</p></Card>
    </>}
  </div>;
}
