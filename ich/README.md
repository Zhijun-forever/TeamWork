# 非遗数字化管理平台 · 后端（FastAPI 版）

> **重构说明（2026-11-30，周世航）**：后端框架由 Flask 整体迁移到 **FastAPI**，
> HTTP 契约（路径、`{code,message,data}` 信封、Cookie 会话、CSRF 头）保持 100% 不变，
> 因此前端除两个新功能外无需改动；同时新增 **项目位置（腾讯地图）** 与
> **项目留言 / 点赞 / 追评** 两个功能分区。详见
> [docs/重构说明_FastAPI与新增功能.md](docs/重构说明_FastAPI与新增功能.md)。

---

## 一、技术栈

| 层 | 选型 | 说明 |
| --- | --- | --- |
| Web 框架 | **FastAPI 0.165** | 同步 `def` 端点 + 线程池，SQLAlchemy 阻塞调用模型不变 |
| ASGI 服务器 | **Uvicorn** | 开发/演示 `python run.py`；生产可加 `--workers` |
| ORM | **SQLAlchemy 2.x**（手写兼容层 `app/db.py`） | 保留 `db.Model / db.Column / db.session / paginate()` 用法 |
| 会话 | **starlette SessionMiddleware** 签名 Cookie | 键 `uid`，HttpOnly + SameSite=Lax，替代 flask-login |
| CSRF | 双提交（`GET /api/csrf` + `X-CSRFToken`） | 与 Flask 版逐字节一致的校验口径 |
| 密码 | `werkzeug.security`（scrypt） | 沿用历史哈希，老账号无需重置 |
| 数据库 | SQLite（默认，WAL + 外键强制）/ MySQL | `DATABASE_URL` 一键切换 |
| 前端 | Vue 3 + Vite + Element Plus | 产物 `frontend/dist` 由 Nginx 托管 |

## 二、快速开始

```bash
python -m pip install -r requirements.txt
cp .env.example .env            # 填 SECRET_KEY / 大模型 key / 腾讯地图 key
python migrate_fastapi.py       # 已有旧库 → 补位置列 + 建留言三表（幂等）
python seed.py                  # 首次可选：写入演示账号与 50 条非遗项目
python run.py                   # http://127.0.0.1:8000 ，接口文档 /api/docs
```

前端：

```bash
cd frontend
pnpm install        # 或 npm install
pnpm run dev        # 开发：http://127.0.0.1:5173，/api 与 /media 代理到 8000
pnpm run build      # 产物 dist/，交给 Nginx
```

### 本地"一体化预览"（没有 Nginx 也能像线上一样跑）

```bash
# 窗口 1：后端
python run.py                 # http://127.0.0.1:8000

# 窗口 2：静态资源 + /api 反代（前台已 build 过）
python serve_local.py         # http://127.0.0.1:8090  ← 浏览器打开这个
```

`serve_local.py` 等价于服务器上的 Nginx：`/` 走 `frontend/dist` 并做 SPA 回退，
`/api/*`、`/media/*` 反代到 8000，Cookie/CSRF 原样透传。
> 端口说明：Windows 上 8080 常被 Hyper-V 保留（`WinError 10013`），故默认用 8090，可用 `--port` 改。

演示账号（`seed.py` 写入）：`sysadmin / admin01 / manager01 / user01`，密码均 `123456`。

## 三、目录结构

```
app/
├── __init__.py          # 应用工厂：中间件、路由注册、统一错误信封
├── config.py            # 配置（.env 注入，密钥不落代码）
├── db.py                # SQLAlchemy 兼容层（db.Model/db.session/paginate）
├── compat.py            # abort() / current_app / UserMixin 兼容层
├── responses.py         # {code,message,data} 统一响应与错误码
├── security.py          # 会话与 CSRF 双提交校验
├── deps.py              # 依赖注入：会话、当前用户、角色守卫、CSRF
├── adapters.py          # UploadFile→FileStorage、flask session 同形适配
├── serializers.py       # 用户/留言作者序列化
├── models.py            # 17 张表（含新增留言三表与项目位置三列）
├── permissions.py       # 对象层权限纯函数（BR-04/06/07）
├── routers/             # 路由层（auth/projects/admin/ai/comments/map/meta）
└── services/            # 业务层（project/query_builder/rag/ops/location）
frontend/                # Vue3 SPA
tests/                   # pytest（FastAPI TestClient，临时库）
legacy_flask/            # 重构前的 Flask 路由/入口（仅存档，不参与运行）
tests_legacy_flask/      # 重构前的 Flask 测试（仅存档）
migrate_fastapi.py       # 旧库增量迁移
seed.py                  # 幂等种子数据
```

## 四、两个新功能

### 1. 项目位置（腾讯地图，非必填）

- 后台项目表单新增「项目位置（可选）」页签：地点描述 + 经纬度 + 「按地址定位」/「使用默认位置」；
- 每个项目详情页都有地图：**未标注位置的项目回落到默认坐标（北京天安门广场 116.39742, 39.909）**并显示“默认位置”徽标，方便演示；
- key 只存放在 `.env` 的 `TENCENT_MAP_KEY`，前端通过 `GET /api/config` 取得（浏览器端 key 本就公开）；
- 服务端提供 `GET /api/map/geocode`、`GET /api/map/reverse` 代理，避免把 WebService key 暴露给第三方。

### 2. 项目留言 / 点赞 / 追评

- 任意已登录角色可发表（游客只读）；内容 1–200 字，UTF-8；
- 留言按**点赞数**倒序（同赞按时间倒序），默认展示前三条，可「加载更多」；
- 追评挂在所属留言下方，按**发表先后**排列；
- 点赞为切换式，`comment_like` 唯一约束防重复，计数冗余在 `project_comment.like_count`；
- 接口：`GET/POST /api/projects/{id}/comments`、`POST /api/comments/{id}/like`、
  `POST /api/comments/{id}/replies`。

## 五、测试

```bash
python -m pytest tests -q          # 13 项接口回归（临时 SQLite，不碰真实库）
python smoke_fastapi.py            # 可选：对运行中的服务做 28 项端到端冒烟
```

## 六、部署（Nginx + Uvicorn）

```bash
# /etc/systemd/system/ich.service
ExecStart=/opt/ich/venv/bin/python /opt/ich/run.py
```

Nginx：站点根目录指向 `frontend/dist`，`/api` 与 `/media` 反代到 `127.0.0.1:8000`，
SPA 路由回退 `try_files $uri $uri/ /index.html`。

---

> 重构前基于 Flask 的模块说明（M2/M3 逐文件说明、Jinja 模板清单等）已归档至
> [docs/legacy_README_M2M3.md](docs/legacy_README_M2M3.md)。