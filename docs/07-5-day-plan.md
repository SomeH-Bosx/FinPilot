# FinPilot 五天开发计划

**假设**：每天有效开发 8–10 小时；一人全栈；设计文档已完成（Day 0）。  
**原则**：先打通「分仓 → NL 解析 → 审批 → 入库」，再叠月度分析；**规则定审批 status与仓数字，LLM 只写文案**。

---

## 总览甘特

```mermaid
gantt
  title FinPilot 5-Day MVP (Zero-Based)
  dateFormat  YYYY-MM-DD
  axisFormat  %m-%d

  section Day1
  后端骨架与SQLite分仓模型 :d1a, 2026-08-21, 1d
  Provider Adapter骨架     :d1b, 2026-08-21, 1d

  section Day2
  解析+审批规则+流水       :d2a, 2026-08-22, 1d
  收入零基API与黄金集      :d2b, 2026-08-22, 1d

  section Day3
  Taro壳与首页仓剩余       :d3a, 2026-08-23, 1d
  NL确认卡含审批联调       :d3b, 2026-08-23, 1d

  section Day4
  分仓页与流水双标签       :d4a, 2026-08-24, 1d
  月度分析聚合与LLM        :d4b, 2026-08-24, 1d

  section Day5
  Seed演示与打磨           :d5a, 2026-08-25, 1d
  README简历与录屏         :d5b, 2026-08-25, 1d
```

---

## Day 1 — 地基：API 骨架 + Adapter + 分仓表结构

**目标**：`GET /health`、`/health/llm`、`/meta/enums` 可用；三 Provider 可切换（至少 Ollama 真通）。

| 时段 | 任务 | Done 定义 |
|------|------|-----------|
| 上午 | FastAPI、config、SQLite：users / buckets / accounts / incomes / allocations / transactions / analysis_cache / llm_calls | 表存在；enums 可查 |
| 下午 | `LLMProvider` Protocol + Ollama + factory | `LLM_PROVIDER=ollama` 可达 |
| 晚上 | DashScope / DeepSeek 骨架；统一错误类型 | 改 env 能切换实例 |

**交付物**：`app/` 可运行；`.env.example`；可 curl。

---

## Day 2 — 核心：零基 + 解析 + 审批 + 流水

**目标**：收入分仓平衡校验；`parse-and-approve` → `POST transactions`；黄金集与审批规则单测。

| 时段 | 任务 | Done 定义 |
|------|------|-----------|
| 上午 | `POST /incomes` 零基校验；`GET /buckets/snapshot` | 差额 1 分拒绝；snapshot 正确 |
| 下午 | ExpenseExtract + 规则审批引擎 + SpendApproval 文案；transactions CRUD | 闭环 curl 通 |
| 晚上 | 黄金句子 + 审批表单测；`llm_calls` 落库 | 测试绿 |

**交付物**：后端核心完成（分析可 stub）。

---

## Day 3 — 前端：消费确认（含审批条）

**目标**：微信开发者工具可演示 NL 消费 + 审批结论 + 流水。

| 时段 | 任务 | Done 定义 |
|------|------|-----------|
| 上午 | Taro TabBar（首页/预算仓/流水/分析）、请求封装、`X-User-Id` | 首页拉 summary |
| 下午 | `spend/nl`：解析 → 确认卡（仓+账户+审批）→ 提交 | 真后端闭环 |
| 晚上 | 流水列表双标签；首页仓剩余与最近 3 笔 | 演示路径 60% |

**砍活**：登录、动画、语音、账户真实余额。

---

## Day 4 — 分仓页 + 月度分析

**目标**：零基分仓 UI；分析页「图数据规则 + 文案 LLM」。

| 时段 | 任务 | Done 定义 |
|------|------|-----------|
| 上午 | `income/allocate`；预算仓 Tab 进度 | 不平衡无法保存 |
| 下午 | aggregation；`/analysis/monthly`；cache 失效 | 空态正确 |
| 晚上 | MonthlyBudgetAnalysis Schema；分析 UI 三结论 | refresh 可用 |

**交付物**：MVP 功能全集。

---

## Day 5 — 演示就绪

**目标**：90 秒脚本可重复；README「克隆即跑」。

| 时段 | 任务 | Done 定义 |
|------|------|-----------|
| 上午 | seed/reset（含分仓+审批样例）；边界 bug；Provider 切换 | demo 一键就绪 |
| 下午 | README（领域公理、架构、演示步骤）；录屏 2–3 分钟 | 他人可跑 |
| 晚上 | 简历 bullet；Limitations；可选 Dockerfile | 投递材料齐 |

---

## 每日站会自检（3 问）

1. 今天是否推进了「分仓 → 审批消费」演示路径？
2. 有没有让 LLM 决定审批 status 或仓占比？（禁止）
3. Bucket 与 Account 是否在 UI/API 上仍被混用？（禁止）

---

## 缓冲与砍 scope 顺序

若延期，按此顺序砍：

1. SpendApproval LLM 文案 → 仅规则 status + 模板 reason  
2. 分析 cache → 每次实时生成  
3. DeepSeek → 只保留 Ollama + DashScope  
4. 流水筛选 → 只保留列表  
5. 收入多笔编辑 → 仅支持 seed + 单笔创建  

**不可砍**：零基平衡校验、Bucket/Account 分离、Structured Output、规则审批 status、Provider Adapter、金额整数分、NL 确认卡。

---

## 目录落地预览（Day1 起创建，本阶段仅预告）

```
FinPilot/
  docs/                 # 本阶段已完成
  backend/
  miniapp/
  README.md
  .env.example
```
