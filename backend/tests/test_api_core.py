def _balanced_income(amount: float = 10000.0) -> dict:
    return {
        "amount": amount,
        "currency": "CNY",
        "account": "bank",
        "occurred_at": "2026-08-01T09:00:00+08:00",
        "note": "八月工资",
        "allocations": [
            {"bucket": "daily_food", "amount": 3000.0},
            {"bucket": "entertainment", "amount": 1000.0},
            {"bucket": "shopping", "amount": 1500.0},
            {"bucket": "education", "amount": 500.0},
            {"bucket": "savings", "amount": 4000.0},
        ],
    }


def test_zero_based_rejects_one_cent_delta(client):
    body = _balanced_income()
    body["allocations"][0]["amount"] = 2999.99  # -1 cent
    resp = client.post("/v1/incomes", json=body, headers={"X-User-Id": "1"})
    assert resp.status_code == 422
    err = resp.json()["error"]
    assert err["code"] == "ZERO_BASED_UNBALANCED"
    assert abs(err["details"]["delta"] + 0.01) < 1e-9


def test_income_and_snapshot(client):
    resp = client.post(
        "/v1/incomes",
        json=_balanced_income(),
        headers={"X-User-Id": "1"},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["income"]["amount"] == 10000.0
    snap = data["bucket_snapshot"]
    assert snap["zero_based_balanced"] is True
    assert snap["income_total"] == 10000.0
    food = next(b for b in snap["buckets"] if b["bucket"] == "daily_food")
    assert food["limit"] == 3000.0
    assert food["spent"] == 0.0


def test_parse_approve_and_post_transaction(client):
    assert (
        client.post(
            "/v1/incomes",
            json=_balanced_income(),
            headers={"X-User-Id": "1"},
        ).status_code
        == 201
    )

    parsed = client.post(
        "/v1/ai/parse-and-approve?heuristic=true",
        json={
            "text": "今天午饭沙县 18",
            "reference_now": "2026-08-20T12:00:00+08:00",
        },
        headers={"X-User-Id": "1"},
    )
    assert parsed.status_code == 200, parsed.text
    body = parsed.json()
    assert body["route"] == "expense"
    assert body["approval"]["status"] == "approve"

    p = body["parse"]
    a = body["approval"]
    created = client.post(
        "/v1/transactions",
        json={
            "amount": p["amount"],
            "bucket": p["bucket"],
            "account": p["account"] or "wechat",
            "merchant": p["merchant"],
            "note": p["note"],
            "occurred_at": p["occurred_at"],
            "raw_text": p["raw_text"],
            "confidence": p["confidence"],
            "source": "nl_ai",
            "approval_status": a["status"],
            "approval_reason": a["reason"],
            "remaining_before": a["remaining_before"],
            "override": False,
        },
        headers={"X-User-Id": "1"},
    )
    assert created.status_code == 201, created.text
    tx = created.json()["transaction"]
    assert tx["amount"] == 18.0
    assert tx["bucket"] == "daily_food"
    assert tx["approval_status"] == "approve"

    listed = client.get("/v1/transactions", headers={"X-User-Id": "1"})
    assert listed.status_code == 200
    assert listed.json()["summary"]["expense_total"] == 18.0


def test_reject_without_override(client):
    small = {
        "amount": 100.0,
        "currency": "CNY",
        "account": "bank",
        "occurred_at": "2026-08-01T09:00:00+08:00",
        "allocations": [
            {"bucket": "daily_food", "amount": 100.0},
            {"bucket": "entertainment", "amount": 0.0},
            {"bucket": "shopping", "amount": 0.0},
            {"bucket": "education", "amount": 0.0},
            {"bucket": "savings", "amount": 0.0},
        ],
    }
    assert client.post("/v1/incomes", json=small, headers={"X-User-Id": "1"}).status_code == 201
    resp = client.post(
        "/v1/transactions",
        json={
            "amount": 150.0,
            "bucket": "daily_food",
            "account": "wechat",
            "occurred_at": "2026-08-10T12:00:00+08:00",
            "source": "manual",
            "override": False,
        },
        headers={"X-User-Id": "1"},
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "SPEND_REJECTED"


def test_list_filter_and_patch_transaction(client):
    assert (
        client.post(
            "/v1/incomes",
            json=_balanced_income(),
            headers={"X-User-Id": "1"},
        ).status_code
        == 201
    )
    created = client.post(
        "/v1/transactions",
        json={
            "amount": 18.0,
            "bucket": "daily_food",
            "account": "wechat",
            "merchant": "沙县",
            "occurred_at": "2026-08-10T12:00:00+08:00",
            "source": "manual",
            "override": False,
        },
        headers={"X-User-Id": "1"},
    )
    assert created.status_code == 201, created.text
    tx_id = created.json()["transaction"]["id"]

    filtered = client.get(
        "/v1/transactions",
        params={
            "bucket": "daily_food",
            "account": "wechat",
            "date_from": "2026-08-01T00:00:00+08:00",
            "date_to": "2026-09-01T00:00:00+08:00",
        },
        headers={"X-User-Id": "1"},
    )
    assert filtered.status_code == 200
    body = filtered.json()
    assert body["summary"]["expense_total"] == 18.0
    assert len(body["items"]) == 1

    patched = client.patch(
        f"/v1/transactions/{tx_id}",
        json={
            "amount": 20.0,
            "merchant": "沙县升级",
            "note": "加鸡腿",
        },
        headers={"X-User-Id": "1"},
    )
    assert patched.status_code == 200, patched.text
    tx = patched.json()
    assert tx["amount"] == 20.0
    assert tx["merchant"] == "沙县升级"
    assert tx["note"] == "加鸡腿"
