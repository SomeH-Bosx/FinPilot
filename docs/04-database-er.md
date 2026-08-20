# FinPilot 数据库 ER 图（SQLite）

**约定**：

- 金额一律 **分（integer）**，展示时 `/100`。
- 时间存 **ISO-8601 文本**（推荐带偏移）。
- 单机 SQLite；`user_id` 预留多用户演示。
- **公理**：预算权限在 Bucket；支付通道在 Account；二者不得共用一张「分类表」糊弄过去。

---

## 1. ER 总图

```mermaid
erDiagram
  users ||--o{ incomes : owns
  users ||--o{ income_allocations : owns
  users ||--o{ transactions : owns
  users ||--o{ analysis_cache : owns
  users ||--o{ llm_calls : triggers

  incomes ||--o{ income_allocations : splits
  budget_buckets ||--o{ income_allocations : receives
  budget_buckets ||--o{ transactions : envelopes
  accounts ||--o{ incomes : optional_in
  accounts ||--o{ transactions : paid_from

  users {
    integer id PK
    text openid UK
    text nickname
    text created_at
  }

  budget_buckets {
    text code PK
    text name_zh
    integer sort_order
  }

  accounts {
    text code PK
    text name_zh
    integer sort_order
  }

  incomes {
    integer id PK
    integer user_id FK
    integer amount_cents
    text currency
    text account_code FK
    text occurred_at
    text note
    text created_at
    text updated_at
  }

  income_allocations {
    integer id PK
    integer income_id FK
    integer user_id FK
    text bucket_code FK
    integer amount_cents
  }

  transactions {
    integer id PK
    integer user_id FK
    text type
    integer amount_cents
    text currency
    text bucket_code FK
    text account_code FK
    text merchant
    text note
    text raw_text
    text occurred_at
    real confidence
    text source
    text approval_status
    text approval_reason
    integer remaining_before_cents
    integer override
    text created_at
    text updated_at
  }

  analysis_cache {
    integer id PK
    integer user_id FK
    text month
    text stats_json
    text analysis_json
    text provider
    text model
    text created_at
    text expires_at
  }

  llm_calls {
    integer id PK
    integer user_id FK
    text provider
    text model
    text purpose
    integer latency_ms
    integer prompt_tokens
    integer completion_tokens
    integer ok
    text error
    text created_at
  }
```

---

## 2. 表定义

### 2.1 `users`

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | INTEGER | PK | |
| openid | TEXT | UNIQUE | 微信 openid；demo 可用 `demo-user` |
| nickname | TEXT | | |
| created_at | TEXT | NOT NULL | |

### 2.2 `budget_buckets`（种子 · 预算仓）

| code | name_zh |
|------|---------|
| daily_food | 日常吃喝 |
| entertainment | 娱乐 |
| shopping | 购物 |
| education | 学习 |
| savings | 储蓄 |

### 2.3 `accounts`（种子 · 实际账户）

| code | name_zh |
|------|---------|
| wechat | 微信 |
| alipay | 支付宝 |
| bank | 银行卡 |
| cash | 现金 |

### 2.4 `incomes`（收入头）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | INTEGER | PK | |
| user_id | INTEGER | FK NOT NULL | |
| amount_cents | INTEGER | NOT NULL | >0 |
| currency | TEXT | DEFAULT `CNY` | |
| account_code | TEXT | FK NULLABLE | 工资入账账户，可空 |
| occurred_at | TEXT | NOT NULL | |
| note | TEXT | | |
| created_at / updated_at | TEXT | | |

### 2.5 `income_allocations`（零基分仓行）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | INTEGER | PK | |
| income_id | INTEGER | FK NOT NULL | ON DELETE CASCADE |
| user_id | INTEGER | FK NOT NULL | 冗余便于按月聚合 |
| bucket_code | TEXT | FK NOT NULL | |
| amount_cents | INTEGER | NOT NULL | ≥0 |

**约束（应用层强校验 + 可选触发器）**：

