# 数据库导入包 · 非遗数字化管理平台

严格按《数据库表设计 V1.1》的 **14 张表**交付，不创建资源库、传承人、媒体许可、通知等文档之外的业务表。

当前 curated 数据：

```text
120 个项目 / 10 个门类 / 34 个地区 / 144 张项目图（media_asset 170 条）
```

## 目录

```text
database/
├─ schema.sql                  # V1.1 14 张表
├─ seed/
│  ├─ projects.json            # 120 个项目 + 详情 + 标签 + 项目媒体
│  ├─ categories.json          # 10 个门类
│  ├─ regions.json             # 项目对应地区
│  ├─ stats.json               # 项目/门类/地区/浏览统计
│  └─ curation-report.json     # 筛选报告
├─ scripts/
│  ├─ import_seed.py           # 建 14 表并导入
│  ├─ curate_seed.py           # 从完整源数据筛选
│  └─ export_media.py          # 复制项目图片到后端静态目录
├─ media/
│  └─ README.md                # 图片放置说明
└─ README.md
```

## 快速开始

```bash
cd database

# 本地联调：建库 + 导入 + 测试账号 + 少量待审/认证/审核记录
python scripts/import_seed.py --db ../backend-stub/instance/feiyi.db --reset --demo

# 正式导入：不创建测试账号，不伪造审核状态
python scripts/import_seed.py --db ../instance/feiyi.db --reset
```

`--demo` 创建：

| 用户名 | 角色 | 密码 |
|---|---|---|
| `sysadmin` | 系统管理员 | `123456` |
| `admin01` | 管理员 | `123456` |
| `manager01` | 项目管理者 | `123456` |
| `user01` | 普通用户 | `123456` |

> 测试账号只用于本地联调。正式环境不要加 `--demo`；管理员账号由后端 CLI 创建。

实测导入行数：

```text
user 4 / region 142 / category 10 / tag 17
project 120 / project_detail 120 / project_tag 360 / media_asset 170
certification 5 / review_record 3 / edit_request 1
knowledge_chunk 0 / chat_log 2 / audit_log 4
```

## 14 张表

严格对应 `prototype-element/docs/数据库表设计.xlsx`：

1. `user`
2. `region`
3. `category`
4. `tag`
5. `project`
6. `project_detail`
7. `project_tag`
8. `media_asset`
9. `certification`
10. `review_record`
11. `edit_request`
12. `knowledge_chunk`
13. `chat_log`
14. `audit_log`

关键约束：

- 主键统一自增整数；
- `project.status`：`draft/pending/published/rejected/archived`；
- `project.visibility`：`public/internal`；
- `project.level`：中文 `国家级/省级/市级/县级`；
- 项目主键用整数，**没有 `heritage_code` 字段**；
- 项目媒体只用 `media_asset.path`，没有作者/许可字段；
- 资源库、传承人、通知不在 14 表内，前端已下线。

## 数据映射

| `projects.json` 字段 | 目标 |
|---|---|
| `name` | `project.title` |
| `summary` | `project.summary` |
| `cover` | `project.cover_image` |
| `region` / `province` | `region`（省 + 完整地区串），`project.region_id` |
| `category` | `category.name` → `project.category_id` |
| `level`（导入固定国家级） | `project.level` |
| `tags` | `tag` + `project_tag` |
| `content/history/inheritance/protection/source_url` | `project_detail` |
| `media[]` | `media_asset(path/mime/size/is_cover)` |
| `source_id` | 仅用于追溯源数据，不进入数据库 |

## 数据集筛选

完整源数据：

```text
1557 项目 / 3057 传承人 / 1114 资源 / 511 图
```

完整数据保留在 `data-pipeline/normalized/` 和 `prototype-element/data/`；全量图片与抓取原始/缓存
已归档到项目外 `C:/Users/StackFF/Desktop/PythonProject/_archive_feiyi_2026-11-27/`。

curated 只输出 14 表能表达的内容：

```bash
cd database
python scripts/curate_seed.py
```

规则：

1. 项目按封面、描述长度、保护单位、图片数打分；
2. 按标题基名去重；
3. 有封面的项目优先，保证 10 个门类、34 个省级地区覆盖；
4. 资源包只用于补充项目摘要/详情和项目图片；
5. 只保留 `assets/media/project/` 下的项目图片；
6. 不生成资源库、传承人、通知表。

输出报告：`database/seed/curation-report.json`。

## 图片怎么给后端

运行图片在项目根目录 `media/`：

```text
media/project/   # 144 张项目图
```

数据库 `media_asset.path` 存 `assets/media/project/...`，后端返回时映射成：

```text
assets/media/project/m0001.jpg  ->  /media/project/m0001.jpg
```

只复制项目引用的图片：

```bash
cd database
python scripts/export_media.py --target ../backend-stub/media
```

V1.1 没有图片作者/许可字段，因此：

- 不在页面展示每张图的作者/许可；
- 需要署名/许可时，另行在内容运营层处理，不能往 14 表里加字段；
- 公网发布前必须确认图片授权范围。

## 后端接法建议

1. 用 Flask-SQLAlchemy + Flask-Migrate，把 `schema.sql` 作为基线；
2. `import_seed.py` 只用于首次灌数据，不作为迁移工具；
3. 建库后执行：
   ```bash
   sqlite3 ../instance/feiyi.db "PRAGMA integrity_check;"
   sqlite3 ../instance/feiyi.db "SELECT status, COUNT(*) FROM project GROUP BY status;"
   ```
4. 接口 JSON 适配见 `frontend/docs/API-CONTRACT.md`；
5. 不要把 `--demo` 的测试账号写进生产配置。

## 范围外功能

以下功能不在 V1.1 数据库/接口范围，已从新前端下线：

- 资源库（`resource` / `resource_media`）
- 传承人实体（`inheritor` / `inheritor_project`）
- 图片许可表（`media_file`）
- 通知中心（`notification`）
- 名录编号字段（`project.heritage_code`）

如果后续要做，必须走新版本数据库设计，不能直接往 V1.1 14 表上加表/加字段。