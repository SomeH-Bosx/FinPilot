# FinPilot 用户流程

> 主轴：**收入零基分仓 → NL 解析消费 → 仓额度审批 → 入库 → 月度分析**。  
> Account 只在确认与流水中出现，不参与审批计算。

---

## 1. 总览

```mermaid
flowchart TB
  subgraph Client["微信小程序 · Taro"]
    A[打开小程序] --> B{有本地 user?}
    B -->|否| C[静默登录 / Demo User]
    B -->|是| D[首页 · 各仓剩余]
    C --> D
    D --> E[NL 消费]
    D --> F[收入分仓]
    D --> G[看流水]
    D --> H[月度分析]
  end

  subgraph Server["FastAPI"]
    E --> J[ExpenseExtract LLM]
    J --> K[规则算剩余 + SpendApproval LLM]
    K --> L[用户确认入库]
    L --> M[(SQLite)]
    F --> N[零基平衡校验]
    N --> M
    H --> O[规则聚合]
    O --> P[MonthlyBudgetAnalysis LLM]
    P --> M
  end
```

---

## 2. 主流程：自然语言消费 + 预算审批

```mermaid
sequenceDiagram
  actor U as 用户
  participant MP as 小程序
  participant API as FastAPI
  participant LLM as Provider Adapter
  participant DB as SQLite

  U->>MP: 输入「昨天美团外卖 45」
  MP->>API: POST /v1/ai/parse-expense
  API->>LLM: complete_structured(ExpenseExtract)
  LLM-->>API: 消费草稿 + confidence
  API->>DB: 读目标仓当月额度/已用
  API->>API: 规则判定 approve/warn/reject
  API->>LLM: complete_structured(SpendApproval)
  LLM-->>API: reason / suggestion（不改 status）
  API-->>MP: 确认卡 DTO = parse + approval
  alt needs_clarification
    MP-->>U: 澄清问题
    U->>MP: 补充后重试解析
  else 可确认
    U->>MP: 微调仓/账户/金额后确认
    alt status=reject 且未 override
      MP-->>U: 阻止或要求「仍要记录」
    else 允许入库
      MP->>API: POST /v1/transactions
      API->>DB: INSERT expense
      API-->>MP: 201 + bucket_snapshot
      MP-->>U: Toast「已记录」+ 回首页
    end
  end
```

### 步骤说明

| 步骤 | 用户可见 | 系统行为 |
|------|----------|----------|
| 1 | 消费页大输入框 + 「解析」 | 无 |
| 2 | Loading「理解中…」 | ExpenseExtract + Schema；失败 retry 1 次 |
| 3 | 确认卡：金额/仓/账户/时间 + **审批条** | 规则定 status；LLM 写 reason |
| 4 | 点确认 | 写库；返回各仓 snapshot |
| 5 | 点取消 | 丢弃，不落库 |

**产品分流**：若文本明显为收入（如「发了工资」），解析接口返回业务码 `ROUTE_TO_INCOME`，前端跳转分仓页，**不调用消费审批**。

---

## 3. 流程：收入零基分仓

```mermaid
flowchart LR
  A[预算仓 Tab / 首页 CTA] --> B[收入分仓页]
  B --> C[填收入金额与时间]
  B --> D[填五仓分配]
  D --> E{合计 == 收入?}
  E -->|否| F[展示差额，禁止保存]
  E -->|是| G[POST /v1/incomes]
  G --> H[各仓额度累加]
  H --> I[首页仓剩余刷新]
```

**规则**：

- 未完成当月任一笔分仓：首页显示「先完成本月收入分仓」；**不阻断**浏览，但消费确认卡对「额度为 0」的仓给出 `reject`（剩余为 0）。
- 多笔收入：额度累加；分析页展示收入笔数与总分配。
- MVP **不做**仓间调拨流程；改分仓 = 对历史收入做编辑（或新增一笔「调整」型收入——MVP 仅支持编辑最近收入分配，见 API）。

---

## 4. 流程：月度预算分析

```mermaid
sequenceDiagram
  actor U as 用户
  participant MP as 小程序
  participant API as FastAPI
  participant AGG as 聚合层
  participant LLM as Provider Adapter

  U->>MP: 打开分析 Tab
  MP->>API: GET /v1/analysis/monthly?month=2026-08
  API->>AGG: 按仓聚合额度/已用/审批统计
  AGG-->>API: deterministic stats
  opt 缓存未命中或 refresh=true
    API->>LLM: MonthlyBudgetAnalysis(stats)
  end
  API-->>MP: stats + analysis
  MP-->>U: 仓进度（规则）+ 文案/3 条结论（LLM）
```

**关键决策**：数字只来自聚合层；LLM 不得改写使用率。前端以 `stats` 渲染进度，以 `analysis` 渲染段落与建议。

---

## 5. 流程：浏览与修正流水

```mermaid
flowchart TD
  A[流水 Tab] --> B[按日分组列表]
  B --> C[点某条]
  C --> D[详情 / ActionSheet]
  D --> E[改预算仓]
  D --> F[改账户]
  D --> G[改金额]
  D --> H[删除]
  E --> I[PATCH /v1/transactions/:id]
  F --> I
  G --> I
  H --> J[DELETE /v1/transactions/:id]
  I --> B
  J --> B
```

改仓/改金额后：**只重算聚合**，不回溯改写历史 `approval_status`（保留当时审批快照字段）。

---

## 6. 异常与边界流程

| 场景 | 用户体验 | 系统 |
|------|----------|------|
| LLM 超时 | 「解析超时」；降级手工填金额/仓/账户 | `llm_calls.ok=false` |
| Schema 校验失败 | 静默重试；仍失败则降级表单 | `AI_PARSE_FAILED` |
| 审批 LLM 失败 | **仍展示规则 status**；reason 用模板文案 | 不阻断确认 |
| 当月无收入分仓 | 空态引导去分仓 | 消费可解析，审批多为 reject |
| 无支出可分析 | 分析页只展示分仓结构 + 引导消费 | 不调用 Analysis LLM |
| Provider 未配置 | 我的/开发区显示不可用 | `/v1/health/llm` |

---

## 7. 状态机：一笔消费草稿

```mermaid
stateDiagram-v2
  [*] --> Idle
  Idle --> Parsing: 提交文本
  Parsing --> Clarify: 需澄清
  Parsing --> Approving: 解析通过
  Parsing --> Failed: 超时/校验失败
  Clarify --> Parsing: 用户补充
  Approving --> Confirmable: 规则+审批文案就绪
  Confirmable --> Idle: 取消
  Confirmable --> Blocked: reject 且未 override
  Confirmable --> Saved: 确认入库
  Blocked --> Confirmable: 勾选仍要记录
  Failed --> Idle: 关闭
  Failed --> Manual: 降级手工录入
  Manual --> Approving: 提交手工草稿
  Saved --> [*]
```
