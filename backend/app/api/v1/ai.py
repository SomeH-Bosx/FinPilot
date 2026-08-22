from __future__ import annotations

from fastapi import APIRouter, Query

from app.core.deps import DbDep, UserDep
from app.schemas.common import ApproveSpendRequest, ParseExpenseRequest
from app.services import ai as ai_service

router = APIRouter(tags=["ai"])


@router.post("/ai/parse-expense")
async def parse_expense(
    payload: ParseExpenseRequest,
    db: DbDep,
    user_id: UserDep,
    heuristic: bool = Query(False, description="Force heuristic parser (tests/dev)"),
) -> dict:
    return await ai_service.parse_expense(
        db,
        user_id=user_id,
        text=payload.text,
        reference_now=payload.reference_now,
        use_heuristic_only=heuristic,
    )


@router.post("/ai/approve-spend")
async def approve_spend(
    payload: ApproveSpendRequest,
    db: DbDep,
    user_id: UserDep,
    skip_llm: bool = Query(False),
) -> dict:
    return await ai_service.approve_spend(
        db,
        user_id=user_id,
        amount=payload.amount,
        bucket=payload.bucket,
        occurred_at=payload.occurred_at,
        merchant=payload.merchant,
        note=payload.note,
        skip_llm=skip_llm,
    )


@router.post("/ai/parse-and-approve")
async def parse_and_approve(
    payload: ParseExpenseRequest,
    db: DbDep,
    user_id: UserDep,
    heuristic: bool = Query(False),
) -> dict:
    return await ai_service.parse_and_approve(
        db,
        user_id=user_id,
        text=payload.text,
        reference_now=payload.reference_now,
        use_heuristic_only=heuristic,
    )
