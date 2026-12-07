# [负责人：周世航（代方成朋合流）| M6 管理路由 | 依据：《系统接口清单》V2.0 API-07~13 / 23~25 / 30~31]
"""管理蓝图（app/admin.py，前缀 /api 由应用工厂注册）

API-07/08/09  用户列表 / 创建 / 编辑禁用（admin/sysadmin；角色约束见 permissions.can_create_role）
API-10/11     管理者认证：我的认证列表 / 申请 / 撤销（manager）
API-12/13     认证审核列表 / 审批（admin/sysadmin；仅 pending 可审，重复审批 409）
API-23        管理工作台（admin/sysadmin/manager；manager 只统计自己的项目）
API-24/25     归档修改申请列表 / 审批（approve 后项目 archived→draft，BR-06）
API-30        运维信息（sysadmin；返回 md 契约与前端参考桩两种形状的并集）
API-31        数据库备份下载（sysadmin；ops_service 热备份 + zip 下载）

响应形状兼容策略：前端按参考桩字段消费（real_name/user_name/project_title/stats/info/logs），
md 契约字段（name/reviewed_by_name/system/database/ai/backups）同时给出，两边都不缺。
"""

from __future__ import annotations

import io
import os
import re
import zipfile

from flask import Blueprint, abort, current_app, jsonify, request, send_file
from flask_login import current_user

from app import db
from app.auth import serialize_user
from app.models import (
    AuditLog, Certification, CertStatus, EditRequest, EditRequestStatus,
    KnowledgeChunk, Project, ProjectStatus, ReviewRecord, Role, User,
    UserStatus, now_cn, today_start_cn,
)
from app.permissions import (
    admin_required, can_create_role, can_manage_user, role_required, sysadmin_required,
)
from app.services import ops_service
from app.services.project_service import fmt_time, serialize_project

admin_bp = Blueprint("admin", __name__)

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_USERNAME_RE = re.compile(r"^[\w\u4e00-\u9fa5-]{3,50}$")


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------

def _ok(data=None, message: str = "success"):
    return jsonify(code="OK", message=message, data=data)


def _body() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _page_args() -> tuple[int, int]:
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 12, type=int), 1), 50)
    return page, per_page


def _paginated(query, serialize) -> dict:
    page, per_page = _page_args()
    pg = query.paginate(page=page, per_page=per_page, error_out=False)
    return {"items": [serialize(x) for x in pg.items],
            "total": pg.total, "page": pg.page, "per_page": pg.per_page}


def _audit(action: str, target_type: str, target_id: int, detail: str = "") -> None:
    AuditLog.record(action, user_id=current_user.id, target_type=target_type,
                    target_id=target_id, detail=detail[:500], ip=request.remote_addr)


def _cert_dict(c: Certification) -> dict:
    return {
        "id": c.id, "user_id": c.user_id, "project_id": c.project_id,
        "status": c.status, "reason": c.reason,
        "applied_at": fmt_time(c.applied_at),
        "reviewed_by": c.reviewed_by, "reviewed_at": fmt_time(c.reviewed_at),
        "comment": c.comment,
        # 前端参考桩口径
        "username": c.user.username if c.user else None,
        "user_name": c.user.display_name if c.user else None,
        "project_title": c.project.title if c.project else None,
        # md 契约口径
        "reviewed_by_name": c.reviewer.display_name if c.reviewer else None,
    }


def _er_dict(er: EditRequest) -> dict:
    return {
        "id": er.id, "project_id": er.project_id, "requester_id": er.requester_id,
        "reason": er.reason, "status": er.status,
        "created_at": fmt_time(er.created_at),
        "reviewed_by": er.reviewed_by, "reviewed_at": fmt_time(er.reviewed_at),
        "comment": er.comment,
        "project_title": er.project.title if er.project else None,
        "requester_name": er.requester.display_name if er.requester else None,
        "reviewed_by_name": er.reviewer.display_name if er.reviewer else None,
    }


def _audit_dict(a: AuditLog) -> dict:
    return {
        "id": a.id, "created_at": fmt_time(a.created_at),
        "user": a.user.username if a.user else None,
        "username": a.user.username if a.user else None,
        "action": a.action,
        "target": a.detail, "detail": a.detail,
        "target_type": a.target_type, "target_id": a.target_id,
        "ip": a.ip,
    }


# ---------------------------------------------------------------------------
# API-07/08/09 用户管理
# ---------------------------------------------------------------------------

