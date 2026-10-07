from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class TransactionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transaction_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
    step: Annotated[int, Field(strict=True, ge=1, le=2147483647)]
    type: Literal["CASH_IN", "CASH_OUT", "DEBIT", "PAYMENT", "TRANSFER"]
    amount: Annotated[Decimal, Field(ge=0, max_digits=16, decimal_places=2, allow_inf_nan=False)]

    @field_validator("amount", mode="before")
    @classmethod
    def reject_boolean(cls, value):
        if isinstance(value, bool):
            raise ValueError("amount must be a decimal number")
        return value

    def canonical(self) -> dict:
        return {
            "transaction_id": self.transaction_id,
            "step": self.step,
            "type": self.type,
            "amount": format(self.amount, ".2f"),
        }


class ReasonCode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    contribution: Annotated[float, Field(gt=0, allow_inf_nan=False)]


class LinearReasonCode(ReasonCode):
    feature: str


class TreeReasonCode(ReasonCode):
    group: str
    features: list[str]


class DecisionPolicyOut(BaseModel):
    mode: Literal["disabled", "demo"]
    version: str | None
    review_threshold: float | None
    block_threshold: float | None
    simulated: Literal[True] = True


class TransactionOut(BaseModel):
    transaction: TransactionIn
    model_score: float
    risk_score: float = Field(ge=0, le=100)
    reason_codes: list[LinearReasonCode | TreeReasonCode] = Field(default_factory=list)
    explanation_method: Literal["linear_contribution", "lightgbm_tree_shap"] | None = None
    explanation: dict | None = None
    artifact_sha256: str | None = None
    model_version: str
    model_sha256: str
    scoring_mode: Literal["baseline_demo", "lightgbm_runtime"] = "baseline_demo"
    score_semantics: Literal["uncalibrated_ranking_score"] = "uncalibrated_ranking_score"
    decision: Literal["APPROVE", "REVIEW", "BLOCK_SIMULATED"] | None = None
    decision_policy: DecisionPolicyOut | None = None
    received_at: str


class FeedbackIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    request_id: UUID
    expected_version: Annotated[int, Field(strict=True, ge=0, le=2147483646)]
    assigned_to: Annotated[str, Field(min_length=1, max_length=80)] | None
    status: Literal["NEW", "INVESTIGATING", "RESOLVED"]
    conclusion: Literal["FRAUD", "LEGITIMATE"] | None
    note: Annotated[str, Field(max_length=4000)]

    @model_validator(mode="after")
    def consistent_workflow(self):
        if self.status != "NEW" and not self.assigned_to:
            raise ValueError("Assign an analyst before investigating or resolving")
        if self.status == "RESOLVED":
            if self.conclusion is None or not self.note:
                raise ValueError("Resolution requires a conclusion and a note")
        elif self.conclusion is not None:
            raise ValueError("Only a resolved review may have a conclusion")
        return self


class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,80}$")]
    password: Annotated[str, Field(min_length=1, max_length=256)]
