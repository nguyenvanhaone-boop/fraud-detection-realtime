"use client";

import { AlertCard } from "./AlertCard";
import { cn } from "@/lib/utils";
import type { Alert, AlertStatus } from "@/lib/types";

const COLUMNS: { status: AlertStatus; title: string; borderColor: string }[] = [
  { status: "NEW", title: "Mới", borderColor: "border-t-danger" },
  { status: "INVESTIGATING", title: "Đang điều tra", borderColor: "border-t-info" },
  { status: "FRAUD", title: "Gian lận", borderColor: "border-t-danger" },
  { status: "LEGITIMATE", title: "Hợp lệ", borderColor: "border-t-success" },
  { status: "CLOSED", title: "Đã đóng", borderColor: "border-t-border-default" },
];

export function AlertBoard({ alerts }: { alerts: Alert[] }) {
  return (
    <div className="flex gap-3 overflow-x-auto pb-4">
      {COLUMNS.map((col) => {
        const colAlerts = alerts.filter((a) => a.status === col.status);
        return (
          <div key={col.status} className="flex flex-col w-72 shrink-0">
            <div className={cn("flex items-center justify-between px-3 py-2 rounded-t-lg bg-bg-elevated border-t-2", col.borderColor)}>
              <span className="text-xs font-semibold text-text-primary">{col.title}</span>
              <span className="px-1.5 py-0.5 text-[10px] font-medium rounded-full bg-bg-muted text-text-muted tabular-nums">{colAlerts.length}</span>
            </div>
            <div className="flex flex-col gap-2 p-2 bg-bg-surface rounded-b-lg min-h-[200px]">
              {colAlerts.length === 0 ? (
                <div className="flex items-center justify-center py-12 text-[11px] text-text-muted">Không có cảnh báo</div>
              ) : colAlerts.map((alert) => <AlertCard key={alert.id} alert={alert} />)}
            </div>
          </div>
        );
      })}
    </div>
  );
}
