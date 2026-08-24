from __future__ import annotations

from fastapi import APIRouter, Query, status
from pydantic import BaseModel, Field

from app.core.deps import DbDep
from app.services import bucket_catalog as catalog

router = APIRouter(tags=["buckets"])


class BucketCreate(BaseModel):
    name_zh: str = Field(min_length=1, max_length=32)
    code: str | None = Field(default=None, max_length=32)
    sort_order: int | None = None
    keywords: list[str] | None = None


class BucketPatch(BaseModel):
    name_zh: str | None = Field(default=None, min_length=1, max_length=32)
    sort_order: int | None = None
    keywords: list[str] | None = None
    is_active: bool | None = None


@router.get("/buckets")
def list_buckets(
    db: DbDep,
    include_inactive: bool = Query(default=False),
) -> dict:
    return {
        "items": catalog.list_bucket_catalog(
            db, include_inactive=include_inactive
        )
    }


@router.post("/buckets", status_code=status.HTTP_201_CREATED)
def create_bucket(payload: BucketCreate, db: DbDep) -> dict:
    return catalog.create_bucket(
        db,
        name_zh=payload.name_zh,
        code=payload.code,
        sort_order=payload.sort_order,
        keywords=payload.keywords,
    )


@router.patch("/buckets/{code}")
def patch_bucket(code: str, payload: BucketPatch, db: DbDep) -> dict:
    return catalog.update_bucket(
        db,
        code,
        name_zh=payload.name_zh,
        sort_order=payload.sort_order,
        keywords=payload.keywords,
        is_active=payload.is_active,
    )


@router.delete("/buckets/{code}")
def delete_bucket(code: str, db: DbDep) -> dict:
    return catalog.delete_or_deactivate_bucket(db, code)
