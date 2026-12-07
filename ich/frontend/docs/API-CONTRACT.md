# 前端 JSON API 契约 · V3.0（FastAPI 重构版）

> **V3.0（2026-11-30）**：后端由 Flask 迁移到 FastAPI，**路径、`{code,message,data}` 信封、
> Cookie 会话、`X-CSRFToken` 双提交全部保持不变**，前端无需改动既有调用；
> 新增 `GET /api/config`（地图 key）、`/api/map/*`（地址解析代理）与
> `2.13` 留言/点赞/追评四个接口。详见 [../../docs/重构说明_FastAPI与新增功能.md](../../docs/重构说明_FastAPI与新增功能.md)。
> 运行期接口文档：`http://<host>/api/docs`（OpenAPI，FastAPI 自动生成）。

> 基线：`prototype-element/docs/系统接口清单.xlsx`（V1.1 / 2026-11-25）
>
> 本文件不是另起一套业务，而是把 V1.1 的接口语义**适配成 Vue3 SPA 可消费的 JSON 形式**。
> 业务路径、字段、权限、状态机、错误码尽量保持 V1.1 不变；差异集中在：
> `/api` 前缀、JSON 响应、SPA 登录跳转；数据库严格按 V1.1 的 14 张表。

## 0. 为什么需要 JSON 适配

V1.1 明确是 **Flask + Jinja2 服务端渲染**：

- 页面路由返回 HTML；
- 表单 POST 成功返回 302；
- 只有 AI、健康检查返回 JSON。

Vue3 + Element Plus 是 SPA，无法直接消费 HTML/302。因此有两个选择：

1. **放弃 Vue，继续 Jinja2 SSR**；
2. **保留 Vue，把页面接口增加 JSON 表示**。

当前选择 2。建议后端对同一业务路径增加 `Accept: application/json` 的 JSON 分支，
或统一加 `/api` 前缀。本项目前端使用后者：**所有 JSON 接口都在 `/api` 下**，页面路径由 Vue Router 处理。

生产部署建议**同源**：

```text
https://example.org/            -> Vue dist/index.html
https://example.org/assets/...  -> Vue 静态资源
https://example.org/api/...     -> Flask JSON
https://example.org/media/...   -> 图片（Nginx 或 Flask）
```

这样 Flask-Login 的 Cookie、CSRF 和 SameSite 都最简单，不需要 CORS。

## 1. 通用约定

| 项目 | 约定 |
|---|---|
| Base URL | `/api`（开发期 Vite 代理到 `http://127.0.0.1:8000`） |
| 认证 | Flask-Login 会话 Cookie：`HttpOnly`、`SameSite=Lax`；生产加 `Secure` |
| 前端请求 | Axios `withCredentials: true`；同源部署 |
| CSRF | `GET /api/csrf` 返回 `{code:"OK",data:{csrf_token}}`；写请求带 `X-CSRFToken` |
| 请求体 | JSON 为主；项目新建/编辑使用 `multipart/form-data`（含封面文件） |
| 成功响应 | `{"code":"OK","message":"success","data":...}` |
| 失败响应 | `{"code":"ERROR_CODE","message":"用户可读信息","data":null}` |
| 状态码 | 400 参数；401 未登录；403 越权；404 不存在；409 状态冲突；413 文件过大；429 限流；500 服务器错误；503 外部服务不可用 |
| 分页 | `page` 从 1；`per_page` 默认 12；`{items,total,page,per_page}` |
| 时间 | `Asia/Shanghai`，`YYYY-MM-DD HH:MM:SS` |
| 主键 | 数据库自增整数；V1.1 没有 `heritage_code` 字段，不显示名录编号 |
| 角色 | `sysadmin` / `admin` / `manager` / `user` |
| 项目状态 | `draft` / `pending` / `published` / `rejected` / `archived` |
| 名录级别 | 按数据库设计存中文：`国家级` / `省级` / `市级` / `县级` |
| 可见性 | `public` / `internal` |

**401 的区分**：

- `/api/*` 一律返回 401 JSON，不要 302 到登录页；
- 页面路由才由 Flask 302 到 `/login`；
- 前端 `http.js` 收到 401 会派发 `feiyi:unauthorized`，路由守卫跳登录并带 `redirect`。

**权限**：前端隐藏菜单/按钮只是体验；每个接口都要在服务端校验角色和对象归属。
manager 只能操作自己认证的项目；admin 不能创建 sysadmin；sysadmin 账号只由命令行维护。

## 2. 接口清单

### 2.1 账户

