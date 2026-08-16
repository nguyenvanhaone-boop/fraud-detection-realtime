"use client";

import { TransactionTable } from "@/components/transactions/TransactionTable";
import { TransactionDrawer } from "@/components/transactions/TransactionDrawer";
import { generateTransactions } from "@/lib/mock-data";
import { useState, useEffect } from "react";
import type { Transaction } from "@/lib/types";

export default function TransactionsPage() {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [selectedTx, setSelectedTx] = useState<Transaction | null>(null);

  useEffect(() => { setTransactions(generateTransactions(100)); }, []);

  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <span className="text-[11px] font-semibold text-primary">Transaction history</span>
        <h1 className="text-2xl font-bold text-text-primary tracking-tight">Giao dịch</h1>
        <p className="text-xs text-text-muted">Tìm kiếm và lọc toàn bộ giao dịch đã xử lý</p>
      </div>
      <TransactionTable transactions={transactions} onRowClick={setSelectedTx} showFilters />
      <TransactionDrawer tx={selectedTx} onClose={() => setSelectedTx(null)} />
    </div>
  );
}
