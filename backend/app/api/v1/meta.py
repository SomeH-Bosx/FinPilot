from fastapi import APIRouter

from app.core.db import get_connection, list_accounts, list_buckets

router = APIRouter(tags=["meta"])


@router.get("/meta/enums")
async def meta_enums() -> dict:
    with get_connection() as conn:
        buckets = [
            {"code": row["code"], "label": row["label"]}
            for row in list_buckets(conn)
        ]
        accounts = [
            {"code": row["code"], "label": row["label"]}
            for row in list_accounts(conn)
        ]
    return {"buckets": buckets, "accounts": accounts}
