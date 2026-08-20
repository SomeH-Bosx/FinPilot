# FinPilot Structured Output JSON Schema

> 所有 LLM 调用必须走 **JSON Schema 约束输出** + **Pydantic 二次校验**。  
> AI 仅三用途：`parse_expense` · `spend_approval` · `monthly_analysis`。  
> 校验失败：同 temperature 重试 1 次；仍失败则业务降级。

通用 system 片段：

```text
你是 FinPilot 零基预算助手。只输出符合给定 JSON Schema 的对象，不要 Markdown，不要解释。
金额单位为元（人民币）。
budget bucket（预算仓）与 account（支付账户）是不同概念：仓决定能不能花，账户只表示从哪支付。
bucket 必须是枚举之一；account 不确定则 null。
reference_now 用于解析相对时间；时间输出带时区的 ISO-8601。
禁止编造用户未提及的精确商户名；不确定则 null。
禁止修改或编造任何由系统提供的统计数字。
```

---

## 1. ExpenseExtract（AI #1 · 消费解析）

**Purpose**：`parse_expense`  
**Temperature**：0.1

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://finpilot.local/schemas/expense-extract.json",
  "title": "ExpenseExtract",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "intent",
    "currency",
    "occurred_at",
    "confidence",
    "needs_clarification",
    "raw_text_echo"
  ],
  "properties": {
    "intent": {
      "type": "string",
      "enum": ["expense", "income", "unknown"],
      "description": "income 时前端分流到分仓页，本 Schema 其余消费字段可空"
    },
    "amount": {
      "type": ["number", "null"],
      "minimum": 0
    },
    "currency": {
      "type": "string",
      "enum": ["CNY"]
    },
    "bucket": {
      "type": ["string", "null"],
      "enum": [
        "daily_food",
        "entertainment",
        "shopping",
        "education",
        "savings",
        null
      ]
    },
    "account": {
      "type": ["string", "null"],
      "enum": ["wechat", "alipay", "bank", "cash", null]
    },
    "merchant": {
      "type": ["string", "null"],
      "maxLength": 64
    },
    "note": {
      "type": ["string", "null"],
      "maxLength": 200
    },
    "occurred_at": {
      "type": "string",
      "description": "ISO-8601 datetime with offset"
    },
    "confidence": {
      "type": "number",
      "minimum": 0,
      "maximum": 1
    },
    "needs_clarification": { "type": "boolean" },
    "clarify_question": {
      "type": ["string", "null"],
      "maxLength": 120
    },
    "raw_text_echo": { "type": "string" }
  },
  "allOf": [
    {
      "if": {
        "properties": { "needs_clarification": { "const": true } }
      },
      "then": {
        "required": ["clarify_question"],
        "properties": {
          "clarify_question": { "type": "string", "minLength": 1 }
        }
      }
    }
  ]
}
```

**仓映射提示（写入 user/system，非开放分类）**：

| 用户说法 | 默认 bucket |
|----------|-------------|
| 午饭/外卖/咖啡/超市食品 | `daily_food` |
| 电影/游戏/聚餐娱乐 | `entertainment` |
| 网购衣物/数码配件 | `shopping` |
| 课程/书/考试 | `education` |
| 转入余额宝/存款/不花 | `savings` |
| 地铁/公交/打车 | `daily_food`（MVP 无交通仓，固定映射） |

**业务规则（代码侧）**：

- `intent=expense` 且 (`amount==null` 或 `bucket==null`) ⇒ 强制澄清
- `intent=income` ⇒ API `route=income`，不跑审批
- `confidence < 0.55` ⇒ 确认卡强调人工核对

---

## 2. SpendApproval（AI #2 · 审批文案）

**Purpose**：`spend_approval`  
**Temperature**：0.2  

**重要**：请求中已注入规则算出的 `status` 与剩余数字；模型 **不得更改 status 与任何数字**，只写 `reason` / `suggestion`。

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://finpilot.local/schemas/spend-approval.json",
  "title": "SpendApproval",
  "type": "object",
  "additionalProperties": false,
  "required": ["reason", "echo_status"],
  "properties": {
    "echo_status": {
      "type": "string",
      "enum": ["approve", "warn", "reject"],
      "description": "必须原样回显输入中的 status，供校验"
    },
    "reason": {
      "type": "string",
      "minLength": 8,
      "maxLength": 120,
      "description": "中文短句，引用输入中的剩余/额度，不发明新数字"
    },
    "suggestion": {
      "type": ["string", "null"],
      "maxLength": 120,
      "description": "可选建议；不得声称已自动改仓"
    }
  }
}
```

