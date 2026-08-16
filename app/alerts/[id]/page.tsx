"use client";

import { RiskGauge } from "@/components/charts/RiskGauge";
import { ReasonCodes } from "@/components/alerts/ReasonCodes";
import { AnalystForm } from "@/components/alerts/AnalystForm";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { generateAlert } from "@/lib/mock-data";
import { formatCurrency, formatTimeAgo } from "@/lib/utils";
import { ArrowLeft, Shield, User, Clock, FileText } from "lucide-react";
import Link from "next/link";
import { useState, useEffect } from "react";
import type { Alert, AlertStatus, Conclusion } from "@/lib/types";

const DECISION_LABELS: Record<string, { label: string; variant: "success" | "warning" | "danger" }> = {
  APPROVE: { label: "Cho phép", variant: "success" },
  REVIEW: { label: "Cần xem xét", variant: "warning" },
  BLOCK_SIMULATED: { label: "Chặn mô phỏng", variant: "danger" },
};

export default function AlertDetailPage({ params }: { params: { id: string } }) {
  const [alert, setAlert] = useState<Alert | null>(null);
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const a = generateAlert(75 + Math.floor(Math.random() * 20));
    a.id = params.id;
    setAlert(a);
    setElapsed(Math.floor((Date.now() - new Date(a.created_at).getTime()) / 1000));
  }, [params.id]);

  if (!alert) return <div className="space-y-6"><h1 className="text-2xl font-bold text-text-primary">Đang tải cảnh báo...</h1><div className="h-56 shimmer rounded-xl" /></div>;

  const decision = DECISION_LABELS[alert.decision];

  const handleUpdate = (data: { status: AlertStatus; conclusion: Conclusion; note: string }) => {
    setAlert((prev) => prev && ({ ...prev, status: data.status, conclusion: data.conclusion, analyst_note: data.note, updated_at: new Date().toISOString() }));
  };

  const detailRows = [
    { label: "ID giao dịch", value: alert.transaction_id, mono: true },
    { label: "Loại giao dịch", value: alert.transaction.type },
    { label: "Số tiền", value: formatCurrency(alert.transaction.amount), mono: true },
    { label: "Tài khoản nguồn", value: alert.transaction.nameOrig, mono: true },
    { label: "Tài khoản đích", value: alert.transaction.nameDest, mono: true },
    { label: "Số dư trước", value: formatCurrency(alert.transaction.oldbalanceOrig), mono: true },
    { label: "Số dư sau", value: formatCurrency(alert.transaction.newbalanceOrig), mono: true },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2.5">
        <Link href="/alerts" className="p-1.5 rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-hover transition-colors cursor-pointer">
          <ArrowLeft className="w-4 h-4" />
        </Link>
        <div className="space-y-0.5">
          <span className="text-[11px] font-semibold text-primary">Analyst workflow</span>
          <h1 className="text-2xl font-bold text-text-primary tracking-tight">Chi tiết cảnh báo</h1>
          <p className="text-[11px] text-text-muted font-mono">ID: {alert.id}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 space-y-4">
          <Card>
            <div className="flex flex-col lg:flex-row items-center gap-6">
              <RiskGauge score={alert.risk_score} size={160} />
              <div className="flex-1 space-y-3 w-full">
                <div className="flex flex-wrap gap-2">
                  <Badge variant={decision.variant} size="sm">{decision.label}</Badge>
                  <Badge variant="danger" size="sm">Rủi ro cao</Badge>
                </div>
                <p className="text-xs text-text-muted">Điểm số là tín hiệu xếp hạng rủi ro, không phải xác suất gian lận đã hiệu chỉnh. Analyst cần xác minh trước khi kết luận.</p>
                <div className="grid grid-cols-2 gap-2">
                  <div className="p-2.5 rounded-lg bg-bg-elevated">
                    <span className="text-[11px] text-text-muted block mb-0.5">Xác suất gian lận</span>
                    <span className="text-base font-bold text-text-primary tabular-nums font-mono">{(alert.fraud_probability * 100).toFixed(1)}%</span>
                  </div>
                  <div className="p-2.5 rounded-lg bg-bg-elevated">
                    <span className="text-[11px] text-text-muted block mb-0.5">Thời gian phát hiện</span>
                    <span className="text-base font-bold text-text-primary tabular-nums">{formatTimeAgo(elapsed)}</span>
                  </div>
                </div>
              </div>
            </div>
          </Card>

          <Card>
            <div className="flex items-center gap-2 mb-3 pb-2.5 border-b border-border-subtle">
              <Shield className="w-4 h-4 text-primary" />
              <h2 className="text-sm font-semibold text-text-primary">Yếu tố đóng góp vào rủi ro</h2>
            </div>
            <ReasonCodes codes={alert.reason_codes} />
          </Card>

          <Card>
            <div className="flex items-center gap-2 mb-3 pb-2.5 border-b border-border-subtle">
              <FileText className="w-4 h-4 text-info" />
              <h2 className="text-sm font-semibold text-text-primary">Thông tin giao dịch</h2>
            </div>
            <div className="space-y-2">
              {detailRows.map((row) => (
                <div key={row.label} className="flex items-center justify-between py-1.5 border-b border-border-subtle last:border-0">
                  <span className="text-xs text-text-muted">{row.label}</span>
                  <span className={`text-xs text-text-primary ${row.mono ? "font-mono" : ""}`}>{row.value}</span>
                </div>
              ))}
            </div>
          </Card>
        </div>

        <div className="space-y-4">
          <AnalystForm alertId={alert.id} currentStatus={alert.status} currentConclusion={alert.conclusion} currentNote={alert.analyst_note} onUpdate={handleUpdate} />
          {alert.assigned_to && (
            <Card>
              <div className="flex items-center gap-2 mb-2.5 pb-2.5 border-b border-border-subtle">
                <User className="w-4 h-4 text-success" />
                <h2 className="text-sm font-semibold text-text-primary">Người xử lý</h2>
              </div>
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-full gradient-primary flex items-center justify-center text-white text-xs font-bold shadow-sm">NNT</div>
                <div className="flex flex-col">
                  <span className="text-xs font-semibold text-text-primary">{alert.assigned_to}</span>
                  <span className="text-[11px] text-text-muted">Đã nhận xử lý</span>
                </div>
              </div>
            </Card>
          )}
          <Card>
            <div className="flex items-center gap-2 mb-2.5 pb-2.5 border-b border-border-subtle">
              <Clock className="w-4 h-4 text-warning" />
              <h2 className="text-sm font-semibold text-text-primary">Audit log</h2>
            </div>
            <div className="space-y-2 text-xs">
              <div className="flex flex-col gap-0.5"><span className="text-[11px] text-text-muted">Tạo cảnh báo</span><span className="text-text-secondary">{new Date(alert.created_at).toLocaleString("en-US")}</span></div>
              <div className="flex flex-col gap-0.5"><span className="text-[11px] text-text-muted">Cập nhật cuối</span><span className="text-text-secondary">{new Date(alert.updated_at).toLocaleString("en-US")}</span></div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
