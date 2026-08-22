# FinPilot 开发日志

> 用途：项目验收时快速回顾过程与踩坑。只记关键节点，不写流水账。

---

## 阶段总览

| 阶段 | 状态 | 摘要 |
|------|------|------|
| M0 设计 | 完成 | 零基预算 PRD / 流程 / 原型 / ER / API / Schema / 五日计划 |
| Day1 地基 | 完成 | FastAPI + SQLite + LLM Adapter + health/enums |
| Day2 核心 | 完成 | 零基收入、解析+规则审批、流水 CRUD、单测 |
| Day3–5 | 未开始 | 小程序 → 分析 → 演示 |

---

## M0 · 产品与技术设计

**做了什么**

- 定位从「NL 记账 + 分类预算」收敛为 **AI 零基预算 Copilot**。
- 定死领域公理：**Budget Bucket（能不能花）≠ Account（从哪付）**。
- AI 只保留三项：解析消费、审批文案、月度分析；**规则算数字 / 定 status，模型只写文案**。
- 产出 `docs/` 八份设计，作为后续实现唯一依据。

**问题与决策**

- 初版设计偏「传统分类预算」，与控钱目标弱相关 → 重构为零基分仓 + 单笔审批，避免作品集变成记账壳。
- 担心 5 天做不完 Agent → 明确不做多工具链，Structured Output + Adapter 即可讲清工程亮点。

---

## Day1 · 后端地基（`backend/`）

**做了什么**

- 搭 FastAPI 包结构：`core` / `api/v1` / `llm`，预留 `services` 等给 Day2+。
- SQLite 按 ER 建全表；种子写入五仓、四账户、`demo-user`。
- 实现 `LLMProvider` + Ollama / DashScope / DeepSeek + factory（`LLM_PROVIDER` 切换）。
- 接通 `GET /v1/health`、`/v1/health/llm`、`/v1/meta/enums`；本地 uvicorn 验证通过。
- 本机 Ollama 健康检查曾成功返回 `reachable: true`。

**遇到的问题**

| 问题 | 处理 |
|------|------|
| Windows PowerShell 不支持 `&&` 串命令 | 改用 `;` 分步执行 |
| 控制台打印中文乱码（PowerShell / cmd） | 数据实为 UTF-8；用写文件/`repr` 核对，不以终端显示为准 |
| `pip install` 较慢，易被后台拉长 | 等 venv 装完再起服务，避免半装状态跑 uvicorn |
| 仓库尚无 commit 时写 message | 按「首次提交设计文档」草拟；实现与文档可分开提交 |
| Day1 范围容易膨胀 | 严格停在 health/enums/Adapter/建表，收入与审批留给 Day2 |

**验收时可现场复查**

```text
cd backend
.\.venv\Scripts\python -m uvicorn app.main:app --port 8000
# GET /v1/health
# GET /v1/health/llm
# GET /v1/meta/enums
```

---

## Day2 · 零基 + 解析审批 + 流水

**做了什么**

- 收入 CRUD + **分单位零基平衡校验**（差 1 分 → `ZERO_BASED_UNBALANCED`）；`GET /v1/buckets/snapshot`。
- 规则引擎定 `approve/warn/reject`（储蓄仓至少 warn）；LLM 只生成审批文案，失败回落模板。
- `parse-expense` / `approve-spend` / `parse-and-approve`；LLM 失败时 **heuristic 回退**（保证可测、可演示）。
- 支出流水 CRUD；服务端重算审批；`reject` 且无 override → `SPEND_REJECTED`；`llm_calls` 落库。
- 附带 `GET /v1/dashboard/summary`（给 Day3 用）。
- 单测：审批规则、黄金句 heuristic、零基/闭环 API、`llm_calls`（`pytest` **11 passed**）。

**遇到的问题**

| 问题 | 处理 |
|------|------|
| 黄金集若绑死真实 Ollama 会脆 | 单测走 heuristic；线上仍优先 LLM，失败再回退 |
| Windows 缺 `tzdata` 时 `ZoneInfo` 不稳 | requirements 增加 `tzdata` |
| 客户端可能篡改 `approval_status` | 入库时服务端按规则重算 status |
| 测试库与开发库串路径 | conftest 用临时 `DATABASE_PATH` + 清 settings 缓存 |

**验收复查**

```text
cd backend
.\.venv\Scripts\python -m pytest -q
# POST /v1/incomes（平衡/不平衡）
# POST /v1/ai/parse-and-approve
# POST /v1/transactions → GET /v1/buckets/snapshot
```

---

## 后续提醒（未做，勿当成已完成）

- Day3：Taro 小程序确认卡闭环  
- Day4：分仓页 + 月度分析  
- Day5：seed/reset、README、录屏、简历量化指标  

**不可破底线（设计已写死）**：零基平衡校验、仓/账户分离、审批 status 由规则决定、金额用分整数存储。
