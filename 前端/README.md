# 非遗数字化管理平台 · 联调与运行指南

本文回答一个问题：**前端和后端到底怎么连起来。**

先记住一句话：

> 前端只访问 `http://127.0.0.1:5173`；Vite 把 `/api` 和 `/media` 代理到
> `http://127.0.0.1:8000` 的 Flask。页面代码不直连后端，所以不需要 CORS。

## 1. 目录与职责

| 目录 | 用途 | 是否上线 |
|---|---|---|
| `frontend/` | Vue 3 + Vite + Element Plus + Pinia + Vue Router 前端 | 是 |
| `media/` | 运行使用的 144 张项目图 | 是 |
| `database/` | schema、curated 种子数据、SQLite 导入/筛选脚本 | 是（数据） |
| `backend-stub/` | Flask 联调参考后端，读 SQLite，先跑通链路 | 否（正式后端另写） |
| `prototype-element/` | 旧静态原型：设计稿、完整数据源；全量图片已归档 | 否 |
| `data-pipeline/` | `normalized/` 数据 + 抓取/清洗脚本；原始缓存已归档 | 否 |
| `非遗数字化管理系统分析与设计报告.docx` | 需求与设计报告 | 参考 |

**推荐项目结构**（以 `frontend/docs/API-CONTRACT.md` 与 `database/schema.sql` 为准）：

```text
前端模板/
├─ frontend/                      # 上线前端
│  ├─ src/
│  │  ├─ api/                     # Axios 封装 + 按接口文档拆分的模块
│  │  ├─ components/              # 公共头尾、侧栏/顶栏、状态标签、分页
│  │  ├─ layouts/                 # Public / Auth / Admin
│  │  ├─ router/                  # 路由 + 角色守卫
│  │  ├─ stores/                  # auth
│  │  ├─ styles/                  # 设计令牌与基础样式
│  │  ├─ utils/                   # 枚举、格式化、文本清洗
│  │  ├─ views/public/            # 首页、项目库、详情、AI、登录、注册、帮助、协议
│  │  ├─ views/admin/             # 工作台、项目、审核、归档、认证、用户、分类、AI、运维、个人
│  │  ├─ views/error/             # 403 / 404
│  │  └─ mock/                    # 开发期 mock 路由（生产不加载）
│  ├─ mock/                       # curated 离线数据（约 0.4MB）
│  ├─ docs/API-CONTRACT.md        # 前后端 JSON 契约（V1.1 适配）
│  ├─ public/                     # favicon / robots.txt
│  ├─ index.html
│  ├─ vite.config.js              # /api、/media 代理；mock 数据插件
│  ├─ package.json
│  └─ .env.example / .env.development / .env.production
├─ media/                         # 144 张项目图（media/project）
├─ database/
│  ├─ schema.sql                  # V1.1 14 张表
│  ├─ seed/                       # 120 项目 / 10 门类 / 34 地区 / 144 图 + curation-report.json
│  ├─ scripts/                    # import_seed.py / curate_seed.py / export_media.py
│  ├─ media/README.md
│  └─ README.md
├─ backend-stub/                  # Flask 参考后端（非生产）
│  ├─ app.py
│  ├─ requirements.txt
│  ├─ instance/feiyi.db           # 本地生成，gitignore
│  └─ README.md
├─ prototype-element/             # 旧原型（仅参考，不部署；图片已归档）
├─ data-pipeline/                 # normalized/ + 抓取清洗脚本（原始缓存已归档）
├─ README.md                      # 本文件：联调与运行指南
└─ 非遗数字化管理系统分析与设计报告.docx
```

> 全量 511 张图片与 `data-pipeline` 原始/缓存文件已移到项目外
> `C:/Users/StackFF/Desktop/PythonProject/_archive_feiyi_2026-11-27/`，不属于运行路径。

正式后端同学需要看：

- `frontend/docs/API-CONTRACT.md`：接口路径、字段、错误码、CSRF、分页、权限；
- `database/README.md`：schema、数据映射、图片放置；
- `backend-stub/app.py`：一个可运行的行为参考。

## 2. 联调原理

### 2.1 两个进程

