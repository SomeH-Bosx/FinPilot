from __future__ import annotations

import sqlite3

from app.core.timeutil import utc_now_iso


def log_llm_call(
    db: sqlite3.Connection,
    *,
    user_id: int | None,
    provider: str,
    model: str,
    purpose: str,
    latency_ms: int | None,
    ok: bool,
    error: str | None = None,
    prompt_tokens: int | None = None,
    completion_tokens: int | None = None,
) -> None:
    db.execute(
        """
        INSERT INTO llm_calls (
            user_id, provider, model, purpose,
            latency_ms, prompt_tokens, completion_tokens,
            ok, error, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            provider,
            model,
            purpose,
            latency_ms,
            prompt_tokens,
            completion_tokens,
            1 if ok else 0,
            error,
            utc_now_iso(),
        ),
    )
