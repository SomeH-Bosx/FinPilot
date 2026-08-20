# FinPilot —— Phase 1 设计文档索引

> AI Zero-Based Budget Copilot · 秋招全栈作品集项目  
> 阶段约束：**本阶段不写业务代码**，仅完成产品与技术设计。

| # | 文档 | 说明 |
|---|------|------|
| 1 | [01-PRD.md](./01-PRD.md) | 产品需求文档 |
| 2 | [02-user-flows.md](./02-user-flows.md) | 用户流程 |
| 3 | [03-page-prototypes.md](./03-page-prototypes.md) | 页面原型（线框） |
| 4 | [04-database-er.md](./04-database-er.md) | 数据库 ER 图 |
| 5 | [05-fastapi-api.md](./05-fastapi-api.md) | FastAPI API 设计 |
| 6 | [06-structured-output-schemas.md](./06-structured-output-schemas.md) | LLM Structured Output JSON Schema |
| 7 | [07-5-day-plan.md](./07-5-day-plan.md) | 五天开发计划 |
| 8 | [08-resume-highlights.md](./08-resume-highlights.md) | 秋招简历亮点 |

## 技术栈（固定）

| 层 | 选型 |
|----|------|
| 客户端 | React + Taro（微信小程序） |
| 后端 | FastAPI |
| 存储 | SQLite |
| 开发 LLM | Ollama · Qwen2.5 7B |
| 演示 LLM | DashScope · Qwen Turbo |
| 可切换 | Provider Adapter · DeepSeek |

## 一句话定位

收入先分仓（Budget Bucket），消费再审批；账户只记钱从哪出去。AI 只做三件事：自然语言解析消费、消费预算审批、月度预算分析。

## 领域公理（全文档共用）

| 概念 | 是什么 | 不是什么 |
|------|--------|----------|
| **Budget Bucket** | 预算仓：花钱的权限信封 | 不是微信/支付宝等支付工具 |
| **Account** | 实际账户：钱的存放与支付通道 | 不是预算分类 |
| **零基** | 每笔收入 100% 划入各仓后才可花 | 不是「月底看还剩多少」的事后记账 |
