def test_demo_seed_and_reset(client):
    headers = {"X-User-Id": "1"}

    seeded = client.post("/v1/demo/seed", headers=headers)
    assert seeded.status_code == 200, seeded.text
    body = seeded.json()
    assert body["ok"] is True
    assert body["summary"]["income_total"] == 10000.0
    assert body["summary"]["zero_based_balanced"] is True
    assert body["summary"]["expense_count"] == 6
    assert "approve" in body["summary"]["approval_statuses"]
    assert "reject" in body["summary"]["approval_statuses"] or "warn" in body[
        "summary"
    ]["approval_statuses"]

    snap = client.get(
        f"/v1/buckets/snapshot?month={body['month']}",
        headers=headers,
    )
    assert snap.status_code == 200
    assert snap.json()["income_total"] == 10000.0

    analysis = client.get(
        f"/v1/analysis/monthly?month={body['month']}&skip_llm=true",
        headers=headers,
    )
    assert analysis.status_code == 200
    assert analysis.json()["analysis"] is not None

    reset = client.post("/v1/demo/reset", headers=headers)
    assert reset.status_code == 200
    empty = client.get(
        f"/v1/analysis/monthly?month={body['month']}",
        headers=headers,
    )
    assert empty.status_code == 200
    assert empty.json().get("empty_state") == "no_income"


def test_demo_disabled(client, monkeypatch):
    monkeypatch.setenv("ENABLE_DEMO_APIS", "false")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("AUTH_SECRET", "auth-test-secret")

    from app.core.config import get_settings
    from app.llm.factory import reset_provider_cache
    from app.services.auth_token import create_access_token

    get_settings.cache_clear()
    reset_provider_cache()

    token = create_access_token(1, "auth-test-secret")
    resp = client.post(
        "/v1/demo/seed",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "DEMO_DISABLED"

    get_settings.cache_clear()
    reset_provider_cache()