```text
┌─────────────────────┐        /api/*         ┌──────────────────────┐
│  Vue dev server     │ ────────────────────> │  Flask / backend     │
│  127.0.0.1:5173     │   Vite proxy 转发      │  127.0.0.1:8000      │
│                     │ <──────────────────── │                      │
│  dist / 页面 / JS   │   JSON / 图片          │  SQLite / media      │
└─────────────────────┘                       └──────────────────────┘
```

浏览器看到的所有请求都是同源 `5173`：

```text
http://127.0.0.1:5173/api/projects
http://127.0.0.1:5173/media/project/m0001.jpg
```

Vite 在 `frontend/vite.config.js` 里把这两个前缀代理到 `8000`。好处：

- 不需要 CORS；
- Cookie 会正常带上；
- CSRF 校验不会因为跨域丢 Cookie；
- 生产环境也可以同源部署，前端和接口在同一个域名下。

### 2.2 一次登录发生了什么

```text
1. 浏览器打开 /login
2. 用户点登录
3. Axios 先 GET /api/csrf
   -> Flask 生成 token，写入 Session Cookie
   -> 返回 {csrf_token}
4. Axios POST /api/auth/login
   -> 带 Cookie + X-CSRFToken
   -> Flask 校验 CSRF，校验密码哈希
   -> 写入 Session（user_id）
   -> 返回 {user, redirect}
5. 前端根据 redirect 跳到 /admin/dashboard
6. 后续请求自动带 Cookie
7. 后端用 Session 判断当前用户和角色
```

所以：

- **Cookie 不是前端手工存的**，由后端 `Set-Cookie`；
- **CSRF token 不是页面里手写的**，由 `src/api/http.js` 自动获取并加到 POST；
- 前端 `sessionStorage` 只在 mock 模式下用，live 模式不用。

### 2.3 为什么登录前控制台会有一次 401

应用启动时会请求 `GET /api/me` 恢复登录态。没登录时后端返回 401 JSON，这是正常的。
前端会吞掉这个 401，不会弹错误；只有页面需要登录时才跳登录页。

关键约定：**`/api/*` 未登录必须返回 401 JSON，不能 302 到登录页。**
如果返回 HTML 登录页，Axios 会解析失败，页面会看起来“什么都没发生”。

### 2.4 图片怎么走

数据库里的 `media_asset.path` 是：

```text
assets/media/project/m0001.jpg
```

后端返回给前端时映射为：

```text
/media/project/m0001.jpg
```

开发期 Vite 的 `/media` 代理到 Flask；参考桩直接读
`media/`（144 张项目图）。正式后端可以：

- 复制 `database/scripts/export_media.py` 导出的 144 张项目图到 `static/media/`；
- 或由 Nginx 直接服务 `/media/`。

## 3. 环境准备

需要：

- Python 3.9+（项目实测 3.12）
- Node.js 18+（项目实测 24）
- Git Bash / PowerShell / macOS 终端均可

安装前端依赖：

```bash
cd frontend
npm install
```

安装参考后端依赖：

```bash
cd backend-stub
python -m pip install -r requirements.txt
```

## 3.1 怎么确认当前环境

前端控制台输入：

```js
FEIYI_ENV
```

会看到：

```json
{ "mode": "development", "dev": true, "prod": false, "mock": true, "dataSource": "mock", "apiBaseURL": "/api" }
```

也可以看开发环境页脚（仅开发环境显示）：

```text
环境：development · mock · API：/api
```

或者看 DevTools Network：

- 请求 `/mock/projects.json`、`/mock-media/...` → **mock**
- 请求 `/api/projects`、`/media/...` → **live**
- 请求直接到 `127.0.0.1:8000` → 没走 Vite 代理

Vite 环境文件优先级：

```text
.env.development.local  >  .env.development  >  .env.local  >  .env
```

当前默认：

- `npm run dev` → development + **mock**（`.env.development` 的 `VITE_USE_MOCK=true`）
- `npm run build` / `preview` → production + **live**（`.env.production` 的 `VITE_USE_MOCK=false`）

开发期切 live：

```bash
cd frontend
printf 'VITE_USE_MOCK=false
VITE_API_BASE_URL=/api
' > .env.development.local
npm run dev
```

临时命令行覆盖也可以：

```bash
VITE_USE_MOCK=false npm run dev
```

## 4. 详细联调步骤

### 第 1 步：准备数据库

项目里已经有一份 curated demo 库：

