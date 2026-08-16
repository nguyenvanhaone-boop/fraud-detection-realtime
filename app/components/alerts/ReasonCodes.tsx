"use client";

import type { ReasonCode } from "@/lib/types";
import { ArrowUp, ArrowDown } from "lucide-react";

export function ReasonCodes({ codes }: { codes: ReasonCode[] }) {
  const maxContribution = Math.max(...codes.map((c) => c.contribution), 0.01);

  return (
    <div className="space-y-2.5">
      {codes.map((code) => {
        const width = (code.contribution / maxContribution) * 100;
        const isIncrease = code.direction === "increase";
        const Icon = isIncrease ? ArrowUp : ArrowDown;
        const color = isIncrease ? "#EF4444" : "#10B981";

        return (
          <div key={code.feature} className="flex flex-col gap-1">
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-1.5 min-w-0 flex-1">
                <Icon className="w-3 h-3 shrink-0" style={{ color }} />
                <span className="text-xs text-text-secondary truncate">{code.label}</span>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <span className="text-[11px] text-text-muted font-mono">{code.value}</span>
                <span className="text-[11px] font-semibold tabular-nums" style={{ color }}>+{(code.contribution * 100).toFixed(0)}%</span>
              </div>
            </div>
            <div className="h-1.5 rounded-full bg-bg-muted overflow-hidden">
              <div className="h-full rounded-full transition-all duration-500" style={{ width: `${width}%`, backgroundColor: color }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}
