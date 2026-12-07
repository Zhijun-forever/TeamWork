# -*- coding: utf-8 -*-
"""FastAPI 路由包。"""
from __future__ import annotations

from fastapi import APIRouter

from app.routers import admin, ai, auth, comments, map as map_router, meta, projects

api_router = APIRouter()
api_router.include_router(meta.router)
api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(admin.router)
api_router.include_router(ai.router)
api_router.include_router(comments.router)
api_router.include_router(map_router.router)

__all__ = ["api_router"]