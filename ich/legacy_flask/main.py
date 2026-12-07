# [负责人：周世航（代方成朋合流）| M0 系统路由 | 依据：《系统接口清单》V2.0 API-22 / API-32]
"""系统蓝图（app/main.py，工厂注册无前缀 → 路由写全路径）

API-22 GET /api/stats    公开统计（首页数字 + 省份/门类分布 + 最新项目）
API-32 GET /api/healthz  健康检查（database / ai / uploads 三组件，不发外部网络请求）

stats 字段形状以前端参考桩为准（frontend 消费口径）：
  provinces/category_stats 均为 [{name, project_count}]；regions = 覆盖省份数；
  latest 取 6 条（参考桩口径，md 写 5，前端按数组渲染不受影响）。
省份归属：项目 region 可能是市/县，沿 parent_id 上溯到 province 级再聚合。
"""

from __future__ import annotations

import os

from flask import Blueprint, current_app, jsonify
from sqlalchemy import text

from app import db
from app.models import Category, Project, ProjectStatus, Region, Visibility, now_cn
from app.services import ops_service
from app.services.project_service import fmt_time, serialize_project

main_bp = Blueprint("main", __name__)


def _ok(data=None, message: str = "success"):
    return jsonify(code="OK", message=message, data=data)


def _public_projects():
    return Project.query.filter(
        Project.status == ProjectStatus.PUBLISHED.value,
        Project.visibility == Visibility.PUBLIC.value,
        Project.is_deleted.is_(False),
    )


# ---------------------------------------------------------------------------
# API-22 公开统计
# ---------------------------------------------------------------------------

@main_bp.get("/api/stats")
def stats():
    projects = _public_projects()
    total = projects.count()
    views = sum(p.views or 0 for p in projects.with_entities(Project.views).all())

    # 省份聚合：region 树缓存 + 上溯 province（120 项目规模，纯 Python 足够）
    regions = {r.id: r for r in Region.query.all()}

    def province_of(region_id):
        node = regions.get(region_id)
        seen = set()
        while node is not None and node.id not in seen:
            seen.add(node.id)
            if node.level == "province" or node.parent_id is None:
                return node.name
            node = regions.get(node.parent_id)
        return None

    province_counts: dict[str, int] = {}
    category_counts: dict[int, int] = {}
    for p in projects.with_entities(Project.region_id, Project.category_id).all():
        name = province_of(p.region_id)
        if name:
            province_counts[name] = province_counts.get(name, 0) + 1
        category_counts[p.category_id] = category_counts.get(p.category_id, 0) + 1

    provinces = [{"name": n, "project_count": c}
                 for n, c in sorted(province_counts.items(), key=lambda kv: -kv[1])]
    categories = Category.query.order_by(Category.sort_order, Category.id).all()
    category_stats = [{"name": c.name, "project_count": category_counts.get(c.id, 0)}
                      for c in categories]

    latest = [serialize_project(p) for p in
              _public_projects().order_by(Project.updated_at.desc(), Project.id.desc()).limit(6)]

    return _ok({
        "projects": total,
        "regions": len(provinces),          # 参考桩口径：覆盖省份数
        "categories": len(categories),
        "views": views,
        "provinces": provinces,
        "category_stats": category_stats,
        "latest": latest,
    })


# ---------------------------------------------------------------------------
# API-32 健康检查
# ---------------------------------------------------------------------------

@main_bp.get("/api/healthz")
def healthz():
    # database：SELECT 1 探活
    try:
        db.session.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        current_app.logger.exception("[HEALTHZ] 数据库探活失败")
        database = "error"
    # ai：只查 key 配置，不发网络请求（ops_service.ai_status）
    ai = ops_service.ai_status()
    # uploads：目录存在且可写
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    uploads = "ok" if os.path.isdir(upload_dir) and os.access(upload_dir, os.W_OK) else "error"

    components = {"database": database, "ai": ai, "uploads": uploads}
    status = "ok" if all(v == "ok" for v in components.values()) else "error"
    return _ok({"status": status,
                "time": now_cn().strftime("%Y-%m-%d %H:%M:%S"),
                "components": components})