```text
backend-stub/instance/feiyi.db
```

如果要重新生成：

```bash
cd database
python scripts/import_seed.py --db ../backend-stub/instance/feiyi.db --reset --demo
```

生成的内容：

```text
120 个项目 / 10 个门类 / 34 个地区 / 144 张项目图
sysadmin / admin01 / manager01 / user01
密码：123456
```

> `--demo` 只用于本地联调。正式环境不要加，管理员用后端 CLI 创建。

### 第 2 步：启动后端

**终端 1：**

```bash
cd backend-stub
python app.py
```

看到：

```text
Running on http://127.0.0.1:8000
```

验证：

```bash
curl http://127.0.0.1:8000/api/healthz
```

返回：

```json
{"code":"OK","message":"success","data":{"status":"ok","db":"ok","ai":"ok"}}
```

### 第 3 步：前端切到 live

在 `frontend/` 下新建 `.env.development.local`（开发期 live 专用）：

```bash
cd frontend
printf 'VITE_USE_MOCK=false\nVITE_API_BASE_URL=/api\n' > .env.development.local
```

然后启动：

```bash
npm run dev
```

> 改 `.env.development.local` 后必须重启 `npm run dev`，因为 Vite 在启动时读取环境变量。
> 注意：`.env.local` 的优先级低于 `.env.development`，开发期不会覆盖 `VITE_USE_MOCK=true`；开发期切 live 要用 `.env.development.local`。

### 第 4 步：登录验收

打开：

```text
http://127.0.0.1:5173/login
```

使用：

```text
admin01 / 123456
```

验收标准：

- 登录后跳转 `/admin/dashboard`；
- 工作台显示 120 个项目（其中公开 101 个，取决于 demo 状态）；
- 项目库、项目详情、后台项目库能加载；
- 图片能显示；
- 关闭浏览器再打开，登录态还在（Session Cookie）。

### 第 5 步：用 curl 验证接口

这一步能帮你判断问题出在前端还是后端。

```bash
# 1. 拿 CSRF token 和 Cookie
curl -c cookie.txt http://127.0.0.1:8000/api/csrf

# 2. 取 token
TOKEN=$(curl -s -b cookie.txt http://127.0.0.1:8000/api/csrf \
  | python -c "import sys,json;print(json.load(sys.stdin)['data']['csrf_token'])")

# 3. 登录
curl -b cookie.txt -c cookie.txt \
  -H "Content-Type: application/json" \
  -H "X-CSRFToken: $TOKEN" \
  -d '{"username":"admin01","password":"123456"}' \
  http://127.0.0.1:8000/api/auth/login

# 4. 当前用户
curl -b cookie.txt http://127.0.0.1:8000/api/me

# 5. 项目列表
curl -b cookie.txt "http://127.0.0.1:8000/api/projects?scope=all&page=1&per_page=3"

# 6. 首页统计
curl -b cookie.txt http://127.0.0.1:8000/api/stats

```

### 第 6 步：页面验收清单

按顺序点：

1. `/` 首页：统计、最新项目、门类、地区、AI 入口；
2. `/projects` 项目库：筛选、分页、进入详情；
3. `/projects/1` 项目详情：概览、历史、保护、影像；
4. `/login` 登录；
5. `/admin/dashboard` 工作台；
6. `/admin/projects` 后台项目库；
7. `/admin/review` 审核工作台；
8. `/admin/profile` 个人中心。

当前参考桩未实现的写接口会返回 501，这是**故意的**，不是联调失败：

- 新建/编辑项目的完整 multipart；
- 创建/编辑用户；
- 认证审批、归档修改申请审批；
- 分类保存。

## 5. 数据集瘦身与筛选

完整源数据：

```text
1557 个项目 / 3057 位传承人 / 1114 条资源 / 511 张图
```

保留在 `data-pipeline/` 和 `prototype-element/data/`，不进入新前端和数据库交付包。

curated 数据：

```text
120 个项目 / 10 个门类 / 34 个地区 / 144 张项目图
JSON 约 0.4 MB
```

筛选脚本：

```bash
cd database
python scripts/curate_seed.py
```

规则：

