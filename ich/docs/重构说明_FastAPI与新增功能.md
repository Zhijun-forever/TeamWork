# [重构说明] Flask → FastAPI 迁移与两个新增功能

> 版本：V3.0（2026-11-30）　负责人：周世航
> 关联交付：`app/routers/*`（FastAPI 路由层）、`app/db.py`（ORM 兼容层）、
> `app/services/location_service.py`、`app/routers/comments.py`、
> `frontend/src/components/ProjectLocation.vue`、`frontend/src/components/ProjectComments.vue`

---

## 一、为什么可以"换框架不改契约"

重构前先把 Flask 版的**契约面**量化，再决定"换哪一层"：

| 契约要素 | 处理方式 | 结果 |
| --- | --- | --- |
| URL 路径与 HTTP 方法 | 路由层逐条平移（同名、同方法、同参数名） | 前端零改动 |
| 响应信封 `{code,message,data}` | `app/responses.py` 统一构造；异常经全局处理器包信封 | 字段与错误码不变 |
| 登录态 | flask-login 的 `session[uid]` → 签名 Cookie 会话（同键 `uid`） | 前端只认 Cookie |
| CSRF | 双提交：`GET /api/csrf` + `X-CSRFToken` 头 | 校验口径逐字节一致 |
| 分页/筛选/排序参数 | `app/services/query_builder.py` 原文复用 | 翻页、排序、标签逻辑不变 |
| 密码哈希 | 继续用 `werkzeug.security`（scrypt） | 历史账号免迁移 |

**结论**：业务层（约 1,600 行 service）+ 模型层（17 张表）几乎原样保留，只重写框架接线（约 900 行路由 + 基础设施）。

## 二、分层落点

```
请求 → app/__init__.py（SessionMiddleware / 异常信封）
     → app/routers/*（薄路由：取参 → 依赖守卫 → 调 service → ok()/fail()）
     → app/deps.py（get_current_user / require_roles / csrf_guard）
     → app/services/*（业务规则，未改语义）
     → app/models.py（SQLAlchemy 模型，新增位置列与留言三表）
```

| 文件 | 作用 | 备注 |
| --- | --- | --- |
| `app/config.py` | 配置字典（.env 注入，`settings[...]` 兼容旧写法） | 新增 `TENCENT_MAP_KEY` 等 |
| `app/db.py` | 兼容 `db.Model/Column/relationship/session`、`paginate()` | 让 500 行 models 与 service 不用改写 |
| `app/compat.py` | `abort()` 抛 `HTTPException`；`current_app.config/logger/instance_path` | service 内的 Flask 调用点平移 |
| `app/adapters.py` | `UploadFile → FileStorage`（`.filename/.mimetype/.stream/.save`）；`SessionShim` | 文件校验、浏览去重逻辑不改 |
| `app/responses.py` | 错误码表 + `ok/fail/field_errors` | 中文不转义 |
| `app/security.py` | 会话签发、CSRF 生成与校验 | 登录时**保留** csrf token，避免前端缓存失效 |
| `app/deps.py` | 依赖注入（用户、角色、CSRF） | 路由不再出现装饰器 |

旧 Flask 入口与路由（`legacy_flask/`）只存档不运行；对应用法：
`role_required(...)` → `Depends(require_roles(...))`；`login_required` → `Depends(require_login)`；
`@csrf` → 路由 `dependencies=[Depends(csrf_guard)]`。

## 三、数据库增量（`migrate_fastapi.py`，幂等）

```sql
ALTER TABLE project ADD COLUMN location_lng FLOAT;          -- 经度（非必填）
ALTER TABLE project ADD COLUMN location_lat FLOAT;          -- 纬度（非必填）
ALTER TABLE project ADD COLUMN location_address VARCHAR(200); -- 地点描述
CREATE TABLE project_comment (...);   -- 留言：like_count、is_deleted
CREATE TABLE comment_reply (...);     -- 追评：comment_id、created_at
CREATE TABLE comment_like (...);      -- 点赞：UNIQUE(comment_id,user_id)
```

