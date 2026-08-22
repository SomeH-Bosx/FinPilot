from __future__ import annotations

from fastapi import APIRouter, Response, status

from app.core.deps import DbDep, UserDep
from app.schemas.common import IncomeCreate, IncomeUpdate
from app.services import incomes as income_service
from app.services.buckets import get_bucket_snapshot

router = APIRouter(tags=["incomes"])


@router.post("/incomes", status_code=status.HTTP_201_CREATED)
def create_income(payload: IncomeCreate, db: DbDep, user_id: UserDep) -> dict:
    return income_service.create_income(db, user_id=user_id, payload=payload)


@router.get("/incomes")
def list_incomes(month: str, db: DbDep, user_id: UserDep) -> dict:
    return {"items": income_service.list_incomes(db, user_id=user_id, month=month)}


@router.get("/incomes/{income_id}")
def get_income(income_id: int, db: DbDep, user_id: UserDep) -> dict:
    return income_service.get_income(db, user_id=user_id, income_id=income_id)


@router.put("/incomes/{income_id}")
def update_income(
    income_id: int,
    payload: IncomeUpdate,
    db: DbDep,
    user_id: UserDep,
) -> dict:
    return income_service.update_income(
        db, user_id=user_id, income_id=income_id, payload=payload
    )


@router.delete("/incomes/{income_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_income(income_id: int, db: DbDep, user_id: UserDep) -> Response:
    income_service.delete_income(db, user_id=user_id, income_id=income_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/buckets/snapshot")
def buckets_snapshot(month: str, db: DbDep, user_id: UserDep) -> dict:
    return get_bucket_snapshot(db, user_id=user_id, month=month)
