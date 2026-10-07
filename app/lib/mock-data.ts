import type { Transaction, Alert, ReasonCode, ModelMetrics, KPI } from "./types";

const TX_TYPES = ["PAYMENT", "TRANSFER", "CASH_OUT", "CASH_IN", "DEBIT"] as const;
const MERCHANT_NAMES = ["C1964", "C8984", "C5983", "C2101", "C3421", "C1098", "C4567", "C8901"];
const CUSTOMER_PREFIX = "C";

function randomId(len: number): string {
  let s = "";
  for (let i = 0; i < len; i++) s += Math.floor(Math.random() * 10);
  return s;
}

function randomAmount(type: string): number {
  if (type === "CASH_IN") return Math.floor(Math.random() * 5000) + 50;
  if (type === "PAYMENT") return Math.floor(Math.random() * 3000) + 10;
  if (type === "DEBIT") return Math.floor(Math.random() * 2000) + 20;
  return Math.floor(Math.random() * 50000) + 100;
}

function randomRiskScore(): number {
  const r = Math.random();
  if (r < 0.85) return Math.floor(Math.random() * 30);
  if (r < 0.96) return Math.floor(Math.random() * 30) + 30;
  return Math.floor(Math.random() * 40) + 60;
}

function decisionFromScore(score: number): "APPROVE" | "REVIEW" | "BLOCK_SIMULATED" {
  if (score >= 70) return "BLOCK_SIMULATED";
  if (score >= 40) return "REVIEW";
  return "APPROVE";
}

function isoNow(offsetSeconds = 0): string {
  return new Date(Date.now() - offsetSeconds * 1000).toISOString();
}

export function generateTransaction(step: number = 350): Transaction {
  const type = TX_TYPES[Math.floor(Math.random() * TX_TYPES.length)];
  const amount = randomAmount(type);
  const oldOrig = Math.floor(Math.random() * 200000) + 5000;
  const newOrig = Math.max(0, oldOrig - amount);
  const oldDest = Math.floor(Math.random() * 100000);
  const newDest = oldDest + amount;
  const risk = randomRiskScore();

  return {
    transaction_id: `TX-${randomId(6)}`,
    step,
    type,
    amount,
    nameOrig: `${CUSTOMER_PREFIX}${randomId(7)}`,
    oldbalanceOrig: oldOrig,
    newbalanceOrig: newOrig,
    nameDest: Math.random() > 0.7 ? MERCHANT_NAMES[Math.floor(Math.random() * MERCHANT_NAMES.length)] : `${CUSTOMER_PREFIX}${randomId(7)}`,
    oldbalanceDest: oldDest,
    newbalanceDest: newDest,
    risk_score: risk,
    fraud_probability: risk / 100,
    decision: decisionFromScore(risk),
    is_simulated: true,
    created_at: isoNow(),
  };
}

export function generateTransactions(count: number, startStep = 350): Transaction[] {
  return Array.from({ length: count }, (_, i) => generateTransaction(startStep + i));
}

const REASON_TEMPLATES: Array<Omit<ReasonCode, "value">> = [
  { feature: "amount_zscore", label: "Số tiền lệch chuẩn lịch sử", contribution: 0.34, direction: "increase" },
  { feature: "tx_count_window_1h", label: "Số giao dịch trong 1 giờ", contribution: 0.22, direction: "increase" },
  { feature: "balance_delta", label: "Thay đổi số dư bất thường", contribution: 0.18, direction: "increase" },
  { feature: "type_risk", label: "Loại giao dịch rủi ro cao", contribution: 0.14, direction: "increase" },
  { feature: "hour_of_day", label: "Giờ giao dịch bất thường", contribution: 0.08, direction: "increase" },
  { feature: "dest_new_account", label: "Tài khoản nhận mới", contribution: 0.04, direction: "increase" },
];

export function generateReasonCodes(tx: Transaction): ReasonCode[] {
  return REASON_TEMPLATES.map((r) => ({
    ...r,
    value: formatReasonValue(r.feature, tx),
  }));
}

function formatReasonValue(feature: string, tx: Transaction): string {
  switch (feature) {
    case "amount_zscore":
      return `${(tx.amount / 1000).toFixed(1)}σ`;
    case "tx_count_window_1h":
      return `${Math.floor(Math.random() * 15) + 3} tx`;
    case "balance_delta":
      return `${tx.oldbalanceOrig > 0 ? (((tx.oldbalanceOrig - tx.newbalanceOrig) / tx.oldbalanceOrig) * 100).toFixed(0) : 0}%`;
    case "type_risk":
      return tx.type;
    case "hour_of_day":
      return `${Math.floor(Math.random() * 6) + 2}:${Math.floor(Math.random() * 60)}h`;
    case "dest_new_account":
      return tx.nameDest.startsWith("M") ? "Merchant" : "New";
    default:
      return "—";
  }
}