@admin_bp.get("/admin/users")
@admin_required
def list_users():
    q = User.query
    if not current_user.is_sysadmin:
        q = q.filter(User.role != Role.SYSADMIN.value)  # admin 列表排除 sysadmin
    keyword = request.args.get("q", "").strip()
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(db.or_(User.username.like(like), User.real_name.like(like)))
    role = request.args.get("role", "").strip()
    if role:
        q = q.filter(User.role == role)
    status = request.args.get("status", "").strip()
    if status:
        q = q.filter(User.status == status)
    return _ok(_paginated(q.order_by(User.id), serialize_user))


@admin_bp.post("/admin/users")
@admin_required
def create_user():
    data = _body()
    username = str(data.get("username") or "").strip()
    password = str(data.get("password") or "")
    real_name = str(data.get("real_name") or "").strip()
    role = str(data.get("role") or "").strip()
    email = str(data.get("email") or "").strip() or None
    phone = str(data.get("phone") or "").strip() or None

    if not can_create_role(current_user, role):
        abort(403, description="无权创建该角色账号（admin 只能建 manager/user；sysadmin 可建 admin）")
    errors = {}
    if not _USERNAME_RE.match(username):
        errors["username"] = "用户名须为 3-50 位字母/数字/下划线/中文/连字符"
    if not 6 <= len(password) <= 128:
        errors["password"] = "密码长度须为 6-128 位"
    if not real_name or len(real_name) > 50:
        errors["real_name"] = "真实姓名必填且不超过 50 字"
    if email and (len(email) > 100 or not _EMAIL_RE.match(email)):
        errors["email"] = "邮箱格式不正确"
    if errors:
        return jsonify(code="BAD_REQUEST", message="表单校验失败", data={"errors": errors}), 400
    if User.query.filter_by(username=username).first() is not None:
        abort(409, description="用户名已被占用")

    user = User(username=username, role=role, real_name=real_name, email=email, phone=phone)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()
    _audit("user_create", "user", user.id, f"创建账号 {username} role={role}")
    db.session.commit()
    return _ok({"user": serialize_user(user)})


@admin_bp.post("/admin/users/<int:user_id>")
@admin_required
def edit_user(user_id: int):
    target = db.session.get(User, user_id)
    if target is None or target.status == UserStatus.DELETED.value:
        abort(404, description="用户不存在")
    if not can_manage_user(current_user, target):
        abort(403, description="无权管理该账号（admin 不能操作 sysadmin）")
    data = _body()

    if "role" in data and data["role"] != target.role:
        new_role = str(data["role"]).strip()
        if not can_create_role(current_user, new_role):
            abort(403, description="无权授予该角色")
        target.role = new_role
    for field, maxlen in (("real_name", 50), ("email", 100), ("phone", 20)):
        if field in data:
            value = str(data[field] or "").strip()
            if field == "email" and value and not _EMAIL_RE.match(value):
                abort(400, description="邮箱格式不正确")
            if len(value) > maxlen:
                abort(400, description=f"{field} 长度不能超过 {maxlen}")
            setattr(target, field, value or None)
    if "status" in data:
        new_status = str(data["status"]).strip()
        if new_status not in (UserStatus.ACTIVE.value, UserStatus.DISABLED.value):
            abort(400, description="status 仅支持 active / disabled")
        if new_status == UserStatus.DISABLED.value and target.id == current_user.id:
            abort(400, description="不能禁用自己的账号")
        target.status = new_status
        target.deleted_at = now_cn() if new_status == UserStatus.DISABLED.value else None

    _audit("user_update", "user", target.id, f"编辑账号 {target.username}")
    db.session.commit()
    return _ok({"user": serialize_user(target)})


# ---------------------------------------------------------------------------
# API-10/11 管理者认证（申请/撤销）
# ---------------------------------------------------------------------------

@admin_bp.get("/manager/certifications")
@role_required("manager")
def my_certifications():
    q = Certification.query.filter(Certification.user_id == current_user.id)
    status = request.args.get("status", "").strip()
    if status:
        q = q.filter(Certification.status == status)
    return _ok(_paginated(q.order_by(Certification.applied_at.desc(), Certification.id.desc()), _cert_dict))


