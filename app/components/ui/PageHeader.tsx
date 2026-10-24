import type { ReactNode } from "react";

export function PageHeader({ title, description, actions, meta }: {
  title: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
  meta?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
      <div className="min-w-0 space-y-1">
        <h1 className="text-xl font-semibold tracking-tight text-text-primary sm:text-[22px]">{title}</h1>
        {description && <p className="max-w-3xl text-[13px] text-text-muted">{description}</p>}
        {meta && <div className="pt-1">{meta}</div>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function Stat({ label, value, hint, tone }: {
  label: ReactNode;
  value: ReactNode;
  hint?: ReactNode;
  tone?: "default" | "warning" | "danger" | "success";
}) {
  const dot = tone === "danger" ? "bg-danger" : tone === "warning" ? "bg-warning" : tone === "success" ? "bg-success" : null;
  return (
    <div className="glass-card min-w-0 px-4 py-3.5">
      <p className="flex items-center gap-1.5 text-xs font-medium text-text-muted">
        {dot && <span className={`size-1.5 rounded-full ${dot}`} aria-hidden="true" />}{label}
      </p>
      <p className="mt-1.5 truncate font-mono text-[22px] font-semibold leading-tight tracking-tight text-text-primary tabular-nums">{value}</p>
      {hint && <p className="mt-1 truncate text-[11px] text-text-muted">{hint}</p>}
    </div>
  );
}
