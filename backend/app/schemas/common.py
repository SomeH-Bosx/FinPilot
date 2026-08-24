from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


# Dynamic budget bucket codes validated against DB at write time.
BucketCode = str
AccountCode = Literal["wechat", "alipay", "bank", "cash"]
ApprovalStatus = Literal["approve", "warn", "reject"]
SourceCode = Literal["nl_ai", "manual", "seed"]


class AllocationIn(BaseModel):
    bucket: BucketCode = Field(min_length=1, max_length=32)
    amount: float = Field(ge=0)


class IncomeCreate(BaseModel):
    amount: float = Field(gt=0)
    currency: Literal["CNY"] = "CNY"
    account: AccountCode | None = None
    occurred_at: str
    note: str | None = None
    allocations: list[AllocationIn]

    @field_validator("allocations")
    @classmethod
    def non_empty(cls, v: list[AllocationIn]) -> list[AllocationIn]:
        if not v:
            raise ValueError("allocations must not be empty")
        return v


class IncomeUpdate(IncomeCreate):
    pass


class ParseExpenseRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    reference_now: str | None = None


class ApproveSpendRequest(BaseModel):
    amount: float = Field(gt=0)
    bucket: BucketCode = Field(min_length=1, max_length=32)
    occurred_at: str
    merchant: str | None = None
    note: str | None = None


class TransactionCreate(BaseModel):
    amount: float = Field(gt=0)
    currency: Literal["CNY"] = "CNY"
    bucket: BucketCode = Field(min_length=1, max_length=32)
    account: AccountCode
    merchant: str | None = None
    note: str | None = None
    occurred_at: str
    raw_text: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    source: SourceCode = "nl_ai"
    approval_status: ApprovalStatus | None = None
    approval_reason: str | None = None
    remaining_before: float | None = None
    override: bool = False


class TransactionPatch(BaseModel):
    amount: float | None = Field(default=None, gt=0)
    bucket: BucketCode | None = Field(default=None, min_length=1, max_length=32)
    account: AccountCode | None = None
    occurred_at: str | None = None
    merchant: str | None = None
    note: str | None = None


class ExpenseExtractModel(BaseModel):
    intent: Literal["expense", "income", "unknown"]
    amount: float | None = Field(default=None, ge=0)
    currency: Literal["CNY"] = "CNY"
    bucket: BucketCode | None = None
    account: AccountCode | None = None
    merchant: str | None = None
    note: str | None = None
    occurred_at: str
    confidence: float = Field(ge=0, le=1)
    needs_clarification: bool
    clarify_question: str | None = None
    raw_text_echo: str


class SpendApprovalModel(BaseModel):
    echo_status: ApprovalStatus
    reason: str = Field(min_length=8, max_length=120)
    suggestion: str | None = Field(default=None, max_length=120)


class AnalysisRefreshRequest(BaseModel):
    month: str = Field(pattern=r"^\d{4}-\d{2}$")


class MonthlyAnalysisAction(BaseModel):
    title: str = Field(max_length=40)
    body: str = Field(min_length=20, max_length=160)
    priority: int = Field(ge=1, le=3)
    bucket: BucketCode
    action_type: Literal["reallocate", "cut", "cap", "protect_savings", "track"]


class MonthlyBucketTag(BaseModel):
    bucket: BucketCode
    tag: str = Field(max_length=16)


class RecommendedAllocation(BaseModel):
    bucket: BucketCode
    pct: float = Field(ge=0, le=100)
    amount_hint: float = Field(ge=0)
    spend_share_pct: float = Field(ge=0, le=100)
    rationale: str = Field(max_length=120)


class MonthlyBudgetAnalysisModel(BaseModel):
    summary: str = Field(min_length=40, max_length=300)
    bucket_tags: list[MonthlyBucketTag] = Field(min_length=1, max_length=20)
    actions: list[MonthlyAnalysisAction] = Field(min_length=3, max_length=3)
    recommended_allocations: list[RecommendedAllocation] = Field(
        default_factory=list, max_length=20
    )


def ok(data: Any) -> dict[str, Any]:
    return {"ok": True, "data": data, "error": None}
