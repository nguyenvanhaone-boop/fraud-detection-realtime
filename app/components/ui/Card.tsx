import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

interface CardProps {
  children?: ReactNode;
  className?: string;
  hover?: boolean;
  onClick?: () => void;
  /** Kept for compatibility; colour is now reserved for risk and status. */
  accent?: "primary" | "success" | "warning" | "danger" | "info" | "violet";
  title?: ReactNode;
  description?: ReactNode;
  action?: ReactNode;
  /** Remove body padding, e.g. for edge-to-edge tables. */
  flush?: boolean;
}

export function Card({ children, className, hover = false, onClick, title, description, action, flush = false }: CardProps) {
  const header = title || description || action;
  return (
    <div
      className={cn("glass-card min-w-0", hover && "glass-card-hover", className)}
      onClick={onClick}
      onKeyDown={onClick ? (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          onClick();
        }
      } : undefined}
      role={onClick ? "button" : undefined}
      tabIndex={onClick ? 0 : undefined}
    >
      {header && (
        <div className={cn("flex flex-wrap items-start justify-between gap-x-4 gap-y-2 px-5 pt-4", flush ? "pb-3" : "pb-0")}>
          <div className="min-w-0">
            {title && <h2 className="text-[13px] font-semibold text-text-primary">{title}</h2>}
            {description && <p className="mt-0.5 text-xs text-text-muted">{description}</p>}
          </div>
          {action && <div className="flex shrink-0 items-center gap-2">{action}</div>}
        </div>
      )}
      {children !== undefined && <div className={cn(!flush && "p-5", !flush && header && "pt-4")}>{children}</div>}
    </div>
  );
}