1. 按封面、描述长度、保护单位、图片数打分；
2. 按标题基名去重，保留得分高的一条；
3. 有封面的项目优先，保证 10 个门类、34 个省级地区都有覆盖；
4. 只保留项目图片，过滤图集/地区影像；
5. 同一张图只保留一个项目媒体引用；
6. 每个项目只保留必要图片；
7. 不生成资源库、传承人、通知表。

结果报告：

```text
database/seed/curation-report.json
```

只复制 curated 引用的图片：

```bash
cd database
python scripts/export_media.py --target ../backend-stub/media
```

不要直接复制全量 58MB；完整素材已归档到 `C:/Users/StackFF/Desktop/PythonProject/_archive_feiyi_2026-11-27/prototype-media-511`。

## 6. 前端重复内容优化

除了数据去重，页面层也做了处理：

- 首页「最新发布」只取前 3 个项目，「近期项目」取第 4–9 个，不再重复展示同一批；
- 项目库按标题基名去重，避免「扩展项目 / 同名项目」反复出现；
- 项目详情的相关项目会排除当前项目；

如果还要继续缩减，可以改：

```bash
python scripts/curate_seed.py --projects 80
```

## 7. 接口与数据库约定

### 7.1 路径

前端统一请求：

```text
/api/auth/login
/api/projects
/api/projects/1
/api/admin/dashboard
```

页面路径由 Vue Router 处理，不请求后端 HTML。

### 7.2 响应

成功：

```json
{"code":"OK","message":"success","data":{}}
```

失败：

```json
{"code":"ERROR_CODE","message":"用户可读信息","data":null}
```

分页：

```json
{"items":[],"total":0,"page":1,"per_page":12}
```

### 7.3 主键与枚举

- 数据库主键：自增整数；
- 项目主键：数据库自增整数；V1.1 没有 `heritage_code` 字段；
- 项目状态：`draft/pending/published/rejected/archived`；
- 级别：中文 `国家级/省级/市级/县级`（按数据库设计）；
- 角色：`sysadmin/admin/manager/user`；
- 地区/门类：传 `region_id/category_id`，不要传中文名称。

### 7.4 认证与权限

- Flask-Login Session Cookie，`HttpOnly`、`SameSite=Lax`；
- 生产加 `Secure`；
- 写请求带 `X-CSRFToken`；
- 服务端逐路由校验角色和对象归属；
- 前端隐藏菜单只是体验，不是权限。

## 8. 账号与管理员授权

公开注册只允许：

- 普通用户 `user`
- 项目管理者 `manager`

**注册页不提供管理员注册。** 管理员权限规则：

```text
sysadmin（系统管理员） -> 可以授权 admin（管理员）
admin                 -> 不能创建 admin，只能管理 user/manager
```

后端必须强制：

- `POST /api/auth/register` 只接受 `user/manager`，传 `admin/sysadmin` 返回 403；
- 创建管理员只能走 sysadmin 的用户管理接口；
- 系统管理员账号只由命令行/数据库维护。

## 9. 换成正式后端

参考桩只是让你先跑通。正式后端可以换实现，只要满足契约：

1. 在 `8000` 启动 Flask（或改 `vite.config.js` 代理目标）；
2. 所有 JSON 接口在 `/api` 下；
3. 未登录 `/api/*` 返回 401 JSON；
4. 登录写 Session Cookie；
5. 写请求校验 CSRF；
6. 列表分页 `{items,total,page,per_page}`；
7. 图片返回 `/media/...` 可访问 URL；
8. 项目主键用整数；V1.1 没有 `heritage_code`，不要新增该字段；
9. 管理员注册必须 403，管理员由 sysadmin 授权。

替换步骤：

```bash
# 1. 停掉参考桩
# 2. 启动正式 Flask
# 3. 前端 .env.development.local 保持
VITE_USE_MOCK=false
VITE_API_BASE_URL=/api
# 4. 重新 npm run dev
```

如果正式后端端口不是 8000，改 `frontend/vite.config.js` 里的 proxy target。

