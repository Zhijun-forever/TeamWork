# -*- coding: utf-8 -*-
"""Flask → FastAPI 兼容垫片（app/compat.py）

只做三件事：
1. ``abort(code, description)``：服务层大量 ``abort(403, description=...)``，
   统一抛 fastapi.HTTPException，由全局处理器包成 V2.0 错误信封；
2. ``current_app``：提供 ``.config``（字典式）、``.logger``、``.instance_path``；
3. ``UserMixin``：替代 flask_login.UserMixin 的最小实现（models.User 继承它）。
"""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import HTTPException

from app.config import INSTANCE_DIR, settings

_DEFAULT_MESSAGES = {
    400: "请求参数有误",
    401: "未登录或会话已过期，请先登录",
    403: "无权执行该操作",
    404: "资源不存在",
    405: "请求方法不被允许",
    409: "操作与当前状态冲突",
    413: "上传文件过大",
    429: "请求过于频繁",
    500: "服务器内部错误",
    503: "服务暂不可用",
}


def abort(code: int, description: Optional[str] = None) -> None:
    """等价于 Flask 的 abort：抛出带中文描述的 HTTPException。"""
    raise HTTPException(status_code=code, detail=description or _DEFAULT_MESSAGES.get(code, "请求失败"))


class _CurrentApp:
    """current_app 的最小替身（服务层只需要 config / logger / instance_path）。"""

    config = settings
    instance_path = str(INSTANCE_DIR)

    @property
    def logger(self) -> logging.Logger:
        logger = logging.getLogger("ich")
        if not logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(
                logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
            )
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger


current_app = _CurrentApp()


class UserMixin:
    """flask_login.UserMixin 的最小替代（字段由 models.User 提供）。"""

    @property
    def is_authenticated(self) -> bool:
        return True

    @property
    def is_anonymous(self) -> bool:
        return False

    @property
    def is_active(self) -> bool:
        return True

    def get_id(self) -> str:
        return str(self.id)