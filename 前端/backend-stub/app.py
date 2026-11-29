#!/usr/bin/env python3
"""
非遗平台 · 联调参考后端（不是最终后端）
=====================================

目的：让 Vue 前端在不等待完整 Flask 后端的情况下，先把“真实请求链路”跑通。
它直接读取 database/scripts/import_seed.py 生成的 SQLite，实现了联调最常用的接口：
健康检查、CSRF、登录/退出、当前用户、项目列表/详情、统计、分类、资源库、通知、
工作台、用户列表、认证列表、归档修改申请、AI 额度/问答、审核状态流转、备份下载。

运行：
  cd backend-stub
  python -m pip install -r requirements.txt
  python ../database/scripts/import_seed.py --db instance/feiyi.db --reset --demo
  python app.py

然后前端：
  cd ../frontend
  # 新建 .env.local，内容：
  # VITE_USE_MOCK=false
  # VITE_API_BASE_URL=/api
  npm run dev

注意：
  - 这是联调桩，不是生产后端；生产请按 frontend/docs/API-CONTRACT.md 实现。
  - 使用 Flask 签名 Session + 手写 CSRF；正式后端建议 Flask-Login + Flask-WTF。
  - 未实现：新建/编辑项目的完整 multipart、用户创建、认证审批等，返回 501。
"""

from __future__ import annotations

import io
import os
import sqlite3
import secrets
import zipfile
from datetime import datetime
from functools import wraps
from pathlib import Path

from flask import Flask, g, jsonify, request, send_file, send_from_directory, session
from werkzeug.security import check_password_hash, generate_password_hash

BASE = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("FEIYI_DB", BASE / "instance" / "feiyi.db")).resolve()
MEDIA_DIR = (BASE.parent / "media").resolve()
DISABLE_CSRF = os.environ.get("FEIYI_DISABLE_CSRF") == "1"

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,  # 本地 HTTP；生产 HTTPS 时改为 True
    JSON_SORT_KEYS=False,
)
app.json.ensure_ascii = False


class ApiError(Exception):
    def __init__(self, status: int, message: str, code: str = "ERROR"):
        super().__init__(message)
        self.status = status
        self.message = message
        self.code = code


def db() -> sqlite3.Connection:
    if "db" not in g:
        if not DB_PATH.exists():
            raise RuntimeError(
                f"数据库不存在：{DB_PATH}\n"
                "请先运行：python ../database/scripts/import_seed.py "
                "--db instance/feiyi.db --reset --demo"
            )
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def ok(data=None, message="success"):
    return jsonify({"code": "OK", "message": message, "data": data})


def error(status, message, code="ERROR"):
    return jsonify({"code": code, "message": message, "data": None}), status


@app.errorhandler(ApiError)
def handle_api_error(exc: ApiError):
    return error(exc.status, exc.message, exc.code)


@app.errorhandler(404)
def handle_404(_exc):
    if request.path.startswith("/api/"):
        return error(404, "接口不存在", "NOT_FOUND")
    return "Not Found", 404


@app.errorhandler(Exception)
def handle_unexpected(exc):
    if isinstance(exc, ApiError):
        return handle_api_error(exc)
    app.logger.exception("unhandled error")
    return error(500, f"服务器内部错误：{exc}", "INTERNAL_ERROR")


@app.before_request
def csrf_protect():
    if DISABLE_CSRF:
        return None
    if not request.path.startswith("/api/"):
        return None
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return None
    token = request.headers.get("X-CSRFToken") or request.form.get("csrf_token")
    expected = session.get("_csrf")
    if not token or not expected or not secrets.compare_digest(str(token), str(expected)):
        raise ApiError(400, "CSRF token 无效，请先 GET /api/csrf", "CSRF_ERROR")
    return None


@app.after_request
def no_store(response):
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


def rowdict(row):
    return dict(row) if row is not None else None


