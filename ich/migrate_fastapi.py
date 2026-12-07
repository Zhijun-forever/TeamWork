# -*- coding: utf-8 -*-
"""FastAPI 重构数据库迁移（幂等）。

Flask → FastAPI 重构新增：
1. project 表三列：location_lng / location_lat / location_address（项目位置，非必填）
2. 三张新表：project_comment（留言）/ comment_reply（追评）/ comment_like（点赞）

执行：``python migrate_fastapi.py``（可重复执行，已存在的列/表自动跳过）
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from app.config import settings  # noqa: E402
from app.db import db  # noqa: E402


def sqlite_path() -> Path:
    uri = settings["SQLALCHEMY_DATABASE_URI"]
    if not uri.startswith("sqlite:///"):
        raise SystemExit("本脚本仅处理 SQLite；MySQL 请用 ALTER TABLE 手工迁移")
    return Path(uri[len("sqlite:///"):])


def add_columns(conn: sqlite3.Connection) -> None:
    existing = {row[1] for row in conn.execute("PRAGMA table_info(project)")}
    columns = {
        "location_lng": "FLOAT",
        "location_lat": "FLOAT",
        "location_address": "VARCHAR(200)",
    }
    for name, ddl in columns.items():
        if name in existing:
            print(f"  project.{name} 已存在，跳过")
            continue
        conn.execute(f"ALTER TABLE project ADD COLUMN {name} {ddl}")
        print(f"  project.{name} 已添加")


def main() -> None:
    path = sqlite_path()
    print(f"数据库：{path}")
    if not path.exists():
        raise SystemExit("数据库文件不存在")

    conn = sqlite3.connect(path)
    try:
        print("1) 补齐 project 位置列")
        add_columns(conn)
        conn.commit()

        print("2) 建新表（留言/追评/点赞）")
        db.create_all()

        tables = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
        ]
        print(f"   当前表（{len(tables)}）：{', '.join(tables)}")
        for table in ("project_comment", "comment_reply", "comment_like"):
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"   {table}: {count} 行")
    finally:
        conn.close()
    print("迁移完成 ✓")


if __name__ == "__main__":
    main()