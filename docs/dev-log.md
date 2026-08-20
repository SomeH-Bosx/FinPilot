# FinPilot 开发日志

> 用途：项目验收时快速回顾过程与踩坑。只记关键节点，不写流水账。

---

## 阶段总览

| 阶段 | 状态 | 摘要 |
|------|------|------|
| M0 设计 | 完成 | 零基预算 PRD / 流程 / 原型 / ER / API / Schema / 五日计划 |
| Day1 地基 | 完成 | FastAPI + SQLite + LLM Adapter + health/enums |
| Day2–5 | 未开始 | 零基/审批/流水 → 小程序 → 分析 → 演示 |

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

## 后续提醒（未做，勿当成已完成）

- Day2：零基收入 API、解析+规则审批、流水 CRUD、黄金集单测  
- Day3：Taro 小程序确认卡闭环  
- Day4：分仓页 + 月度分析  
- Day5：seed/reset、README、录屏、简历量化指标  

**不可破底线（设计已写死）**：零基平衡校验、仓/账户分离、审批 status 由规则决定、金额用分整数存储。