def media_url(path: str | None) -> str:
    if not path:
        return ""
    if path.startswith("http://") or path.startswith("https://"):
        return path
    if path.startswith("assets/media/"):
        return "/media/" + path[len("assets/media/"):]
    if path.startswith("/"):
        return path
    return "/media/" + path


def current_user():
    uid = session.get("uid")
    if not uid:
        return None
    return rowdict(db().execute("SELECT * FROM user WHERE id = ? AND status = 'active'", (uid,)).fetchone())


def require_user(roles: tuple[str, ...] | None = None):
    user = current_user()
    if not user:
        raise ApiError(401, "请先登录", "UNAUTHORIZED")
    if roles and user["role"] not in roles:
        raise ApiError(403, "当前角色无权执行此操作", "FORBIDDEN")
    return user


def serialize_user(row):
    if not row:
        return None
    return {
        "id": row["id"],
        "username": row["username"],
        "real_name": row["real_name"] or row["username"],
        "role": row["role"],
        "status": row["status"],
        "phone": row["phone"] or "",
        "email": row["email"] or "",
        "created_at": row["created_at"],
    }


def paginate(page, per_page, total, items):
    return {"items": items, "total": total, "page": page, "per_page": per_page}


PROJECT_FROM = """
FROM project p
JOIN region r ON r.id = p.region_id
LEFT JOIN region pr ON pr.id = r.parent_id
JOIN category c ON c.id = p.category_id
JOIN user u ON u.id = p.owner_id
"""