`db.create_all()` 只建缺失表，不改旧表，因此三列由迁移脚本补齐；脚本可重复执行。

## 四、新功能一：项目位置（腾讯地图）

**数据流**：后台表单填地址 →（可选）`GET /api/map/geocode` 取经纬度 → multipart 提交 →
`location_service.apply_location()` 校验并写库 → 详情 `GET /api/projects/{id}` 返回
`data.location = {address,lng,lat,has_coords}` 或 `null`。

**非必填语义**（关键）：

| 填写情况 | 详情页表现 |
| --- | --- |
| 全空 | 地图与文字都回落到**默认坐标（北京天安门广场）**，并标注"默认位置"徽标 |
| 只有地址 | 显示地址文字，地图标注在默认坐标（标注状态为"默认位置"） |
| 地址 + 坐标 | 地图打点在真实发祥地 |
| 只有经纬度 | 允许，地图打点 |
| 经度/纬度只填一个、或超范围 | 400，字段级错误 `location` |

> 兜底坐标由 `.env` 的 `DEFAULT_LOCATION_ADDRESS / DEFAULT_LOCATION_LNG / DEFAULT_LOCATION_LAT` 控制（默认北京天安门广场 116.39742, 39.909），
> 数据库里仍是 NULL（保持"非必填"的数据语义），只在序列化层回落，因此随时可改回贵州或真实地址。

**实现要点**：

1. key 不入前端源码：`.env` 的 `TENCENT_MAP_KEY` → `GET /api/config` → 前端动态加载 JS SDK；
2. 降级：key 白名单未配置 / 网络失败 → 显示"地图加载失败"+「在腾讯地图中打开」外链，页面不报错；
3. 后台「按地址定位」走服务端代理（`requests` 调 `apis.map.qq.com/ws/geocoder/v1`），
   避免把 WebService 调用散落到浏览器；未登录不可调用（`require_login`）。

## 五、新功能二：留言 / 点赞 / 追评

**接口**

| 方法 | 路径 | 权限 | 说明 |
| --- | --- | --- | --- |
| GET | `/api/projects/{id}/comments` | 公开 | `page/per_page`，默认 `per_page=3`；按 `like_count DESC, created_at DESC` |
| POST | `/api/projects/{id}/comments` | 登录 | 1–200 字；返回完整留言对象 |
| POST | `/api/comments/{id}/like` | 登录 | 切换式，返回 `{liked, like_count}` |
| POST | `/api/comments/{id}/replies` | 登录 | 追评 1–200 字，挂在该留言下 |

**排序与展示**

- 留言：`like_count` 倒序；同赞按发表时间倒序；默认 3 条 + `has_more` 控制"加载更多"；
- 追评：`created_at` 正序（先发表的在上），随留言一起返回，前端缩进展示；
- 点赞：`comment_like` 唯一约束 + `like_count` 冗余计数，避免每次 COUNT。

**边界**：游客只读；空内容/超 200 字 → 400；对不可见项目留言 → 404（防探测）；
重复点赞 → 取消；留言/追评均记录作者昵称与角色标签。

## 六、验证记录

| 项 | 命令 | 结果 |
| --- | --- | --- |
| 接口回归 | `python -m pytest tests -q` | **13 passed** |
| 端到端冒烟 | `python smoke_fastapi.py` | **28/28 通过**（含留言排序、追评顺序、CSRF、越权 403、游客 401） |
| 位置全链路 | `python smoke_project_location.py` | 创建/清空/非法坐标 三条路径通过，测试数据自动清理 |
| 前端构建 | `pnpm run build` | 成功，`ProjectDetailView` / `ProjectFormView` 产物含新分区 |

## 七、回滚方式

1. 代码：`E:\DeepSeekWorkPlace\backups\ich_flask_20261130_122556.tar.gz`（含 `.env`、`instance/app.db`、`uploads`、`frontend`）；
2. 数据库：迁移只做**新增**（三列 + 三表），旧 Flask 代码可继续运行，无需回滚数据；
3. 部署：把 `ich.service` 的 ExecStart 改回 `run_flask.py` 并重启即可。