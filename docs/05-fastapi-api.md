# FinPilot FastAPI API 设计

**Base URL**：`http://127.0.0.1:8000`  
**前缀**：`/v1`  
**鉴权（MVP）**：Header `X-User-Id: <int>`；生产可换微信登录 JWT。  
**金额**：API 对外用 **元（number，两位小数）**；服务端转分存储。  
**领域**：Bucket = 预算仓；Account = 支付账户；审批只看 Bucket。

**统一响应包络（可选）**：

```json
{
  "ok": true,
  "data": {},
  "error": null
}
```

---

## 1. 健康与元信息

### `GET /v1/health`

```json
{ "status": "ok", "time": "2026-08-20T04:00:00Z" }
```

### `GET /v1/health/llm`

```json
{
  "provider": "ollama",
  "model": "qwen2.5:7b",
  "reachable": true,
  "latency_ms": 812
}
```

### `GET /v1/meta/enums`

返回固定枚举，供前端下拉：

```json
{
  "buckets": [
    { "code": "daily_food", "label": "日常吃喝" },
    { "code": "entertainment", "label": "娱乐" },
    { "code": "shopping", "label": "购物" },
    { "code": "education", "label": "学习" },
    { "code": "savings", "label": "储蓄" }
  ],
  "accounts": [
    { "code": "wechat", "label": "微信" },
    { "code": "alipay", "label": "支付宝" },
    { "code": "bank", "label": "银行卡" },
    { "code": "cash", "label": "现金" }
  ]
}
```

---

## 2. AI #1：解析消费

### `POST /v1/ai/parse-expense`

**Request**

```json
{
  "text": "昨天晚饭火锅 128，微信付的，和同事",
  "reference_now": "2026-08-20T12:00:00+08:00"
}
```

**Response 200（可进入审批）**

```json
{
  "route": "expense",
  "parse": {
    "amount": 128.0,
    "currency": "CNY",
    "bucket": "daily_food",
    "account": "wechat",
    "merchant": "火锅",
    "note": "和同事",
    "occurred_at": "2026-08-19T19:00:00+08:00",
    "confidence": 0.86,
    "needs_clarification": false,
    "clarify_question": null,
    "raw_text": "昨天晚饭火锅 128，微信付的，和同事"
  },
  "display": {
    "bucket_label": "日常吃喝",
    "account_label": "微信",
    "occurred_at_label": "昨天"
  }
}
```

**Response 200（需澄清）**：`needs_clarification=true`，`amount` 或 `bucket` 可能为 null。

**Response 200（分流到收入）**

```json
{
  "route": "income",
  "message": "检测到收入表述，请前往零基分仓",
  "hint_amount": 15000.0
}
```

前端跳转 `pages/income/allocate`，不调用审批。

**错误码**：`AI_PARSE_FAILED` · `LLM_UNAVAILABLE` · `VALIDATION_ERROR`

---

## 3. AI #2：消费预算审批

### `POST /v1/ai/approve-spend`

在确认卡展示前调用；也可由「解析并审批」组合接口一次返回（见 3.1）。

**Request**

```json
{
  "amount": 128.0,
  "bucket": "daily_food",
  "occurred_at": "2026-08-19T19:00:00+08:00",
  "merchant": "火锅",
  "note": "和同事"
}
```

**服务端**：

1. 按 `occurred_at` 所在月计算该仓 `limit` / `spent` / `remaining`
2. **规则**写入 `status`（模型不得覆盖）
3. 调用 `SpendApproval` 仅生成 `reason` / `suggestion`

**Response 200**

```json
{
  "status": "warn",
  "bucket": "daily_food",
  "bucket_label": "日常吃喝",
  "limit": 3000.0,
  "spent": 2850.0,
  "remaining_before": 150.0,
  "remaining_after_if_posted": 22.0,
  "reason": "本笔将用掉该仓剩余的约 85%，接近见底。",
  "suggestion": "若是聚餐，可考虑是否部分记入娱乐仓（需你手动改仓）。",
  "rule_version": "v1"
}
```

