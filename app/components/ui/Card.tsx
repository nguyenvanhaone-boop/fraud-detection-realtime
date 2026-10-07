import type { ReactNode } from "react";

interface CardProps {
  children: ReactNode;
  className?: string;
  hover?: boolean;
  onClick?: () => void;
  accent?: "primary" | "success" | "warning" | "danger" | "info" | "violet";
}

export function Card({ children, className = "", hover = false, onClick, accent }: CardProps) {
  const accentBorders = {
    primary: "border-l-primary",
    success: "border-l-success",
    warning: "border-l-warning",
    danger: "border-l-danger",
    info: "border-l-info",
    violet: "border-l-violet",
  };

  const accentClass = accent ? `${accentBorders[accent]} border-l-2` : "";

  return (
    <div
      className={`glass-card p-5 ${hover ? "glass-card-hover" : ""} ${accentClass} ${className}`}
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
      {children}
    </div>
  );
}