export function generateAlert(riskOverride?: number): Alert {
  const tx = generateTransaction();
  const risk = riskOverride ?? (Math.floor(Math.random() * 40) + 60);
  tx.risk_score = risk;
  tx.fraud_probability = risk / 100;
  tx.decision = decisionFromScore(risk);

  const statuses = ["NEW", "INVESTIGATING", "FRAUD", "LEGITIMATE", "CLOSED"] as const;
  const statusWeights = [0.4, 0.25, 0.15, 0.1, 0.1];
  const r = Math.random();
  let acc = 0;
  let status: (typeof statuses)[number] = statuses[0];
  for (let i = 0; i < statuses.length; i++) {
    acc += statusWeights[i];
    if (r < acc) {
      status = statuses[i];
      break;
    }
  }

  const conclusion =
    status === "FRAUD" ? "FRAUD" : status === "LEGITIMATE" ? "LEGITIMATE" : null;

  return {
    id: `AL-${randomId(6)}`,
    transaction_id: tx.transaction_id,
    risk_score: risk,
    fraud_probability: risk / 100,
    decision: tx.decision,
    status,
    conclusion,
    reason_codes: generateReasonCodes(tx),
    transaction: tx,
    created_at: isoNow(Math.floor(Math.random() * 3600)),
    updated_at: isoNow(Math.floor(Math.random() * 1800)),
    assigned_to: status !== "NEW" ? "Nguyễn Văn Hảo" : null,
    analyst_note: status === "CLOSED" || status === "FRAUD" ? "Đã xác minh qua hệ thống nội bộ, phát hiện bất hợp lệ." : null,
  };
}

export function generateAlerts(count: number): Alert[] {
  return Array.from({ length: count }, () => generateAlert()).sort(
    (a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
  );
}

export const MOCK_KPIS: KPI[] = [
  {
    label: "Tổng giao dịch",
    value: "12,483",
    delta: "+142",
    deltaDirection: "up",
    deltaLabel: "/ phút",
    icon: "activity",
    tone: "info",
  },
  {
    label: "Tỷ lệ bị gắn cờ",
    value: "3.2%",
    delta: "+0.4%",
    deltaDirection: "up",
    deltaLabel: "so với giờ trước",
    icon: "flag",
    tone: "warning",
  },
  {
    label: "Cảnh báo đang mở",
    value: "7",
    delta: "2 critical",
    deltaDirection: "neutral",
    deltaLabel: "",
    icon: "alert-triangle",
    tone: "danger",
  },
  {
    label: "Độ trễ p95",
    value: "0.84s",
    delta: "< 1s",
    deltaDirection: "down",
    deltaLabel: "đạt SLA",
    icon: "zap",
    tone: "success",
  },
];

export const MOCK_METRICS: ModelMetrics = {
  pr_auc: 0.8421,
  precision: 0.6834,
  recall: 0.8124,
  f1: 0.7438,
  p95_latency_ms: 840,
  threshold: 0.72,
  confusion_matrix: {
    true_positive: 667,
    false_positive: 309,
    true_negative: 954841,
    false_negative: 154,
  },
  model_version: "lightgbm-v1.0.0",
  baseline_pr_auc: 0.1105,
};

export function generateRealtimePoints(count: number, baseRate = 142): Array<{ t: number; rate: number; fraud: number }> {
  return Array.from({ length: count }, (_, i) => {
    const noise = (Math.random() - 0.5) * 40;
    const surge = i > count * 0.7 && i < count * 0.85 ? 30 : 0;
    return {
      t: i,
      rate: Math.max(50, Math.floor(baseRate + noise + surge)),
      fraud: Math.floor(Math.random() * 4) + (surge > 0 ? 2 : 0),
    };
  });
}

export function generateRiskHistogram(): Array<{ bin: string; count: number; isFraud: boolean }> {
  const bins = [
    { bin: "0-10", count: 8430, isFraud: false },
    { bin: "11-20", count: 2410, isFraud: false },
    { bin: "21-30", count: 980, isFraud: false },
    { bin: "31-40", count: 312, isFraud: false },
    { bin: "41-50", count: 145, isFraud: false },
    { bin: "51-60", count: 98, isFraud: true },
    { bin: "61-70", count: 67, isFraud: true },
    { bin: "71-80", count: 34, isFraud: true },
    { bin: "81-90", count: 22, isFraud: true },
    { bin: "91-100", count: 15, isFraud: true },
  ];
  return bins;
}

export const DECISION_DISTRIBUTION = [
  { name: "Cho phép", value: 11988, color: "#10B981" },
  { name: "Cần xem xét", value: 350, color: "#F59E0B" },
  { name: "Chặn mô phỏng", value: 145, color: "#EF4444" },
];
