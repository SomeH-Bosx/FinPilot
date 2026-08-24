def test_list_buckets(client):
    resp = client.get("/v1/buckets", headers={"X-User-Id": "1"})
    assert resp.status_code == 200
    items = resp.json()["items"]
    codes = {b["code"] for b in items}
    assert "daily_food" in codes
    assert "savings" in codes
    assert all(b["is_active"] for b in items)


def test_create_rename_deactivate_custom_bucket(client):
    headers = {"X-User-Id": "1"}
    create = client.post(
        "/v1/buckets",
        json={"name_zh": "交通", "keywords": ["地铁", "打车", "公交"]},
        headers=headers,
    )
    assert create.status_code == 201, create.text
    bucket = create.json()
    assert bucket["code"].startswith("custom_")
    assert bucket["is_system"] is False
    assert "地铁" in bucket["keywords"]

    patch = client.patch(
        f"/v1/buckets/{bucket['code']}",
        json={"name_zh": "出行交通"},
        headers=headers,
    )
    assert patch.status_code == 200
    assert patch.json()["name_zh"] == "出行交通"

    delete = client.delete(f"/v1/buckets/{bucket['code']}", headers=headers)
    assert delete.status_code == 200
    assert delete.json()["action"] == "deleted"


def test_cannot_delete_system_bucket(client):
    resp = client.delete("/v1/buckets/savings", headers={"X-User-Id": "1"})
    assert resp.status_code == 403


def test_enums_include_new_bucket(client):
    headers = {"X-User-Id": "1"}
    client.post(
        "/v1/buckets",
        json={"name_zh": "医疗", "code": "medical"},
        headers=headers,
    )
    enums = client.get("/v1/meta/enums", headers=headers)
    assert enums.status_code == 200
    codes = {b["code"] for b in enums.json()["buckets"]}
    assert "medical" in codes
