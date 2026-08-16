import { clsx, type ClassValue } from "clsx";

export function cn(...inputs: ClassValue[]) {
  return clsx(inputs);
}

export function formatNumber(n: number): string {
  return new Intl.NumberFormat("en-US").format(n);
}

export function formatCurrency(n: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(n);
}

export function formatTimeAgo(seconds: number): string {
  if (seconds < 5) return "vừa xong";
  if (seconds < 60) return `${seconds}s trước`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}p trước`;
  return `${Math.floor(seconds / 3600)}h trước`;
}

export function riskColor(score: number): "success" | "warning" | "danger" {
  if (score <= 30) return "success";
  if (score <= 60) return "warning";
  return "danger";
}

export function riskHex(score: number): string {
  if (score <= 30) return "#10B981";
  if (score <= 60) return "#F59E0B";
  return "#EF4444";
}
