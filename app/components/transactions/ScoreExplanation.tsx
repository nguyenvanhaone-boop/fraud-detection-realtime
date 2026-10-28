import type { ScoredTransaction } from "@/lib/live-types";

const labels: Record<string, string> = {
  amount: "Số tiền giao dịch", hour: "Giờ giao dịch trong ngày", weekday: "Ngày trong tuần",
  transaction_type: "Loại giao dịch PaySim", amount_log1p: "Số tiền (log1p)",
  hour_sin: "Chu kỳ giờ (sin)", hour_cos: "Chu kỳ giờ (cos)",
  weekday_sin: "Chu kỳ tuần (sin)", weekday_cos: "Chu kỳ tuần (cos)",
};

export function ScoreExplanation({ transaction, heading = true }: { transaction: ScoredTransaction; heading?: boolean }) {
  const reasons = transaction.reason_codes ?? [];
  const method = transaction.explanation_method;
  const maximum = Math.max(0.0001, ...reasons.map((reason) => reason.contribution));
  const methodLabel = method === "lightgbm_tree_shap" ? "TreeSHAP · LightGBM" : method === "linear_contribution" ? "Đóng góp tuyến tính · Baseline" : "Chưa có giải thích";

  return <section className="space-y-3.5">
    <div className="flex flex-wrap items-center justify-between gap-2">
      {heading && <h2 className="text-[13px] font-semibold text-text-primary">Yếu tố làm tăng điểm mô hình (Risk Insights)</h2>}
      <span className="inline-flex items-center rounded-md border border-border-default bg-bg-elevated px-2 py-0.5 font-mono text-[11px] font-medium text-text-secondary">
        {methodLabel}
      </span>
    </div>
    <p className="text-xs leading-relaxed text-text-muted">
      {method
        ? "Đóng góp dương lớn nhất vào log-odds xếp hạng của giao dịch này; không phải phần trăm xác suất hay nguyên nhân nhân quả."
        : "Giải thích chưa được lưu cho bản ghi giao dịch này."}
    </p>
    {!!reasons.length && <ol className="space-y-2.5">
      {reasons.map((reason, index) => {
        const key = reason.group ?? reason.feature ?? reason.code;
        const pct = Math.min(100, Math.max(4, (Math.max(0, reason.contribution) / maximum) * 100));
        return <li key={reason.code} className="rounded-lg border border-border-subtle bg-bg-elevated/40 p-3 text-xs">
          <div className="flex items-center justify-between gap-2">
            <div className="flex min-w-0 items-center gap-2">
              <span className="grid size-5 shrink-0 place-items-center rounded-md bg-primary-soft font-mono text-[11px] font-semibold text-primary">
                {index + 1}
              </span>
              <span className="truncate font-medium text-text-primary">{labels[key] ?? key}</span>
              <span className="hidden rounded bg-bg-surface px-1.5 py-0.5 font-mono text-[10px] text-text-muted ring-1 ring-inset ring-border-default sm:inline-block">
                {key}
              </span>
            </div>
            <span className="shrink-0 rounded-md bg-primary-soft px-2 py-0.5 font-mono text-[11px] font-semibold tabular-nums text-primary">
              +{reason.contribution.toFixed(4)}
            </span>
          </div>
          <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-bg-elevated" aria-hidden="true">
            <span className="block h-full rounded-full bg-primary transition-[width] duration-300" style={{ width: `${pct}%` }} />
          </div>
        </li>;
      })}
    </ol>}
    {!!reasons.length && <p className="text-[11px] text-text-muted">Thanh tỷ lệ chuẩn hóa theo yếu tố đóng góp lớn nhất trong giao dịch này.</p>}
    {method && !reasons.length && <p className="rounded-lg border border-border-subtle bg-bg-elevated/40 px-3 py-2.5 text-xs text-text-muted">Không có đặc trưng nào đóng góp dương làm tăng điểm rủi ro.</p>}
  </section>;
}
