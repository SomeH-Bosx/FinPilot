from __future__ import annotations

from fastapi import APIRouter, Response, status

from app.core.deps import DbDep, UserDep
from app.schemas.common import TransactionCreate, TransactionPatch
from app.services import transactions as tx_service

router = APIRouter(tags=["transactions"])


@router.post("/transactions", status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate,
    db: DbDep,
    user_id: UserDep,
) -> dict:
    result = tx_service.create_transaction(db, user_id=user_id, payload=payload)
    return {
        "transaction": result["transaction"],
        "bucket_snapshot": result["bucket_snapshot"],
    }


@router.get("/transactions")
def list_transactions(
    db: DbDep,
    user_id: UserDep,
    date_from: str | None = None,
    date_to: str | None = None,
    bucket: str | None = None,
    account: str | None = None,
    limit: int = 50,
    cursor: int | None = None,
) -> dict:
    return tx_service.list_transactions(
        db,
        user_id=user_id,
        date_from=date_from,
        date_to=date_to,
        bucket=bucket,
        account=account,
        limit=limit,
        cursor=cursor,
    )


@router.get("/transactions/{tx_id}")
def get_transaction(tx_id: int, db: DbDep, user_id: UserDep) -> dict:
    return tx_service.get_transaction(db, user_id=user_id, tx_id=tx_id)


@router.patch("/transactions/{tx_id}")
def patch_transaction(
    tx_id: int,
    payload: TransactionPatch,
    db: DbDep,
    user_id: UserDep,
) -> dict:
    return tx_service.patch_transaction(
        db, user_id=user_id, tx_id=tx_id, payload=payload
    )


@router.delete("/transactions/{tx_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(tx_id: int, db: DbDep, user_id: UserDep) -> Response:
    tx_service.delete_transaction(db, user_id=user_id, tx_id=tx_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
