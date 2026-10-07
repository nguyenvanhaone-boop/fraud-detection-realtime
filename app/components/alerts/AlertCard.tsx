"use client";

import { riskHex, formatTimeAgo, formatCurrency } from "@/lib/utils";
import { Badge } from "@/components/ui/Badge";
import { ArrowUpRight, Clock } from "lucide-react";
import Link from "next/link";
import type { Alert } from "@/lib/types";
import { useEffect, useState } from "react";

const STATUS_LABELS: Record<string, { label: string; variant: "default" | "info" | "warning" | "danger" | "success" }> = {
  NEW: { label: "Mới", variant: "danger" },
  INVESTIGATING: { label: "Đang điều tra", variant: "info" },
  FRAUD: { label: "Gian lận", variant: "danger" },
  LEGITIMATE: { label: "Hợp lệ", variant: "success" },
  CLOSED: { label: "Đã đóng", variant: "default" },
};

export function AlertCard({ alert }: { alert: Alert }) {
  const status = STATUS_LABELS[alert.status];
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    const updateElapsed = () => setElapsed(Math.max(0, Math.floor((Date.now() - new Date(alert.created_at).getTime()) / 1000)));
    updateElapsed();
    const interval = setInterval(updateElapsed, 1000);
    return () => clearInterval(interval);
  }, [alert.created_at]);

  return (
    <Link href={`/alerts/${alert.id}`}>
      <div className="p-3 rounded-lg bg-bg-elevated hover:bg-bg-hover transition-all cursor-pointer group shadow-sm">
        <div className="flex items-start justify-between mb-2">
          <Badge variant={status.variant} size="sm">{status.label}</Badge>
          <div className="flex items-center gap-1 text-[11px] text-text-muted">
            <Clock className="w-3 h-3" />{formatTimeAgo(elapsed)}
          </div>
        </div>
        <div className="flex items-center gap-2.5 mb-2">
          <div className="w-9 h-9 rounded-lg flex items-center justify-center text-xs font-bold tabular-nums shrink-0" style={{ backgroundColor: `${riskHex(alert.risk_score)}15`, color: riskHex(alert.risk_score) }}>
            {alert.risk_score}
          </div>
          <div className="flex flex-col min-w-0 flex-1">
            <span className="text-xs font-semibold text-text-primary truncate">{alert.transaction_id}</span>
            <span className="text-[11px] text-text-muted">{alert.transaction.type} · {formatCurrency(alert.transaction.amount)}</span>
          </div>
        </div>
        {alert.reason_codes.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {alert.reason_codes.slice(0, 2).map((rc) => (
              <span key={rc.feature} className="text-[10px] px-1.5 py-0.5 rounded bg-bg-surface text-text-muted">{rc.label}</span>
            ))}
            {alert.reason_codes.length > 2 && <span className="text-[10px] px-1.5 py-0.5 rounded bg-bg-surface text-text-muted">+{alert.reason_codes.length - 2}</span>}
          </div>
        )}
        <div className="flex items-center gap-1 mt-2 text-[11px] text-primary opacity-0 group-hover:opacity-100 transition-opacity">
          <span>Xem chi tiết</span><ArrowUpRight className="w-3 h-3" />
        </div>
      </div>
    </Link>
  );
}
