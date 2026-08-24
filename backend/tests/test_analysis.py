from app.core.money import yuan_to_cents
from app.schemas.common import IncomeCreate, AllocationIn
from app.services.aggregation import aggregate_monthly_stats, template_monthly_analysis
from app.services.incomes import create_income


def _seed_income(client):
    body = {
        "amount": 10000.0,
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
    assert client.post("/v1/incomes", json=body, headers={"X-User-Id": "1"}).status_code == 201


def test_monthly_analysis_empty_without_income(client):
    resp = client.get(
        "/v1/analysis/monthly?month=2026-08",
        headers={"X-User-Id": "1"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["analysis"] is None
    assert data.get("empty_state") == "no_income"


def test_monthly_analysis_with_template(client):
    _seed_income(client)
    resp = client.get(
        "/v1/analysis/monthly?month=2026-08&refresh=true&skip_llm=true",
        headers={"X-User-Id": "1"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["stats"]["income_total"] == 10000.0
    assert data["stats"]["zero_based_balanced"] is True
    assert data["analysis"] is not None
    assert len(data["analysis"]["actions"]) == 3
    assert data["analysis"].get("recommended_allocations")
    assert abs(
        sum(r["pct"] for r in data["analysis"]["recommended_allocations"]) - 100
    ) < 0.05


def test_template_analysis_summary_length():
    stats = {
        "income_total": 10000.0,
        "expense_total": 2000.0,
        "buckets": [
            {
                "bucket": "daily_food",
                "label": "日常吃喝",
                "limit": 3000.0,
                "spent": 2500.0,
                "ratio": 0.83,
                "status": "warn",
            },
            {
                "bucket": "savings",
                "label": "储蓄",
                "limit": 7000.0,
                "spent": 0.0,
                "ratio": 0.0,
                "status": "ok",
            },
        ],
    }
    result = template_monthly_analysis(stats)
    assert len(result["summary"]) >= 40
    assert len(result["actions"]) == 3
    assert result["recommended_allocations"]