| 方法 | 路径 | 请求 | 响应 data | 说明 |
|---|---|---|---|---|
| POST | `/api/auth/login` | `{username,password,remember?}` | `{user, redirect}` | 成功设置会话 Cookie；失败 401 |
| POST | `/api/auth/register` | `{username,password,real_name,email,role?}` | `{user}` | 公开注册；role 只允许 `user/manager`；传 `admin/sysadmin` 必须 403，管理员只能由 sysadmin 授权 |
| POST | `/api/auth/logout` | `{}` | `{redirect:"/"}` | 清空会话 |
| GET | `/api/me` | — | `{user, ai_remaining}` | 恢复登录态 |
| POST | `/api/me` | `{action:"profile"|"password"|"deactivate",...}` | `{user}` 或 `{message}` | 修改资料/密码/注销 |
| GET | `/api/csrf` | — | `{csrf_token}` | 为 SPA 提供 CSRF token |

`user` 结构：

```json
{
  "id": 2,
  "username": "admin01",
  "real_name": "陈立",
  "role": "admin",
  "status": "active",
  "phone": "13800000021",
  "email": "admin01@example.org",
  "created_at": "2026-09-01 09:20:00"
}
```

登录 `redirect` 由服务端按角色返回，前端只做兜底：

```text
sysadmin/admin -> /admin/dashboard
manager        -> /admin/projects
user           -> /
```

### 2.2 项目管理

| 方法 | 路径 | 请求 | 响应 data | 说明 |
|---|---|---|---|---|
| GET | `/api/projects` | `scope,q,region,category,tag,level,status,sort,order,page,per_page` | `{items,total,page,per_page}` | `scope=public` 默认；`mine` 登录本人；`all` 仅管理员 |
| GET | `/api/projects/:id` | — | `{project,detail,tags,media,review_records,permissions}` | 公开项目/作者/管理员；浏览量 +1 |
| POST | `/api/projects/new` | multipart，见下 | `{project}` | manager 存草稿；admin 可 `publish=1` |
| POST | `/api/projects/:id/edit` | multipart | `{project}` | 认证管理者/管理员；归档只读 |
| POST | `/api/projects/:id/status` | `{action,comment?}` | `{project}` | `submit/approve/reject/archive/restore/request_edit/delete` |

`GET /api/projects` 参数：

- `scope`：`public`（默认）/ `mine` / `all`
- `q`：标题、摘要、地区、门类、名录编号
- `region`：地区名称或 region_id（建议后端同时支持）
- `category`：门类名称或 category_id
- `tag`：标签名
- `level`：中文级别
- `status`：状态码（仅 scope=mine/all）
- `sort`：`views` / `updated_at` / `created_at` / `archived_at`
- `order`：`asc` / `desc`；默认 `updated_at desc`
- 每页 12；非法 sort 返回 400

`project` 列表项建议结构：

```json
{
  "id": 12,
  "title": "安顺地戏",
  "summary": "……",
  "cover": "/media/project/m0001.jpg",
  "region": "贵州省安顺市",
  "province": "贵州省",
  "category": "传统戏剧",
  "level": "国家级",
  "status": "published",
  "visibility": "public",
  "owner": {"id": 4, "username": "manager01", "name": "赵敏"},
  "views": 12480,
  "created_at": "2026-11-18 16:40:00",
  "updated_at": "2026-11-21 10:24:00",
  "tags": ["传统戏剧", "新增项目", "2006"]
}
```

项目详情额外返回：

```json
{
  "detail": {
    "content": "……",
    "history": "……",
    "inheritance": "……",
    "protection": "……",
    "source_url": "https://www.ihchina.cn/..."
  },
  "media": [
    {
      "id": "m0001",
      "url": "/media/project/m0001.jpg",
      "caption": "",
      "author": "",
      "license": "图片版权归原作者及原网站所有",
      "license_url": "",
      "source_url": "https://www.ihchina.cn/tuji_details/7291.html"
    }
  ],
  "review_records": [],
  "permissions": {
    "can_edit": true,
    "can_review": false,
    "can_archive": true,
    "can_restore": false,
    "can_submit": false
  }
}
```

**`permissions` 很重要**：前端用它决定按钮显示，但服务端仍要在动作接口再校验一次。
这样前端不需要复制“谁在什么状态能做什么”的规则。

项目新建/编辑 multipart 字段（与数据库设计对齐）：

| 字段 | 说明 |
|---|---|
| `title` | 必填，≤100 |
| `summary` | 必填，≤300 |
| `region_id` | 必填，整数 |
| `category_id` | 必填，整数 |
| `level` | 中文级别，可选 |
| `tags` | 可重复字段，标签名 |
| `content` / `history` / `inheritance` / `protection` | 长文本 |
| `protection_unit` | 保护单位 |
| `source_url` | 来源链接 |
| `visibility` | `public` / `internal` |
| `cover` | 文件，jpg/png/webp ≤10MB |
| `publish` | `1` 时管理员直接发布 |

> V1.1 写的是 `cover`，但未定义上传方式；这里统一为 multipart。
> 后端要返回真实文件 URL，前端不再使用 base64。

