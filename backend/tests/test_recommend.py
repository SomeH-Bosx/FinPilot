from app.services.aggregation import recommend_allocations, template_monthly_analysis


def test_recommend_allocations_sum_to_100():
    stats = {
        "income_total": 10000.0,
        "expense_total": 5000.0,
        "buckets": [
            {
                "bucket": "daily_food",
                "label": "日常吃喝",
                "limit": 3000.0,
                "spent": 3500.0,
                "ratio": 1.17,
                "status": "over",
            },
            {
                "bucket": "entertainment",
                "label": "娱乐",
                "limit": 1000.0,
                "spent": 200.0,
                "ratio": 0.2,
                "status": "ok",
            },
            {
                "bucket": "shopping",
                "label": "购物",
                "limit": 1500.0,
                "spent": 800.0,
                "ratio": 0.53,
                "status": "ok",
            },
            {
                "bucket": "education",
                "label": "学习",
                "limit": 500.0,
                "spent": 0.0,
                "ratio": 0.0,
                "status": "ok",
            },
            {
                "bucket": "savings",
                "label": "储蓄",
                "limit": 4000.0,
                "spent": 500.0,
                "ratio": 0.125,
                "status": "ok",
            },
        ],
    }
    rec = recommend_allocations(stats)
    assert rec
    total = sum(r["pct"] for r in rec)
    assert abs(total - 100.0) < 0.05
    sav = next(r for r in rec if r["bucket"] == "savings")
    assert sav["pct"] >= 20.0


def test_template_includes_recommendations():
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
    assert abs(sum(r["pct"] for r in result["recommended_allocations"]) - 100) < 0.05
