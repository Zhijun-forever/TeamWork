# 非遗数字化管理平台 · Vue3 前端

`frontend/` 是面向真实上线的新前端工程：Vue 3 + Vite + Vue Router + Pinia + Element Plus + Axios。
旧的 `prototype-element/` 只保留为设计稿和完整数据源；运行图片在项目根目录 `media/`，全量图片已归档，不再作为上线代码。

## 运行

```bash
cd frontend
npm install
npm run dev        # http://127.0.0.1:5173
npm run build      # 输出 dist/
npm run preview
```

当前 `.env.development` 默认 `VITE_USE_MOCK=true`：

- `mock/` 下是筛选后的离线数据（120 个项目、10 个门类、34 个地区、144 张项目图），已按标题/图片去重；
- `/mock` 与 `/mock-media` 由 `vite.config.js` 的开发插件提供；
- 开发测试账号：`sysadmin / admin01 / manager01 / user01`，密码 `123456`（见 `database/README.md`）。
  登录页不展示测试账号；生产构建也不会把 mock 代码或测试账号打进 `dist/`。

接后端时新建 `.env.development.local`（开发期 live）：

```bash
VITE_USE_MOCK=false
VITE_API_BASE_URL=/api
```

> `.env.local` 的优先级低于 `.env.development`，开发期不会覆盖 mock；请用 `.env.development.local`。

Vite 会把 `/api` 代理到 `http://127.0.0.1:8000`。生产构建 `.env.production` 已强制
`VITE_USE_MOCK=false`，不会打包 mock 入口。

后端还没开始时，可以直接用 `../backend-stub/` 的 Flask 参考桩跑通登录、项目列表、详情、
项目库、审核等链路；步骤见 `../backend-stub/README.md`。

## 怎么确认当前环境

### 1. 浏览器控制台

启动 `npm run dev` 后，打开任意页面，按 F12 进入 Console，输入：

```js
FEIYI_ENV
```

当前默认会返回：

```json
{
  "mode": "development",
  "dev": true,
  "prod": false,
  "mock": true,
  "dataSource": "mock",
  "apiBaseURL": "/api"
}
```

判断方式：

- `mode=development` + `dataSource=mock`：`npm run dev` 默认 mock；
- `mode=development` + `dataSource=live`：`.env.development.local` 或命令行覆盖；
- `mode=production` + `dataSource=live`：`npm run build` 产物。

### 2. 页脚 / 后台菜单

开发环境页脚会显示：

```text
环境：development · mock · API：/api
```

后台右上角用户菜单里也会显示：

```text
开发环境 · Mock
```

生产环境不显示开发环境页脚提示。

### 3. DevTools Network

- 请求 `/mock/projects.json`、`/mock-media/...` → **mock**
- 请求 `/api/projects`、`/media/...` → **live**
- 请求直接到 `127.0.0.1:8000` → 没有走 Vite 代理

### 4. Vite 环境文件优先级

```text
.env.development.local  >  .env.development  >  .env.local  >  .env
```

`.env.local` 的优先级低于 `.env.development`，**开发期不会覆盖** `.env.development` 里的
`VITE_USE_MOCK=true`。所以开发期切 live 必须用 `.env.development.local`，或者命令行覆盖。

### 5. 当前默认状态

| 启动方式 | 环境 | 数据源 |
|---|---|---|
| `npm run dev`，没有 `.env.development.local` | development | **mock** |
| `npm run dev`，有 `.env.development.local` 且 `VITE_USE_MOCK=false` | development | **live** |
| `npm run build` / `npm run preview` | production | **live** |

### 6. 开发期切 live

新建 `frontend/.env.development.local`：

```bash
VITE_USE_MOCK=false
VITE_API_BASE_URL=/api
```

然后重启：

```bash
cd frontend
npm run dev
```

也可以临时命令行覆盖：

```bash
VITE_USE_MOCK=false npm run dev
```

再刷新页面，`FEIYI_ENV.dataSource` 应该变成 `live`。

### 7. 切回 mock

```bash
rm frontend/.env.development.local
cd frontend
npm run dev
```

### 8. 后端怎么看

如果 `dataSource=live`，后端必须是：

```bash
cd backend-stub
python app.py
```

启动时会打印：

```text
DB: .../backend-stub/instance/feiyi.db
MEDIA: .../media
Running on http://127.0.0.1:8000
```

验证：

```bash
curl http://127.0.0.1:8000/api/healthz
```

当前默认 `npm run dev` 是 **development + mock**，不需要启动 Flask。

## 目录

```text
frontend/
├─ src/
│  ├─ api/                 # Axios 封装 + 按接口文档拆分的模块
│  ├─ components/          # 公共头尾、后台侧栏/顶栏、状态标签、分页等
│  ├─ layouts/             # Public / Auth / Admin 三套骨架
│  ├─ router/              # 路由 + 角色守卫 + 标题
│  ├─ stores/              # auth
│  ├─ mock/                # 开发期 mock 路由（生产不加载）
│  ├─ styles/              # 设计令牌与基础样式
│  ├─ utils/               # 枚举、格式化、文本清洗
│  └─ views/
│     ├─ public/           # 首页、项目库、详情、AI、登录、注册、帮助、协议
│     ├─ admin/            # 工作台、项目、审核、归档、认证、用户、分类、AI、运维、个人
│     └─ error/            # 403 / 404
├─ mock/                   # 筛选后的开发期离线数据（约 0.4MB）
├─ docs/API-CONTRACT.md    # 前后端 JSON 契约（V1.1 适配，联调必看）
├─ public/                 # favicon.svg / robots.txt
├─ index.html
├─ vite.config.js          # /api、/media 代理与 mock 数据插件
├─ package.json
├─ package-lock.json
└─ .env.example / .env.development / .env.production
```

