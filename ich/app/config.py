# -*- coding: utf-8 -*-
"""运行配置（app/config.py）

全部从环境变量/.env 读取，提供字典式访问以兼容既有服务层代码
（services 中大量使用 current_app.config["KEY"] 与 .get("KEY")）。
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"
UPLOAD_FOLDER = INSTANCE_DIR / "uploads"
BACKUP_DIR = INSTANCE_DIR / "backups"

load_dotenv(BASE_DIR / ".env")

MAX_UPLOAD_IMAGE_BYTES = 10 * 1024 * 1024
MAX_UPLOAD_PDF_BYTES = 20 * 1024 * 1024
MAX_CONTENT_LENGTH_BYTES = 25 * 1024 * 1024


def _env(key: str, default: str = "") -> str:
    return os.environ.get(key, default) or default


def _int(key: str, default: int) -> int:
    try:
        return int(os.environ.get(key, "") or default)
    except ValueError:
        return default


database_uri = _env("DATABASE_URL") or f"sqlite:///{INSTANCE_DIR / 'app.db'}"

_CONFIG: dict[str, object] = {
    "SECRET_KEY": _env("SECRET_KEY") or _env("ICH_SECRET_KEY") or "dev-only-insecure-key",
    "SQLALCHEMY_DATABASE_URI": database_uri,
    "DATABASE_URL": database_uri,
    "INSTANCE_DIR": str(INSTANCE_DIR),
    "UPLOAD_FOLDER": str(UPLOAD_FOLDER),
    "BACKUP_DIR": str(BACKUP_DIR),
    "MAX_CONTENT_LENGTH": MAX_CONTENT_LENGTH_BYTES,
    "MAX_UPLOAD_IMAGE_BYTES": MAX_UPLOAD_IMAGE_BYTES,
    "MAX_UPLOAD_PDF_BYTES": MAX_UPLOAD_PDF_BYTES,
    "SESSION_COOKIE_SECURE": _env("SESSION_COOKIE_SECURE", "0") == "1",
    # --- AI ---
    "DASHSCOPE_API_KEY": _env("DASHSCOPE_API_KEY"),
    "QWEN_MODEL": _env("QWEN_MODEL", "qwen3.8-max"),
    "QWEN_BASE_URL": _env(
        "QWEN_BASE_URL", "https://token-plan.maas.qianwenaiapi.com/compatible-mode/v1"
    ),
    "QWEN_MAX_TOKENS": 400,
    "SILICONFLOW_API_KEY": _env("SILICONFLOW_API_KEY"),
    "EMBEDDING_MODEL": _env("EMBEDDING_MODEL", "BAAI/bge-m3"),
    "AI_DAILY_LIMIT": 15,
    "AI_TOP_K": 3,
    # --- 腾讯位置服务（项目位置模块）---
    "TENCENT_MAP_KEY": _env("TENCENT_MAP_KEY"),
    # 默认中心点 / 未标注项目的兜底坐标：北京天安门广场（便于课堂演示，可改回项目所在地）
    "TENCENT_MAP_CENTER_LNG": float(_env("TENCENT_MAP_CENTER_LNG", "116.39742") or 116.39742),
    "TENCENT_MAP_CENTER_LAT": float(_env("TENCENT_MAP_CENTER_LAT", "39.909") or 39.909),
    "DEFAULT_LOCATION_ADDRESS": _env("DEFAULT_LOCATION_ADDRESS", "北京天安门广场"),
    "DEFAULT_LOCATION_LNG": float(_env("DEFAULT_LOCATION_LNG", "116.39742") or 116.39742),
    "DEFAULT_LOCATION_LAT": float(_env("DEFAULT_LOCATION_LAT", "39.909") or 39.909),
    "HOST": _env("HOST", "127.0.0.1"),
    "PORT": _int("PORT", 8000),
    "TESTING": False,
}


class Settings:
    """字典式配置（兼容 current_app.config["X"] / .get("X") / ["X"]）。"""

    def __getitem__(self, key: str):
        try:
            return _CONFIG[key]
        except KeyError as exc:
            raise KeyError(f"配置项不存在：{key}") from exc

    def get(self, key: str, default=None):
        return _CONFIG.get(key, default)

    def __contains__(self, key: str) -> bool:
        return key in _CONFIG

    def items(self):
        return _CONFIG.items()

    def update(self, mapping: dict) -> None:
        _CONFIG.update(mapping)

    def setdefault(self, key: str, default):
        return _CONFIG.setdefault(key, default)


settings = Settings()