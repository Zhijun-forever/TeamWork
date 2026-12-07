# -*- coding: utf-8 -*-
"""账户路由（app/routers/auth.py）——API-01~05。

与 Flask 版契约逐字一致：成功 200 信封；失败 abort → 全局处理器包错误信封；
写请求经 csrf_guard 校验 X-CSRFToken。
登录成功后会话写入签名 Cookie（uid），游客访问写接口得到 401。
"""
from __future__ import annotations

import re
from typing import Optional

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.compat import abort
from app.db import db
from app.deps import csrf_guard, get_db, require_login
from app.models import AuditLog, ChatLog, Role, User, UserStatus
from app.responses import field_errors, ok
from app.security import login_session, logout_session
from app.serializers import EMAIL_RE, USERNAME_RE, serialize_user

router = APIRouter()

PHONE_RE = re.compile(r"^[\d+\- ]{5,20}$")


class RegisterIn(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None
    role: Optional[str] = None
    real_name: Optional[str] = None
    email: Optional[str] = None


class LoginIn(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None
    remember: bool = False


class MeIn(BaseModel):
    action: Optional[str] = None
    real_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    old_password: Optional[str] = None
    new_password: Optional[str] = None


def _audit(request: Request, action: str, user_id: Optional[int], detail: str = "") -> None:
    AuditLog.record(
        action,
        user_id=user_id,
        target_type="user",
        target_id=user_id,
        detail=detail[:500],
        ip=request.client.host if request.client else None,
    )


@router.post("/api/auth/register", dependencies=[Depends(csrf_guard)])
def register(body: RegisterIn, request: Request, dbs: Session = Depends(get_db)):
    username = (body.username or "").strip()
    password = body.password or ""
    role = (body.role or Role.USER.value).strip()
    real_name = (body.real_name or "").strip() or None
    email = (body.email or "").strip() or None

    errors: dict[str, str] = {}
    if not USERNAME_RE.match(username):
        errors["username"] = "用户名须为 3-50 位字母/数字/下划线/中文/连字符"
    if not 6 <= len(password) <= 128:
        errors["password"] = "密码长度须为 6-128 位"
    if email and (len(email) > 100 or not EMAIL_RE.match(email)):
        errors["email"] = "邮箱格式不正确"
    if real_name and len(real_name) > 50:
        errors["real_name"] = "姓名不能超过 50 字"
    if errors:
        return field_errors(errors)

    if role not in (Role.USER.value, Role.MANAGER.value):
        abort(403, "公开注册仅允许普通用户或项目管理者角色")
    if User.query.filter_by(username=username).first() is not None:
        abort(409, "用户名已被占用")

    user = User(username=username, role=role, real_name=real_name, email=email)
    user.set_password(password)
    dbs.add(user)
    dbs.flush()
    _audit(request, "register", user.id, f"公开注册 role={role}")
    dbs.commit()
    return ok({"user": serialize_user(user)})


def _safe_redirect(target: Optional[str]) -> str:
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return "/"


@router.post("/api/auth/login", dependencies=[Depends(csrf_guard)])
def login(body: LoginIn, request: Request, dbs: Session = Depends(get_db)):
    username = (body.username or "").strip()
    password = body.password or ""
    if not username or not password:
        abort(400, "请输入用户名和密码")
    user = User.query.filter_by(username=username).first()
    if user is None or not user.check_password(password):
        abort(401, "用户名或密码错误")
    if user.status != UserStatus.ACTIVE.value:
        abort(403, "账号已被禁用或注销，请联系管理员")
    login_session(request, user.id)
    _audit(request, "login", user.id, "登录成功")
    dbs.commit()
    return ok(
        {
            "user": serialize_user(user),
            "redirect": _safe_redirect(request.query_params.get("redirect")),
        }
    )


@router.post("/api/auth/logout", dependencies=[Depends(csrf_guard)])
def logout(request: Request, user: User = Depends(require_login), dbs: Session = Depends(get_db)):
    uid = user.id
    logout_session(request)
    _audit(request, "logout", uid, "退出登录")
    dbs.commit()
    return ok({"redirect": "/"})


@router.get("/api/me")
def me(user: User = Depends(require_login)):
    from app.config import settings

    limit = settings["AI_DAILY_LIMIT"]
    remaining = max(0, limit - ChatLog.count_today(user.id))
    return ok({"user": serialize_user(user), "ai_remaining": remaining})


@router.post("/api/me", dependencies=[Depends(csrf_guard)])
def update_me(
    body: MeIn, request: Request, user: User = Depends(require_login), dbs: Session = Depends(get_db)
):
    action = (body.action or "").strip()

    if action == "profile":
        errors: dict[str, str] = {}
        for field, maxlen in (("real_name", 50), ("email", 100), ("phone", 20)):
            value = getattr(body, field, None)
            if value is None:
                continue
            value = str(value).strip()
            if field == "email" and value and not EMAIL_RE.match(value):
                errors[field] = "邮箱格式不正确"
            elif field == "phone" and value and not PHONE_RE.match(value):
                errors[field] = "手机号格式不正确"
            elif len(value) > maxlen:
                errors[field] = f"长度不能超过 {maxlen}"
            else:
                setattr(user, field, value or None)
        if errors:
            return field_errors(errors)
        _audit(request, "profile_update", user.id, "修改个人资料")
        dbs.commit()
        return ok({"user": serialize_user(user)})

    if action == "password":
        if not user.check_password(body.old_password or ""):
            abort(401, "原密码错误")
        new = body.new_password or ""
        if not 6 <= len(new) <= 128:
            abort(400, "新密码长度须为 6-128 位")
        user.set_password(new)
        _audit(request, "password_change", user.id, "修改密码")
        dbs.commit()
        return ok({"user": serialize_user(user)})

    if action == "deactivate":
        uid = user.id
        user.soft_delete()
        _audit(request, "deactivate", uid, "账号注销")
        dbs.commit()
        logout_session(request)
        return ok({"message": "账号已注销"})

    abort(400, "action 须为 profile / password / deactivate")