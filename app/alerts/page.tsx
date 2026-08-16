"use client";

import { AlertBoard } from "@/components/alerts/AlertBoard";
import { generateAlerts } from "@/lib/mock-data";
import { useState, useEffect } from "react";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { Search } from "lucide-react";

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<ReturnType<typeof generateAlerts>>([]);
  const [search, setSearch] = useState("");
  const [riskFilter, setRiskFilter] = useState("all");

  useEffect(() => { setAlerts(generateAlerts(40)); }, []);

  const filtered = alerts.filter((a) => {
    const matchSearch = a.transaction_id.toLowerCase().includes(search.toLowerCase()) || a.transaction.nameOrig.toLowerCase().includes(search.toLowerCase());
    const matchRisk = riskFilter === "all" || (riskFilter === "high" && a.risk_score >= 70) || (riskFilter === "medium" && a.risk_score >= 40 && a.risk_score < 70) || (riskFilter === "low" && a.risk_score < 40);
    return matchSearch && matchRisk;
  });

  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <span className="text-[11px] font-semibold text-primary">Analyst workflow</span>
        <h1 className="text-2xl font-bold text-text-primary tracking-tight">Cảnh báo gian lận</h1>
        <p className="text-xs text-text-muted">Bảng điều phối cảnh báo — Click thẻ để xem chi tiết</p>
      </div>
      <div className="flex flex-col sm:flex-row gap-2">
        <div className="flex-1"><Input placeholder="Tìm theo ID giao dịch hoặc tài khoản..." value={search} onChange={(e) => setSearch(e.target.value)} icon={<Search className="w-4 h-4" />} /></div>
        <Select value={riskFilter} onChange={(e) => setRiskFilter(e.target.value)} options={[
          { value: "all", label: "Tất cả mức rủi ro" }, { value: "high", label: "Cao (70-100)" },
          { value: "medium", label: "Trung bình (40-69)" }, { value: "low", label: "Thấp (0-39)" },
        ]} className="w-44" />
      </div>
      <AlertBoard alerts={filtered} />
    </div>
  );
}
