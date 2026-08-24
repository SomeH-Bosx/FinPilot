from __future__ import annotations

from typing import Any

import httpx

from app.core.errors import AppError

WECHAT_CODE2SESSION = "https://api.weixin.qq.com/sns/jscode2session"


async def exchange_wechat_code(app_id: str, app_secret: str, code: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            WECHAT_CODE2SESSION,
            params={
                "appid": app_id,
                "secret": app_secret,
                "js_code": code,
                "grant_type": "authorization_code",
            },
        )
    try:
        data = resp.json()
    except ValueError as exc:
        raise AppError(
            "WECHAT_AUTH_FAILED",
            "WeChat login response invalid",
            status_code=502,
        ) from exc

    errcode = data.get("errcode", 0)
    if errcode not in (0, None):
        raise AppError(
            "WECHAT_AUTH_FAILED",
            data.get("errmsg") or f"WeChat error {errcode}",
            status_code=401,
            details={"errcode": errcode},
        )

    openid = data.get("openid")
    if not openid:
        raise AppError(
            "WECHAT_AUTH_FAILED",
            "Missing openid from WeChat",
            status_code=401,
        )
    return data
