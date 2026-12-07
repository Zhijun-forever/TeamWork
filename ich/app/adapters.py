# -*- coding: utf-8 -*-
"""上传文件与 Flask 会话的适配器（app/adapters.py）

服务层按 werkzeug FileStorage 与 flask session 编写，这里提供同形薄包装，
使 ProjectService 的校验/落盘/浏览去重逻辑无需改写。
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Optional

from fastapi import UploadFile


class UploadedFile:
    """werkzeug.datastructures.FileStorage 的最小同形实现。

    服务层用到的属性/方法：filename、mimetype、stream（seek/tell/read）、save(dst)。
    """

    def __init__(self, upload: Optional[UploadFile]):
        self._upload = upload
        self.filename = (upload.filename or "") if upload is not None else ""
        self.mimetype = (upload.content_type or "application/octet-stream") if upload else ""
        self.stream = upload.file if upload is not None else None

    def save(self, dst: str | Path) -> None:
        dst = Path(dst)
        self.stream.seek(0)
        with open(dst, "wb") as target:
            shutil.copyfileobj(self.stream, target)

    def read(self, size: int = -1) -> bytes:
        return self.stream.read(size)


def wrap_uploads(uploads) -> list[UploadedFile]:
    return [UploadedFile(item) for item in uploads or []]


class SessionShim:
    """Flask 风格 session 的最小同形实现（view_detail 的浏览去重用）。

    真实存储在 starlette 的签名 Cookie 会话里，只写入 JSON 可序列化值。
    """

    def __init__(self, session: dict):
        self._session = session
        self.modified = False

    def get(self, key: str, default: Any = None) -> Any:
        return self._session.get(key, default)

    def __getitem__(self, key: str) -> Any:
        return self._session[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self._session[key] = value
        self.modified = True