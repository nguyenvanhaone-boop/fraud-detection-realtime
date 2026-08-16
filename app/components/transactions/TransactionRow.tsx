"use client";

import { cn, riskColor, riskHex, formatCurrency, formatTimeAgo } from "@/lib/utils";
import { Badge } from "@/components/ui/Badge";
import { ChevronRight } from "lucide-react";
import { useState, useEffect } from "react";
import type { Transaction } from "@/lib/types";

const DECISION_LABELS: Record<string, { label: string; variant: "success" | "warning" | "danger" }> = {
  APPROVE: { label: "Cho phép", variant: "success" },
  REVIEW: { label: "Cần xem xét", variant: "warning" },
  BLOCK_SIMULATED: { label: "Chặn", variant: "danger" },
};

export function TransactionRow({
  tx,
  onRowClick,
}: {
  tx: Transaction;
  onRowClick?: (tx: Transaction) => void;
}) {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      const now = Date.now();
      const created = new Date(tx.created_at).getTime();
      setElapsed(Math.floor((now - created) / 1000));
    }, 1000);
    return () => clearInterval(interval);
  }, [tx.created_at]);

  const decision = DECISION_LABELS[tx.decision];

  return (
    <tr
      onClick={() => onRowClick?.(tx)}
      className="border-b border-border-subtle hover:bg-bg-hover transition-colors cursor-pointer group"
    >
      <td className="px-3 py-2.5 font-mono text-xs text-text-secondary">{tx.transaction_id}</td>
      <td className="px-3 py-2.5"><span className="text-xs text-text-primary">{tx.type}</span></td>
      <td className="px-3 py-2.5 text-xs text-text-primary tabular-nums font-mono">{formatCurrency(tx.amount)}</td>
      <td className="px-3 py-2.5">
        <div className="flex items-center gap-2">
          <div className="relative w-8 h-1.5 rounded-full bg-bg-muted overflow-hidden">
            <div className="absolute inset-y-0 left-0 rounded-full" style={{ width: `${tx.risk_score}%`, backgroundColor: riskHex(tx.risk_score) }} />
          </div>
          <span className="text-xs font-semibold tabular-nums" style={{ color: riskHex(tx.risk_score) }}>{tx.risk_score}</span>
        </div>
      </td>
      <td className="px-3 py-2.5"><Badge variant={decision.variant} size="sm">{decision.label}</Badge></td>
      <td className="px-3 py-2.5 text-[11px] text-text-muted">{formatTimeAgo(elapsed)}</td>
      <td className="px-3 py-2.5 text-right"><ChevronRight className="w-4 h-4 text-text-disabled group-hover:text-text-primary transition-colors ml-auto" /></td>
    </tr>
  );
}
