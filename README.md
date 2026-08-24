# FinPilot

**AI 零基预算 Copilot** — 微信小程序（Taro/React）+ FastAPI + SQLite。

收入先 100% 分入 Budget Bucket，消费经 NL 解析后由**规则引擎**审批仓额度；LLM 只做结构化解析与文案。账户（微信/支付宝等）≠ 预算仓。

---

## 领域公理（必读）

1. **Budget Bucket（能不能花）≠ Account（从哪付）**
2. **审批 status 由规则决定**；LLM 不得改写额度数字或 status
3. 金额以**分整数**存储；零基分仓差额 ≠ 0 拒绝入库
4. AI 能力边界仅三项：消费解析 / 审批文案 / 月度分析

---

## 快速开始

### 1. 后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# 按需编辑 LLM_PROVIDER / API Key / OLLAMA_MODEL
python -m uvicorn app.main:app --reload --port 8000
```

健康检查：

- http://127.0.0.1:8000/v1/health  
- http://127.0.0.1:8000/v1/health/llm  
- API 文档：http://127.0.0.1:8000/docs  

一键演示数据：

```powershell
curl.exe -X POST http://127.0.0.1:8000/v1/demo/seed -H "X-User-Id: 1"
curl.exe -X POST http://127.0.0.1:8000/v1/demo/reset -H "X-User-Id: 1"
```

（`ENABLE_DEMO_APIS=true` 时可用；production 默认应关闭。）

### 2. 小程序

```powershell
cd miniapp
npm install
npm run dev:weapp
```

用**微信开发者工具**打开目录 `miniapp/`（`miniprogramRoot` = `dist/`），勾选：

- 不校验合法域名、web-view、TLS 版本以及 HTTPS 证书  

前端默认请求 `http://127.0.0.1:8000`（见 `miniapp/config/dev.ts`）。

### 3. 本地 / 云端 LLM

编辑 `backend/.env`：

| Provider | 配置 |
|----------|------|
| **Ollama（默认本地）** | `LLM_PROVIDER=ollama`，`OLLAMA_MODEL=qwen3.5:2b`，无需 API Key |
| **通义 DashScope** | `LLM_PROVIDER=dashscope`，填 `DASHSCOPE_API_KEY` |
| **DeepSeek** | `LLM_PROVIDER=deepseek`，填 `DEEPSEEK_API_KEY` |

说明：微信小程序请求超时约 60s。本地小模型较慢时，解析会**规则兜底**，分析页默认用**模板文案**（数字仍规则聚合）。云端 Provider 更适合「真·LLM 文案」演示。

---

## 90 秒演示路径

详见 [`docs/demo-90s.md`](docs/demo-90s.md)。

摘要：

1. `POST /v1/demo/seed`  
2. 首页看仓剩余 → 记一笔（规则或 AI 解析）→ 确认卡看审批条  
3. 流水页看仓×账户双标签；可筛选/编辑  
4. 分析 Tab 看仓健康 + 三结论  

---

## 架构一览

```
miniapp (Taro)  --HTTP-->  FastAPI /v1
                              ├── incomes (零基校验)
                              ├── transactions + approval rules
                              ├── ai (parse / approve / parse-and-approve)
                              ├── analysis (聚合数字 + 文案)
                              ├── demo (seed / reset)
                              └── llm/* Provider Adapter
```

设计文档：`docs/`（PRD、流程、原型、ER、API、Schema、五日计划、简历亮点）。

---

## 测试

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q
```

---

## Limitations

- 非银行级账务；账户无真实余额同步  
- 单用户演示向（`X-User-Id: 1` / `demo-user`），未接微信正式登录  
- 审批建议与月度结论中的定性描述非审计结论  
- MVP 固定五仓；本地 Ollama 解析/分析以稳定演示为优先（规则/模板兜底）  

---

## 许可证

个人作品集项目；按需自行约定使用范围。