@admin_bp.post("/manager/certifications")
@role_required("manager")
def apply_certification():
    data = _body()
    action = str(data.get("action") or "").strip()

    if action == "apply":
        project_id = data.get("project_id")
        project = db.session.get(Project, project_id) if isinstance(project_id, int) else None
        if project is None or project.is_deleted:
            abort(404, description="项目不存在")
        if Certification.has_active(current_user.id, project.id):
            abort(409, description="已存在该项目的有效认证（待审或已通过），请勿重复申请")
        reason = str(data.get("reason") or "").strip() or None
        if reason and len(reason) > 255:
            abort(400, description="申请理由不能超过 255 字")
        cert = Certification(user_id=current_user.id, project_id=project.id, reason=reason)
        db.session.add(cert)
        db.session.flush()
        _audit("cert_apply", "certification", cert.id, f"申请认证项目《{project.title}》")
        db.session.commit()
        return _ok({"message": "认证申请已提交，等待管理员审批"})

    if action == "cancel":
        cert_id = data.get("id")
        cert = db.session.get(Certification, cert_id) if isinstance(cert_id, int) else None
        if cert is None or cert.user_id != current_user.id:
            abort(404, description="认证申请不存在")
        if cert.status == CertStatus.APPROVED.value:
            abort(409, description="已通过的认证不能自行撤销，请联系管理员")
        if cert.status != CertStatus.PENDING.value:
            abort(409, description="该申请已处理，无法撤销")
        cert.status = CertStatus.REVOKED.value
        _audit("cert_cancel", "certification", cert.id, "撤销认证申请")
        db.session.commit()
        return _ok({"message": "认证申请已撤销"})

    abort(400, description="action 须为 apply / cancel")


# ---------------------------------------------------------------------------
# API-12/13 认证审核（admin/sysadmin）
# ---------------------------------------------------------------------------

@admin_bp.get("/admin/certifications")
@admin_required
def list_certifications():
    q = Certification.query
    status = request.args.get("status", "").strip()
    if status:
        q = q.filter(Certification.status == status)
    return _ok(_paginated(q.order_by(Certification.applied_at.desc(), Certification.id.desc()), _cert_dict))


@admin_bp.post("/admin/certifications/<int:cert_id>")
@admin_required
def review_certification(cert_id: int):
    cert = db.session.get(Certification, cert_id)
    if cert is None:
        abort(404, description="认证申请不存在")
    data = _body()
    action = str(data.get("action") or "").strip()
    comment = str(data.get("comment") or "").strip()
    if action not in ("approve", "reject"):
        abort(400, description="action 须为 approve / reject")
    if cert.status != CertStatus.PENDING.value:
        abort(409, description="该申请已处理，请勿重复审批")
    if action == "reject" and not comment:
        abort(400, description="驳回必须填写审核意见")

    cert.status = CertStatus.APPROVED.value if action == "approve" else CertStatus.REJECTED.value
    cert.reviewed_by = current_user.id
    cert.reviewed_at = now_cn()
    cert.comment = comment or None
    db.session.add(ReviewRecord(
        project_id=cert.project_id, action=f"cert_{action}",
        from_status=CertStatus.PENDING.value, to_status=cert.status,
        reviewer_id=current_user.id, comment=comment or None,
    ))
    _audit(f"cert_{action}", "certification", cert.id, f"审批认证：{cert.status}")
    db.session.commit()
    return _ok({"certification": _cert_dict(cert)})


# ---------------------------------------------------------------------------
# API-23 管理工作台
# ---------------------------------------------------------------------------

@admin_bp.get("/admin/dashboard")
@role_required("admin", "sysadmin", "manager")
def dashboard():
    pq = Project.query.filter(Project.is_deleted.is_(False))
    if current_user.is_manager:
        pq = pq.filter(Project.owner_id == current_user.id)  # manager 只看自己

    counts = {"total": 0}
    for status, count in pq.with_entities(Project.status, db.func.count(Project.id)).group_by(Project.status).all():
        counts[status] = count
        counts["total"] += count
    status_stats = [{"status": s, "count": counts.get(s, 0)}
                    for s in ("draft", "pending", "published", "rejected", "archived")]
    recent = [serialize_project(p) for p in pq.order_by(Project.updated_at.desc(), Project.id.desc()).limit(6)]
    activities = [_audit_dict(a) for a in
                  AuditLog.query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(6)]
    todos = [
        {"label": "待审核项目", "count": counts.get("pending", 0), "to": "/admin/review"},
        {"label": "归档修改申请",
         "count": EditRequest.query.filter_by(status=EditRequestStatus.PENDING.value).count(),
         "to": "/admin/archive"},
        {"label": "待审批认证",
         "count": Certification.query.filter_by(status=CertStatus.PENDING.value).count(),
         "to": "/admin/certifications"},
    ]
    return _ok({"counts": counts, "status_stats": status_stats,
                "recent": recent, "todos": todos, "activities": activities})


# ---------------------------------------------------------------------------
# API-24/25 归档修改申请
# ---------------------------------------------------------------------------

@admin_bp.get("/admin/edit-requests")
@admin_required
def list_edit_requests():
    q = EditRequest.query.order_by(EditRequest.created_at.desc(), EditRequest.id.desc())
    return _ok(_paginated(q, _er_dict))