### 2.3 用户管理

| 方法 | 路径 | 请求 | 响应 data | 说明 |
|---|---|---|---|---|
| GET | `/api/admin/users` | `q,role,status,page,per_page` | `{items,total,page,per_page}` | admin 列表排除 sysadmin |
| POST | `/api/admin/users` | `{username,password,real_name,role,email,phone}` | `{user}` | admin 可建 user/manager；sysadmin 可建 admin |
| POST | `/api/admin/users/:id` | `{real_name,role,email,phone,status}` | `{user}` | 禁用是软删除；不硬删 |

### 2.4 项目认证

| 方法 | 路径 | 请求 | 响应 data | 说明 |
|---|---|---|---|---|
| GET | `/api/manager/certifications` | `status,page` | `{items,total,page,per_page}` | 当前 manager 的认证 |
| POST | `/api/manager/certifications` | `{action:"apply"|"cancel",project_id,reason?}` | `{message}` | 同一用户同一项目只保留一条有效认证 |
| GET | `/api/admin/certifications` | `status,page` | `{items,total,page,per_page}` | 按申请时间倒序 |
| POST | `/api/admin/certifications/:id` | `{action:"approve"|"reject",comment}` | `{certification}` | 审批写认证状态与审核记录 |

### 2.5 分类体系

| 方法 | 路径 | 请求 | 响应 data | 说明 |
|---|---|---|---|---|
| GET | `/api/taxonomy` | — | `{regions,categories,tags}` | **公开**字典，供项目表单/筛选使用 |
| GET | `/api/admin/taxonomy` | — | 同上 | 管理员维护页 |
| POST | `/api/admin/taxonomy` | `{type:"region"|"category"|"tag",action,id?,name,...}` | `{message}` | 被引用时禁止删除，返回 409 |

> V1.1 只有 `/admin/taxonomy`。项目管理者也需要地区/门类选择，所以新增公开 `GET /api/taxonomy`；
> 它只返回字典，不包含审计/用户信息。

### 2.7 AI

| 方法 | 路径 | 请求 | 响应 data | 说明 |
|---|---|---|---|---|
| GET | `/api/ai/quota` | — | `{remaining,limit}` | 登录用户；每日 15 次 |
| POST | `/api/ai/chat` | `{question}` | `{answer,mode,sources,remaining}` | 只检索 published+public；429 超限 |
| POST | `/api/admin/ai/rebuild` | `{}` | `{projects,chunks}` | 仅 sysadmin |
| GET | `/api/admin/ai/logs` | `page,per_page` | `{items,total,page,per_page}` | 管理员查看问答日志 |

`sources` 必须返回数据库整数 `project_id`，前端用它跳 `/projects/:id`。

AI 降级：模型超时/429 → `mode=retrieval`；嵌入不可用 → `mode=keyword`；超范围 → `mode=reject`。

### 2.9 工作台 / 统计

| 方法 | 路径 | 请求 | 响应 data |
|---|---|---|---|
| GET | `/api/stats` | — | `{projects,categories,regions,views,provinces,category_stats,latest}` |
| GET | `/api/admin/dashboard` | — | `{counts,status_stats,recent,todos,activities}` |

`counts` 至少包含 `total/published/pending/archived`；manager 只统计自己的项目。

### 2.10 归档修改申请（JSON 适配新增）

| 方法 | 路径 | 请求 | 响应 data |
|---|---|---|---|
| GET | `/api/admin/edit-requests` | `page,per_page` | `{items,total,page,per_page}` |
| POST | `/api/admin/edit-requests/:id` | `{action:"approve"|"reject",comment}` | `{request}` |

### 2.11 运维 / 健康检查

| 方法 | 路径 | 请求 | 响应 data | 说明 |
|---|---|---|---|---|
| GET | `/api/admin/ops` | `tab=stats|logs|info,page` | `{stats,info,logs}` | 仅 sysadmin |
| GET | `/api/admin/backup` | — | ZIP 文件 | 仅 sysadmin；文件名带日期 |
| GET | `/api/healthz` | — | `{status,db,ai}` | 公开；不返回密钥 |

> V1.1 的备份是 GET 下载。保留 GET 方便浏览器下载，但要校验 sysadmin；
> 如果希望防 CSRF，可改成 POST + 一次性下载 token，前端 `backupApi.download` 需要同步调整。

### 2.12 项目位置与地图代理（V3.0 新增）

| 方法 | 路径 | 请求 | 响应 data | 说明 |
|---|---|---|---|---|
| GET | `/api/config` | — | `{map:{provider,key,center:{lng,lat},enabled},site}` | 公开；前端据此动态加载腾讯地图 JS SDK |
| GET | `/api/map/geocode` | `address` | `{address,lng,lat,province,city,district}` | 登录用户；服务端代理腾讯 WebService |
| GET | `/api/map/reverse` | `lng,lat` | `{address,lng,lat,province,city,district}` | 登录用户；地图选点回填地址 |

