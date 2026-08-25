from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Isolate DB before app imports settings cache
_TEST_DB = Path(__file__).resolve().parent / "_test_finpilot.db"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("WECHAT_APP_ID", "")
    monkeypatch.setenv("WECHAT_APP_SECRET", "")

    from app.core.config import get_settings
    from app.llm.factory import reset_provider_cache

    get_settings.cache_clear()
    reset_provider_cache()

    from app.core.db import init_db
    from app.main import app

    init_db()
    with TestClient(app) as c:
        yield c

    get_settings.cache_clear()
    reset_provider_cache()
