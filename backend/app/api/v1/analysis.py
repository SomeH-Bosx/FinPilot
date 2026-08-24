from fastapi import APIRouter

from app.core.deps import DbDep, UserDep
from app.schemas.common import AnalysisRefreshRequest
from app.services.analysis import get_monthly_analysis

router = APIRouter(tags=["analysis"])


@router.get("/analysis/monthly")
async def monthly_analysis(
    month: str,
    db: DbDep,
    user_id: UserDep,
    refresh: bool = False,
    skip_llm: bool = False,
) -> dict:
    return await get_monthly_analysis(
        db,
        user_id=user_id,
        month=month,
        refresh=refresh,
        skip_llm=skip_llm,
    )


@router.post("/analysis/refresh")
async def refresh_analysis(
    payload: AnalysisRefreshRequest,
    db: DbDep,
    user_id: UserDep,
    skip_llm: bool = True,
) -> dict:
    return await get_monthly_analysis(
        db,
        user_id=user_id,
        month=payload.month,
        refresh=True,
        skip_llm=skip_llm,
    )