## 已落地页面

**公众端（9）**：首页、项目库、项目详情、AI 问答、登录、注册、帮助中心、用户协议、隐私说明。

**管理后台（12）**：工作台、项目库、新建项目、编辑项目、审核工作台、归档管理、项目认证、
用户管理、分类体系、AI 知识库、系统运维、个人中心。

**异常（2）**：403、404。

## 已实现的真实交互

- 登录/注册走 API 层，Element Plus 表单校验；登录后按角色跳转；路由守卫拦截未登录与越权。
- 项目库服务端分页/筛选/排序；URL query 可分享、可后退。
- 项目详情标签页、真实项目数据、媒体预览、编辑入口按 `permissions` 显示。
- 后台项目库筛选、分页、批量选择、状态动作（提交/通过/驳回/归档/恢复）。
- 新建/编辑项目表单：地区 ID、门类 ID、标签、长文本、封面上传、草稿/提交/发布。
- 审核工作台左右联动；驳回必须填写意见。
- 归档恢复、修改申请审批。
- 认证审批、用户创建/编辑/禁用、分类维护、AI 索引重建与日志、运维信息与备份下载。
- 个人资料与密码修改。
- 首页「最新发布」与「近期项目」使用不同切片，避免同一批项目重复出现；项目数据按标题去重。
- 403/404 独立页面。

## 接口约定

完整契约见 [`docs/API-CONTRACT.md`](docs/API-CONTRACT.md)。几个关键点：

- 所有 JSON 走 `/api`；页面路由由 Vue Router 处理；
- 同源部署，Flask-Login 会话 Cookie + CSRF；
- 列表统一 `{items,total,page,per_page}`，每页 12；
- 数据库整数 ID 用于路由；V1.1 没有 `heritage_code` 字段；
- `level` 按数据库设计存中文（国家级/省级/市级/县级）；
- 工作台、归档修改申请、AI 额度/日志是 Vue JSON 适配层新增接口；资源库/通知不在 V1.1 范围，未实现；
- 项目新建/编辑用 multipart，字段 `region_id/category_id/tags/cover/...`。

## 与 V1.1 接口文档的取舍

V1.1 是 Flask + Jinja2 SSR（页面 HTML、表单 302），Vue3 SPA 不能直接消费。
本工程保留 V1.1 的业务路径、字段、权限和状态机，增加了 JSON 表示与 `/api` 前缀。
这不是“另起一套”，而是必要的适配；后端也可以对同一路径增加 `Accept: application/json` 分支。
如果后端坚持纯 SSR，应继续用 Jinja2，不要把 Vue 当模板引擎用。

## 数据与后端

`../database/` 是给后端的数据交付包，`../media/` 是运行图片：

- `schema.sql`：严格 V1.1 的 14 张表，不包含资源库/传承人/通知扩展；
- `seed/`：120 个项目、10 个门类、34 个地区、144 张项目图（完整源数据仍在 `data-pipeline/` 与 `prototype-element/data/`）；
- `scripts/import_seed.py`：一键导入 SQLite，支持 `--demo`；
- `README.md`：导入步骤、字段映射、图片放置、已知简化点；
- `../media/`：144 张项目图，mock 与参考后端都从这里读。

## 已知限制 / 上线前还要做

1. **图片版权**：当前资源包仍来自公开图集与 Wikimedia Commons，声明“仅用于教学/原型演示”；
   公网发布前必须取得授权或替换素材；V1.1 没有作者/许可字段，如需逐图署名要在内容层另行维护。
2. **Element Plus 全量引入**：首屏 JS 约 365KB gzip；可用 `unplugin-vue-components` 按需引入进一步压缩。
3. **mock 数据仅开发用**：`mock/` 不进入生产构建；生产不能出现测试账号。
4. **AI/上传/备份**：前端已接接口，真实 RAG、文件存储、ZIP 备份由后端实现。
5. **SEO**：SPA 的 title/description 已设置，但详情页需要服务端预渲染或 SSR 才能被百度稳定收录。
6. **合规**：用户协议/隐私说明是模板，上线前需运营主体补充 ICP/公安备案、联系方式与数据处理条款。
7. **范围**：资源库、传承人、通知中心不在 V1.1 数据库/接口范围，已下线；需要时另立版本。
7. **测试**：尚未加入 Vitest/Playwright；建议补登录、权限、状态机、分页的冒烟测试。

## 建议的联调顺序

1. `GET /api/csrf` → `POST /api/auth/login` → `GET /api/me`
2. `GET /api/projects` → `GET /api/projects/:id`
3. `GET /api/stats` → 首页
4. `GET /api/taxonomy` → 项目表单
5. `POST /api/projects/new` → `POST /api/projects/:id/status`
6. 审核/归档/认证/用户
7. AI → 运维

每完成一个接口，把对应页面的 mock 行为替换为真实请求即可；其余页面继续用 mock，不会被阻塞。