# FinPilot 90 秒演示脚本

> 目标：面试官 / 评审可在约 90 秒内看懂「零基分仓 → 审批消费 → 流水 → 分析」。

## 准备（录屏前 1 分钟）

```powershell
# 终端 1
cd backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --port 8000

# 终端 2
cd miniapp
npm run dev:weapp
```

微信开发者工具打开 `miniapp/`，勾选不校验合法域名。

```powershell
curl.exe -X POST http://127.0.0.1:8000/v1/demo/seed -H "X-User-Id: 1"
```

---

## 口播稿（≈90s）

| 秒 | 画面 | 说什么 |
|----|------|--------|
| 0–10 | 首页 | 「FinPilot 是 AI **零基预算** Copilot。收入必须先分进预算仓，不是记完账再分类。」 |
| 10–25 | 预算仓 | 「五仓已 seed：吃喝/娱乐/购物/学习/储蓄。**仓管能不能花，账户只管从哪付**。」 |
| 25–50 | 记一笔 | 「输入『午饭沙县 18』，走解析→确认卡。审批条里的 **approve/warn/reject 是规则算的**，模型只写理由。」（可用「快速规则解析」保证稳定） |
| 50–65 | 流水 | 「流水同时打 **仓 + 账户** 双标签，支持筛选和编辑。」 |
| 65–90 | 分析 | 「月度分析：仓健康与审批统计是聚合数字；下面三结论是文案层。本地演示可用模板，云端可换 DashScope。」 |

---

## 录屏检查清单

- [ ] seed 后首页有仓剩余  
- [ ] 确认卡可见审批条  
- [ ] 流水有双标签  
- [ ] 分析有三结论  
- [ ] 口播强调「规则定 status，LLM 写文案」  

清空演示：

```powershell
curl.exe -X POST http://127.0.0.1:8000/v1/demo/reset -H "X-User-Id: 1"
```
