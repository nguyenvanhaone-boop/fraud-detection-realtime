"use client";

import { Card } from "@/components/ui/Card";
import { cn } from "@/lib/utils";
import {
  Activity,
  Flag,
  AlertTriangle,
  Zap,
  TrendingUp,
  TrendingDown,
  Minus,
  type LucideIcon,
} from "lucide-react";
import type { KPI } from "@/lib/types";

const ICON_MAP: Record<string, LucideIcon> = {
  activity: Activity,
  flag: Flag,
  "alert-triangle": AlertTriangle,
  zap: Zap,
};

const TONE_ICON_BG: Record<KPI["tone"], string> = {
  default: "bg-primary-soft text-primary",
  success: "bg-[var(--success-soft)] text-success",
  warning: "bg-[var(--warning-soft)] text-warning",
  danger: "bg-[var(--danger-soft)] text-danger",
  info: "bg-[var(--info-soft)] text-info",
};

const TONE_ACCENT: Record<KPI["tone"], string> = {
  default: "border-l-primary",
  success: "border-l-success",
  warning: "border-l-warning",
  danger: "border-l-danger",
  info: "border-l-info",
};

export function KPICard({ kpi }: { kpi: KPI }) {
  const Icon = ICON_MAP[kpi.icon] ?? Activity;
  const DeltaIcon = kpi.deltaDirection === "up" ? TrendingUp : kpi.deltaDirection === "down" ? TrendingDown : Minus;
  const deltaColor =
    kpi.deltaDirection === "up" ? "text-success" : kpi.deltaDirection === "down" ? "text-info" : "text-text-muted";

  return (
    <Card accent={kpi.tone === "default" ? "primary" : kpi.tone} className="!p-4">
      <div className="flex items-start justify-between mb-3">
        <span className="text-[10px] font-semibold text-text-muted uppercase tracking-wider">
          {kpi.label}
        </span>
        <div className={cn(
          "flex items-center justify-center w-8 h-8 rounded-lg",
          TONE_ICON_BG[kpi.tone]
        )}>
          <Icon className="w-4 h-4" strokeWidth={2} />
        </div>
      </div>
      <div className="text-2xl font-bold text-text-primary tabular-nums font-mono leading-none">
        {kpi.value}
      </div>
      <div className="flex items-center gap-1.5 mt-2">
        <DeltaIcon className={cn("w-3 h-3", deltaColor)} strokeWidth={2} />
        <span className={cn("text-[11px] font-semibold", deltaColor)}>{kpi.delta}</span>
        {kpi.deltaLabel && (
          <span className="text-[11px] text-text-muted">{kpi.deltaLabel}</span>
        )}
      </div>
    </Card>
  );
}

export function KPIRow({ kpis }: { kpis: KPI[] }) {
  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
      {kpis.map((kpi) => (
        <KPICard key={kpi.label} kpi={kpi} />
      ))}
    </div>
  );
}