**注入上下文示例**：

```json
{
  "status": "warn",
  "bucket": "daily_food",
  "amount": 128,
  "limit": 3000,
  "spent": 2850,
  "remaining_before": 150,
  "remaining_after_if_posted": 22
}
```

**代码校验**：`echo_status` 必须等于注入的 `status`；否则丢弃模型输出，改用模板 reason。

**规则引擎（非 LLM）**：

```text
if remaining_before <= 0 or amount > remaining_before: reject
elif amount >= remaining_before * 0.8: warn
else: approve
```

对 `bucket=savings` 的支出：即便额度足够，规则可强制至少 `warn`（文案强调「动用储蓄仓」）。

---

## 3. MonthlyBudgetAnalysis（AI #3 · 月度分析）

**Purpose**：`monthly_analysis`  
**Temperature**：0.4  
**硬约束**：数字只读输入；恰好 3 条 `actions`。

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://finpilot.local/schemas/monthly-budget-analysis.json",
  "title": "MonthlyBudgetAnalysis",
  "type": "object",
  "additionalProperties": false,
  "required": ["summary", "bucket_tags", "actions"],
  "properties": {
    "summary": {
      "type": "string",
      "minLength": 40,
      "maxLength": 300
    },
    "bucket_tags": {
      "type": "array",
      "minItems": 1,
      "maxItems": 5,
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["bucket", "tag"],
        "properties": {
          "bucket": {
            "type": "string",
            "enum": [
              "daily_food",
              "entertainment",
              "shopping",
              "education",
              "savings"
            ]
          },
          "tag": {
            "type": "string",
            "maxLength": 16
          }
        }
      }
    },
    "actions": {
      "type": "array",
      "minItems": 3,
      "maxItems": 3,
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": [
          "title",
          "body",
          "priority",
          "bucket",
          "action_type"
        ],
        "properties": {
          "title": { "type": "string", "maxLength": 40 },
          "body": { "type": "string", "minLength": 20, "maxLength": 160 },
          "priority": { "type": "integer", "minimum": 1, "maximum": 3 },
          "bucket": {
            "type": "string",
            "enum": [
              "daily_food",
              "entertainment",
              "shopping",
              "education",
              "savings"
            ]
          },
          "action_type": {
            "type": "string",
            "enum": ["reallocate", "cut", "cap", "protect_savings", "track"]
          }
        }
      }
    }
  }
}
```

**优先级规则**：`priority` 为 1,2,3 各一次；若存在 `status=over` 的仓，至少 1 条 action 命中该仓。

---

## 4. Provider 适配要点

| Provider | Structured 方式 |
|----------|-----------------|
| Ollama | `format` + JSON Schema；Qwen2.5 |
| DashScope | JSON Mode / 官方 JSON 输出 |
| DeepSeek | `json_object` + Schema 进 prompt；Pydantic 兜底 |

```python
class LLMProvider(Protocol):
    async def complete_structured(
        self,
        *,
        purpose: str,
        messages: list[dict],
        schema: dict,
        temperature: float,
    ) -> dict: ...
```

---

## 5. 黄金测试集（摘录，落地扩到 30）

| 输入 | intent | amount | bucket | account |
|------|--------|--------|--------|---------|
| 今天午饭沙县 18 | expense | 18 | daily_food | null |
| 昨天美团外卖 45，微信 | expense | 45 | daily_food | wechat |
| 买书 59 支付宝 | expense | 59 | education | alipay |
| 电影两张 90 | expense | 90 | entertainment | null |
| 发了工资 15000 | income | 15000 | — | — |
| 上周咖啡 | expense | null | daily_food | 需澄清 |

**审批规则单测（与 LLM 无关）**：

| remaining | amount | 期望 status |
|-----------|--------|-------------|
| 200 | 50 | approve |
| 100 | 85 | warn |
| 40 | 128 | reject |
| 0 | 10 | reject |

---

## 6. 与 API / DB 的映射

| Schema | API | 持久化 |
|--------|-----|--------|
| ExpenseExtract | `POST /v1/ai/parse-expense` | 确认后 → `transactions` |
| SpendApproval | `POST /v1/ai/approve-spend` | `transactions.approval_*` |
| MonthlyBudgetAnalysis | `GET /v1/analysis/monthly` | `analysis_cache.analysis_json` |
| （无）stats | analysis.stats | `analysis_cache.stats_json`（非 LLM） |
| （无）零基 | `POST /v1/incomes` | `incomes` + `income_allocations` |
