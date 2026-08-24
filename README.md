# FinPilot

**AI 零基预算 Copilot** — 微信小程序（Taro/React）+ FastAPI + SQLite。

收入先 100% 分入 Budget Bucket，消费经 NL 解析后由**规则引擎**审批仓额度；LLM 只做结构化解析与文案。**预算仓（能不能花）≠ 支付账户（从哪付）**。领域规则与设计详见 [`docs/`](docs/)。

---

## 快速开始

### 1. 后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python -m uvicorn app.main:app --reload --port 8000
```

API 文档与健康检查：http://127.0.0.1:8000/docs

### 2. 小程序

```powershell
cd miniapp
npm install
npm run dev:weapp
```

用微信开发者工具打开 `miniapp/`（`miniprogramRoot` = `dist/`）；本地开发勾选「不校验合法域名」。前端默认请求 `http://127.0.0.1:8000`（`miniapp/config/dev.ts`）。

### 3. LLM（可选）

编辑 `backend/.env`：

| Provider | 配置 |
|----------|------|
| **Ollama（默认本地）** | `LLM_PROVIDER=ollama`，`OLLAMA_MODEL=qwen3.5:2b` |
| **通义 DashScope** | `LLM_PROVIDER=dashscope`，填 `DASHSCOPE_API_KEY` |
| **DeepSeek** | `LLM_PROVIDER=deepseek`，填 `DEEPSEEK_API_KEY` |

---

## 演示

90 秒演示脚本（含 seed 与口播）：[`docs/demo-90s.md`](docs/demo-90s.md)

---

## 架构

```
miniapp (Taro)  --HTTP-->  FastAPI /v1
                              ├── incomes (零基校验)
                              ├── transactions + approval rules
                              ├── ai (parse / approve)
                              ├── analysis (聚合 + 文案)
                              ├── buckets (预算仓 CRUD)
                              └── llm/* Provider Adapter
```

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
- 单用户演示向（`X-User-Id: 1`），未接微信正式登录
- 支持自定义预算仓；系统储蓄仓不可删除
- 审批建议与月度结论中的定性描述非审计结论

---

## 许可证

© 2026 [Bosx HUO](https://github.com/SomeH-Bosx)（[@SomeH-Bosx](https://github.com/SomeH-Bosx)）。保留所有权利。

本项目为个人作品集，未经授权请勿用于商业用途或再分发。
