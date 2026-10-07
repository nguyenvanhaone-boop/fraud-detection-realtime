"use client";

import { TransactionRow } from "./TransactionRow";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { Search } from "lucide-react";
import { useState } from "react";
import type { Transaction } from "@/lib/types";

export function TransactionTable({
  transactions,
  onRowClick,
  showFilters = true,
  maxHeight,
}: {
  transactions: Transaction[];
  onRowClick?: (tx: Transaction) => void;
  showFilters?: boolean;
  maxHeight?: string;
}) {
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const [decisionFilter, setDecisionFilter] = useState("all");

  const filtered = transactions.filter((tx) => {
    const matchSearch =
      tx.transaction_id.toLowerCase().includes(search.toLowerCase()) ||
      tx.nameOrig.toLowerCase().includes(search.toLowerCase()) ||
      tx.nameDest.toLowerCase().includes(search.toLowerCase());
    const matchType = typeFilter === "all" || tx.type === typeFilter;
    const matchDecision = decisionFilter === "all" || tx.decision === decisionFilter;
    return matchSearch && matchType && matchDecision;
  });

  return (
    <div className="flex flex-col">
      {showFilters && (
        <div className="flex flex-col sm:flex-row gap-2 mb-3 p-3 rounded-lg bg-bg-elevated">
          <div className="flex-1">
            <Input placeholder="Tìm theo ID, tài khoản nguồn/đích..." value={search} onChange={(e) => setSearch(e.target.value)} icon={<Search className="w-4 h-4" />} />
          </div>
          <div className="flex gap-2">
            <Select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} options={[
              { value: "all", label: "Tất cả loại" }, { value: "PAYMENT", label: "Payment" },
              { value: "TRANSFER", label: "Transfer" }, { value: "CASH_OUT", label: "Cash Out" },
              { value: "CASH_IN", label: "Cash In" }, { value: "DEBIT", label: "Debit" },
            ]} className="w-36" />
            <Select value={decisionFilter} onChange={(e) => setDecisionFilter(e.target.value)} options={[
              { value: "all", label: "Tất cả quyết định" }, { value: "APPROVE", label: "Cho phép" },
              { value: "REVIEW", label: "Cần xem xét" }, { value: "BLOCK_SIMULATED", label: "Chặn" },
            ]} className="w-40" />
          </div>
        </div>
      )}

      <div className="overflow-x-auto rounded-lg bg-bg-surface shadow-sm" style={maxHeight ? { maxHeight } : undefined}>
        <table className="w-full min-w-[640px]">
          <thead>
            <tr className="border-b border-border-default bg-bg-elevated">
              <th className="px-3 py-2.5 text-left text-[11px] font-medium text-text-muted uppercase tracking-wider">ID</th>
              <th className="px-3 py-2.5 text-left text-[11px] font-medium text-text-muted uppercase tracking-wider">Loại</th>
              <th className="px-3 py-2.5 text-left text-[11px] font-medium text-text-muted uppercase tracking-wider">Số tiền</th>
              <th className="px-3 py-2.5 text-left text-[11px] font-medium text-text-muted uppercase tracking-wider">Rủi ro</th>
              <th className="px-3 py-2.5 text-left text-[11px] font-medium text-text-muted uppercase tracking-wider">Quyết định</th>
              <th className="px-3 py-2.5 text-left text-[11px] font-medium text-text-muted uppercase tracking-wider">Thời gian</th>
              <th className="px-3 py-2.5"></th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr><td colSpan={7} className="px-3 py-12 text-center text-sm text-text-muted">Không tìm thấy giao dịch phù hợp.</td></tr>
            ) : (
              filtered.map((tx) => <TransactionRow key={tx.transaction_id} tx={tx} onRowClick={onRowClick} />)
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
