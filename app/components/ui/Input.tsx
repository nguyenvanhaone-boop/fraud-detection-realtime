import { cn } from "@/lib/utils";
import type { InputHTMLAttributes } from "react";

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  icon?: React.ReactNode;
}

export function Input({ icon, className, ...props }: InputProps) {
  return (
    <div className="relative">
      {icon && (
        <span className="absolute left-3 top-1/2 -translate-y-1/2 text-text-muted pointer-events-none">
          {icon}
        </span>
      )}
      <input
        className={cn(
          "w-full rounded-lg bg-bg-muted px-4 py-2 text-sm text-text-primary placeholder:text-text-disabled",
          "focus:outline-none focus:ring-2 focus:ring-primary/20 focus:bg-bg-surface",
          "transition-all duration-150",
          icon && "pl-10",
          className
        )}
        {...props}
      />
    </div>
  );
}
