import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export function PageHeader({ title, description, actions, meta }: {
  title: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
  meta?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3 border-b border-border-subtle pb-4">
      <div className="min-w-0 space-y-1">
        <h1 className="text-xl font-semibold tracking-tight text-text-primary sm:text-[22px]">{title}</h1>
        {description && <p className="max-w-3xl text-[13px] leading-relaxed text-text-muted">{description}</p>}
        {meta && <div className="pt-1">{meta}</div>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

const TONE_STYLES = {
  default: {
    bar: "bg-border-strong",
    dot: "bg-text-muted",
    icon: "bg-bg-elevated text-text-secondary",
  },
  primary: {
    bar: "bg-primary",
    dot: "bg-primary",
    icon: "bg-primary-soft text-primary",
  },
  warning: {
    bar: "bg-warning",
    dot: "bg-warning",
    icon: "bg-warning-soft text-warning",
  },
  danger: {
    bar: "bg-danger",
    dot: "bg-danger",
    icon: "bg-danger-soft text-danger",
  },
  success: {
    bar: "bg-success",
    dot: "bg-success",
    icon: "bg-success-soft text-success",
  },
} as const;

export function Stat({ label, value, hint, tone = "default", icon }: {
  label: ReactNode;
  value: ReactNode;
  hint?: ReactNode;
  tone?: keyof typeof TONE_STYLES;
  icon?: ReactNode;
}) {
  const style = TONE_STYLES[tone];
  return (
    <div className="glass-card relative min-w-0 overflow-hidden px-4 py-3.5">
      <span className={cn("absolute inset-x-0 top-0 h-[2px]", style.bar)} aria-hidden="true" />
      <div className="flex items-start justify-between gap-2">
        <p className="flex min-w-0 items-center gap-1.5 text-xs font-medium text-text-muted">
          {tone !== "default" && !icon && <span className={cn("size-1.5 shrink-0 rounded-full", style.dot)} aria-hidden="true" />}
          <span className="truncate">{label}</span>
        </p>
        {icon && (
          <span className={cn("grid size-7 shrink-0 place-items-center rounded-lg", style.icon)} aria-hidden="true">
            {icon}
          </span>
        )}
      </div>
      <p className="mt-1.5 truncate font-mono text-[22px] font-semibold leading-tight tracking-tight text-text-primary tabular-nums">{value}</p>
      {hint && <p className="mt-1 truncate text-[11px] text-text-muted">{hint}</p>}
    </div>
  );
}
