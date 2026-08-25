# FinPilot 开发日志

> 用途：项目验收时快速回顾过程与踩坑。只记关键节点，不写流水账。

---

## 阶段总览

| 阶段 | 状态 | 摘要 |
|------|------|------|
| M0 设计 | 完成 | 零基预算 PRD / 流程 / 原型 / ER / API / Schema / 五日计划 |
| Day1 地基 | 完成 | FastAPI + SQLite + LLM Adapter + health/enums |
| Day2 核心 | 完成 | 零基收入、解析+规则审批、流水 CRUD、单测 |
| Day3 小程序 | 完成 | Taro TabBar + 首页/流水 + NL 确认卡闭环 |
| Day4 分仓+分析 | 完成 | 零基分仓 UI、月度分析 API + 分析页三结论 |
| Day5 演示 | 完成 | seed/reset、根 README、90s 脚本、简历量化 |
| Post-Day5 增强 | 完成 | 动态仓 CRUD、分仓百分比/可改、分析看板与推荐 |
| 微信登录 + 移动 UX | 完成 | wx.login Bearer、Tab 刷新/自定义导航、真机联调路径 |
| 消费时间解析 | 完成 | 规则解析 occurred_at；无日期词用记录时刻；确认页可改 |
| 体验版部署 | 暂缓 | `deploy/` 与文档已就绪；域名/云服务器暂不购买 |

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

**遇到的问题**

| 问题 | 处理 |
|------|------|
| Windows PowerShell 不支持 `&&` | 改用 `;` 分步执行 |
| 控制台中文乱码 | 数据 UTF-8 正常；不以终端显示为准 |
| Day1 范围膨胀 | 严格停在 health/enums/Adapter/建表 |

---

## Day2 · 零基 + 解析审批 + 流水

**做了什么**

- 收入 CRUD + 分单位零基平衡校验；`GET /v1/buckets/snapshot`。
- 规则引擎定审批 status；LLM 写文案；heuristic 回退。
- `parse-expense` / `approve-spend` / `parse-and-approve`；transactions CRUD；`llm_calls` 落库。
- `pytest` 11 passed。

**遇到的问题**

| 问题 | 处理 |
|------|------|
| 黄金集绑 Ollama 会脆 | 单测走 heuristic |
| Windows 缺 tzdata | requirements 增加 `tzdata` |
| 客户端篡改 approval_status | 入库服务端重算 |

---

## Day3 · Taro 小程序（`miniapp/`）

**做了什么**

- 初始化 Taro 3.6 + React；TabBar：**首页 / 预算仓 / 流水 / 分析**。
- `services/api.ts` 封装请求，统一 `X-User-Id: 1`；`TARO_APP_API_BASE` 指向 `http://127.0.0.1:8000`。
- **首页**：拉 `/v1/dashboard/summary`，展示各仓剩余、最近 3 笔、一键进入记账。
- **`pages/spend/nl`**：`parse-and-approve` → 确认卡（仓/账户 Picker + `ApprovalBanner`）→ `POST /transactions`；reject 支持 override 勾选。
- **流水页**：按日分组列表，`TxListItem` 双标签（仓·账户）；长按删除。
- **预算仓页**：展示当月 snapshot（分仓表单留 Day4）；**分析页**占位。
- 组件：`BucketProgress`、`ApprovalBanner`、`TxListItem`。
- `npm run build:weapp` 编译通过。

**遇到的问题**

| 问题 | 处理 |
|------|------|
| tabBar 必须有图标 | `scripts/gen_tab_icons.py` 生成占位 PNG |
| 微信域名校验 | `project.config.json` 设 `urlCheck: false`（开发） |
| 解析失败 / 需澄清 | 降级手工表单 + `approve-spend?skip_llm=true` |
| 首次无收入数据 | 首页提示去预算仓；需先 POST incomes 或等 Day5 seed |

**验收复查**

```text
# 终端1
cd backend && .\.venv\Scripts\python -m uvicorn app.main:app --port 8000

# 终端2
cd miniapp && npm run dev:weapp
# 微信开发者工具打开 miniapp/dist，勾选不校验合法域名
# 演示：首页 → 记一笔 → 确认 → 流水可见
```

---

## Day4 · 零基分仓 + 月度分析

**做了什么**

