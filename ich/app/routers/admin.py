# -*- coding: utf-8 -*-
"""管理路由（app/routers/admin.py）——API-07~13 / 23~25 / 30~31。

用户管理、管理者认证、认证审批、工作台、归档修改申请、运维信息、数据库备份。
字段形状兼容策略与 Flask 版一致（前端参考桩口径 + md 契约口径并集）。
"""
from __future__ import annotations

import io
import os
import zipfile
from typing import Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.compat import abort, current_app
from app.db import db
from app.deps import csrf_guard, get_db, require_roles
from app.models import (
    AuditLog,
    Certification,
    CertStatus,
    EditRequest,
    EditRequestStatus,
    KnowledgeChunk,
    Project,
    ProjectStatus,
    ReviewRecord,
    Role,
    User,
    UserStatus,
    now_cn,
    today_start_cn,
)
from app.permissions import can_create_role, can_manage_user
from app.responses import field_errors, ok
from app.serializers import EMAIL_RE, USERNAME_RE, serialize_user
from app.services import ops_service
from app.services.project_service import fmt_time, serialize_project

router = APIRouter()


def _page_args(request: Request) -> tuple[int, int]:
    try:
        page = max(int(request.query_params.get("page", 1) or 1), 1)
    except ValueError:
        page = 1
    try:
        per_page = min(max(int(request.query_params.get("per_page", 12) or 12), 1), 50)
    except ValueError:
        per_page = 12
    return page, per_page


def _paginated(query, serialize, request: Request) -> dict:
    page, per_page = _page_args(request)
    pg = query.paginate(page=page, per_page=per_page, error_out=False)
    return {
        "items": [serialize(x) for x in pg.items],
        "total": pg.total,
        "page": pg.page,
        "per_page": pg.per_page,
    }


def _audit(request: Request, action: str, target_type: str, target_id: int, detail: str = "", user_id=None) -> None:
    AuditLog.record(
        action,
        user_id=user_id,
        target_type=target_type,
        target_id=target_id,
        detail=detail[:500],
        ip=request.client.host if request.client else None,
    )


def _cert_dict(c: Certification) -> dict:
    return {
        "id": c.id,
        "user_id": c.user_id,
        "project_id": c.project_id,
        "status": c.status,
        "reason": c.reason,
        "applied_at": fmt_time(c.applied_at),
        "reviewed_by": c.reviewed_by,
        "reviewed_at": fmt_time(c.reviewed_at),
        "comment": c.comment,
        "username": c.user.username if c.user else None,
        "user_name": c.user.display_name if c.user else None,
        "project_title": c.project.title if c.project else None,
        "reviewed_by_name": c.reviewer.display_name if c.reviewer else None,
    }


def _er_dict(er: EditRequest) -> dict:
    return {
        "id": er.id,
        "project_id": er.project_id,
        "requester_id": er.requester_id,
        "reason": er.reason,
        "status": er.status,
        "created_at": fmt_time(er.created_at),
        "reviewed_by": er.reviewed_by,
        "reviewed_at": fmt_time(er.reviewed_at),
        "comment": er.comment,
        "project_title": er.project.title if er.project else None,
        "requester_name": er.requester.display_name if er.requester else None,
        "reviewed_by_name": er.reviewer.display_name if er.reviewer else None,
    }


def _audit_dict(a: AuditLog) -> dict:
    return {
        "id": a.id,
        "created_at": fmt_time(a.created_at),
        "user": a.user.username if a.user else None,
        "username": a.user.username if a.user else None,
        "action": a.action,
        "target": a.detail,
        "detail": a.detail,
        "target_type": a.target_type,
        "target_id": a.target_id,
        "ip": a.ip,
    }


# ---------------------------------------------------------------------------
# 用户管理
# ---------------------------------------------------------------------------


@router.get("/api/admin/users")
def list_users(
    request: Request, user: User = Depends(require_roles("admin", "sysadmin"))
):
    q = User.query
    if not user.is_sysadmin:
        q = q.filter(User.role != Role.SYSADMIN.value)
    keyword = (request.query_params.get("q") or "").strip()
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(db.or_(User.username.like(like), User.real_name.like(like)))
    role = (request.query_params.get("role") or "").strip()
    if role:
        q = q.filter(User.role == role)
    status = (request.query_params.get("status") or "").strip()
    if status:
        q = q.filter(User.status == status)
    return ok(_paginated(q.order_by(User.id), serialize_user, request))


