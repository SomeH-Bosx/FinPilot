from __future__ import annotations

import copy

EXPENSE_EXTRACT_SCHEMA: dict = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "ExpenseExtract",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "intent",
        "currency",
        "occurred_at",
        "confidence",
        "needs_clarification",
        "raw_text_echo",
    ],
    "properties": {
        "intent": {"type": "string", "enum": ["expense", "income", "unknown"]},
        "amount": {"type": ["number", "null"], "minimum": 0},
        "currency": {"type": "string", "enum": ["CNY"]},
        "bucket": {"type": ["string", "null"]},
        "account": {
            "type": ["string", "null"],
            "enum": ["wechat", "alipay", "bank", "cash", None],
        },
        "merchant": {"type": ["string", "null"], "maxLength": 64},
        "note": {"type": ["string", "null"], "maxLength": 200},
        "occurred_at": {"type": "string"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "needs_clarification": {"type": "boolean"},
        "clarify_question": {"type": ["string", "null"], "maxLength": 120},
        "raw_text_echo": {"type": "string"},
    },
}

SPEND_APPROVAL_SCHEMA: dict = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "SpendApproval",
    "type": "object",
    "additionalProperties": False,
    "required": ["reason", "echo_status"],
    "properties": {
        "echo_status": {
            "type": "string",
            "enum": ["approve", "warn", "reject"],
        },
        "reason": {"type": "string", "minLength": 8, "maxLength": 120},
        "suggestion": {"type": ["string", "null"], "maxLength": 120},
    },
}

SYSTEM_PROMPT = (
    "你是 FinPilot 零基预算助手。只输出符合给定 JSON Schema 的对象，不要 Markdown，不要解释。"
    "金额单位为元（人民币）。"
    "budget bucket（预算仓）与 account（支付账户）是不同概念：仓决定能不能花，账户只表示从哪支付。"
    "bucket 必须是给定活跃仓 code 之一；account 不确定则 null。"
    "reference_now 用于解析相对时间；时间输出带时区的 ISO-8601。"
    "示例：reference_now=2026-08-25T10:00+08:00，user_text=「昨天晚饭火锅128」"
    "→ occurred_at=2026-08-24T19:00:00+08:00；"
    "「晚饭火锅120」→ 当天19:00；无日期/餐次/时段词 → 使用 reference_now。"
    "禁止编造用户未提及的精确商户名；不确定则 null。"
    "禁止修改或编造任何由系统提供的统计数字。"
)

BUCKET_HINT = (
    "仓映射：午饭/外卖/咖啡/地铁/打车→daily_food；"
    "电影/游戏/聚餐娱乐→entertainment；"
    "网购衣物/数码→shopping；课程/书→education；存款/余额宝→savings。"
)

MONTHLY_BUDGET_ANALYSIS_SCHEMA: dict = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "MonthlyBudgetAnalysis",
    "type": "object",
    "additionalProperties": False,
    "required": ["summary", "bucket_tags", "actions", "recommended_allocations"],
    "properties": {
        "summary": {"type": "string", "minLength": 40, "maxLength": 300},
        "bucket_tags": {
            "type": "array",
            "minItems": 1,
            "maxItems": 20,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["bucket", "tag"],
                "properties": {
                    "bucket": {"type": "string"},
                    "tag": {"type": "string", "maxLength": 16},
                },
            },
        },
        "actions": {
            "type": "array",
            "minItems": 3,
            "maxItems": 3,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["title", "body", "priority", "bucket", "action_type"],
                "properties": {
                    "title": {"type": "string", "maxLength": 40},
                    "body": {"type": "string", "minLength": 20, "maxLength": 160},
                    "priority": {"type": "integer", "minimum": 1, "maximum": 3},
                    "bucket": {"type": "string"},
                    "action_type": {
                        "type": "string",
                        "enum": [
                            "reallocate",
                            "cut",
                            "cap",
                            "protect_savings",
                            "track",
                        ],
                    },
                },
            },
        },
        "recommended_allocations": {
            "type": "array",
            "minItems": 0,
            "maxItems": 20,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "bucket",
                    "pct",
                    "amount_hint",
                    "spend_share_pct",
                    "rationale",
                ],
                "properties": {
                    "bucket": {"type": "string"},
                    "pct": {"type": "number", "minimum": 0, "maximum": 100},
                    "amount_hint": {"type": "number", "minimum": 0},
                    "spend_share_pct": {"type": "number", "minimum": 0, "maximum": 100},
                    "rationale": {"type": "string", "maxLength": 120},
                },
            },
        },
    },
}


def expense_extract_schema_for(bucket_codes: list[str]) -> dict:
    schema = copy.deepcopy(EXPENSE_EXTRACT_SCHEMA)
    enum = list(bucket_codes) + [None]
    schema["properties"]["bucket"] = {
        "type": ["string", "null"],
        "enum": enum,
    }
    return schema


def monthly_analysis_schema_for(bucket_codes: list[str]) -> dict:
    schema = copy.deepcopy(MONTHLY_BUDGET_ANALYSIS_SCHEMA)
    if bucket_codes:
        for path in (
            schema["properties"]["bucket_tags"]["items"]["properties"]["bucket"],
            schema["properties"]["actions"]["items"]["properties"]["bucket"],
            schema["properties"]["recommended_allocations"]["items"]["properties"][
                "bucket"
            ],
        ):
            path["enum"] = list(bucket_codes)
    return schema
