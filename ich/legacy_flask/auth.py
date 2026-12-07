# [负责人：周世航（代方成朋合流）| M1 账户路由 | 依据：《系统接口清单》V2.0 API-01~05]
"""账户蓝图（app/auth.py，前缀 /api 由应用工厂注册）

API-01 POST /api/auth/register  公开注册（仅 user/manager，BR-01）
API-02 POST /api/auth/login     登录（Flask-Login 会话，remember 可选）
API-03 POST /api/auth/logout    退出
API-04 GET  /api/me             当前用户 + AI 剩余次数
API-05 POST /api/me             profile / password / deactivate

约定：成功一律 200 信封；失败 abort → 工厂统一错误处理器包 JSON；
写请求由全局 CSRFProtect 校验 X-CSRFToken（BR-10）。
User 序列化同时给 name（md 契约）与 real_name（前端参考桩口径），值相同。
手机号按《数据库表设计》脱敏展示（138****1234）。
"""

from __future__ import annotations

import re
from typing import Optional

from flask import Blueprint, abort, jsonify, request
from flask_login import current_user, login_user, logout_user

from app import db
from app.models import AuditLog, ChatLog, Role, User, UserStatus, now_cn
from app.permissions import login_required
from app.services.project_service import fmt_time

auth_bp = Blueprint("auth", __name__)

_USERNAME_RE = re.compile(r"^[\w\u4e00-\u9fa5-]{3,50}$")  # 字母数字下划线中文连字符
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ---------------------------------------------------------------------------
# 公共工具（admin.py 复用）
# ---------------------------------------------------------------------------

def mask_phone(phone: Optional[str]) -> Optional[str]:
    """脱敏：保留前 3 后 4；不足 7 位原样返回（DB 设计「脱敏展示」）。"""
    if not phone:
        return None
    return phone[:3] + "****" + phone[-4:] if len(phone) >= 7 else phone


def serialize_user(user: User) -> dict:
    """User 公共结构（md §3.1 + 前端 real_name 口径，双键兼容）。"""
    return {
        "id": user.id,
        "username": user.username,
        "name": user.display_name,
        "real_name": user.display_name,
        "role": user.role,
        "status": user.status,
        "phone": mask_phone(user.phone),
        "email": user.email,
        "created_at": fmt_time(user.created_at),
    }


def _ok(data=None, message: str = "success"):
    return jsonify(code="OK", message=message, data=data)


def _body() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _audit(action: str, user_id: Optional[int], detail: str = "") -> None:
    AuditLog.record(action, user_id=user_id, target_type="user",
                    target_id=user_id, detail=detail[:500],
                    ip=request.remote_addr)


# ---------------------------------------------------------------------------
# API-01 注册
# ---------------------------------------------------------------------------

@auth_bp.post("/auth/register")
def register():
    data = _body()
    username = str(data.get("username") or "").strip()
    password = str(data.get("password") or "")
    role = str(data.get("role") or Role.USER.value).strip()
    real_name = str(data.get("real_name") or "").strip() or None
    email = str(data.get("email") or "").strip() or None

    errors = {}
    if not _USERNAME_RE.match(username):
        errors["username"] = "用户名须为 3-50 位字母/数字/下划线/中文/连字符"
    if not 6 <= len(password) <= 128:
        errors["password"] = "密码长度须为 6-128 位"
    if email and (len(email) > 100 or not _EMAIL_RE.match(email)):
        errors["email"] = "邮箱格式不正确"
    if real_name and len(real_name) > 50:
        errors["real_name"] = "姓名不能超过 50 字"
    if errors:
        return jsonify(code="BAD_REQUEST", message="表单校验失败", data={"errors": errors}), 400
    # BR-01：公开注册仅 user/manager；admin/sysadmin 一律 403
    if role not in (Role.USER.value, Role.MANAGER.value):
        abort(403, description="公开注册仅允许普通用户或项目管理者角色")
    if User.query.filter_by(username=username).first() is not None:
        abort(409, description="用户名已被占用")

    user = User(username=username, role=role, real_name=real_name, email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()  # 取 id
    _audit("register", user.id, f"公开注册 role={role}")
    db.session.commit()
    return _ok({"user": serialize_user(user)})


# ---------------------------------------------------------------------------
# API-02 登录 / API-03 退出
# ---------------------------------------------------------------------------

def _safe_redirect(target: Optional[str]) -> str:
    """只允许站内相对路径，防开放重定向。"""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return "/"


@auth_bp.post("/auth/login")
def login():
    data = _body()
    username = str(data.get("username") or "").strip()
    password = str(data.get("password") or "")
    if not username or not password:
        abort(400, description="请输入用户名和密码")
    user = User.query.filter_by(username=username).first()
    if user is None or not user.check_password(password):
        abort(401, description="用户名或密码错误")
    if user.status != UserStatus.ACTIVE.value:
        abort(403, description="账号已被禁用或注销，请联系管理员")
    login_user(user, remember=bool(data.get("remember")))
    _audit("login", user.id, "登录成功")
    db.session.commit()
    return _ok({"user": serialize_user(user),
                "redirect": _safe_redirect(request.args.get("redirect"))})


@auth_bp.post("/auth/logout")
@login_required
def logout():
    uid = current_user.id
    logout_user()
    _audit("logout", uid, "退出登录")
    db.session.commit()
    return _ok({"redirect": "/"})


# ---------------------------------------------------------------------------
# API-04 GET /me / API-05 POST /me
# ---------------------------------------------------------------------------

@auth_bp.get("/me")
@login_required
def me():
    from app.compat import current_app
    limit = current_app.config["AI_DAILY_LIMIT"]
    remaining = max(0, limit - ChatLog.count_today(current_user.id))
    return _ok({"user": serialize_user(current_user), "ai_remaining": remaining})


@auth_bp.post("/me")
@login_required
def update_me():
    data = _body()
    action = str(data.get("action") or "").strip()

    if action == "profile":
        errors = {}
        for field, maxlen in (("real_name", 50), ("email", 100), ("phone", 20)):
            if field in data and data[field] is not None:
                value = str(data[field]).strip()
                if field == "email" and value and not _EMAIL_RE.match(value):
                    errors[field] = "邮箱格式不正确"
                elif field == "phone" and value and not re.fullmatch(r"[\d+\- ]{5,20}", value):
                    errors[field] = "手机号格式不正确"
                elif len(value) > maxlen:
                    errors[field] = f"长度不能超过 {maxlen}"
                else:
                    setattr(current_user, field, value or None)
        if errors:
            return jsonify(code="BAD_REQUEST", message="表单校验失败", data={"errors": errors}), 400
        if any(k in data for k in ("username", "role", "status")):
            abort(400, description="用户名、角色、状态不可在此修改")
        _audit("profile_update", current_user.id, "修改个人资料")
        db.session.commit()
        return _ok({"user": serialize_user(current_user)})

    if action == "password":
        old = str(data.get("old_password") or "")
        new = str(data.get("new_password") or "")
        if not current_user.check_password(old):
            abort(401, description="原密码错误")
        if not 6 <= len(new) <= 128:
            abort(400, description="新密码长度须为 6-128 位")
        current_user.set_password(new)
        _audit("password_change", current_user.id, "修改密码")
        db.session.commit()
        return _ok({"user": serialize_user(current_user)})

    if action == "deactivate":
        uid = current_user.id
        current_user.soft_delete()  # status=deleted + deleted_at（软删除，不物理删）
        _audit("deactivate", uid, "账号注销")
        db.session.commit()
        logout_user()
        return _ok({"message": "账号已注销"})

    abort(400, description="action 须为 profile / password / deactivate")
