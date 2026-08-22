from app.core.db import connect, init_db
from app.services.llm_log import log_llm_call


def test_llm_calls_persisted(tmp_path, monkeypatch):
    db_path = tmp_path / "llm.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    from app.core.config import get_settings

    get_settings.cache_clear()
    init_db()
    conn = connect()
    log_llm_call(
        conn,
        user_id=1,
        provider="ollama",
        model="qwen2.5:7b",
        purpose="parse_expense",
        latency_ms=12,
        ok=True,
    )
    conn.commit()
    row = conn.execute("SELECT purpose, ok FROM llm_calls").fetchone()
    conn.close()
    assert row["purpose"] == "parse_expense"
    assert row["ok"] == 1
    get_settings.cache_clear()
