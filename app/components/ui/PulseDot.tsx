import { cn } from "@/lib/utils";

interface PulseDotProps {
  status?: "live" | "offline" | "warning";
  size?: "sm" | "md";
  className?: string;
}

export function PulseDot({ status = "live", size = "sm", className }: PulseDotProps) {
  const colorClasses = {
    live: "bg-success",
    offline: "bg-danger",
    warning: "bg-warning",
  };

  const sizeClasses = {
    sm: "w-2 h-2",
    md: "w-2.5 h-2.5",
  };

  return (
    <span className={cn("relative inline-flex", className)}>
      <span
        className={cn(
          "pulse-ring absolute inset-0 rounded-full opacity-60",
          colorClasses[status]
        )}
      />
      <span
        className={cn(
          "pulse-dot relative inline-flex rounded-full",
          colorClasses[status],
          sizeClasses[size]
        )}
      />
    </span>
  );
}