项目对象新增三个**可选**字段：`location_address`（≤200 字）、`location_lng`、`location_lat`（创建/编辑为 multipart 字段）。
详情返回 `data.location = {address,lng,lat,has_coords,is_default}`，**始终非 null**：未标注位置的项目回落到默认坐标
（`.env` 的 `DEFAULT_LOCATION_*`，默认北京天安门广场 116.39742/39.909），此时 `is_default=true`、`has_coords=false`，
前端据此显示地图并打上"默认位置"徽标；真实标注的项目 `is_default=false`。
经纬度必须成对出现且 `lng∈[-180,180]`、`lat∈[-90,90]`，否则 400 且 `data.errors.location`。

### 2.13 项目留言 / 点赞 / 追评（V3.0 新增）

| 方法 | 路径 | 请求 | 响应 data | 说明 |
|---|---|---|---|---|
| GET | `/api/projects/:id/comments` | `page,per_page`（默认 3） | `{items,total,page,per_page,has_more}` | 公开可读；按 `like_count DESC, created_at DESC` 排序 |
| POST | `/api/projects/:id/comments` | `{content}`（1–200 字） | `{comment}` | 登录用户可发；游客 401 |
| POST | `/api/comments/:id/like` | `{}` | `{liked,like_count}` | 登录用户；切换式点赞（唯一约束防重复） |
| POST | `/api/comments/:id/replies` | `{content}`（1–200 字） | `{reply}` | 登录用户；追评按发表时间正序嵌套在留言下 |

`comment = {id,content,like_count,liked,created_at,author:{id,name,role},replies:[{id,content,created_at,author}]}`。
写请求同样需要 `X-CSRFToken`；空内容或超 200 字返回 400。

## 3. 与 V1.1 的差异清单

| V1.1 | JSON 适配 / 前端实际 |
|---|---|
| 页面路由返回 HTML | SPA 页面由 Vue Router；JSON 全在 `/api` |
| 表单 POST → 302 | JSON 200 + `{code,message,data}`；前端自行跳转 |
| `/auth/login` 返回 302 | `/api/auth/login` 返回 `{user,redirect}` |
| `/me` 是页面 | `/api/me` 返回用户 JSON |
| `/projects` 返回 HTML | `/api/projects` 返回分页 JSON |
| `/projects/new` 字段 `region_id/category_id` | 前端已按此发送 multipart |
| `/admin/users` 只有 GET | 新增 `POST /api/admin/users`（创建） |
| 无工作台统计 | 新增 `/api/admin/dashboard`、`/api/stats` |
| 无归档修改申请接口 | 新增 `/api/admin/edit-requests` |
| 无 AI 额度/日志接口 | 新增 `/api/ai/quota`、`/api/admin/ai/logs` |
| `level` 中文 CHECK | 前端按中文值发送，不再用 national/provincial |

## 4. 联调步骤

1. 后端用 `database/scripts/import_seed.py` 建库并导入；`--demo` 只用于本地。
2. 后端实现 `GET /api/csrf`、`POST /api/auth/login`、`GET /api/me`、`GET /api/projects`、`GET /api/projects/:id`。
3. 前端 `.env.local`：
   ```bash
   VITE_USE_MOCK=false
   VITE_API_BASE_URL=/api
   ```
4. `npm run dev`；Vite 会把 `/api` 代理到 `127.0.0.1:8000`。
5. 按页面顺序切：首页 → 项目库 → 项目详情 → 登录 → 后台工作台 → 项目表单 → 审核 → 其他。
6. 每切一个接口，保留 mock 作为回退；但**生产构建不能加载 mock**（`.env.production` 已设 `VITE_USE_MOCK=false`）。
7. 联调重点用例：
   - 未登录访问 `/admin/*` → 登录页；
   - user 访问 `/admin` → 403；
   - manager 访问他人项目 → 403；
   - 归档项目编辑 → 409/403；
   - 驳回不填意见 → 400；
   - 重复审核 → 409；
   - AI 第 16 次 → 429；
   - 上传 >10MB → 413；
   - 无效项目 id → 404。

## 5. 不要做的事

- 不要让 `/api/*` 在未登录时 302 到登录页；前端会拿到 HTML 解析失败。
- 不要把角色/权限判断只放在前端。
- 不要往 V1.1 14 表里加 `heritage_code`、资源库、传承人、通知等字段/表。
- 不要在列表接口返回完整长文/全部图片，列表只返回摘要和封面。
- 不要在生产环境返回 mock 数据或测试账号。
- 不要丢失图片作者/许可/来源；资源详情页需要展示。