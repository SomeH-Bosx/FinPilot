from __future__ import annotations

from fastapi import APIRouter

from app.core.deps import DbDep, UserDep
from app.services import demo as demo_service

router = APIRouter(tags=["demo"])


@router.post("/demo/reset")
def demo_reset(db: DbDep, user_id: UserDep) -> dict:
    """Clear demo user's incomes / transactions / analysis cache."""
    result = demo_service.reset_demo_data(db, user_id=user_id)
    return {"ok": True, **result}


@router.post("/demo/seed")
def demo_seed(db: DbDep, user_id: UserDep) -> dict:
    """Reset then seed balanced income + approve/warn/override sample spends."""
    result = demo_service.seed_demo_data(db, user_id=user_id)
    return {"ok": True, **result}