`status`：`approve` | `warn` | `reject`

### 3.1 组合接口（推荐前端主路径）

### `POST /v1/ai/parse-and-approve`

Request 同 `parse-expense`。  
Response = `parse` 结果 + `approval`（若 `route=expense` 且可审批）；澄清或收入分流时无 `approval`。

---

## 4. 交易流水（支出）

### `POST /v1/transactions`

确认卡最终提交。

```json
{
  "amount": 128.0,
  "currency": "CNY",
  "bucket": "daily_food",
  "account": "wechat",
  "merchant": "火锅",
  "note": "和同事",
  "occurred_at": "2026-08-19T19:00:00+08:00",
  "raw_text": "昨天晚饭火锅 128，微信付的，和同事",
  "confidence": 0.86,
  "source": "nl_ai",
  "approval_status": "warn",
  "approval_reason": "……",
  "remaining_before": 150.0,
  "override": false
}
```

**校验**：

- `account` 必填
- 若服务端重算 `status=reject` 且 `override!=true` → `400 SPEND_REJECTED`
- 服务端可重算 approval 字段，以防客户端篡改 status；以服务端为准并回写

**Response 201**：完整 `Transaction` + `bucket_snapshot`（当月各仓）。

### `GET /v1/transactions`

Query：`from` `to` `bucket` `account` `limit` `cursor`

**Response**

```json
{
  "items": [ /* Transaction */ ],
  "next_cursor": null,
  "summary": { "expense_total": 2140.0 }
}
```

### `GET /v1/transactions/{id}`

### `PATCH /v1/transactions/{id}`

可改：`amount` `bucket` `account` `occurred_at` `merchant` `note`  
不重跑审批；保留原 `approval_*` 快照。

### `DELETE /v1/transactions/{id}` → 204

---

## 5. 收入与零基分仓

### `POST /v1/incomes`

```json
{
  "amount": 10000.0,
  "currency": "CNY",
  "account": "bank",
  "occurred_at": "2026-08-01T09:00:00+08:00",
  "note": "八月工资",
  "allocations": [
    { "bucket": "daily_food", "amount": 3000.0 },
    { "bucket": "entertainment", "amount": 1000.0 },
    { "bucket": "shopping", "amount": 1500.0 },
    { "bucket": "education", "amount": 500.0 },
    { "bucket": "savings", "amount": 4000.0 }
  ]
}
```

**校验**：`sum(allocations.amount) == amount`（分比较）；否则 `422 ZERO_BASED_UNBALANCED`，`error.details.delta` 为差额。

**Response 201**：`Income`（含 allocations）+ 当月 `bucket_snapshot`。

### `GET /v1/incomes?month=2026-08`

### `GET /v1/incomes/{id}`

### `PUT /v1/incomes/{id}`

整单替换金额与 allocations（仍校验零基平衡）。

### `DELETE /v1/incomes/{id}` → 204（级联删除 allocations）

### `GET /v1/buckets/snapshot?month=2026-08`

```json
{
  "month": "2026-08",
  "income_total": 10000.0,
  "allocated_total": 10000.0,
  "zero_based_balanced": true,
  "buckets": [
    {
      "bucket": "daily_food",
      "label": "日常吃喝",
      "limit": 3000.0,
      "spent": 2180.0,
      "remaining": 820.0,
      "ratio": 0.727,
      "status": "ok"
    }
  ]
}
```

仓 `status`：`ok` | `warn`（≥80%）| `over`（>100%）| `unset`（额度为 0）

---

## 6. 首页摘要

### `GET /v1/dashboard/summary`

```json
{
  "month": "2026-08",
  "zero_based_balanced": true,
  "income_total": 10000.0,
  "expense_total": 2140.0,
  "buckets": [ /* 同 snapshot.buckets，可精简 */ ],
  "recent": [ /* 最多 3 条 Transaction */ ]
}
```

