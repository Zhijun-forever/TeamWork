# -*- coding: utf-8 -*-
"""会话与 CSRF（app/security.py）

契约与 Flask 版保持一致，前端零改动：
- 登录态：签名 Cookie 会话（starlette SessionMiddleware），键 ``uid``；
- CSRF：``GET /api/csrf`` 生成随机 token 存会话并返回，写请求带 ``X-CSRFToken`` 头；
  双提交校验（会话内 token 与请求头逐字节比较）。
"""
from __future__ import annotations

import secrets

from fastapi import Request

from app.compat import abort


def issue_csrf(request: Request) -> str:
    """生成并保存会话级 CSRF token（同一会话内复用，避免多标签页互相失效）。"""
    token = request.session.get("csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf"] = token
    return token


def validate_csrf(request: Request) -> None:
    """写请求 CSRF 校验：请求头与会话 token 必须同时存在且一致。"""
    sent = request.headers.get("X-CSRFToken") or ""
    expected = request.session.get("csrf") or ""
    if not sent or not expected or not secrets.compare_digest(sent, expected):
        abort(400, "CSRF 校验失败：缺少 X-CSRFToken 或会话已过期，请刷新页面重试")


def login_session(request: Request, user_id: int) -> None:
    """登录：会话只保留 uid，但 CSRF token 必须继承（否则前端缓存 token 会失效）。"""
    token = request.session.get("csrf")
    request.session.clear()
    if token:
        request.session["csrf"] = token
    request.session["uid"] = int(user_id)


def logout_session(request: Request) -> None:
    """登出：清 uid 但保留 CSRF token（前端 resetCsrf 后会重新获取，保留更平滑）。"""
    token = request.session.get("csrf")
    request.session.clear()
    if token:
        request.session["csrf"] = token