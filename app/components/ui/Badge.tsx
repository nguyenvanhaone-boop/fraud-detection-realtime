import { cn } from "@/lib/utils";
import type { ReactNode } from "react";

type BadgeVariant = "default" | "primary" | "success" | "warning" | "danger" | "info" | "violet";

interface BadgeProps {
  variant?: BadgeVariant;
  size?: "sm" | "md";
  children: ReactNode;
  className?: string;
}

export function Badge({ variant = "default", size = "sm", children, className }: BadgeProps) {
  const variantClasses = {
    default: "bg-bg-muted text-text-secondary",
    primary: "bg-primary-soft text-primary",
    success: "bg-[var(--success-soft)] text-success",
    warning: "bg-[var(--warning-soft)] text-warning",
    danger: "bg-[var(--danger-soft)] text-danger",
    info: "bg-[var(--info-soft)] text-info",
    violet: "bg-[var(--violet-soft)] text-violet",
  };

  const sizeClasses = {
    sm: "px-2 py-0.5 text-[10px]",
    md: "px-2.5 py-1 text-[11px]",
  };

  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md font-semibold",
        variantClasses[variant],
        sizeClasses[size],
        className
      )}
    >
      {children}
    </span>
  );
}
