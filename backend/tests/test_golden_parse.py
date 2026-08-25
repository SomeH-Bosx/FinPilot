from app.services.heuristic_parse import heuristic_parse_expense

REF = "2026-08-20T12:00:00+08:00"

# (text, intent, amount, bucket, account, needs_clarification)
GOLDEN = [
    ("今天午饭沙县 18", "expense", 18.0, "daily_food", None, False),
    ("昨天美团外卖 45，微信", "expense", 45.0, "daily_food", "wechat", False),
    ("买书 59 支付宝", "expense", 59.0, "education", "alipay", False),
    ("电影两张 90", "expense", 90.0, "entertainment", None, False),
    ("发了工资 15000", "income", 15000.0, None, None, False),
    ("上周咖啡", "expense", None, "daily_food", None, True),
    ("晚饭火锅 120 微信", "expense", 120.0, "daily_food", "wechat", False),
    ("早餐 12", "expense", 12.0, "daily_food", None, False),
    ("滴滴打车 35", "expense", 35.0, "daily_food", None, False),
    ("地铁 6元", "expense", 6.0, "daily_food", None, False),
    ("KTV 300 支付宝", "expense", 300.0, "entertainment", "alipay", False),
    ("聚餐 人均 80", "expense", 80.0, "entertainment", None, False),
    ("游戏充值 68", "expense", 68.0, "entertainment", None, False),
    ("淘宝买衣服 199", "expense", 199.0, "shopping", None, False),
    ("拼多多 39.9", "expense", 39.9, "shopping", None, False),
    ("京东数码 899 银行卡", "expense", 899.0, "shopping", "bank", False),
    ("网课 199", "expense", 199.0, "education", None, False),
    ("考试报名费 120 微信", "expense", 120.0, "education", "wechat", False),
    ("存余额宝 5000", "expense", 5000.0, "savings", None, False),
    ("买衣服", "expense", None, "shopping", None, True),
    ("微信付款 28", "expense", 28.0, None, "wechat", True),
    ("现金买菜 50", "expense", 50.0, "daily_food", "cash", False),
    ("星巴克咖啡 32", "expense", 32.0, "daily_food", None, False),
    ("今日发薪 8000", "income", 8000.0, None, None, False),
    ("工资到账 12000 银行卡", "income", 12000.0, None, "bank", False),
    ("和同事午饭 人均45", "expense", 45.0, "daily_food", None, False),
    ("看电影", "expense", None, "entertainment", None, True),
    ("书", "expense", None, "education", None, True),
    ("网购", "expense", None, "shopping", None, True),
    ("¥15 午饭", "expense", 15.0, "daily_food", None, False),
]


def test_golden_heuristic_parse():
    assert len(GOLDEN) == 30
    for text, intent, amount, bucket, account, needs in GOLDEN:
        m = heuristic_parse_expense(text, reference_now=REF)
        assert m.intent == intent, text
        assert m.amount == amount, text
        assert m.bucket == bucket, text
        assert m.account == account, text
        assert m.needs_clarification is needs, text


def test_golden_yesterday_occurred_at():
    m = heuristic_parse_expense("昨天美团外卖 45，微信", reference_now=REF)
    assert m.occurred_at.startswith("2026-08-19T19:00:00")


def test_golden_dinner_occurred_at():
    m = heuristic_parse_expense("晚饭火锅 120 微信", reference_now=REF)
    assert m.occurred_at.startswith("2026-08-20T19:00:00")


def test_golden_no_date_uses_reference():
    m = heuristic_parse_expense("滴滴打车 35", reference_now=REF)
    assert m.occurred_at == REF


def test_golden_colleague_note():
    m = heuristic_parse_expense("和同事午饭 人均45", reference_now=REF)
    assert m.note == "和同事"