@admin_bp.post("/admin/edit-requests/<int:request_id>")
@admin_required
def review_edit_request(request_id: int):
    er = db.session.get(EditRequest, request_id)
    if er is None:
        abort(404, description="修改申请不存在")
    data = _body()
    action = str(data.get("action") or "").strip()
    comment = str(data.get("comment") or "").strip()
    if action not in ("approve", "reject"):
        abort(400, description="action 须为 approve / reject")
    if er.status != EditRequestStatus.PENDING.value:
        abort(409, description="该申请已处理，请勿重复审批")
    if action == "reject" and not comment:
        abort(400, description="驳回必须填写审批意见")

    er.status = EditRequestStatus.APPROVED.value if action == "approve" else EditRequestStatus.REJECTED.value
    er.reviewed_by = current_user.id
    er.reviewed_at = now_cn()
    er.comment = comment or None

    if action == "approve":
        # BR-06：审批通过 → 归档项目恢复为草稿，可编辑后重新走审核
        project = er.project
        if project is not None and project.status == ProjectStatus.ARCHIVED.value:
            project.status = ProjectStatus.DRAFT.value
            project.archived_at = None
            db.session.add(ReviewRecord(
                project_id=project.id, action="edit_request_approve",
                from_status=ProjectStatus.ARCHIVED.value, to_status=ProjectStatus.DRAFT.value,
                reviewer_id=current_user.id, comment=comment or None,
            ))
    _audit(f"edit_request_{action}", "edit_request", er.id, f"审批归档修改申请：{er.status}")
    db.session.commit()
    return _ok({"request": _er_dict(er)})


# ---------------------------------------------------------------------------
# API-30 运维信息（sysadmin）
# ---------------------------------------------------------------------------

@admin_bp.get("/admin/ops")
@sysadmin_required
def ops():
    cfg = current_app.config
    uri = cfg["SQLALCHEMY_DATABASE_URI"]
    db_size_bytes = None
    tables = len(db.metadata.tables)
    if uri.startswith("sqlite:///"):
        path = uri[len("sqlite:///"):]
        if os.path.exists(path):
            db_size_bytes = os.path.getsize(path)
        try:
            tables = db.session.execute(db.text(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table'")).scalar()
        except Exception:
            pass

    backup_dir = os.path.join(current_app.instance_path, "backups")
    backup_files = []
    if os.path.isdir(backup_dir):
        for name in sorted(os.listdir(backup_dir), reverse=True):
            if name.startswith("app-") and name.endswith(".db"):
                fp = os.path.join(backup_dir, name)
                backup_files.append({"name": name, "size": os.path.getsize(fp),
                                     "created_at": fmt_time(now_cn())})
    chunks = KnowledgeChunk.query.count()
    indexed = db.session.query(db.func.count(db.distinct(KnowledgeChunk.project_id))).scalar() or 0
    logs = [_audit_dict(a) for a in
            AuditLog.query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(20)]
    requests_today = AuditLog.query.filter(AuditLog.created_at >= today_start_cn()).count()

    system = ops_service.system_info()
    database = {"dialect": db.engine.dialect.name,
                "size_bytes": db_size_bytes,
                "size": f"{(db_size_bytes or 0) // 1024} KB",
                "tables": tables}
    ai = {"status": ops_service.ai_status(), "model": cfg.get("QWEN_MODEL"),
          "embedding_model": cfg.get("EMBEDDING_MODEL"),
          "chunks": chunks, "indexed_projects": indexed}
    backups = {"count": len(backup_files),
               "latest": backup_files[0]["name"] if backup_files else None,
               "files": backup_files[:10]}
    # 前端参考桩口径（OpsView 消费 stats/info/logs）
    stats = {"uptime": "运行中", "db_size": database["size"],
             "requests_today": requests_today, "error_rate": "0%"}
    info = {"framework": "Flask 3 · Waitress", "python": system["python"],
            "database": database["dialect"].upper(),
            "deploy": f"{os.environ.get('HOST', '127.0.0.1')}:{os.environ.get('PORT', '8000')}",
            "embedding": ai["embedding_model"], "model": ai["model"],
            "tables": tables, "backup": "手动（滚动保留 10 份）"}
    return _ok({"system": system, "database": database, "ai": ai, "backups": backups,
                "stats": stats, "info": info, "logs": logs})


# ---------------------------------------------------------------------------
# API-31 数据库备份下载（sysadmin）
# ---------------------------------------------------------------------------

@admin_bp.get("/admin/backup")
@sysadmin_required
def backup():
    dest = ops_service.backup_database()  # 热备份 + 滚动清理（WAL 安全）
    _audit("backup", "database", 0, f"数据库备份：{os.path.basename(dest)}")
    db.session.commit()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(dest, arcname=os.path.basename(dest))
    buffer.seek(0)
    stamp = now_cn().strftime("%Y%m%d-%H%M%S")
    return send_file(buffer, mimetype="application/zip", as_attachment=True,
                     download_name=f"ich-backup-{stamp}.zip")
