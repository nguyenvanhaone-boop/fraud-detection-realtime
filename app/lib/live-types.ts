export interface DecisionPolicy {
  mode: "disabled" | "demo";
  version: string | null;
  review_threshold: number | null;
  block_threshold: number | null;
  simulated: true;
}

export interface ScoredTransaction {
  transaction: {
    transaction_id: string;
    step: number;
    type: string;
    amount: string;
  };
  model_score: number;
  risk_score?: number;
  reason_codes?: Array<{ code: string; feature?: string; group?: string; features?: string[]; contribution: number }>;
  explanation_method?: "linear_contribution" | "lightgbm_tree_shap" | null;
  model_version: string;
  model_sha256: string;
  scoring_mode: "baseline_demo" | "lightgbm_runtime";
  score_semantics: "uncalibrated_ranking_score";
  decision: "APPROVE" | "REVIEW" | "BLOCK_SIMULATED" | null;
  decision_policy?: DecisionPolicy | null;
  received_at: string;
}

export interface DashboardSnapshot {
  total: number;
  transactions: ScoredTransaction[];
}

export interface EvaluationSplit {
  rows: number;
  fraud: number;
  pr_auc: number;
  precision: number;
  recall: number;
  f1: number;
  alert_rate: number;
  confusion_matrix: { true_positive: number; false_positive: number; true_negative: number; false_negative: number };
}

export interface ModelEvaluation {
  model_type: string;
  model_version: string;
  model_sha256: string;
  threshold: number;
  threshold_source: string;
  target_recall: number;
  validation: EvaluationSplit;
  test: EvaluationSplit;
  latency: { p95_ms: number | null; source: string; sample_count?: number };
  decision_policy?: DecisionPolicy;
}

export interface Alerts {
  policy: DecisionPolicy;
  items: ScoredTransaction[];
}

export interface ReviewCandidates {
  mode: "baseline_review_candidates" | "lightgbm_review_candidates";
  operational_threshold: null;
  model_sha256: string;
  items: ScoredTransaction[];
}

export interface Feedback {
  transaction_id: string;
  version: number;
  status: "NEW" | "INVESTIGATING" | "RESOLVED";
  assigned_to: string | null;
  conclusion: "FRAUD" | "LEGITIMATE" | null;
  note: string;
  updated_at: string | null;
}

export interface AuditEntry {
  id: string;
  transaction_id: string;
  actor: string;
  actor_verified: boolean;
  before_state: Feedback;
  after_state: Feedback;
  created_at: string;
}
