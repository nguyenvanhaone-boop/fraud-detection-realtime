import { cn } from "@/lib/utils";
import type { TextareaHTMLAttributes } from "react";

interface TextAreaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {}

export function TextArea({ className, ...props }: TextAreaProps) {
  return (
    <textarea
      className={cn(
        "w-full rounded-lg bg-bg-muted px-4 py-2 text-sm text-text-primary placeholder:text-text-disabled resize-none",
        "focus:outline-none focus:ring-2 focus:ring-primary/20 focus:bg-bg-surface",
        "transition-all duration-150",
        className
      )}
      {...props}
    />
  );
}
