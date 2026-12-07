# -*- coding: utf-8 -*-
"""统一响应信封（V2.0 契约：{code, message, data}，中文不转义）。"""
from __future__ import annotations

from typing import Any, Optional

from fastapi.responses import JSONResponse

#: HTTP 状态 → 契约错误码（与 Flask 版工厂保持一致）
ERROR_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    413: "FILE_TOO_LARGE",
    429: "TOO_MANY_REQUESTS",
    500: "INTERNAL_ERROR",
    503: "SERVICE_UNAVAILABLE",
}


def ok(data: Any = None, message: str = "success", status_code: int = 200) -> JSONResponse:
    """成功信封：接口约定下 HTTP 一律 200（含创建成功）。"""
    return JSONResponse(
        {"code": "OK", "message": message, "data": data}, status_code=status_code
    )


def fail(
    status_code: int,
    message: str,
    data: Optional[Any] = None,
    code: Optional[str] = None,
) -> JSONResponse:
    """失败信封（错误处理器与个别路由直接返回时使用）。"""
    return JSONResponse(
        {
            "code": code or ERROR_CODES.get(status_code, "ERROR"),
            "message": message,
            "data": data,
        },
        status_code=status_code,
    )


def field_errors(errors: dict, message: str = "表单校验失败") -> JSONResponse:
    """400 + data.errors 逐字段提示（契约例外，前端表单依赖此形状）。"""
    return JSONResponse(
        {"code": "BAD_REQUEST", "message": message, "data": {"errors": dict(errors)}},
        status_code=400,
    )