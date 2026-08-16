export type TransactionType = "PAYMENT" | "TRANSFER" | "CASH_OUT" | "CASH_IN" | "DEBIT";

export type Decision = "APPROVE" | "REVIEW" | "BLOCK_SIMULATED";

export type AlertStatus = "NEW" | "INVESTIGATING" | "FRAUD" | "LEGITIMATE" | "CLOSED";

export type Conclusion = "FRAUD" | "LEGITIMATE" | null;

export interface Transaction {
  transaction_id: string;
  step: number;
  type: TransactionType;
  amount: number;
  nameOrig: string;
  oldbalanceOrig: number;
  newbalanceOrig: number;
  nameDest: string;
  oldbalanceDest: number;
  newbalanceDest: number;
  risk_score: number;
  fraud_probability: number;
  decision: Decision;
  is_simulated: boolean;
  created_at: string;
}

export interface ReasonCode {
  feature: string;
  label: string;
  contribution: number;
  direction: "increase" | "decrease";
  value: string;
}

export interface Alert {
  id: string;
  transaction_id: string;
  risk_score: number;
  fraud_probability: number;
  decision: Decision;
  status: AlertStatus;
  conclusion: Conclusion;
  reason_codes: ReasonCode[];
  transaction: Transaction;
  created_at: string;
  updated_at: string;
  assigned_to: string | null;
  analyst_note: string | null;
}

export interface KPI {
  label: string;
  value: string;
  delta: string;
  deltaDirection: "up" | "down" | "neutral";
  deltaLabel: string;
  icon: string;
  tone: "default" | "success" | "warning" | "danger" | "info";
}

export interface ModelMetrics {
  pr_auc: number;
  precision: number;
  recall: number;
  f1: number;
  p95_latency_ms: number;
  threshold: number;
  confusion_matrix: {
    true_positive: number;
    false_positive: number;
    true_negative: number;
    false_negative: number;
  };
  model_version: string;
  baseline_pr_auc: number;
}
