"use client";

import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { MOCK_METRICS } from "@/lib/mock-data";
import { TrendingUp, TrendingDown, Gauge, Target, Zap, GitCompare, CheckCircle2 } from "lucide-react";
import { cn } from "@/lib/utils";

function MetricCard({ label, value, baseline, suffix = "", icon: Icon, tone, description }: {
  label: string; value: number; baseline?: number; suffix?: string;
  icon: React.ElementType; tone: "success" | "warning" | "danger" | "info"; description: string;
}) {
  const toneClasses = {
    success: { text: "text-success", bg: "bg-[var(--success-soft)]" },
    warning: { text: "text-warning", bg: "bg-[var(--warning-soft)]" },
    danger: { text: "text-danger", bg: "bg-[var(--danger-soft)]" },
    info: { text: "text-info", bg: "bg-[var(--info-soft)]" },
  };
  const t = toneClasses[tone];
  const improvement = baseline !== undefined ? ((value - baseline) / baseline) * 100 : 0;
  const improved = improvement > 0;
  const ImprovementIcon = improved ? TrendingUp : TrendingDown;

  return (
    <Card className="!p-4">
      <div className="flex items-start justify-between mb-3">
        <span className="text-[11px] font-medium text-text-muted uppercase tracking-wider">{label}</span>
        <div className={cn("flex items-center justify-center w-8 h-8 rounded-lg", t.bg, t.text)}>
          <Icon className="w-4 h-4" />
        </div>
      </div>
      <div className="flex items-baseline gap-1">
        <span className="text-2xl font-bold text-text-primary tabular-nums font-mono">{value.toFixed(suffix === "%" ? 2 : 3)}</span>
        {suffix && <span className="text-base text-text-muted">{suffix}</span>}
      </div>
      <div className="flex items-center gap-1.5 mt-2">
        {baseline !== undefined ? (
          <>
            <ImprovementIcon className={cn("w-3 h-3", improved ? "text-success" : "text-danger")} />
            <span className={cn("text-[11px] font-medium", improved ? "text-success" : "text-danger")}>{improved ? "+" : ""}{improvement.toFixed(1)}% vs baseline</span>
          </>
        ) : (<span className="text-[11px] text-text-muted">{description}</span>)}
      </div>
    </Card>
  );
}

export default function MetricsPage() {
  const m = MOCK_METRICS;
  const { confusion_matrix: cm } = m;
  const total = cm.true_positive + cm.false_positive + cm.true_negative + cm.false_negative;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="space-y-1">
          <span className="text-[11px] font-semibold text-primary">Model evaluation</span>
          <h1 className="text-2xl font-bold text-text-primary tracking-tight">Đánh giá mô hình</h1>
          <p className="text-xs text-text-muted">Chất lượng AI và hiệu năng hệ thống</p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="info" size="sm">{m.model_version}</Badge>
          <Badge variant="primary" size="sm">Threshold: {m.threshold.toFixed(2)}</Badge>
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <MetricCard label="PR-AUC" value={m.pr_auc} baseline={m.baseline_pr_auc} icon={Target} tone="success" description="Precision-Recall area" />
        <MetricCard label="Precision" value={m.precision} icon={Gauge} tone="info" description="Tỷ lệ phát hiện đúng" />
        <MetricCard label="Recall" value={m.recall} icon={Target} tone="warning" description="Tỷ lệ bắt được gian lận" />
        <MetricCard label="p95 Latency" value={m.p95_latency_ms} suffix="ms" icon={Zap} tone="success" description="SLA: < 1000ms" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card>
          <div className="flex items-center gap-2 mb-3 pb-2.5 border-b border-border-subtle">
            <GitCompare className="w-4 h-4 text-primary" />
            <h2 className="text-sm font-semibold text-text-primary">Confusion Matrix</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr>
                  <th className="text-left text-[11px] text-text-muted p-2"></th>
                  <th className="text-center text-[11px] text-text-muted p-2 uppercase tracking-wider">Thực: Gian lận</th>
                  <th className="text-center text-[11px] text-text-muted p-2 uppercase tracking-wider">Thực: Hợp lệ</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td className="text-[11px] text-text-muted p-2 font-medium">Dự đoán gian lận</td>
                  <td className="text-center p-2"><span className="inline-block px-2.5 py-1 rounded-lg font-mono text-xs font-semibold tabular-nums bg-[var(--success-soft)] text-success">{cm.true_positive.toLocaleString("en-US")}</span></td>
                  <td className="text-center p-2"><span className="inline-block px-2.5 py-1 rounded-lg font-mono text-xs font-semibold tabular-nums bg-[var(--warning-soft)] text-warning">{cm.false_positive.toLocaleString("en-US")}</span></td>
                </tr>
                <tr>
                  <td className="text-[11px] text-text-muted p-2 font-medium">Dự đoán hợp lệ</td>
                  <td className="text-center p-2"><span className="inline-block px-2.5 py-1 rounded-lg font-mono text-xs font-semibold tabular-nums bg-[var(--warning-soft)] text-warning">{cm.false_negative.toLocaleString("en-US")}</span></td>
                  <td className="text-center p-2"><span className="inline-block px-2.5 py-1 rounded-lg font-mono text-xs font-semibold tabular-nums bg-[var(--info-soft)] text-info">{cm.true_negative.toLocaleString("en-US")}</span></td>
                </tr>
              </tbody>
            </table>
          </div>
          <div className="mt-3 pt-3 border-t border-border-subtle grid grid-cols-2 gap-2 text-[11px]">
            <div><span className="text-text-muted">F1 Score: </span><span className="text-text-primary font-semibold font-mono">{m.f1.toFixed(4)}</span></div>
            <div><span className="text-text-muted">Tổng mẫu test: </span><span className="text-text-primary font-semibold font-mono tabular-nums">{total.toLocaleString("en-US")}</span></div>
          </div>
        </Card>

        <Card>
          <div className="flex items-center gap-2 mb-3 pb-2.5 border-b border-border-subtle">
            <GitCompare className="w-4 h-4 text-success" />
            <h2 className="text-sm font-semibold text-text-primary">So sánh mô hình</h2>
          </div>
          <div className="space-y-3">
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-xs text-text-secondary">Logistic Regression (baseline)</span>
                <span className="text-xs font-mono text-text-muted">{m.baseline_pr_auc.toFixed(4)}</span>
              </div>
              <div className="h-2.5 rounded-full bg-bg-muted overflow-hidden">
                <div className="h-full rounded-full bg-text-disabled" style={{ width: `${(m.baseline_pr_auc / m.pr_auc) * 100}%` }} />
              </div>
            </div>
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-xs text-text-secondary font-medium">LightGBM (chính)</span>
                <span className="text-xs font-mono text-success font-semibold">{m.pr_auc.toFixed(4)}</span>
              </div>
              <div className="h-2.5 rounded-full bg-bg-muted overflow-hidden">
                <div className="h-full rounded-full gradient-success" style={{ width: "100%" }} />
              </div>
            </div>
            <div className="p-2.5 rounded-lg bg-[var(--success-soft)] border border-success/20 mt-3">
              <p className="text-[11px] text-text-secondary">
                <span className="font-medium text-success">Cải thiện: </span>
                Mô hình chính tốt hơn baseline <span className="font-mono text-success">{((m.pr_auc - m.baseline_pr_auc) / m.baseline_pr_auc * 100).toFixed(1)}%</span> về PR-AUC trên cùng temporal test set.
              </p>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}
