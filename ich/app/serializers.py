# -*- coding: utf-8 -*-
"""用户序列化与校验正则（auth / admin 路由共用；自 Flask 版 app/auth.py 迁出）。"""
from __future__ import annotations

import re
from typing import Optional

from app.models import User
from app.services.project_service import fmt_time

USERNAME_RE = re.compile(r"^[\w\u4e00-\u9fa5-]{3,50}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def mask_phone(phone: Optional[str]) -> Optional[str]:
    """脱敏：保留前 3 后 4（数据库设计「脱敏展示」）。"""
    if not phone:
        return None
    return phone[:3] + "****" + phone[-4:] if len(phone) >= 7 else phone


def serialize_user(user: User) -> dict:
    """User 公共结构（name 与 real_name 双键兼容前端）。"""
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


def serialize_comment_author(user: Optional[User]) -> dict:
    """留言/追评的作者最小信息（前端展示昵称与角色标识）。"""
    if user is None:
        return {"id": None, "name": "已注销用户", "role": "user"}
    return {"id": user.id, "name": user.display_name, "role": user.role}