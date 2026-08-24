# FinPilot 本地 Docker 指南

> 无需域名、无需 Caddy。API 暴露 `localhost:8000`，供本机或局域网小程序联调。

---

## 0. 前置

| 项目 | 要求 |
|------|------|
| Docker Desktop | [下载](https://www.docker.com/products/docker-desktop/)，Windows 安装后重启 |
| Ollama（可选） | 宿主机运行，供 AI 解析；不用 AI 可跳过 |
| 小程序 | `miniapp/config/dev.ts` 指向 API；真机登录需后端 `WECHAT_APP_SECRET` |

**微信登录（真机）**：`deploy/.env` 或 `backend/.env` 填入 AppSecret；小程序 `TARO_APP_ALLOW_DEV_USER: "false"`（默认）。模拟器可设 `"true"` 跳过。

---

## 1. 准备环境文件

```powershell
cd deploy
copy .env.local.example .env
```

按需编辑 `.env`（默认 development + demo API + Ollama 即可）。

---

## 2. 构建并启动

```powershell
cd deploy
docker compose -f docker-compose.local.yml up -d --build
```

首次会拉 Python 镜像并构建，约 1–3 分钟。

---

## 3. 验证

```powershell
curl http://127.0.0.1:8000/v1/health
curl http://127.0.0.1:8000/v1/health/llm
```

浏览器打开：http://127.0.0.1:8000/docs

Seed 演示数据：

```powershell
curl.exe -X POST http://127.0.0.1:8000/v1/demo/seed -H "X-User-Id: 1"
```

---

## 4. 接小程序

**本机模拟器**

`miniapp/config/dev.ts` 保持：

```ts
TARO_APP_API_BASE: '"http://127.0.0.1:8000"',
```

```powershell
cd miniapp
npm run dev:weapp
```

微信开发者工具打开 `miniapp/`，勾选「不校验合法域名」。

**局域网真机**

1. `ipconfig` 查 WLAN IPv4（如 `192.168.1.13`）
2. `dev.ts` 改为 `"http://192.168.1.13:8000"`（勿 commit）
3. 重启 `npm run dev:weapp`
4. 真机调试；手机浏览器先测 `http://192.168.1.13:8000/v1/health`

---

## 5. Ollama 说明

容器内通过 `host.docker.internal:11434` 访问**宿主机** Ollama：

```powershell
# 宿主机另开终端
ollama serve
ollama pull qwen3.5:2b
```

若不用 Ollama，解析/分析会走规则与模板回退，功能仍可用。

改用 DashScope：在 `.env` 设 `LLM_PROVIDER=dashscope` 并填 `DASHSCOPE_API_KEY`，然后：

```powershell
docker compose -f docker-compose.local.yml up -d
```

---

## 6. 常用命令

```powershell
# 查看日志
docker compose -f docker-compose.local.yml logs -f api

# 停止
docker compose -f docker-compose.local.yml down

# 停止并清空数据库卷（慎用）
docker compose -f docker-compose.local.yml down -v

# 重建镜像（改代码后）
docker compose -f docker-compose.local.yml up -d --build
```

---

## 7. 与 uvicorn 本地运行的区别

| | `uvicorn` 直接跑 | Docker 本地 |
|--|------------------|-------------|
| 环境隔离 | 用本机 venv | 容器内 Python 3.11 |
| 数据 | `backend/data/` | Docker 卷 `finpilot-data` |
| 改代码 | `--reload` 即时 | 需 `--build` 重建 |
| 适用 | 日常开发 | 验证部署镜像、演示「容器即跑」 |

开发迭代仍推荐 `uvicorn --reload`；Docker 用于验证打包与环境一致性。

---

## 8. 常见问题

**`port 8000 already in use`**  
本机 uvicorn 占用了 8000。停掉 uvicorn，或改 `docker-compose.local.yml` 为 `"8001:8000"` 并同步改 `dev.ts`。

**`connection refused` 访问 Ollama**  
确认宿主机 Ollama 在跑；Windows Docker Desktop 需 `extra_hosts: host.docker.internal`（已配置）。

**小程序 401**  
本地 `APP_ENV=development` 且未登录时应用 `X-User-Id: 1`；若 `.env` 误设 `production` 会强制 Bearer。

**构建失败 `Dockerfile`**  
确保 `backend/Dockerfile` 为纯 Dockerfile，不含 Markdown 代码块。

---

## 9. 与线上部署的关系

| 文件 | 用途 |
|------|------|
| `docker-compose.local.yml` | 本地，仅 API + 8000 |
| `docker-compose.yml` + Caddy | 上线，需域名 `api.xxx.top` |

本地 Docker **不能**替代微信小程序体验版的 HTTPS 合法域名；体验版上云见 [`deploy-experience.md`](deploy-experience.md)（当前项目暂缓）。
