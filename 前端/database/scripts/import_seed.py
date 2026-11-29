#!/usr/bin/env python3
"""
非遗数字化管理平台 · V1.1 14 表种子导入脚本
==========================================

只使用《数据库表设计 V1.1》规定的 14 张表，不创建资源库/传承人/通知等扩展表。

用法：
  cd database
  python scripts/import_seed.py --db ../backend-stub/instance/feiyi.db --reset --demo
  python scripts/import_seed.py --db ../instance/feiyi.db --reset

数据来源：
  database/seed/projects.json   # 120 个 curated 项目（含详情/标签/媒体）
  database/seed/categories.json
  database/seed/stats.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
import sys
from pathlib import Path

try:
    from werkzeug.security import generate_password_hash
except ImportError:
    generate_password_hash = None

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SEED = ROOT / "seed"
SCHEMA = ROOT / "schema.sql"
DEMO_PASSWORD = "123456"


def now() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def days_ago(days: int, hour: int = 10) -> str:
    value = dt.datetime.now() - dt.timedelta(days=days)
    return value.replace(hour=hour, minute=(days * 7) % 60, second=0, microsecond=0).strftime(
        "%Y-%m-%d %H:%M:%S"
    )


def load(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def hash_password(password: str) -> str:
    return generate_password_hash(password) if generate_password_hash else "!"


def create_user(conn, username, password, role, name, email, status="active"):
    return conn.execute(
        """INSERT INTO user(username,password_hash,role,real_name,phone,email,status,created_at,updated_at)
           VALUES (?,?,?,?,'',?,?,?,?)""",
        (username, hash_password(password) if password else "!", role, name, email, status, days_ago(60), now()),
    ).lastrowid


def demo_status(index: int, demo: bool) -> str:
    if not demo:
        return "published"
    if index % 17 == 0:
        return "pending"
    if index % 23 == 0:
        return "draft"
    if index % 31 == 0:
        return "archived"
    if index % 37 == 0:
        return "rejected"
    return "published"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=str(ROOT / "feiyi.db"))
    parser.add_argument("--seed", default=str(DEFAULT_SEED))
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()

    db_path = Path(args.db).resolve()
    seed_dir = Path(args.seed).resolve()
    if not SCHEMA.exists():
        print(f"找不到 schema.sql：{SCHEMA}", file=sys.stderr)
        return 1
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if args.reset and db_path.exists():
        db_path.unlink()
        print(f"已删除旧数据库：{db_path}")

    projects = load(seed_dir / "projects.json")
    categories = load(seed_dir / "categories.json")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))

    with conn:
        if args.demo:
            if generate_password_hash is None:
                print("警告：未安装 Werkzeug，测试账号将不可登录")
            users = [
                {"id": create_user(conn, "sysadmin", DEMO_PASSWORD, "sysadmin", "系统管理员", "sysadmin@example.org"), "role": "sysadmin"},
                {"id": create_user(conn, "admin01", DEMO_PASSWORD, "admin", "陈立", "admin01@example.org"), "role": "admin"},
                {"id": create_user(conn, "manager01", DEMO_PASSWORD, "manager", "赵敏", "manager01@example.org"), "role": "manager"},
                {"id": create_user(conn, "user01", DEMO_PASSWORD, "user", "林晓", "user01@example.org"), "role": "user"},
            ]
        else:
            users = [
                {
                    "id": create_user(conn, "system", "", "sysadmin", "系统导入账号", "system@example.invalid", "disabled"),
                    "role": "sysadmin",
                }
            ]

        # 门类
        category_ids = {}
        for index, item in enumerate(categories):
            category_ids[item["name"]] = conn.execute(
                "INSERT INTO category(name,code,description,sort_order) VALUES (?,?, '', ?)",
                (item["name"], f"C{index + 1:02d}", index + 1),
            ).lastrowid

        # 地区：省 + 项目完整地区串
        province_ids = {}
        for index, name in enumerate(sorted({p["province"] for p in projects})):
            province_ids[name] = conn.execute(
                "INSERT INTO region(name,parent_id,level,sort_order) VALUES (?,NULL,'province',?)",
                (name, index + 1),
            ).lastrowid
        region_ids = {}
        for project in projects:
            name = project["region"]
            if name in region_ids:
                continue
            province = project["province"]
            if name == province:
                region_ids[name] = province_ids[province]
            else:
                region_ids[name] = conn.execute(
                    "INSERT INTO region(name,parent_id,level,sort_order) VALUES (?,?,'city',?)",
                    (name, province_ids[province], len(region_ids) + 1),
                ).lastrowid

        # 标签
        tag_ids = {}
        for index, name in enumerate(sorted({tag for p in projects for tag in p.get("tags", [])})):
            tag_ids[name] = conn.execute(
                "INSERT INTO tag(name,created_at) VALUES (?,?)", (name, days_ago(90))
            ).lastrowid

        managers = [u["id"] for u in users if u["role"] == "manager"] or [users[0]["id"]]
        project_ids = []
        for index, project in enumerate(projects):
            status = demo_status(index, args.demo)
            age = (index % 18) + 1 if status == "pending" else (index * 37) % 240 + 1
            visibility = "internal" if status == "draft" else "public"
            project_id = conn.execute(
                """INSERT INTO project(title,summary,cover_image,region_id,category_id,level,status,visibility,
                                       owner_id,views,created_at,updated_at,published_at,archived_at,is_deleted,deleted_at)
                   VALUES (?,?,?,?,?,'国家级',?,?,?,?,?,?,?,?,0,NULL)""",
                (
                    project["name"],
                    project.get("summary") or "",
                    project.get("cover") or "",
                    region_ids[project["region"]],
                    category_ids[project["category"]],
                    status,
                    visibility,
                    managers[index % len(managers)],
                    1200 + (index * 37) % 20000,
                    days_ago(age + 2),
                    days_ago(age),
                    days_ago(age) if status in ("published", "archived") else None,
                    days_ago(max(1, age - 5)) if status == "archived" else None,
                ),
            ).lastrowid
            project_ids.append(project_id)
            conn.execute(
                """INSERT INTO project_detail(project_id,content,history,inheritance,protection,source_url,updated_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (
                    project_id,
                    project.get("content") or "",
                    project.get("history") or "",
                    project.get("inheritance") or "",
                    project.get("protection") or "",
                    project.get("source_url") or "",
                    days_ago(age),
                ),
            )
            for tag in project.get("tags") or []:
                if tag in tag_ids:
                    conn.execute(
                        "INSERT OR IGNORE INTO project_tag(project_id,tag_id) VALUES (?,?)",
                        (project_id, tag_ids[tag]),
                    )
            for media in project.get("media") or []:
                conn.execute(
                    """INSERT INTO media_asset(project_id,type,path,mime,size,is_cover,uploaded_by,created_at)
                       VALUES (?,'image',?,?,?,?,?,?)""",
                    (
                        project_id,
                        media.get("path") or "",
                        media.get("mime") or "image/jpeg",
                        media.get("size") or 0,
                        1 if media.get("is_cover") else 0,
                        users[0]["id"],
                        days_ago(age),
                    ),
                )

        # 演示业务数据（14 表内）
        if args.demo and project_ids:
            admin_id = next((u["id"] for u in users if u["role"] == "admin"), users[0]["id"])
            manager_id = managers[0]
            for index, status in enumerate(["pending", "pending", "pending", "approved", "approved"]):
                conn.execute(
                    """INSERT OR IGNORE INTO certification(user_id,project_id,status,applied_at,reviewed_by,reviewed_at,comment)
                       VALUES (?,?,?,?,?,?,?)""",
                    (
                        manager_id,
                        project_ids[(index + 2) % len(project_ids)],
                        status,
                        days_ago(index + 1, 10),
                        admin_id if status != "pending" else None,
                        days_ago(index + 1, 16) if status != "pending" else None,
                        "材料完整" if status == "approved" else "",
                    ),
                )
            for index, action in enumerate(["approve", "reject", "submit"]):
                conn.execute(
                    """INSERT INTO review_record(project_id,action,from_status,to_status,reviewer_id,comment,created_at)
                       VALUES (?,?,?,?,?,?,?)""",
                    (
                        project_ids[(index + 8) % len(project_ids)],
                        action,
                        "pending" if action in ("approve", "reject") else "draft",
                        "published" if action == "approve" else "rejected" if action == "reject" else "pending",
                        admin_id,
                        "资料完整，同意发布" if action == "approve" else "补充保护单位材料" if action == "reject" else "提交审核",
                        days_ago(index + 2, 11),
                    ),
                )
            conn.execute(
                """INSERT INTO edit_request(project_id,requester_id,reason,status,created_at)
                   VALUES (?,?,?,'pending',?)""",
                (project_ids[5 % len(project_ids)], manager_id, "补充年度传承活动记录。", days_ago(1, 15)),
            )
            for action, target, detail in [
                ("approve_project", "project", "审核通过项目"),
                ("login", "user", "账号密码登录"),
                ("submit_project", "project", "提交项目审核"),
                ("backup", "system", "生成数据库备份"),
            ]:
                conn.execute(
                    """INSERT INTO audit_log(user_id,action,target_type,target_id,detail,ip,created_at)
                       VALUES (?,?,?,NULL,?,'127.0.0.1',?)""",
                    (admin_id, action, target, detail, days_ago(0)),
                )
            for index, question in enumerate(["贵州有哪些传统音乐类项目？", "苗族刺绣和侗族大歌有什么区别？"]):
                conn.execute(
                    """INSERT INTO chat_log(user_id,question,answer,retrieved_ids,mode,latency_ms,tokens,created_at)
                       VALUES (?,?,?,'[]','rag',820,168,?)""",
                    (users[-1]["id"], question, "示例回答，正式环境由后端接入 RAG。", days_ago(0, 9 + index)),
                )

    counts = {}
    for table in [
        "user", "region", "category", "tag", "project", "project_detail", "project_tag",
        "media_asset", "certification", "review_record", "edit_request", "knowledge_chunk",
        "chat_log", "audit_log",
    ]:
        counts[table] = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    conn.close()

    print(f"\n导入完成：{db_path}")
    for table, count in counts.items():
        print(f"  {table:<18} {count:>6}")
    if args.demo:
        print("\n测试账号（仅本地）：sysadmin / admin01 / manager01 / user01，密码 123456")
    print("\n注意：V1.1 14 表不包含资源库、传承人、图片许可和通知表。")
    print("项目图片在 media_asset.path，图片文件从项目根目录 media/ 提供。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())