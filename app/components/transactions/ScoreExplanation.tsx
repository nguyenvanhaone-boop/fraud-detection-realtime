import type { ScoredTransaction } from "@/lib/live-types";

const labels: Record<string, string> = {
  amount: "Số tiền", hour: "Giờ giao dịch", weekday: "Ngày trong tuần",
  transaction_type: "Loại giao dịch", amount_log1p: "Số tiền (log)",
  hour_sin: "Giờ giao dịch (sin)", hour_cos: "Giờ giao dịch (cos)",
  weekday_sin: "Ngày trong tuần (sin)", weekday_cos: "Ngày trong tuần (cos)",
};

export function ScoreExplanation({ transaction }: { transaction: ScoredTransaction }) {
  const reasons = transaction.reason_codes ?? [];
  const method = transaction.explanation_method;
  const maximum = Math.max(0.0001, ...reasons.map((reason) => reason.contribution));
  return <section className="mt-4 space-y-3">
    <h2 className="text-sm font-semibold">Yếu tố làm tăng điểm mô hình</h2>
    <p className="text-xs text-text-muted">{method === "lightgbm_tree_shap" ? "TreeSHAP" : method === "linear_contribution" ? "Đóng góp tuyến tính" : "Giải thích chưa được lưu cho giao dịch này"}{method ? " · Đóng góp vào log-odds của mô hình, không phải phần trăm xác suất hay nguyên nhân gian lận." : "."}</p>
    {reasons.map((reason) => <div key={reason.code} className="rounded-lg bg-bg-elevated px-3 py-3 text-xs space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-3"><span>{labels[reason.group ?? reason.feature ?? ""] ?? reason.feature ?? reason.code}</span>
      <span className="font-mono text-info">+{reason.contribution.toFixed(4)}</span></div>
      <div className="h-1.5 rounded-full bg-bg-hover overflow-hidden" aria-hidden="true"><div className="h-full rounded-full bg-info" style={{ width: `${Math.max(0, reason.contribution) / maximum * 100}%` }} /></div>
    </div>)}
    {!!reasons.length && <p className="text-[11px] text-text-muted">Độ dài thanh so với yếu tố đóng góp lớn nhất trong giao dịch này.</p>}
    {method && !reasons.length && <p className="text-xs text-text-muted">Không có đóng góp dương.</p>}
  </section>;
}