- 同一 `income_id` 下 `SUM(amount_cents) == incomes.amount_cents`
- 建议同一收入对每个 bucket 至多一行：`UNIQUE(income_id, bucket_code)`
- 允许某仓为 0（显式分到 0）

**当月仓额度**：

```sql
SELECT bucket_code, SUM(amount_cents) AS limit_cents
FROM income_allocations a
JOIN incomes i ON i.id = a.income_id
WHERE a.user_id = ?
  AND i.occurred_at >= ? AND i.occurred_at < ?
GROUP BY bucket_code;
```

### 2.6 `transactions`（消费流水；收入展示可联表 incomes）

| 列 | 类型 | 约束 | 说明 |
|----|------|------|------|
| id | INTEGER | PK | |
| user_id | INTEGER | FK NOT NULL | |
| type | TEXT | NOT NULL | MVP 本表主要存 `expense`；收入走 `incomes` |
| amount_cents | INTEGER | NOT NULL | >0 |
| currency | TEXT | DEFAULT `CNY` | |
| bucket_code | TEXT | FK NOT NULL | **扣哪一仓** |
| account_code | TEXT | FK NOT NULL | **从哪一账户付** |
| merchant | TEXT | | |
| note | TEXT | | |
| raw_text | TEXT | | 用户原文 |
| occurred_at | TEXT | NOT NULL | |
| confidence | REAL | | NL 解析置信度 |
| source | TEXT | NOT NULL | `nl_ai` \| `manual` \| `seed` |
| approval_status | TEXT | NOT NULL | `approve` \| `warn` \| `reject` |
| approval_reason | TEXT | | 规则模板或 LLM 文案 |
| remaining_before_cents | INTEGER | | 审批时仓剩余快照 |
| override | INTEGER | NOT NULL DEFAULT 0 | 1=拒绝后仍入库 |
| created_at / updated_at | TEXT | | |

**索引**：

- `(user_id, occurred_at DESC)`
- `(user_id, bucket_code, occurred_at)`
- `(user_id, account_code, occurred_at)`

**当月仓已用**（不计 `type` 以外；仅 expense）：

```sql
SELECT bucket_code, SUM(amount_cents) AS spent_cents
FROM transactions
WHERE user_id = ?
  AND type = 'expense'
  AND occurred_at >= ? AND occurred_at < ?
GROUP BY bucket_code;
```

> 流水列表若需展示收入：`UNION` `incomes` 投影为列表 DTO，或 API 层合并。不必把收入分配行拆成多条 transaction。

### 2.7 `analysis_cache`

| 列 | 说明 |
|----|------|
| month | `YYYY-MM` |
| stats_json | 确定性聚合（仓进度、审批计数、零基平衡） |
| analysis_json | LLM `MonthlyBudgetAnalysis` |
| expires_at | 默认 6–12 小时 |

**失效**：新 income / allocation / expense 写入时删除该 user 当月 cache。

### 2.8 `llm_calls`

`purpose` 枚举建议：`parse_expense` | `spend_approval` | `monthly_analysis`

---

## 3. 与旧模型的映射（重构说明）

| 旧表/概念 | 新模型 |
|-----------|--------|
| `categories` | 拆为 `budget_buckets` + `accounts` |
| `budgets.limit`（月总/分类） | 由 `income_allocations` 汇总派生，**不再单独设静态预算表** |
| `transactions.category_code` | `bucket_code` + `account_code` |
| `insights_cache` | `analysis_cache`（月度预算分析） |

---

## 4. 种子数据建议

- 1 个 demo user
- 1 笔本月收入 + 五仓分配（已平衡）
- 近 30 天约 **40–60** 笔支出（吃喝偏多；含少量 warn/reject/override）
- 便于 90 秒演示：首页有剩余 → 消费审批 → 分析有超支仓

---

## 5. 迁移策略

MVP：启动时 `CREATE TABLE IF NOT EXISTS` + seed。  
无历史生产数据；旧 Phase1「分类预算」设计作废，以本文为准。
