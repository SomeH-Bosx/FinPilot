# FinPilot 体验版内测部署（方案 A）

> 目标：Oracle 免费 VM + 自有域名 + DashScope + 微信登录 + 体验版内测  
> API 域名示例：`https://api.somehboxs.top`

---

## 0. 前置清单

| 项目 | 说明 |
|------|------|
| 微信小程序 | AppID `wxdcdf47044d50271a`（或换成你的） |
| AppSecret | 公众平台 → 开发 → 开发管理 → 开发设置 |
| 域名 | 建议 `somehboxs.top` + 子域 `api.somehboxs.top`（约 ¥10–30/年） |
| Oracle Cloud | Always Free ARM VM |
| DashScope | 已配置 API Key |

---

## 1. 购买域名并解析

1. 购买域名（如 `somehboxs.top`）
2. DNS 添加 **A 记录**：`api` → Oracle VM 公网 IP
3. 等待生效（通常几分钟到数小时）

---

## 2. Oracle Cloud 创建 VM

1. 注册 [Oracle Cloud Free Tier](https://www.oracle.com/cloud/free/)
2. 创建 **Compute → Instance**（Ubuntu 22.04，ARM Ampere 免费 shape）
3. 安全组 / Ingress 放行：**22、80、443**
4. SSH 登录服务器

```bash
sudo apt update && sudo apt install -y docker.io docker-compose-v2 git
sudo usermod -aG docker $USER
# 重新登录 shell
```

---

## 3. 部署后端

```bash
git clone <你的仓库> finpilot
cd finpilot/deploy
cp .env.production.example .env
nano .env   # 填入 DASHSCOPE_API_KEY、WECHAT_APP_SECRET、AUTH_SECRET
```

`.env` 必填项：

```env
APP_ENV=production
ENABLE_DEMO_APIS=false
LLM_PROVIDER=dashscope
DASHSCOPE_API_KEY=sk-...
WECHAT_APP_ID=wxdcdf47044d50271a
WECHAT_APP_SECRET=...
AUTH_SECRET=<openssl rand -hex 32>
```

启动：

```bash
docker compose up -d --build
docker compose logs -f api
```

验证：

```bash
curl https://api.somehboxs.top/v1/health
```

Caddy 会自动申请 Let's Encrypt 证书（需 DNS 已指向本机且 80/443 可达）。

---

## 4. 微信公众平台

1. **开发 → 开发管理 → 服务器域名**
   - request 合法域名：`https://api.somehboxs.top`
2. **开发 → 开发管理 → 开发设置**
   - 确认 AppID / AppSecret 与服务器 `.env` 一致
3. **管理 → 成员管理 → 体验成员**
   - 添加内测微信号

---

## 5. 构建并上传小程序

本地（生产构建）：

```powershell
cd miniapp
npm run build:weapp
```

确认 `miniapp/config/prod.ts` 中：

```ts
TARO_APP_API_BASE: '"https://api.somehboxs.top"'
```

微信开发者工具：

1. 打开 `miniapp/`
2. **上传**（版本号如 `0.6.0-exp`）
3. 公众平台 → **版本管理 → 体验版** → 选刚上传的版本

内测用户扫码即可打开；首次启动会自动 `wx.login` → 后端按 openid 创建独立用户。

---

## 6. 费用粗估

| 项目 | 内测成本 |
|------|----------|
| Oracle VM | ¥0 |
| 域名 | ¥10–30/年 |
| HTTPS | ¥0（Caddy + Let's Encrypt） |
| DashScope | 按量，5–10 人内测通常个位数/月 |

---

## 7. 常见问题

**小程序「登录失败」**  
- 检查 `WECHAT_APP_SECRET` 是否正确  
- AppID 必须与 `project.config.json` 一致  
- 体验版也需配置 request 合法域名  

**API 401**  
- 生产环境必须走 Bearer token；重新打开小程序触发登录  

**AI 解析慢/超时**  
- 已用 DashScope；可继续用「快速规则解析」作兜底  

**换域名**  
- 改 `deploy/Caddyfile`、`prod.ts`、公众平台合法域名三处保持一致  

---

## 8. 本地开发 vs 体验版

| 环境 | API | 登录 |
|------|-----|------|
| 本地 dev | `dev.ts` → `127.0.0.1` | 可继续 `X-User-Id: 1`（`APP_ENV=development`） |
| 体验版 | `prod.ts` → `https://api.somehboxs.top` | 必须微信登录 |
