import type { DecisionPolicy, ScoredTransaction } from "@/lib/live-types";
import { cn } from "@/lib/utils";

type Decision = ScoredTransaction["decision"];

export const DECISIONS = [
  { key: "APPROVE", label: "Chấp thuận", short: "Chấp thuận", tone: "success", color: "var(--success)" },
  { key: "REVIEW", label: "Cần xem xét", short: "Xem xét", tone: "warning", color: "var(--warning)" },
  { key: "BLOCK_SIMULATED", label: "Chặn mô phỏng", short: "Chặn (mô phỏng)", tone: "danger", color: "var(--danger)" },
  { key: null, label: "Chưa áp dụng policy", short: "Chưa áp dụng", tone: "muted", color: "var(--text-muted)" },
] as const;

export function decisionMeta(decision: Decision) {
  return DECISIONS.find((entry) => entry.key === decision) ?? DECISIONS[3];
}

const TONE_CLASS = {
  success: "bg-success-soft text-success ring-1 ring-inset ring-success/25",
  warning: "bg-warning-soft text-warning ring-1 ring-inset ring-warning/30",
  danger: "bg-danger-soft text-danger ring-1 ring-inset ring-danger/30",
  muted: "bg-bg-elevated text-text-muted ring-1 ring-inset ring-border-default",
} as const;

export function DecisionBadge({ decision, className }: { decision: Decision; className?: string }) {
  const item = decisionMeta(decision);
  return <span className={cn("inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-0.5 text-[11px] font-semibold", TONE_CLASS[item.tone], className)}>
    <span className="size-1.5 rounded-full bg-current" aria-hidden="true" />{item.label}
  </span>;
}

/** Display score on a 0–100 scale; the API value is an uncalibrated ranking score. */
export function riskOf(row: ScoredTransaction) {
  return row.risk_score ?? row.model_score * 100;
}

const BAR_CLASS = { success: "bg-success", warning: "bg-warning", danger: "bg-danger", muted: "bg-text-disabled" } as const;
const TEXT_TONE_CLASS = { success: "text-text-primary", warning: "text-warning", danger: "text-danger", muted: "text-text-primary" } as const;

/** Compact score cell: number plus a bar coloured by the stored decision, not by invented risk bands. */
export function ScoreBar({ row, className }: { row: ScoredTransaction; className?: string }) {
  const risk = riskOf(row);
  const tone = decisionMeta(row.decision).tone;
  return <span className={cn("inline-flex items-center gap-2.5", className)} title={`Điểm mô hình ${row.model_score.toFixed(4)} (chưa calibration)`}>
    <span className={cn("w-9 text-right font-mono text-[13px] font-semibold tabular-nums", TEXT_TONE_CLASS[tone])}>{risk.toFixed(1)}</span>
    <span className="h-1.5 w-16 overflow-hidden rounded-full bg-bg-elevated ring-1 ring-inset ring-border-subtle" aria-hidden="true">
      <span className={cn("block h-full rounded-full transition-[width] duration-200", BAR_CLASS[tone])} style={{ width: `${Math.min(100, Math.max(3, risk))}%` }} />
    </span>
  </span>;
}

/** Large score meter with the demo policy thresholds marked on the same 0–100 scale. */
export function ScoreMeter({ row, policy }: { row: ScoredTransaction; policy?: DecisionPolicy | null }) {
  const risk = riskOf(row);
  const tone = decisionMeta(row.decision).tone;
  const marks = policy?.mode === "demo" ? [
    policy.review_threshold != null ? { at: policy.review_threshold * 100, label: "Review", raw: policy.review_threshold, tone: "warning" as const } : null,
    policy.block_threshold != null ? { at: policy.block_threshold * 100, label: "Block", raw: policy.block_threshold, tone: "danger" as const } : null,
  ].filter((mark): mark is { at: number; label: string; raw: number; tone: "warning" | "danger" } => mark !== null) : [];
  return <div className="space-y-2">
    <div className="flex items-center justify-between text-[10px] font-mono text-text-disabled" aria-hidden="true">
      <span>0</span><span>25</span><span>50</span><span>75</span><span>100</span>
    </div>
    <div className="relative h-3 rounded-full bg-bg-elevated ring-1 ring-inset ring-border-default">
      <div className={cn("h-full rounded-full transition-[width] duration-300", BAR_CLASS[tone])} style={{ width: `${Math.min(100, Math.max(1, risk))}%` }} />
      {marks.map((mark) => <span key={mark.label} className={cn("absolute -top-1 h-5 w-0.5 rounded-full", mark.tone === "danger" ? "bg-danger" : "bg-warning")} style={{ left: `calc(${Math.min(100, mark.at)}% - 1px)` }} aria-hidden="true" />)}
    </div>
    {/* Labels sit beside their mark without leaving the bar: near 0 they start at the left edge,
        near 100 they end at the right edge, otherwise the first ends at its mark and the next starts at it. */}
    <div className="relative h-4 text-[10px] font-medium text-text-muted">
      {marks.map((mark, index) => <span key={mark.label} title={`${mark.label} ≥ ${mark.raw} (thang điểm mô hình 0–1)`} className={cn("absolute whitespace-nowrap font-mono", mark.tone === "danger" ? "text-danger" : "text-warning")}
        style={mark.at < 15 ? { left: 0 } : mark.at > 85 ? { right: 0 } : index === 0 && marks.length > 1 ? { right: `${100 - mark.at}%`, paddingRight: 4 } : { left: `${mark.at}%`, paddingLeft: 4 }}>
        {mark.label} ≥ {formatThreshold(mark.at)}
      </span>)}
    </div>
  </div>;
}

/** Show threshold on the 0–100 display scale without rounding small values down to 0. */
export function formatThreshold(value: number) {
  if (value >= 10) return value.toFixed(0);
  if (value >= 1) return value.toFixed(1);
  return Number(value.toPrecision(2)).toString();
}
