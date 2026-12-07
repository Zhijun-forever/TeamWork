# [负责人：周世航 | 应用工厂（FastAPI 版）| 配置/中间件/路由注册/统一错误响应]
"""应用工厂（app/__init__.py，FastAPI）

对应 Flask 版职责，一一迁移：
- 统一配置：app/config.py（.env 注入；SQLite→MySQL 只改 DATABASE_URL）；
- 中间件：签名 Cookie 会话（starlette SessionMiddleware，HttpOnly + SameSite=Lax）；
- 路由注册：app/routers/*（auth / projects / admin / ai / comments / map / meta）；
- 统一错误响应：HTTPException / 参数校验错误 / 未捕获异常一律包
  ``{"code", "message", "data"}``；中文不转义；
- 生命周期：启动时建表（幂等）并确保 instance/uploads/backups 目录存在。
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from app.config import BACKUP_DIR, INSTANCE_DIR, UPLOAD_FOLDER, settings
from app.db import db
from app.deps import get_db
from app.responses import fail

logger = logging.getLogger("ich")

__all__ = ["create_app", "app", "db", "settings"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    for directory in (INSTANCE_DIR, UPLOAD_FOLDER, BACKUP_DIR):
        directory.mkdir(parents=True, exist_ok=True)
    db.create_all()  # 幂等建表（新增留言/位置表自动补齐；已有表不重建）
    logger.info("[启动] 数据库与上传目录就绪：%s", INSTANCE_DIR)
    yield


def _validation_errors(exc: RequestValidationError) -> dict[str, str]:
    errors: dict[str, str] = {}
    for item in exc.errors():
        location = item.get("loc") or ()
        field = str(location[-1]) if location else "body"
        errors.setdefault(field, item.get("msg") or "参数不合法")
    return errors


def create_app() -> FastAPI:
    app = FastAPI(
        title="非遗数字化管理平台 API",
        version="3.0.0",
        description="Flask → FastAPI 重构版：项目/审核/检索/RAG 问答/留言/地图位置",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        SessionMiddleware,
        secret_key=settings["SECRET_KEY"],
        session_cookie="session",
        max_age=14 * 24 * 3600,
        same_site="lax",
        https_only=bool(settings.get("SESSION_COOKIE_SECURE", False)),
    )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException):
        message = exc.detail if isinstance(exc.detail, str) and exc.detail else "请求失败"
        if exc.status_code == 400 and "CSRF" in message:
            message = "CSRF 校验失败：缺少 X-CSRFToken 或会话已过期，请刷新页面重试"
        return fail(exc.status_code, message)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError):
        return fail(400, "请求参数有误", data={"errors": _validation_errors(exc)})

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception):
        logger.exception("未处理异常：%s", exc)
        return fail(500, "服务器内部错误，请稍后重试或联系系统管理员")

    # 逐个子路由直接注册（FastAPI 0.165 的嵌套 include 生成惰性 _IncludedRouter，需平铺）；
    # router 级 get_db 依赖保证每个请求结束时清理 scoped_session。
    from app.routers.admin import router as admin_router
    from app.routers.ai import router as ai_router
    from app.routers.auth import router as auth_router
    from app.routers.comments import router as comments_router
    from app.routers.map import router as map_router
    from app.routers.meta import router as meta_router
    from app.routers.projects import router as projects_router

    for _router in (
        meta_router,
        auth_router,
        projects_router,
        admin_router,
        ai_router,
        comments_router,
        map_router,
    ):
        app.include_router(_router, dependencies=[Depends(get_db)])

    @app.get("/", include_in_schema=False)
    def index():
        return {
            "service": "非遗数字化管理平台 API（FastAPI）",
            "docs": "/api/docs",
            "healthz": "/api/healthz",
        }

    return app


app = create_app()