---

## 7. AI #3：月度预算分析

### `GET /v1/analysis/monthly?month=2026-08&refresh=false`

```json
{
  "month": "2026-08",
  "stats": {
    "income_total": 10000.0,
    "allocated_total": 10000.0,
    "zero_based_balanced": true,
    "expense_total": 2140.0,
    "buckets": [
      {
        "bucket": "shopping",
        "label": "购物",
        "limit": 1500.0,
        "spent": 1530.0,
        "ratio": 1.02,
        "status": "over"
      }
    ],
    "approval_counts": {
      "approve": 28,
      "warn": 5,
      "reject": 2,
      "override": 1
    },
    "top_expenses": [
      { "bucket": "daily_food", "merchant": "火锅", "amount": 128.0 }
    ]
  },
  "analysis": {
    "summary": "……",
    "bucket_tags": [
      { "bucket": "shopping", "tag": "超支" },
      { "bucket": "savings", "tag": "未挪用" }
    ],
    "actions": [
      {
        "title": "下月上调购物仓或砍非必要网购",
        "body": "……",
        "priority": 1,
        "bucket": "shopping",
        "action_type": "reallocate"
      }
    ]
  },
  "meta": {
    "from_cache": true,
    "provider": "ollama",
    "model": "qwen2.5:7b",
    "generated_at": "2026-08-20T10:00:00+08:00"
  }
}
```

无支出：`analysis` 可为 null，仅返回分仓 `stats`。  
无收入：返回空态引导，不调用 LLM。

### `POST /v1/analysis/refresh`

```json
{ "month": "2026-08" }
```

强制重跑 Analysis LLM。

---

## 8. 演示工具

### `POST /v1/demo/seed`  
### `POST /v1/demo/reset`

仅非 production 或 `ENABLE_DEMO_APIS=true`。

---

## 9. 资源形状

### `Transaction`

```json
{
  "id": 12,
  "type": "expense",
  "amount": 45.0,
  "currency": "CNY",
  "bucket": "daily_food",
  "bucket_label": "日常吃喝",
  "account": "wechat",
  "account_label": "微信",
  "merchant": "美团",
  "note": null,
  "raw_text": "午饭美团 45",
  "occurred_at": "2026-08-20T12:30:00+08:00",
  "confidence": 0.91,
  "source": "nl_ai",
  "approval_status": "approve",
  "approval_reason": "额度充足。",
  "remaining_before": 865.0,
  "override": false,
  "created_at": "2026-08-20T12:31:02+08:00"
}
```

### `Income`

```json
{
  "id": 1,
  "amount": 10000.0,
  "account": "bank",
  "account_label": "银行卡",
  "occurred_at": "2026-08-01T09:00:00+08:00",
  "note": "八月工资",
  "allocations": [
    { "bucket": "daily_food", "amount": 3000.0 }
  ]
}
```

---

## 10. 模块划分（后端包）

```
app/
  main.py
  api/v1/
  schemas/
  models/
  services/
    incomes.py          # 零基校验与分仓
    buckets.py          # snapshot 聚合
    transactions.py
    approval.py         # 规则引擎 + LLM reason
    analysis.py
    aggregation.py
  llm/
    base.py
    ollama.py
    dashscope.py
    deepseek.py
    factory.py
    prompts/
  core/config.py
```

---

## 11. 错误码表

| code | HTTP | 含义 |
|------|------|------|
| VALIDATION_ERROR | 422 | 参数错误 |
| NOT_FOUND | 404 | 资源不存在 |
| ZERO_BASED_UNBALANCED | 422 | 分仓合计 ≠ 收入 |
| SPEND_REJECTED | 400 | 审批拒绝且未 override |
| AI_PARSE_FAILED | 422 | 无法结构化 |
| LLM_UNAVAILABLE | 503 | Provider 不可达 |
| DEMO_DISABLED | 403 | 演示接口关闭 |
