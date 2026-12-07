# -*- coding: utf-8 -*-
"""系统路由（app/routers/meta.py）

API-22 GET /api/stats     公开统计（首页数字 + 省份/门类分布 + 最新项目）
API-32 GET /api/healthz   健康检查（database / ai / uploads）
GET /api/csrf             CSRF token（前端写请求前获取）
GET /api/config           客户端公开配置（腾讯地图 key / 默认中心点）
"""
from __future__ import annotations

import os

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.compat import current_app
from app.config import settings
from app.db import db
from app.deps import get_db
from app.models import Category, Project, ProjectStatus, Region, Visibility, now_cn
from app.responses import ok
from app.security import issue_csrf
from app.services import ops_service
from app.services.project_service import serialize_project

router = APIRouter()


@router.get("/api/csrf")
def csrf(request: Request):
    return ok({"csrf_token": issue_csrf(request)})


@router.get("/api/config")
def public_config():
    """公开配置：腾讯地图 key 由 .env 注入，前端 JS SDK 动态加载。"""
    return ok(
        {
            "map": {
                "provider": "tencent",
                "key": settings.get("TENCENT_MAP_KEY", ""),
                "center": {
                    "lng": settings.get("TENCENT_MAP_CENTER_LNG", 107.0),
                    "lat": settings.get("TENCENT_MAP_CENTER_LAT", 29.0),
                },
                "enabled": bool(settings.get("TENCENT_MAP_KEY")),
            },
            "site": {"name": "非遗数字化管理平台"},
        }
    )


def _public_projects():
    return Project.query.filter(
        Project.status == ProjectStatus.PUBLISHED.value,
        Project.visibility == Visibility.PUBLIC.value,
        Project.is_deleted.is_(False),
    )


@router.get("/api/stats")
def stats(dbs: Session = Depends(get_db)):
    projects = _public_projects()
    total = projects.count()
    views = sum(p.views or 0 for p in projects.with_entities(Project.views).all())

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

    provinces = [
        {"name": n, "project_count": c}
        for n, c in sorted(province_counts.items(), key=lambda kv: -kv[1])
    ]
    categories = Category.query.order_by(Category.sort_order, Category.id).all()
    category_stats = [
        {"name": c.name, "project_count": category_counts.get(c.id, 0)} for c in categories
    ]

    latest = [
        serialize_project(p)
        for p in _public_projects().order_by(Project.updated_at.desc(), Project.id.desc()).limit(6)
    ]

    return ok(
        {
            "projects": total,
            "regions": len(provinces),
            "categories": len(categories),
            "views": views,
            "provinces": provinces,
            "category_stats": category_stats,
            "latest": latest,
        }
    )


@router.get("/api/healthz")
def healthz(dbs: Session = Depends(get_db)):
    try:
        dbs.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        current_app.logger.exception("[HEALTHZ] 数据库探活失败")
        database = "error"

    ai = ops_service.ai_status()
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    uploads = "ok" if os.path.isdir(upload_dir) and os.access(upload_dir, os.W_OK) else "error"

    components = {"database": database, "ai": ai, "uploads": uploads}
    status = "ok" if all(v == "ok" for v in components.values()) else "error"
    return ok(
        {
            "status": status,
            "time": now_cn().strftime("%Y-%m-%d %H:%M:%S"),
            "components": components,
        }
    )