- **后端**：`aggregation.py` 聚合当月仓健康、审批统计、支出结构；`analysis.py` 读 `analysis_cache`，LLM 写三结论，失败回退模板文案。
- API：`GET /v1/analysis/monthly`（`refresh` / `skip_llm`）、`POST /v1/analysis/refresh`；收入/流水变更时失效缓存。
- Schema：`MONTHLY_BUDGET_ANALYSIS_SCHEMA`；`pytest` 14 passed（含空态、模板分析）。
- **小程序**：`pages/income/allocate` 零基分仓表单（差额≠0 禁用保存，`POST /v1/incomes`）。
- **预算仓 Tab**：展示 snapshot +「登记收入并分仓」入口。
- **分析 Tab**：仓进度、审批统计、LLM 三结论卡片；无收入空态；刷新按钮。
- 首页无收入时引导跳转分仓页；`npm run build:weapp` 通过。

**遇到的问题**

| 问题 | 处理 |
|------|------|
| 分析数字不能交给 LLM | 聚合全在 `aggregation`；LLM 只填 narrative 字段 |
| 无收入月份分析无意义 | `empty_state: no_income` + 前端引导分仓 |
| LLM 慢或不可用 | `skip_llm` + 模板三结论回退 |

**验收复查**

```text
# 终端1
cd backend && .\.venv\Scripts\python -m uvicorn app.main:app --port 8000

# 终端2
cd miniapp && npm run dev:weapp
# 微信开发者工具打开 miniapp/，勾选不校验合法域名
# 演示：预算仓 → 登记收入并分仓 → 记一笔 → 分析 Tab 刷新看三结论
```

---

## Day5 · 演示就绪

**做了什么**

- API：`POST /v1/demo/seed`、`POST /v1/demo/reset`（`ENABLE_DEMO_APIS` 门禁）；seed 含当月零基分仓 + approve/warn/override 样例流水，并预热分析缓存。
- 根目录 `README.md`：公理、克隆即跑、Provider 切换、Limitations。
- `docs/demo-90s.md` 口播稿；`docs/08-resume-highlights.md` 填实量化；`backend/Dockerfile` 可选。
- 联调加固（跨 Day）：Ollama 超时/规则兜底、分析页模板秒开、流水筛选编辑、黄金集 30。

**遇到的问题**

| 问题 | 处理 |
|------|------|
| 微信 request ≈60s 上限 | 本地解析/分析默认规则或模板；云端再走 LLM |
| 分析页缓存失效后卡死 | Ollama 下强制模板文案；前端 `skip_llm` |

**验收复查**

```text
curl.exe -X POST http://127.0.0.1:8000/v1/demo/seed -H "X-User-Id: 1"
# 小程序：首页仓剩余 → 记一笔 → 流水双标签 → 分析三结论
# 按 docs/demo-90s.md 录屏（需自行完成录屏文件）
```

---

## Post-Day5 · 分析增强 / 分仓 CRUD / UI

**做了什么**

- 动态预算仓：`GET/POST/PATCH/DELETE /v1/buckets`；系统仓可改名不可删；自定义仓可增删停用；enums/启发式/LLM 动态注入活跃仓。
- 分仓页：加载当月收入进入编辑（`PUT /incomes/{id}`）；金额 / 百分比双模式；分析页「按推荐去改分仓」。
- 分析：按消费占比生成 `recommended_allocations`（合计 100%，储蓄保护下限）；数据看板（KPI / 仓占比 / 审批 / Top）；可执行建议带占比数字。
- UI：首页最近 3 笔可点进编辑；预算仓「管理仓种类」页；主按钮统一为 View。

**验收复查**

```text
# 仓 CRUD
curl.exe -X POST http://127.0.0.1:8000/v1/buckets -H "Content-Type: application/json" -H "X-User-Id: 1" -d "{\"name_zh\":\"交通\"}"
# 分析推荐
curl.exe "http://127.0.0.1:8000/v1/analysis/monthly?month=2026-08&refresh=true&skip_llm=true" -H "X-User-Id: 1"
# 小程序：预算仓→管理 / 分仓百分比 / 分析看板 / 首页点最近流水
```

---

## 微信登录 + 移动端 UX + 部署文档

**做了什么**

