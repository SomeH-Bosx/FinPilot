from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ApprovalStatus = Literal["approve", "warn", "reject"]


@dataclass(frozen=True)
class RuleDecision:
    status: ApprovalStatus
    rule_version: str = "v1"


def decide_approval(
    *,
    amount_cents: int,
    remaining_before_cents: int,
    bucket: str,
) -> RuleDecision:
    """Deterministic budget approval. LLM must not override status."""
    if remaining_before_cents <= 0 or amount_cents > remaining_before_cents:
        status: ApprovalStatus = "reject"
    elif amount_cents >= int(remaining_before_cents * 0.8):
        status = "warn"
    else:
        status = "approve"

    # Moving savings is always at least warn when otherwise approve.
    if bucket == "savings" and status == "approve":
        status = "warn"

    return RuleDecision(status=status)


def template_reason(
    *,
    status: ApprovalStatus,
    bucket_label: str,
    amount_yuan: float,
    remaining_before_yuan: float,
    remaining_after_yuan: float,
) -> str:
    if status == "approve":
        return (
            f"{bucket_label}剩余约 {remaining_before_yuan:.2f} 元，"
            f"本笔 {amount_yuan:.2f} 元可通过。"
        )
    if status == "warn":
        return (
            f"本笔将用掉 {bucket_label} 较多剩余"
            f"（约剩 {remaining_after_yuan:.2f} 元），请确认是否必要。"
        )
    return (
        f"{bucket_label}剩余约 {remaining_before_yuan:.2f} 元，"
        f"不足以支付 {amount_yuan:.2f} 元。"
    )


def template_suggestion(*, status: ApprovalStatus, bucket: str) -> str | None:
    if status == "reject":
        return "可减少金额、改到其他仓，或开启仍要记录（override）。"
    if bucket == "savings" and status == "warn":
        return "动用储蓄仓前请确认这不是可推迟的消费。"
    if status == "warn":
        return "若非必要开支，建议改日再花或换仓记录。"
    return None
