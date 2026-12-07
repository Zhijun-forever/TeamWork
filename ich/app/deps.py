# -*- coding: utf-8 -*-
"""FastAPI 依赖：数据库会话、当前用户、角色校验、CSRF。"""
from __future__ import annotations

from typing import Optional

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.compat import abort
from app.db import session_scope
from app.models import User, UserStatus
from app.security import validate_csrf


def get_db():
    """请求级数据库会话（scoped_session，结束时 remove）。"""
    yield from session_scope()


def get_current_user(request: Request, db: Session = Depends(get_db)) -> Optional[User]:
    """从签名 Cookie 会话还原当前用户；禁用/注销账号视为未登录。"""
    uid = request.session.get("uid")
    if not uid:
        return None
    try:
        user = db.get(User, int(uid))
    except (TypeError, ValueError):
        request.session.clear()
        return None
    if user is None or user.status != UserStatus.ACTIVE.value:
        request.session.clear()
        return None
    return user


def require_login(user: Optional[User] = Depends(get_current_user)) -> User:
    """任意已登录角色（游客除外）。"""
    if user is None:
        abort(401, "未登录或会话已过期，请先登录")
    return user  # type: ignore[return-value]


def require_roles(*roles: str, message: Optional[str] = None):
    """角色白名单依赖工厂：require_roles("admin", "sysadmin")。"""

    def dependency(user: User = Depends(require_login)) -> User:
        if user.role not in roles:
            abort(403, message or f"需要 {' / '.join(roles)} 角色才能执行此操作")
        return user

    return dependency


#: 常用角色依赖
require_admin = require_roles("admin", "sysadmin")
require_sysadmin = require_roles("sysadmin")
require_manager = require_roles("manager")


def csrf_guard(request: Request) -> None:
    """写操作 CSRF 校验依赖（POST/PUT/PATCH/DELETE 路由挂上即可）。"""
    validate_csrf(request)