## 10. 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| 前端还是 mock 数据 | `.env.local` 被 `.env.development` 覆盖 | 用 `.env.development.local` 或命令行覆盖，再重启 |
| 登录 400 CSRF | 没先 GET `/api/csrf`，或 Cookie 没带 | 前端自动处理；curl 用 `-c/-b` |
| 登录 401 | 密码不对 / 库不是 `--demo` 导入 | 重新导入带 `--demo` 的库 |
| 接口 404 | 后端没加 `/api` 前缀 | 统一 `/api` |
| 图片 404 | `/media` 没映射 | 参考桩读项目根目录 `media/`；正式后端映射 `media_asset.path` |
| 401 后页面空白 | 后端返回登录页 HTML 而不是 JSON | `/api/*` 未登录返回 401 JSON |
| 跨域 Cookie 不生效 | 前端直接请求 8000，没走代理 | 用 Vite 代理或同源部署 |
| 新建项目 501 | 参考桩没实现写接口 | 正式后端按契约补，读链路已通 |
| 页面数据重复 | 旧全量数据未去重 | 跑 `curate_seed.py`，它已按标题/图片去重 |

## 11. 上线前仍未解决

- 正式 Flask 后端（RBAC、CSRF、事务、审计、上传）；
- 真实 AI/RAG、文件上传、ZIP 备份；
- 图片版权授权、ICP/公安备案、隐私政策；
- SPA 的 SEO/预渲染（详情页目前靠前端渲染）；
- Element Plus 全量引入，首屏 JS 约 365KB gzip；
- Vitest/Playwright 自动化测试。

这些不影响现在联调，但属于上线前必须补的项。

## 12. 可清理项与建议

当前项目里不是所有文件都参与运行。按“是否影响运行”分三类：

| 路径 | 当前大小 | 作用 | 建议 |
|---|---:|---|---|
| `frontend/node_modules/` | ~150 MB | 前端依赖 | 不要提交/打包；可删除后用 `npm ci` 重建 |
| `frontend/dist/` | 构建产物 | 生产静态文件 | 可随时删除，`npm run build` 重新生成 |
| `frontend/.env.development.local` | 按需创建 | 开发期 live 开关 | 需要 live 时创建；不要提交 |
| `backend-stub/__pycache__/` | 已删除 | Python 缓存 | 可随时清理 |
| `backend-stub/instance/feiyi.db` | ~1.4 MB | 参考桩 SQLite | 可删，按 README 重新导入；不要提交 |
| `prototype-element/assets/screenshots/` | 2.5 MB | 旧原型自检截图 | 已删除 |
| `media/` | ~16 MB | 运行使用的 144 张项目图 | 保留；mock 与参考后端都从这里读 |
| `_archive_feiyi_2026-11-27/`（项目外） | ~80 MB | 全量 511 张图 + data-pipeline 原始文件 | 已归档，不在运行路径 |
| `prototype-element/data/` | ~4.5 MB | 旧原型完整资源包 | 只供重新 curation；curated 包已复制到 `database/seed` 和 `frontend/mock` |
| `prototype-element/` 旧页面 | ~400 KB | 设计参考 | 不部署；需要留档可整体移到 `archive/` |
| `data-pipeline/normalized/` + `.py` | ~3 MB | 重新 curation 所需的标准化数据与脚本 | 保留 |
| `data-pipeline` 原始/缓存/构建文件 | 已归档 | 抓取原始数据、探测缓存、build | 已移到项目外 `_archive_feiyi_2026-11-27/data-pipeline-raw` |
| `database/seed/curation-report.json` | <1 KB | 筛选报告 | 建议保留，便于说明数据口径 |

**运行必需**（不要清理）：

- `frontend/src/`、`frontend/package.json`、`frontend/package-lock.json`、`frontend/vite.config.js`、`frontend/index.html`、`frontend/public/`、`frontend/mock/`（mock 开发时）；
- `database/schema.sql`、`database/seed/`、`database/scripts/`；
- `backend-stub/app.py`、`backend-stub/requirements.txt`、`backend-stub/README.md`；
- `README.md`、`非遗数字化管理系统分析与设计报告.docx`；
- `media/` 是 mock/参考后端的图片来源，已迁移完成。

**已完成的空间优化**：144 张项目图已复制到根目录 `media/`，`frontend/vite.config.js` 与
`backend-stub/app.py` 已指向 `media/`；全量 511 张素材与 `data-pipeline` 原始/缓存文件已移到项目外
`C:/Users/StackFF/Desktop/PythonProject/_archive_feiyi_2026-11-27/`。运行目录从约 250MB 降到约 35MB（不含 `frontend/node_modules` 的 150MB）。
