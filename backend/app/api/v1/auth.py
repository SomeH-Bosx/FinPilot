from __future__ import annotations

from pydantic import BaseModel, Field

from fastapi import APIRouter

from app.core.config import get_settings
from app.core.deps import DbDep
from app.core.errors import AppError
from app.services.auth_token import create_access_token
from app.services.users import get_or_create_user
from app.services.wechat_auth import exchange_wechat_code

router = APIRouter(tags=["auth"])


class WechatLoginRequest(BaseModel):
    code: str = Field(min_length=1, max_length=512)


@router.post("/auth/wechat")
async def wechat_login(body: WechatLoginRequest, db: DbDep) -> dict:
    settings = get_settings()
    if not settings.wechat_app_id or not settings.wechat_app_secret:
        raise AppError(
            "WECHAT_NOT_CONFIGURED",
            "WeChat AppID/AppSecret not configured on server",
            status_code=503,
        )

    session = await exchange_wechat_code(
        settings.wechat_app_id,
        settings.wechat_app_secret,
        body.code.strip(),
    )
    openid = str(session["openid"])
    user_id = get_or_create_user(db, openid)
    token = create_access_token(user_id, settings.auth_secret)
    return {
        "token": token,
        "user_id": user_id,
        "openid": openid,
    }
