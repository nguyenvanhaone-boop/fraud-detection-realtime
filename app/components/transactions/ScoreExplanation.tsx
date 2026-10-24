import type { ScoredTransaction } from "@/lib/live-types";

const labels: Record<string, string> = {
  amount: "Số tiền", hour: "Giờ giao dịch", weekday: "Ngày trong tuần",
  transaction_type: "Loại giao dịch", amount_log1p: "Số tiền (log)",
  hour_sin: "Giờ giao dịch (sin)", hour_cos: "Giờ giao dịch (cos)",
  weekday_sin: "Ngày trong tuần (sin)", weekday_cos: "Ngày trong tuần (cos)",
};

export function ScoreExplanation({ transaction, heading = true }: { transaction: ScoredTransaction; heading?: boolean }) {
  const reasons = transaction.reason_codes ?? [];
  const method = transaction.explanation_method;
  const maximum = Math.max(0.0001, ...reasons.map((reason) => reason.contribution));
  return <section className="space-y-3">
    {heading && <h2 className="text-[13px] font-semibold">Yếu tố làm tăng điểm mô hình</h2>}
    <p className="text-xs text-text-muted">{method === "lightgbm_tree_shap" ? "TreeSHAP" : method === "linear_contribution" ? "Đóng góp tuyến tính" : "Giải thích chưa được lưu cho giao dịch này"}{method ? " · đóng góp vào log-odds, không phải phần trăm xác suất hay nguyên nhân gian lận." : "."}</p>
    {!!reasons.length && <ol className="space-y-2.5">
      {reasons.map((reason, index) => <li key={reason.code} className="grid grid-cols-[1.25rem_minmax(0,1fr)_auto] items-center gap-x-3 gap-y-1.5 text-xs">
        <span className="font-mono text-[11px] text-text-disabled">{index + 1}</span>
        <span className="truncate font-medium text-text-secondary">{labels[reason.group ?? reason.feature ?? ""] ?? reason.feature ?? reason.code}</span>
        <span className="font-mono font-semibold tabular-nums text-text-primary">+{reason.contribution.toFixed(4)}</span>
        <span className="col-start-2 col-end-4 h-1.5 overflow-hidden rounded-full bg-bg-elevated" aria-hidden="true">
          <span className="block h-full rounded-full bg-primary/80" style={{ width: `${Math.max(0, reason.contribution) / maximum * 100}%` }} />
        </span>
      </li>)}
    </ol>}
    {!!reasons.length && <p className="text-[11px] text-text-muted">Độ dài thanh so với yếu tố đóng góp lớn nhất trong giao dịch này.</p>}
    {method && !reasons.length && <p className="text-xs text-text-muted">Không có đóng góp dương.</p>}
  </section>;
}