- **微信登录（后端）**：`POST /v1/auth/wechat`（code → openid → user）；HMAC Bearer token（`auth_token.py`）；生产 `APP_ENV=production` 强制鉴权，开发仍可用 `X-User-Id`。
- **微信登录（小程序）**：`ensureLogin()` + `LoginGate`；默认 `TARO_APP_ALLOW_DEV_USER=false` 禁止 X-User-Id 静默 bypass；后端配 AppSecret 后拒绝无 Bearer 请求。
- **储蓄强制锁定**：`savings_pool.py` — 可支配=收入−储蓄；`收入−总支出<储蓄分仓` 判定动用储蓄；非储蓄审批 `min(仓剩余, 可支配剩余)`。
- **移动端 UX**：首页记一笔后「最近 3 笔」刷新（`useTabRefresh` + `emitDataChanged`）；AI 解析失败补 merchant/note 手工字段；全局字号缩小；Tab 页下拉刷新；分析页 donut/KPI 动画；流水显示 HH:mm；首页布局调整。
- **Tab 图标 / 导航**：`gen_tab_icons.py` 从 `picture/` 生成真实图标（不再覆盖为色块）；`predev:weapp` 触发；`AppNavBar` + `TabPage` 自定义顶栏。
- **部署资产**：`deploy/`（Docker Compose + Caddy + `.env.production.example`）；`docs/deploy-experience.md`（Oracle / 腾讯云香港路径、体验版清单）；`prod.ts` → `https://api.somehboxs.top`。
- **决策**：Oracle 注册需国外/双币卡验证 → 暂放弃购买域名与上云；本地 + 局域网真机调试继续。

**遇到的问题**

| 问题 | 处理 |
|------|------|
| 真机未触发登录 | api.ts 无 token 时降级 X-User-Id → 默认 REQUIRE_LOGIN + LoginGate |
| dev.ts URL 空格 | 导致小程序请求失败而浏览器正常 |
| Tab 图标变 40×40 色块 | `prebuild` 误跑占位脚本 → 改 `predev:weapp` + 保护已有图标 |
| Oracle 绑卡失败 | 无国外卡 → 部署暂缓；文档保留腾讯云香港备选 |
| TS 6 报红 tsconfig | monorepo 根无 `node_modules/typescript` → `.vscode/settings.json` 指 `miniapp/` |

**验收复查**

```text
cd backend && pytest -q                                    # 32 passed
# 真机登录：backend/.env 填 WECHAT_APP_SECRET → 真机调试先见 LoginGate → 成功后进首页
# 模拟器免登录：dev.ts 设 TARO_APP_ALLOW_DEV_USER: "true"
```

---

## 消费时间解析（NL 记一笔）

**做了什么**

- **规则引擎** `time_resolve.py`：从自然语言解析 `occurred_at`；相对日期（昨天/前天/今天）、餐次（早饭 08:00 / 午饭 12:00 / 晚饭 19:00 / 夜宵 22:00）、时段词（早上/下午/晚上等）；**无日期/餐次/时段信号 → 使用 `reference_now`（当前记录时刻）**；规则结果覆盖 LLM 返回的时间。
- **API**：`parse-expense` / `parse-and-approve` 接收客户端 `reference_now`（ISO 本地时间）。
- **小程序**：确认页展示并可编辑消费日期/时间（Picker + 快捷餐次）；手工记账修复 `toISOString()` 时区问题；`parseAndApprove` 附带 `clientReferenceNow()`。
- **测试**：`test_time_resolve.py` 10 例 + 黄金集 `occurred_at` 断言；`conftest` 清空微信 env 避免本地 `.env` 导致 401。

**规则要点**

| 输入示例 | 结果 |
|----------|------|
| 昨天晚饭火锅 128 | 昨天 19:00 |
| 晚饭火锅 128 | 今天 19:00 |
| 咖啡 32 | **记录时刻**（非当前整点） |
| 今天午饭 | 今天 12:00 |
| 今天咖啡 | **记录时刻**（「今天」 alone 不强制餐次时间） |

**验收复查**

```text
cd backend && pytest -q                                    # 45 passed
# 小程序：记一笔 →「昨天晚饭火锅 128」确认页应为昨天 19:00
# 「咖啡 32」应为打开页面时的记录时间；可手动改日期/时间后提交
```

---

## 后续提醒（可选）

- 自行录制 2–3 分钟演示视频并挂到作品集  
- 体验版上云（域名 + 香港轻量 / Oracle）— **当前暂缓**  
- 收入多笔编辑、账户真实余额

**不可破底线**：零基平衡校验、仓/账户分离、审批 status 由规则决定、金额用分整数存储。
