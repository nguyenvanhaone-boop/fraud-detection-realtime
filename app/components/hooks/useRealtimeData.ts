"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import { generateTransaction } from "@/lib/mock-data";
import type { Transaction } from "@/lib/types";

const MAX_TRANSACTIONS = 50;

export function useRealtimeData(enabled = true) {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [tps, setTps] = useState(142);
  const [totalProcessed, setTotalProcessed] = useState(12483);
  const [mounted, setMounted] = useState(false);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);
  const lastUpdate = useRef<number>(Date.now());

  const pushTransaction = useCallback((tx: Transaction) => {
    setTransactions((prev) => [tx, ...prev].slice(0, MAX_TRANSACTIONS));
    setTotalProcessed((prev) => prev + 1);
    setTps((prev) => Math.max(50, Math.round(prev * 0.9 + Math.random() * 40)));
  }, []);

  useEffect(() => {
    if (!enabled) return;

    // Generate initial batch
    const initial = Array.from({ length: 20 }, () => generateTransaction(350));
    setTransactions(initial);
    setMounted(true);

    intervalRef.current = setInterval(() => {
      const now = Date.now();
      const elapsed = now - lastUpdate.current;
      lastUpdate.current = now;

      if (Math.random() < 0.7) {
        const tx = generateTransaction(350 + Math.floor(now / 1000) % 1000);
        pushTransaction(tx);
      }
    }, 800);

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [enabled, pushTransaction]);

  return { transactions, tps, totalProcessed, pushTransaction, mounted };
}
