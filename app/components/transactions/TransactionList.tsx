"use client";

import type { ScoredTransaction } from "@/lib/live-types";
import { DecisionBadge, ScoreBar } from "@/components/ui/Decision";
import { cn, formatAmount, formatDateTime } from "@/lib/utils";

/** Dense, scannable transaction table (desktop) with a card list fallback on phones. */
export function TransactionList({ rows, onSelect, selectedId, empty }: {
  rows: ScoredTransaction[];
  onSelect: (row: ScoredTransaction) => void;
  selectedId?: string;
  empty?: string;
}) {
  if (!rows.length) return <p className="px-5 py-12 text-center text-sm text-text-muted">{empty ?? "Không có giao dịch."}</p>;
  return <>
    <ul className="divide-y divide-border-subtle sm:hidden">
      {rows.map((row) => <li key={row.transaction.transaction_id}>
        <button type="button" onClick={() => onSelect(row)} className="w-full space-y-2 px-4 py-3.5 text-left hover:bg-bg-hover">
          <span className="flex items-center justify-between gap-2"><strong className="text-sm">{row.transaction.type}</strong><DecisionBadge decision={row.decision} /></span>
          <span className="flex items-center justify-between gap-2"><span className="font-mono text-sm">{formatAmount(row.transaction.amount)}</span><ScoreBar row={row} /></span>
          <span className="block truncate font-mono text-[11px] text-text-muted">{row.transaction.transaction_id} · {formatDateTime(row.received_at)}</span>
        </button>
      </li>)}
    </ul>
    <div className="hidden overflow-x-auto sm:block">
      <table className="w-full text-left text-[13px]">
        <thead>
          <tr className="border-y border-border-default bg-bg-elevated/60 text-[11px] font-medium uppercase tracking-wide text-text-muted">
            <th scope="col" className="px-5 py-2.5 font-medium">ID giao dịch</th>
            <th scope="col" className="px-3 py-2.5 font-medium">Loại</th>
            <th scope="col" className="px-3 py-2.5 text-right font-medium">Số tiền PaySim</th>
            <th scope="col" className="px-3 py-2.5 font-medium">Điểm rủi ro</th>
            <th scope="col" className="px-3 py-2.5 font-medium">Quyết định</th>
            <th scope="col" className="px-5 py-2.5 text-right font-medium">Nhận lúc</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border-subtle">
          {rows.map((row) => {
            const selected = row.transaction.transaction_id === selectedId;
            return <tr key={row.transaction.transaction_id} onClick={() => onSelect(row)} className={cn("cursor-pointer transition-colors hover:bg-bg-hover", selected && "bg-primary-soft hover:bg-primary-soft")}>
              <td className="max-w-[16rem] px-5 py-2.5">
                <button type="button" onClick={(event) => { event.stopPropagation(); onSelect(row); }} className="block max-w-full truncate font-mono text-xs text-text-primary hover:text-primary hover:underline" title={row.transaction.transaction_id}>{row.transaction.transaction_id}</button>
              </td>
              <td className="px-3 py-2.5"><span className="rounded-md bg-bg-elevated px-1.5 py-0.5 font-mono text-[11px] text-text-secondary">{row.transaction.type}</span></td>
              <td className="whitespace-nowrap px-3 py-2.5 text-right font-mono tabular-nums">{formatAmount(row.transaction.amount)}</td>
              <td className="px-3 py-2.5"><ScoreBar row={row} /></td>
              <td className="px-3 py-2.5"><DecisionBadge decision={row.decision} /></td>
              <td className="whitespace-nowrap px-5 py-2.5 text-right text-xs text-text-muted tabular-nums">{formatDateTime(row.received_at)}</td>
            </tr>;
          })}
        </tbody>
      </table>
    </div>
  </>;
}
