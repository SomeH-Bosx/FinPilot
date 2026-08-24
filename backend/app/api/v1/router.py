from fastapi import APIRouter

from app.api.v1 import (
    ai,
    analysis,
    auth,
    buckets,
    dashboard,
    demo,
    health,
    incomes,
    meta,
    transactions,
)

api_router = APIRouter(prefix="/v1")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(meta.router)
api_router.include_router(buckets.router)
api_router.include_router(incomes.router)
api_router.include_router(transactions.router)
api_router.include_router(ai.router)
api_router.include_router(dashboard.router)
api_router.include_router(analysis.router)
api_router.include_router(demo.router)