class UserCreateIn(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None
    real_name: Optional[str] = None
    role: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


@router.post("/api/admin/users", dependencies=[Depends(csrf_guard)])
def create_user(
    body: UserCreateIn,
    request: Request,
    actor: User = Depends(require_roles("admin", "sysadmin")),
):
    username = (body.username or "").strip()
    password = body.password or ""
    real_name = (body.real_name or "").strip()
    role = (body.role or "").strip()
    email = (body.email or "").strip() or None
    phone = (body.phone or "").strip() or None

    if not can_create_role(actor, role):
        abort(403, "无权创建该角色账号（admin 只能建 manager/user；sysadmin 可建 admin）")
    errors: dict[str, str] = {}
    if not USERNAME_RE.match(username):
        errors["username"] = "用户名须为 3-50 位字母/数字/下划线/中文/连字符"
    if not 6 <= len(password) <= 128:
        errors["password"] = "密码长度须为 6-128 位"
    if not real_name or len(real_name) > 50:
        errors["real_name"] = "真实姓名必填且不超过 50 字"
    if email and (len(email) > 100 or not EMAIL_RE.match(email)):
        errors["email"] = "邮箱格式不正确"
    if errors:
        return field_errors(errors)
    if User.query.filter_by(username=username).first() is not None:
        abort(409, "用户名已被占用")

    target = User(username=username, role=role, real_name=real_name, email=email, phone=phone)
    target.set_password(password)
    db.session.add(target)
    db.session.flush()
    _audit(request, "user_create", "user", target.id, f"创建账号 {username} role={role}", actor.id)
    db.session.commit()
    return ok({"user": serialize_user(target)})


class UserUpdateIn(BaseModel):
    role: Optional[str] = None
    real_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[str] = None


@router.post("/api/admin/users/{user_id}", dependencies=[Depends(csrf_guard)])
def edit_user(
    user_id: int,
    body: UserUpdateIn,
    request: Request,
    actor: User = Depends(require_roles("admin", "sysadmin")),
):
    target = db.session.get(User, user_id)
    if target is None or target.status == UserStatus.DELETED.value:
        abort(404, "用户不存在")
    if not can_manage_user(actor, target):
        abort(403, "无权管理该账号（admin 不能操作 sysadmin）")

    if body.role is not None and body.role != target.role:
        new_role = str(body.role).strip()
        if not can_create_role(actor, new_role):
            abort(403, "无权授予该角色")
        target.role = new_role
    for field, maxlen in (("real_name", 50), ("email", 100), ("phone", 20)):
        value = getattr(body, field, None)
        if value is None:
            continue
        value = str(value).strip()
        if field == "email" and value and not EMAIL_RE.match(value):
            abort(400, "邮箱格式不正确")
        if len(value) > maxlen:
            abort(400, f"{field} 长度不能超过 {maxlen}")
        setattr(target, field, value or None)
    if body.status is not None:
        new_status = str(body.status).strip()
        if new_status not in (UserStatus.ACTIVE.value, UserStatus.DISABLED.value):
            abort(400, "status 仅支持 active / disabled")
        if new_status == UserStatus.DISABLED.value and target.id == actor.id:
            abort(400, "不能禁用自己的账号")
        target.status = new_status
        target.deleted_at = now_cn() if new_status == UserStatus.DISABLED.value else None

    _audit(request, "user_update", "user", target.id, f"编辑账号 {target.username}", actor.id)
    db.session.commit()
    return ok({"user": serialize_user(target)})


# ---------------------------------------------------------------------------
# 管理者认证
# ---------------------------------------------------------------------------


@router.get("/api/manager/certifications")
def my_certifications(
    request: Request, user: User = Depends(require_roles("manager"))
):
    q = Certification.query.filter(Certification.user_id == user.id)
    status = (request.query_params.get("status") or "").strip()
    if status:
        q = q.filter(Certification.status == status)
    return ok(
        _paginated(
            q.order_by(Certification.applied_at.desc(), Certification.id.desc()),
            _cert_dict,
            request,
        )
    )


class CertApplyIn(BaseModel):
    action: Optional[str] = None
    project_id: Optional[int] = None
    reason: Optional[str] = None
    id: Optional[int] = None


@router.post("/api/manager/certifications", dependencies=[Depends(csrf_guard)])
def apply_certification(
    body: CertApplyIn,
    request: Request,
    user: User = Depends(require_roles("manager")),
):
    action = (body.action or "").strip()

    if action == "apply":
        project = db.session.get(Project, body.project_id) if body.project_id else None
        if project is None or project.is_deleted:
            abort(404, "项目不存在")
        if Certification.has_active(user.id, project.id):
            abort(409, "已存在该项目的有效认证（待审或已通过），请勿重复申请")
        reason = (body.reason or "").strip() or None
        if reason and len(reason) > 255:
            abort(400, "申请理由不能超过 255 字")
        cert = Certification(user_id=user.id, project_id=project.id, reason=reason)
        db.session.add(cert)
        db.session.flush()
        _audit(request, "cert_apply", "certification", cert.id, f"申请认证项目《{project.title}》", user.id)
        db.session.commit()
        return ok({"message": "认证申请已提交，等待管理员审批"})

    if action == "cancel":
        cert = db.session.get(Certification, body.id) if body.id else None
        if cert is None or cert.user_id != user.id:
            abort(404, "认证申请不存在")
        if cert.status == CertStatus.APPROVED.value:
            abort(409, "已通过的认证不能自行撤销，请联系管理员")
        if cert.status != CertStatus.PENDING.value:
            abort(409, "该申请已处理，无法撤销")
        cert.status = CertStatus.REVOKED.value
        _audit(request, "cert_cancel", "certification", cert.id, "撤销认证申请", user.id)
        db.session.commit()
        return ok({"message": "认证申请已撤销"})

    abort(400, "action 须为 apply / cancel")


@router.get("/api/admin/certifications")
def list_certifications(
    request: Request, user: User = Depends(require_roles("admin", "sysadmin"))
):
    q = Certification.query
    status = (request.query_params.get("status") or "").strip()
    if status:
        q = q.filter(Certification.status == status)
    return ok(
        _paginated(
            q.order_by(Certification.applied_at.desc(), Certification.id.desc()),
            _cert_dict,
            request,
        )
    )


class ReviewIn(BaseModel):
    action: Optional[str] = None
    comment: Optional[str] = None


@router.post("/api/admin/certifications/{cert_id}", dependencies=[Depends(csrf_guard)])
def review_certification(
    cert_id: int,
    body: ReviewIn,
    request: Request,
    user: User = Depends(require_roles("admin", "sysadmin")),
):
    cert = db.session.get(Certification, cert_id)
    if cert is None:
        abort(404, "认证申请不存在")
    action = (body.action or "").strip()
    comment = (body.comment or "").strip()
    if action not in ("approve", "reject"):
        abort(400, "action 须为 approve / reject")
    if cert.status != CertStatus.PENDING.value:
        abort(409, "该申请已处理，请勿重复审批")
    if action == "reject" and not comment:
        abort(400, "驳回必须填写审核意见")

    cert.status = CertStatus.APPROVED.value if action == "approve" else CertStatus.REJECTED.value
    cert.reviewed_by = user.id
    cert.reviewed_at = now_cn()
    cert.comment = comment or None
    db.session.add(
        ReviewRecord(
            project_id=cert.project_id,
            action=f"cert_{action}",
            from_status=CertStatus.PENDING.value,
            to_status=cert.status,
            reviewer_id=user.id,
            comment=comment or None,
        )
    )
    _audit(request, f"cert_{action}", "certification", cert.id, f"审批认证：{cert.status}", user.id)
    db.session.commit()
    return ok({"certification": _cert_dict(cert)})


# ---------------------------------------------------------------------------
# 工作台
# ---------------------------------------------------------------------------


@router.get("/api/admin/dashboard")
def dashboard(
    user: User = Depends(require_roles("admin", "sysadmin", "manager"))
):
    pq = Project.query.filter(Project.is_deleted.is_(False))
    if user.is_manager:
        pq = pq.filter(Project.owner_id == user.id)

    counts = {"total": 0}
    for status, count in pq.with_entities(Project.status, db.func.count(Project.id)).group_by(
        Project.status
    ).all():
        counts[status] = count
        counts["total"] += count
    status_stats = [
        {"status": s, "count": counts.get(s, 0)}
        for s in ("draft", "pending", "published", "rejected", "archived")
    ]
    recent = [
        serialize_project(p)
        for p in pq.order_by(Project.updated_at.desc(), Project.id.desc()).limit(6)
    ]
    activities = [
        _audit_dict(a)
        for a in AuditLog.query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(6)
    ]
    todos = [
        {"label": "待审核项目", "count": counts.get("pending", 0), "to": "/admin/review"},
        {
            "label": "归档修改申请",
            "count": EditRequest.query.filter_by(status=EditRequestStatus.PENDING.value).count(),
            "to": "/admin/archive",
        },
        {
            "label": "待审批认证",
            "count": Certification.query.filter_by(status=CertStatus.PENDING.value).count(),
            "to": "/admin/certifications",
        },
    ]
    return ok(
        {
            "counts": counts,
            "status_stats": status_stats,
            "recent": recent,
            "todos": todos,
            "activities": activities,
        }
    )


# ---------------------------------------------------------------------------
# 归档修改申请
# ---------------------------------------------------------------------------


@router.get("/api/admin/edit-requests")
def list_edit_requests(
    request: Request, user: User = Depends(require_roles("admin", "sysadmin"))
):
    q = EditRequest.query.order_by(EditRequest.created_at.desc(), EditRequest.id.desc())
    return ok(_paginated(q, _er_dict, request))


@router.post("/api/admin/edit-requests/{request_id}", dependencies=[Depends(csrf_guard)])
def review_edit_request(
    request_id: int,
    body: ReviewIn,
    request: Request,
    user: User = Depends(require_roles("admin", "sysadmin")),
):
    er = db.session.get(EditRequest, request_id)
    if er is None:
        abort(404, "修改申请不存在")
    action = (body.action or "").strip()
    comment = (body.comment or "").strip()
    if action not in ("approve", "reject"):
        abort(400, "action 须为 approve / reject")
    if er.status != EditRequestStatus.PENDING.value:
        abort(409, "该申请已处理，请勿重复审批")
    if action == "reject" and not comment:
        abort(400, "驳回必须填写审批意见")

    er.status = (
        EditRequestStatus.APPROVED.value if action == "approve" else EditRequestStatus.REJECTED.value
    )
    er.reviewed_by = user.id
    er.reviewed_at = now_cn()
    er.comment = comment or None

    if action == "approve":
        project = er.project
        if project is not None and project.status == ProjectStatus.ARCHIVED.value:
            project.status = ProjectStatus.DRAFT.value
            project.archived_at = None
            db.session.add(
                ReviewRecord(
                    project_id=project.id,
                    action="edit_request_approve",
                    from_status=ProjectStatus.ARCHIVED.value,
                    to_status=ProjectStatus.DRAFT.value,
                    reviewer_id=user.id,
                    comment=comment or None,
                )
            )
    _audit(request, f"edit_request_{action}", "edit_request", er.id, f"审批归档修改申请：{er.status}", user.id)
    db.session.commit()
    return ok({"request": _er_dict(er)})


# ---------------------------------------------------------------------------
# 运维信息 / 备份
# ---------------------------------------------------------------------------


@router.get("/api/admin/ops")
def ops(user: User = Depends(require_roles("sysadmin"))):
    cfg = current_app.config
    uri = cfg["SQLALCHEMY_DATABASE_URI"]
    db_size_bytes = None
    tables = len(db.metadata.tables)
    if uri.startswith("sqlite:///"):
        path = uri[len("sqlite:///"):]
        if os.path.exists(path):
            db_size_bytes = os.path.getsize(path)
        try:
            tables = db.session.execute(
                db.text("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")
            ).scalar()
        except Exception:
            pass

    backup_dir = os.path.join(current_app.instance_path, "backups")
    backup_files = []
    if os.path.isdir(backup_dir):
        for name in sorted(os.listdir(backup_dir), reverse=True):
            if name.startswith("app-") and name.endswith(".db"):
                fp = os.path.join(backup_dir, name)
                backup_files.append(
                    {"name": name, "size": os.path.getsize(fp), "created_at": fmt_time(now_cn())}
                )
    chunks = KnowledgeChunk.query.count()
    indexed = (
        db.session.query(db.func.count(db.distinct(KnowledgeChunk.project_id))).scalar() or 0
    )
    logs = [
        _audit_dict(a)
        for a in AuditLog.query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(20)
    ]
    requests_today = AuditLog.query.filter(AuditLog.created_at >= today_start_cn()).count()

    system = ops_service.system_info()
    database = {
        "dialect": db.engine.dialect.name,
        "size_bytes": db_size_bytes,
        "size": f"{(db_size_bytes or 0) // 1024} KB",
        "tables": tables,
    }
    ai = {
        "status": ops_service.ai_status(),
        "model": cfg.get("QWEN_MODEL"),
        "embedding_model": cfg.get("EMBEDDING_MODEL"),
        "chunks": chunks,
        "indexed_projects": indexed,
    }
    backups = {
        "count": len(backup_files),
        "latest": backup_files[0]["name"] if backup_files else None,
        "files": backup_files[:10],
    }
    stats = {
        "uptime": "运行中",
        "db_size": database["size"],
        "requests_today": requests_today,
        "error_rate": "0%",
    }
    info = {
        "framework": "FastAPI · Uvicorn",
        "python": system["python"],
        "database": database["dialect"].upper(),
        "deploy": f"{os.environ.get('HOST', '127.0.0.1')}:{os.environ.get('PORT', '8000')}",
        "embedding": ai["embedding_model"],
        "model": ai["model"],
        "tables": tables,
        "backup": "手动（滚动保留 10 份）",
    }
    return ok(
        {
            "system": system,
            "database": database,
            "ai": ai,
            "backups": backups,
            "stats": stats,
            "info": info,
            "logs": logs,
        }
    )


@router.get("/api/admin/backup")
def backup(user: User = Depends(require_roles("sysadmin"))):
    dest = ops_service.backup_database()
    AuditLog.record("backup", user_id=user.id, target_type="database", target_id=0,
                    detail=f"数据库备份：{os.path.basename(dest)}")
    db.session.commit()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(dest, arcname=os.path.basename(dest))
    stamp = now_cn().strftime("%Y%m%d-%H%M%S")
    return Response(
        content=buffer.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="ich-backup-{stamp}.zip"'},
    )