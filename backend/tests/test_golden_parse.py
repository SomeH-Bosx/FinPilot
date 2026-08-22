from app.services.heuristic_parse import heuristic_parse_expense

REF = "2026-08-20T12:00:00+08:00"

GOLDEN = [
    ("今天午饭沙县 18", "expense", 18.0, "daily_food", None, False),
    ("昨天美团外卖 45，微信", "expense", 45.0, "daily_food", "wechat", False),
    ("买书 59 支付宝", "expense", 59.0, "education", "alipay", False),
    ("电影两张 90", "expense", 90.0, "entertainment", None, False),
    ("发了工资 15000", "income", 15000.0, None, None, False),
    ("上周咖啡", "expense", None, "daily_food", None, True),
]


def test_golden_heuristic_parse():
    for text, intent, amount, bucket, account, needs in GOLDEN:
        m = heuristic_parse_expense(text, reference_now=REF)
        assert m.intent == intent, text
        assert m.amount == amount, text
        assert m.bucket == bucket, text
        assert m.account == account, text
        assert m.needs_clarification is needs, text
