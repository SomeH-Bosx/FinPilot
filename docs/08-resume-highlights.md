# FinPilot 项目亮点（面向秋招简历）

---

## 1. 一句话项目介绍（放项目标题下）

> 基于微信小程序 + FastAPI 的 **AI 零基预算 Copilot**：收入先 100% 分入 Budget Bucket，消费经 LLM 结构化解析并由规则引擎审批仓额度；账户（微信/支付宝等）与预算仓分离。通过 Provider Adapter 在 Ollama / 通义 / DeepSeek 间热切换。

---

## 2. 简历 Bullet（可直接粘贴，按岗位微调）

### 通用 / 全栈

- 独立设计并实现 FinPilot（Taro + FastAPI + SQLite）：**零基分仓 → NL 解析消费 → 仓额度审批 → 月度预算分析**闭环，支持 90 秒演示。
- 领域建模上拆分 **Budget Bucket（花钱权限）与 Account（支付通道）**，避免传统记账把「微信」当成预算分类。
- 设计三项 LLM Structured Output（消费解析 / 审批文案 / 月度分析）+ Pydantic 校验与重试；**审批结论由规则引擎决定，模型只生成理由**，防止幻觉改写额度。
- 采用 **「规则聚合算仓进度 + LLM 写分析」**；月度分析缓存并在收入/支出变更时失效。
- 实现 LLM Provider Adapter（Ollama Qwen / DashScope / DeepSeek），统一 `complete_structured` 接口；微信小程序 **wx.login + Bearer** 鉴权，储蓄仓**强制锁定**与可支配池审批。
- 金额以 **分整数** 存储，零基用分校验平衡；seed/reset 与黄金句子集保障演示稳定。

### 偏后端 / AI 应用

- 抽象 `LLMProvider` Protocol，隔离 Prompt、Schema、审批规则与业务服务。
- `llm_calls.purpose` 仅三类，体现 AI 能力边界清晰（解析 / 审批文案 / 月度分析）。
- 相对时间经 `reference_now` + 黄金集覆盖；审批规则表驱动单测（与模型无关）。

### 偏前端

- Taro 信息架构：首页仓剩余 / 预算仓分仓 / 流水（仓×账户双标签）/ 月度分析。
- 核心交互：**NL → 确认卡（含审批条）→ 入库**；reject 需 override；失败降级手工表单仍走规则审批。

---

## 3. 面试官可能追问 · 标准答法

| 追问 | 答法要点 |
|------|----------|
| 为什么不是又一个 AI 记账？ | 记账是入口；产品内核是零基分仓与单笔审批；账户不参与能不能花。 |
| 为什么审批还要 LLM？ | status 规则算；LLM 只解释「为什么 warn/reject」，提升可解释性；LLM 挂了模板兜底。 |
| 为什么不用 Agent？ | 三任务均单次 Structured Output 即可；更稳、更省、更好测。 |
| 如何防幻觉？ | 仓数字只读聚合；审批 status 代码锁定；确认卡人工兜底；零基分比较。 |
| 为什么 SQLite？ | 个人场景零运维；作品集聚焦领域模型与 AI 边界；可迁 Postgres。 |

---

## 4. 技术关键词（ATS / 筛选）

`微信小程序` `Taro` `React` `FastAPI` `SQLite` `Pydantic`  
`零基预算` `Budget Bucket` `LLM` `Structured Output` `JSON Schema`  
`Ollama` `Qwen` `DashScope` `DeepSeek` `Provider Adapter` `规则引擎`

---

## 5. 作品集展示结构建议

1. **封面**：问题（记了账仍超支）→ 方案（零基分仓 + 审批）→ 领域一图（Bucket ≠ Account）  
2. **Demo 录屏**：90 秒（分仓 → 消费审批 → 流水双标签 → 月度分析）  
3. **工程亮点**：审批规则 vs LLM 职责、三 Schema、ER  
4. **指标**：黄金集准确率、审批规则单测、Provider 切换  
5. **反思**：无真实账户余额、无仓间调拨；Next 可演进调拨与 RAG

---

## 6. 差异化卖点（相对同质「ChatGPT 套壳记账」）

| 同质项目常见问题 | FinPilot 对策 |
|------------------|---------------|
| 只会记流水 | 收入必须分仓才能健康消费 |
| 分类=支付方式 | Bucket / Account 分离 |
| 模型直接说「能花」 | 规则定 status，模型写 reason |
| 画像编占比 | 分析页数字与文案分离 |
| AI 能力无边界 | 文档写死仅三项 AI |

---

## 7. 诚实边界（面试加分）

README Limitations 写明：

- 非银行级账务；账户无真实余额同步  
- 单用户演示向（已接微信登录；开发可 `ALLOW_DEV_USER` 跳过）  
- 审批建议与月度结论中的定性描述非审计结论  
- MVP 固定五仓，交通等映射到约定仓  

---

## 8. 量化指标（Day5 实测）

| 指标 | 数值 |
|------|------|
| 黄金集条数 | 30 |
| 审批规则单测 | 5 |
| 后端 pytest（含 demo/分析） | 18+ passed |
| 演示脚本时长 | ≈90 s（见 `docs/demo-90s.md`） |
| 本地 Ollama 解析 | 常 >30s；微信 60s 上限下以规则兜底保演示 |
