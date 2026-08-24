from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from app.services.auth_token import create_access_token, verify_access_token


def test_access_token_roundtrip():
    token = create_access_token(42, "test-secret", ttl_seconds=3600)
    assert verify_access_token(token, "test-secret") == 42
    assert verify_access_token(token, "wrong") is None


@pytest.mark.asyncio
async def test_wechat_login_creates_user(client, monkeypatch):
    monkeypatch.setenv("WECHAT_APP_ID", "wx-test")
    monkeypatch.setenv("WECHAT_APP_SECRET", "secret-test")
    monkeypatch.setenv("AUTH_SECRET", "auth-test-secret")
    from app.core.config import get_settings

    get_settings.cache_clear()

    mock_session = AsyncMock(
        return_value={"openid": "openid-test-user-a", "session_key": "sk"}
    )
    with patch("app.api.v1.auth.exchange_wechat_code", mock_session):
        resp = client.post("/v1/auth/wechat", json={"code": "dummy-code"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["token"]
    assert body["user_id"] >= 1
    assert body["openid"] == "openid-test-user-a"
    assert verify_access_token(body["token"], "auth-test-secret") == body["user_id"]

    headers = {"Authorization": f"Bearer {body['token']}"}
    dash = client.get("/v1/dashboard/summary", headers=headers)
    assert dash.status_code == 200


def test_production_requires_token(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("AUTH_SECRET", "auth-test-secret")
    monkeypatch.setenv("DATABASE_PATH", str(Path(__file__).parent / "_prod_auth.db"))
    from app.core.config import get_settings
    from app.core.db import init_db
    from app.main import app
    from fastapi.testclient import TestClient

    get_settings.cache_clear()
    init_db()
    with TestClient(app) as c:
        resp = c.get("/v1/dashboard/summary")
        assert resp.status_code == 401
    get_settings.cache_clear()
