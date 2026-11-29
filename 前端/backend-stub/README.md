# 联调参考后端（backend-stub）

这不是最终后端，只是一个**能跑通真实请求链路的 Flask 参考桩**。
它直接读取 `database/` 导入的 SQLite，让 Vue 前端从 mock 切到 live 时有东西可请求。
当前 curated 数据为 **120 个项目 / 10 个门类 / 34 个地区 / 144 张项目图**；
数据库严格按 V1.1 14 张表，运行图片在项目根目录 `media/`。

正式后端仍按 `frontend/docs/API-CONTRACT.md` 实现；本目录只用于：

- 理解前后端怎么连；
- 验证登录、Cookie、CSRF、分页、图片 URL；
- 前端切 live 时不被“后端还没写完”卡住。

## 1. 准备数据库

在项目根目录执行：

```bash
cd database
python scripts/import_seed.py --db ../backend-stub/instance/feiyi.db --reset --demo
```

`--demo` 会创建：

```text
sysadmin / admin01 / manager01 / user01
密码：123456
```

导入后数据库约 1.4MB；正式环境不要加 `--demo`。

正式联调时可以不加 `--demo`，但需要后端 CLI 自己创建管理员。

## 2. 启动参考后端

```bash
cd backend-stub
python -m pip install -r requirements.txt
python app.py
```

默认监听 `http://127.0.0.1:8000`。可用环境变量覆盖：

```bash
set FEIYI_DB=...       # Windows
export FEIYI_DB=...    # macOS/Linux
set PORT=8000
set SECRET_KEY=...
```

启动后先验证：

```bash
curl http://127.0.0.1:8000/api/healthz
```

应返回：

```json
{"code":"OK","message":"success","data":{"status":"ok","db":"ok","ai":"ok"}}
```

## 3. 前端切 live

新建 `frontend/.env.development.local`：

```bash
VITE_USE_MOCK=false
VITE_API_BASE_URL=/api
```

然后：

```bash
cd frontend
npm run dev
```

打开 `http://127.0.0.1:5173/login`，用 `admin01 / 123456` 登录。

Vite 会把 `/api` 和 `/media` 代理到 `127.0.0.1:8000`，所以不需要 CORS。

## 4. 用 curl 看懂 CSRF + 登录

CSRF 是联调最容易卡住的地方。流程是：

1. 先 GET `/api/csrf`，拿到 token，同时服务端在 Session Cookie 里记住它；
2. 后续 POST 带 Cookie + `X-CSRFToken`。

Windows Git Bash / macOS / Linux 示例：

```bash
# 1. 拿 token 和 Cookie
curl -c cookie.txt http://127.0.0.1:8000/api/csrf

# 2. 提取 token（如果没有 jq，就手动复制 data.csrf_token）
TOKEN=$(curl -s -b cookie.txt http://127.0.0.1:8000/api/csrf | python -c "import sys,json;print(json.load(sys.stdin)['data']['csrf_token'])")

# 3. 登录
curl -b cookie.txt -c cookie.txt \
  -H "Content-Type: application/json" \
  -H "X-CSRFToken: $TOKEN" \
  -d '{"username":"admin01","password":"123456"}' \
  http://127.0.0.1:8000/api/auth/login

# 4. 查看当前用户
curl -b cookie.txt http://127.0.0.1:8000/api/me

# 5. 项目列表
curl -b cookie.txt "http://127.0.0.1:8000/api/projects?scope=all&page=1&per_page=3"
```

调试期如果不想处理 CSRF，可以临时：

```bash
# 仅本地参考桩
set FEIYI_DISABLE_CSRF=1
python app.py
```

生产不要这样做。

## 5. 已实现 / 未实现

已实现（可以直接联调）：

- `GET /api/healthz`
- `GET /api/csrf`
- `POST /api/auth/login` / `POST /api/auth/register` / `POST /api/auth/logout` / `GET /api/me` / `POST /api/me`
  - 注册只允许 `user/manager`；传 `admin/sysadmin` 返回 403
- `GET /api/projects` / `GET /api/projects/:id`
- `POST /api/projects/:id/status`（submit/approve/reject/archive/restore）
- `GET /api/stats`
- `GET /api/taxonomy` / `GET /api/admin/taxonomy`
- `GET /api/admin/dashboard`
- `GET /api/admin/users`
- `GET /api/admin/certifications`
- `GET /api/admin/edit-requests`
- `GET /api/admin/ops` / `GET /api/admin/backup`
- `GET /api/ai/quota` / `POST /api/ai/chat` / `GET /api/admin/ai/logs` / `POST /api/admin/ai/rebuild`
- `GET /media/<path>`（直接读项目根目录 `media/`）

明确未实现（返回 501，不会假成功）：

- 新建/编辑项目的完整 multipart 写入
- 用户创建/编辑
- 认证审批、归档修改申请审批
- 分类创建/编辑/删除
- 正式 AI RAG、文件上传、真实运维指标

V1.1 14 表没有资源库、传承人、通知、media_file，因此参考桩也不提供这些端点。

这些按 `frontend/docs/API-CONTRACT.md` 在正式 Flask 后端实现即可。前端已经接好了对应 API 调用。

## 6. 常见联调问题

| 现象 | 原因 | 处理 |
|---|---|---|
| 前端仍是 mock 数据 | `.env.local` 被 `.env.development` 覆盖 | 用 `.env.development.local`，重启 `npm run dev` |
| 登录 400 CSRF | 没先 GET `/api/csrf`，或 Cookie 没带上 | 前端 `http.js` 会自动处理；curl 用 `-c/-b cookie.txt` |
| 登录 401 | 密码不对，或数据库不是 `--demo` 导入的 | 重新导入带 `--demo` 的 DB |
| 接口 404 | 前端请求 `/api/...`，后端没加前缀 | 参考桩已加；正式后端也统一 `/api` |
| 图片 404 | `/media/...` 没有映射 | 参考桩直接读项目根目录 `media/`；正式后端映射 `media_asset.path` |
| 401 后页面空白 | 后端返回了登录页 HTML 而不是 JSON | `/api/*` 未登录必须返回 401 JSON |
| 跨域 Cookie 不生效 | 前端 5173 直接请求 8000，没走代理 | 用 Vite 代理，或同源部署 |

## 7. 参考桩与正式后端的差距

- 参考桩用 Flask `session` + 手写 CSRF；正式建议 Flask-Login + Flask-WTF。
- 参考桩的 manager 权限只看 `project.owner_id`，没有完整认证关系校验。
- 参考桩没有事务锁/并发控制、审计完整性、限流、文件安全校验。
- 参考桩的 AI 是关键词 LIKE，不是 RAG。
- 参考桩没有完整的写接口；正式后端按契约补齐。

联调的目的是先让链路通，不是把参考桩当成品上线。