def project_dict(row, tags=None):
    return {
        "id": row["id"],
        "title": row["title"],
        "summary": row["summary"] or "",
        "description": row["summary"] or "",
        "cover": media_url(row["cover_image"]),
        "region": row["region_name"],
        "province": row["province_name"] or row["region_name"],
        "category": row["category_name"],
        "level": row["level"] or "",
        "status": row["status"],
        "visibility": row["visibility"],
        "owner": {
            "id": row["owner_id"],
            "username": row["owner_username"],
            "name": row["owner_real_name"] or row["owner_username"],
        },
        "views": row["views"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "archived_at": row["archived_at"],
        "tags": tags or [],
    }


def tags_for(project_ids):
    if not project_ids:
        return {}
    placeholders = ",".join("?" for _ in project_ids)
    rows = db().execute(
        f"""SELECT pt.project_id, t.name
            FROM project_tag pt JOIN tag t ON t.id = pt.tag_id
            WHERE pt.project_id IN ({placeholders})""",
        tuple(project_ids),
    ).fetchall()
    result = {}
    for row in rows:
        result.setdefault(row["project_id"], []).append(row["name"])
    return result


@app.get("/api/healthz")
def healthz():
    db().execute("SELECT 1").fetchone()
    return ok({"status": "ok", "db": "ok", "ai": "ok"})


@app.get("/api/csrf")
def csrf():
    token = session.get("_csrf") or secrets.token_urlsafe(32)
    session["_csrf"] = token
    return ok({"csrf_token": token})


# ---------------------------------------------------------------- auth
@app.post("/api/auth/login")
def login():
    payload = request.get_json(silent=True) or request.form or {}
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", ""))
    row = db().execute("SELECT * FROM user WHERE username = ?", (username,)).fetchone()
    if not row or row["status"] != "active" or not check_password_hash(row["password_hash"], password):
        raise ApiError(401, "用户名或密码错误", "INVALID_CREDENTIALS")
    session["uid"] = row["id"]
    redirect = "/admin/projects" if row["role"] == "manager" else "/" if row["role"] == "user" else "/admin/dashboard"
    return ok({"user": serialize_user(row), "redirect": redirect})


@app.post("/api/auth/register")
def register():
    payload = request.get_json(silent=True) or request.form or {}
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", ""))
    role = str(payload.get("role", "user"))
    if role not in ("user", "manager"):
        # 公开注册禁止创建管理员；管理员只能由 sysadmin 在用户管理中授权
        raise ApiError(403, "公开注册不能创建管理员，请联系系统管理员授权", "ROLE_FORBIDDEN")
    if not username or not password:
        raise ApiError(400, "请填写用户名和密码", "VALIDATION_ERROR")
    if db().execute("SELECT 1 FROM user WHERE username=?", (username,)).fetchone():
        raise ApiError(409, "用户名已存在", "USERNAME_EXISTS")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor = db().execute(
        """INSERT INTO user(username, password_hash, role, real_name, phone, email, status, created_at, updated_at)
           VALUES (?, ?, ?, ?, '', ?, 'active', ?, ?)""",
        (
            username,
            generate_password_hash(password),
            role,
            payload.get("real_name") or username,
            payload.get("email") or "",
            now,
            now,
        ),
    )
    db().commit()
    row = db().execute("SELECT * FROM user WHERE id=?", (cursor.lastrowid,)).fetchone()
    return ok({"user": serialize_user(row)})


@app.post("/api/auth/logout")
def logout():
    session.clear()
    return ok({"redirect": "/"})


@app.get("/api/me")
def me():
    user = require_user()
    remaining = 15 - db().execute(
        "SELECT COUNT(*) c FROM chat_log WHERE user_id = ? AND date(created_at) = date('now')",
        (user["id"],),
    ).fetchone()["c"]
    return ok({"user": serialize_user(user), "ai_remaining": max(0, remaining)})


@app.post("/api/me")
def update_me():
    user = require_user()
    payload = request.get_json(silent=True) or {}
    action = payload.get("action")
    if action == "password":
        if not payload.get("old_password") or not payload.get("new_password"):
            raise ApiError(400, "请填写原密码与新密码", "VALIDATION_ERROR")
        if not check_password_hash(user["password_hash"], str(payload["old_password"])):
            raise ApiError(401, "原密码错误", "INVALID_PASSWORD")
        db().execute(
            "UPDATE user SET password_hash = ?, updated_at = ? WHERE id = ?",
            (generate_password_hash(str(payload["new_password"])), datetime.now().strftime("%Y-%m-%d %H:%M:%S"), user["id"]),
        )
        db().commit()
        return ok({"message": "密码已更新"})
    db().execute(
        "UPDATE user SET real_name = ?, email = ?, phone = ?, updated_at = ? WHERE id = ?",
        (
            payload.get("real_name") or user["real_name"],
            payload.get("email") or user["email"],
            payload.get("phone") or user["phone"],
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            user["id"],
        ),
    )
    db().commit()
    return ok({"user": serialize_user(db().execute("SELECT * FROM user WHERE id = ?", (user["id"],)).fetchone())})


# ---------------------------------------------------------------- projects
@app.get("/api/projects")
def projects():
    args = request.args
    scope = args.get("scope", "public")
    user = current_user()
    where = ["p.is_deleted = 0"]
    params = []
    if scope == "public":
        where += ["p.status = 'published'", "p.visibility = 'public'"]
    elif scope == "mine":
        if not user:
            raise ApiError(401, "请先登录", "UNAUTHORIZED")
        where.append("p.owner_id = ?")
        params.append(user["id"])
    elif scope == "all":
        if not user or user["role"] not in ("admin", "sysadmin"):
            raise ApiError(403, "无权查看全部项目", "FORBIDDEN")
    else:
        raise ApiError(400, "非法 scope", "VALIDATION_ERROR")

    q = args.get("q", "").strip()
    if q:
        where.append("(p.title LIKE ? OR p.summary LIKE ?)")
        params += [f"%{q}%"] * 2
    if args.get("status"):
        where.append("p.status = ?")
        params.append(args["status"])
    if args.get("region"):
        where.append("r.name LIKE ?")
        params.append(f"%{args['region']}%")
    if args.get("category"):
        where.append("c.name = ?")
        params.append(args["category"])
    if args.get("level"):
        where.append("p.level = ?")
        params.append(args["level"])
    if args.get("tag"):
        where.append("EXISTS (SELECT 1 FROM project_tag pt JOIN tag t ON t.id = pt.tag_id WHERE pt.project_id = p.id AND t.name = ?)")
        params.append(args["tag"])

    sort = args.get("sort", "updated_at")
    order = "ASC" if args.get("order") == "asc" else "DESC"
    sort_map = {
        "views": "p.views",
        "updated_at": "p.updated_at",
        "created_at": "p.created_at",
        "archived_at": "p.archived_at",
    }
    if sort not in sort_map:
        raise ApiError(400, "非法 sort", "VALIDATION_ERROR")
    order_sql = f"{sort_map[sort]} {order}, p.id {order}"
    if sort == "archived_at":
        order_sql = f"p.archived_at IS NULL, {sort_map[sort]} {order}, p.id {order}"

    page = max(1, int(args.get("page", 1) or 1))
    per_page = min(50, max(1, int(args.get("per_page", 12) or 12)))
    where_sql = " AND ".join(where)
    total = db().execute(f"SELECT COUNT(*) c {PROJECT_FROM} WHERE {where_sql}", params).fetchone()["c"]
    rows = db().execute(
        f"""SELECT p.*, r.name AS region_name, pr.name AS province_name,
                   c.name AS category_name, u.username AS owner_username, u.real_name AS owner_real_name
            {PROJECT_FROM}
            WHERE {where_sql}
            ORDER BY {order_sql}
            LIMIT ? OFFSET ?""",
        params + [per_page, (page - 1) * per_page],
    ).fetchall()
    tag_map = tags_for([row["id"] for row in rows])
    items = [project_dict(row, tag_map.get(row["id"], [])) for row in rows]
    return ok(paginate(page, per_page, total, items))


def get_project_row(project_id: int):
    return db().execute(
        f"""SELECT p.*, r.name AS region_name, pr.name AS province_name,
                   c.name AS category_name, u.username AS owner_username, u.real_name AS owner_real_name
            {PROJECT_FROM} WHERE p.id = ?""",
        (project_id,),
    ).fetchone()


def staff(user):
    return user and user["role"] in ("admin", "sysadmin")


def can_manage(user, row):
    return bool(user) and (staff(user) or row["owner_id"] == user["id"])


def permissions_for(user, project_id: int):
    row = get_project_row(project_id)
    if not row:
        return {}
    return {
        "can_edit": can_manage(user, row) and row["status"] != "archived",
        "can_review": staff(user) and row["status"] == "pending",
        "can_archive": staff(user) and row["status"] == "published",
        "can_restore": staff(user) and row["status"] == "archived",
        "can_submit": can_manage(user, row) and row["status"] in ("draft", "rejected"),
    }


@app.get("/api/projects/<int:project_id>")
def project_detail(project_id):
    user = current_user()
    row = get_project_row(project_id)
    if not row:
        raise ApiError(404, "项目不存在", "NOT_FOUND")
    visible = (row["status"] == "published" and row["visibility"] == "public") or can_manage(user, row)
    if not visible:
        raise ApiError(403, "无权查看该项目", "FORBIDDEN")
    db().execute("UPDATE project SET views = views + 1 WHERE id = ?", (project_id,))
    db().commit()
    detail = rowdict(db().execute("SELECT * FROM project_detail WHERE project_id = ?", (project_id,)).fetchone()) or {}
    tag_map = tags_for([project_id])
    media_rows = db().execute(
        """SELECT id, path, mime, size, is_cover, created_at
           FROM media_asset WHERE project_id = ?
           ORDER BY is_cover DESC, id ASC""",
        (project_id,),
    ).fetchall()
    media = [
        {
            "id": item["id"],
            "url": media_url(item["path"]),
            "caption": "",
            "mime": item["mime"] or "",
            "size": item["size"] or 0,
            "is_cover": bool(item["is_cover"]),
        }
        for item in media_rows
    ]
    reviews = [
        dict(item)
        for item in db().execute(
            """SELECT rr.id, rr.action, rr.from_status, rr.to_status, rr.comment, rr.created_at,
                      u.username AS reviewer_name
               FROM review_record rr JOIN user u ON u.id = rr.reviewer_id
               WHERE rr.project_id = ? ORDER BY rr.created_at DESC""",
            (project_id,),
        ).fetchall()
    ]
    project = project_dict(row, tag_map.get(project_id, []))
    project["views"] += 1
    return ok(
        {
            "project": project,
            "detail": {
                "content": detail.get("content") or "",
                "history": detail.get("history") or "",
                "inheritance": detail.get("inheritance") or "",
                "protection": detail.get("protection") or "",
                "source_url": detail.get("source_url") or "",
            },
            "tags": tag_map.get(project_id, []),
            "media": media,
            "review_records": reviews,
            "permissions": permissions_for(user, project_id),
        }
    )


@app.post("/api/projects/<int:project_id>/status")
def project_status(project_id):
    user = require_user()
    row = get_project_row(project_id)
    if not row:
        raise ApiError(404, "项目不存在", "NOT_FOUND")
    if not can_manage(user, row):
        raise ApiError(403, "无权操作该项目", "FORBIDDEN")
    payload = request.get_json(silent=True) or request.form or {}
    action = payload.get("action")
    comment = str(payload.get("comment", ""))
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    from_status = row["status"]
    targets = {
        "submit": ("pending", ("draft", "rejected")),
        "approve": ("published", ("pending",)),
        "reject": ("rejected", ("pending",)),
        "archive": ("archived", ("published",)),
        "restore": ("published", ("archived",)),
    }
    if action == "reject" and not comment.strip():
        raise ApiError(400, "驳回必须填写意见", "VALIDATION_ERROR")
    if action in ("approve", "reject", "archive", "restore") and not staff(user):
        raise ApiError(403, "无权执行该操作", "FORBIDDEN")
    if action not in targets:
        raise ApiError(400, "非法操作", "INVALID_ACTION")
    to_status, allowed = targets[action]
    if from_status not in allowed:
        raise ApiError(409, "当前状态不能执行该操作", "STATUS_CONFLICT")
    db().execute(
        "UPDATE project SET status = ?, visibility = ?, updated_at = ?, published_at = CASE WHEN ? = 'published' THEN ? ELSE published_at END, archived_at = CASE WHEN ? = 'archived' THEN ? ELSE NULL END WHERE id = ?",
        (
            to_status,
            "public" if to_status == "published" else row["visibility"],
            now,
            to_status,
            now,
            to_status,
            now,
            project_id,
        ),
    )
    db().execute(
        """INSERT INTO review_record(project_id, action, from_status, to_status, reviewer_id, comment, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (project_id, action, from_status, to_status, user["id"], comment, now),
    )
    db().commit()
    return ok({"project": project_dict(get_project_row(project_id))})


# ---------------------------------------------------------------- stats / taxonomy
@app.get("/api/stats")
def stats():
    conn = db()
    projects = conn.execute("SELECT COUNT(*) c FROM project WHERE status='published' AND visibility='public' AND is_deleted=0").fetchone()["c"]
    views = conn.execute("SELECT COALESCE(SUM(views),0) c FROM project WHERE status='published' AND visibility='public'").fetchone()["c"]
    provinces = [
        dict(row)
        for row in conn.execute(
            """SELECT COALESCE(pr.name, r.name) AS name, COUNT(*) AS project_count
               FROM project p JOIN region r ON r.id=p.region_id LEFT JOIN region pr ON pr.id=r.parent_id
               WHERE p.status='published' AND p.visibility='public' AND p.is_deleted=0
               GROUP BY COALESCE(pr.name, r.name) ORDER BY project_count DESC"""
        ).fetchall()
    ]
    category_stats = [
        dict(row)
        for row in conn.execute(
            """SELECT c.name, COUNT(*) AS project_count
               FROM project p JOIN category c ON c.id=p.category_id
               WHERE p.status='published' AND p.visibility='public' AND p.is_deleted=0
               GROUP BY c.name ORDER BY c.sort_order"""
        ).fetchall()
    ]
    latest_rows = conn.execute(
        f"""SELECT p.*, r.name AS region_name, pr.name AS province_name,
                   c.name AS category_name, u.username AS owner_username, u.real_name AS owner_real_name
            {PROJECT_FROM}
            WHERE p.status='published' AND p.visibility='public' AND p.is_deleted=0
            ORDER BY p.updated_at DESC, p.id DESC LIMIT 6"""
    ).fetchall()
    latest = [project_dict(row, tags_for([row["id"]]).get(row["id"], [])) for row in latest_rows]
    return ok(
        {
            "projects": projects,
            "regions": len(provinces),
            "categories": conn.execute("SELECT COUNT(*) c FROM category").fetchone()["c"],
            "views": views,
            "provinces": provinces,
            "category_stats": category_stats,
            "latest": latest,
        }
    )


def taxonomy_payload():
    conn = db()
    regions = [
        dict(row)
        for row in conn.execute(
            """SELECT r.id, r.name, r.parent_id, r.level, r.sort_order,
                      (SELECT COUNT(*) FROM project p WHERE p.region_id=r.id) AS project_count
               FROM region r WHERE r.level='province' ORDER BY r.sort_order, r.id"""
        ).fetchall()
    ]
    categories = [
        dict(row)
        for row in conn.execute(
            """SELECT c.id, c.name, c.code, c.description, c.sort_order,
                      (SELECT COUNT(*) FROM project p WHERE p.category_id=c.id) AS project_count
               FROM category c ORDER BY c.sort_order, c.id"""
        ).fetchall()
    ]
    tags = [dict(row) for row in conn.execute("SELECT id, name, created_at FROM tag ORDER BY id").fetchall()]
    return {"regions": regions, "categories": categories, "tags": tags}


@app.get("/api/taxonomy")
def taxonomy_public():
    return ok(taxonomy_payload())


@app.get("/api/admin/taxonomy")
def taxonomy_admin():
    require_user(("admin", "sysadmin"))
    return ok(taxonomy_payload())


# ---------------------------------------------------------------- admin read models
@app.get("/api/admin/dashboard")
def dashboard():
    user = require_user(("sysadmin", "admin", "manager"))
    conn = db()
    where = "p.is_deleted=0"
    params = []
    if user["role"] == "manager":
        where += " AND p.owner_id=?"
        params.append(user["id"])
    counts = {"total": 0}
    for row in conn.execute(f"SELECT status, COUNT(*) c FROM project p WHERE {where} GROUP BY status", params).fetchall():
        counts[row["status"]] = row["c"]
        counts["total"] += row["c"]
    status_stats = [
        {"status": status, "count": counts.get(status, 0)}
        for status in ("draft", "pending", "published", "rejected", "archived")
    ]
    recent_rows = conn.execute(
        f"""SELECT p.*, r.name AS region_name, pr.name AS province_name, c.name AS category_name,
                   u.username AS owner_username, u.real_name AS owner_real_name
            {PROJECT_FROM} WHERE {where} ORDER BY p.updated_at DESC LIMIT 6""",
        params,
    ).fetchall()
    recent = [project_dict(row) for row in recent_rows]
    activities = [
        dict(row)
        for row in conn.execute(
            """SELECT a.id, a.created_at, u.username, a.action, a.detail AS target, a.ip
               FROM audit_log a LEFT JOIN user u ON u.id=a.user_id
               ORDER BY a.created_at DESC LIMIT 6"""
        ).fetchall()
    ]
    pending_count = counts.get("pending", 0)
    return ok(
        {
            "counts": counts,
            "status_stats": status_stats,
            "recent": recent,
            "todos": [
                {"label": "待审核项目", "count": pending_count, "to": "/admin/review"},
                {"label": "归档修改申请", "count": conn.execute("SELECT COUNT(*) c FROM edit_request WHERE status='pending'").fetchone()["c"], "to": "/admin/archive"},
                {"label": "待审批认证", "count": conn.execute("SELECT COUNT(*) c FROM certification WHERE status='pending'").fetchone()["c"], "to": "/admin/certifications"},
            ],
            "activities": activities,
        }
    )


@app.get("/api/admin/users")
def admin_users():
    user = require_user(("admin", "sysadmin"))
    args = request.args
    where = ["1=1"]
    params = []
    if user["role"] != "sysadmin":
        where.append("role <> 'sysadmin'")
    if args.get("q"):
        where.append("(username LIKE ? OR real_name LIKE ?)")
        params += [f"%{args['q']}%"] * 2
    if args.get("role"):
        where.append("role = ?")
        params.append(args["role"])
    if args.get("status"):
        where.append("status = ?")
        params.append(args["status"])
    where_sql = " AND ".join(where)
    page = max(1, int(args.get("page", 1) or 1))
    per_page = min(50, max(1, int(args.get("per_page", 12) or 12)))
    total = db().execute(f"SELECT COUNT(*) c FROM user WHERE {where_sql}", params).fetchone()["c"]
    rows = db().execute(
        f"SELECT * FROM user WHERE {where_sql} ORDER BY id LIMIT ? OFFSET ?",
        params + [per_page, (page - 1) * per_page],
    ).fetchall()
    return ok(paginate(page, per_page, total, [serialize_user(row) for row in rows]))


@app.get("/api/admin/certifications")
def admin_certifications():
    require_user(("admin", "sysadmin"))
    args = request.args
    where = ["1=1"]
    params = []
    if args.get("status"):
        where.append("cert.status = ?")
        params.append(args["status"])
    where_sql = " AND ".join(where)
    rows = db().execute(
        f"""SELECT cert.*, u.real_name AS user_name, u.username, p.title AS project_title
            FROM certification cert JOIN user u ON u.id=cert.user_id JOIN project p ON p.id=cert.project_id
            WHERE {where_sql} ORDER BY cert.applied_at DESC""",
        params,
    ).fetchall()
    items = [dict(row) for row in rows]
    return ok(paginate(1, 50, len(items), items))


@app.get("/api/admin/edit-requests")
def admin_edit_requests():
    require_user(("admin", "sysadmin"))
    rows = db().execute(
        """SELECT er.*, p.title AS project_title, u.real_name AS requester_name
           FROM edit_request er JOIN project p ON p.id=er.project_id JOIN user u ON u.id=er.requester_id
           ORDER BY er.created_at DESC"""
    ).fetchall()
    items = [dict(row) for row in rows]
    return ok(paginate(1, 50, len(items), items))


@app.get("/api/admin/ops")
def admin_ops():
    require_user(("sysadmin",))
    logs = [
        dict(row)
        for row in db().execute(
            """SELECT a.id, a.created_at, u.username, a.action, a.detail AS target, a.ip
               FROM audit_log a LEFT JOIN user u ON u.id=a.user_id ORDER BY a.created_at DESC LIMIT 20"""
        ).fetchall()
    ]
    return ok(
        {
            "stats": {"uptime": "联调中", "db_size": f"{DB_PATH.stat().st_size // 1024} KB", "requests_today": 0, "error_rate": "0%"},
            "info": {
                "framework": "Flask 3 · 参考桩",
                "python": "3.x",
                "database": "SQLite",
                "deploy": "127.0.0.1:8000",
                "embedding": "未接入",
                "model": "未接入",
                "tables": db().execute("SELECT COUNT(*) c FROM sqlite_master WHERE type='table'").fetchone()["c"],
                "backup": "手动",
            },
            "logs": logs,
        }
    )


@app.get("/api/admin/backup")
def admin_backup():
    require_user(("sysadmin",))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(DB_PATH, arcname="feiyi.db")
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name="feiyi-backup.zip", mimetype="application/zip")


# ---------------------------------------------------------------- AI
@app.get("/api/ai/quota")
def ai_quota():
    user = require_user()
    used = db().execute(
        "SELECT COUNT(*) c FROM chat_log WHERE user_id=? AND date(created_at)=date('now')",
        (user["id"],),
    ).fetchone()["c"]
    return ok({"remaining": max(0, 15 - used), "limit": 15})


@app.post("/api/ai/chat")
def ai_chat():
    user = require_user()
    payload = request.get_json(silent=True) or {}
    question = str(payload.get("question", "")).strip()
    if not question:
        raise ApiError(400, "请输入问题", "VALIDATION_ERROR")
    used = db().execute(
        "SELECT COUNT(*) c FROM chat_log WHERE user_id=? AND date(created_at)=date('now')",
        (user["id"],),
    ).fetchone()["c"]
    if used >= 15:
        raise ApiError(429, "今日提问次数已用完", "RATE_LIMITED")
    rows = db().execute(
        """SELECT p.id, p.title, c.name AS category
           FROM project p JOIN category c ON c.id=p.category_id
           WHERE p.status='published' AND p.visibility='public' AND p.is_deleted=0
             AND (p.title LIKE ? OR p.summary LIKE ?)
           LIMIT 3""",
        (f"%{question[:8]}%", f"%{question[:8]}%"),
    ).fetchall()
    sources = [{"project_id": row["id"], "title": row["title"], "category": row["category"]} for row in rows]
    if sources:
        answer = "根据平台公开项目资料，找到以下相关项目：\n" + "\n".join(
            f"{index + 1}. {item['title']}（{item['category']}）" for index, item in enumerate(sources)
        )
        mode = "keyword"
    else:
        answer = "当前资料不足以回答这个问题。请尝试缩小地区或门类范围，或换一个与公开非遗项目相关的问题。"
        mode = "reject"
    remaining = max(0, 15 - used - 1)
    db().execute(
        """INSERT INTO chat_log(user_id, question, answer, retrieved_ids, mode, latency_ms, tokens, created_at)
           VALUES (?, ?, ?, ?, ?, 0, 0, ?)""",
        (user["id"], question, answer, str([item["project_id"] for item in sources]), mode, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    db().commit()
    return ok({"answer": answer, "mode": mode, "sources": sources, "remaining": remaining})


@app.get("/api/admin/ai/logs")
def ai_logs():
    require_user(("admin", "sysadmin"))
    rows = db().execute(
        """SELECT cl.id, cl.question, cl.mode, cl.created_at, u.username AS user
           FROM chat_log cl JOIN user u ON u.id=cl.user_id ORDER BY cl.created_at DESC LIMIT 50"""
    ).fetchall()
    items = [dict(row) for row in rows]
    return ok(paginate(1, 50, len(items), items))


@app.post("/api/admin/ai/rebuild")
def ai_rebuild():
    require_user(("sysadmin",))
    projects = db().execute("SELECT COUNT(*) c FROM project WHERE status='published' AND visibility='public'").fetchone()["c"]
    return ok({"projects": projects, "chunks": projects * 2})


@app.get("/media/<path:filename>")
def media(filename):
    return send_from_directory(MEDIA_DIR, filename, conditional=True)


# 未实现的写接口明确返回 501，前端会显示错误，不会“假成功”
@app.post("/api/projects/new")
@app.post("/api/projects/<int:project_id>/edit")
@app.post("/api/admin/users")
@app.post("/api/admin/users/<int:user_id>")
@app.post("/api/admin/certifications/<int:certification_id>")
@app.post("/api/admin/edit-requests/<int:request_id>")
@app.post("/api/admin/taxonomy")
def not_implemented(**_kwargs):
    raise ApiError(501, "参考桩未实现该写接口；请按 frontend/docs/API-CONTRACT.md 在正式后端实现", "NOT_IMPLEMENTED")


if __name__ == "__main__":
    print(f"DB: {DB_PATH}")
    print(f"MEDIA: {MEDIA_DIR}")
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 8000)), debug=True)