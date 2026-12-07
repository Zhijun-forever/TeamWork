# -*- coding: utf-8 -*-
"""项目 / 分类 / 媒体路由（app/routers/projects.py）——API-14~21 / API-33。

与 Flask 版契约一致：
- 列表/详情/字典 GET，创建/编辑 multipart，状态机 JSON，媒体读取无 /api 前缀；
- 未登录访问 scope=mine|all 返回 401；权限错误 403、参数错误 400、状态冲突 409。
新增：创建/编辑可携带位置字段（location_address / location_lng / location_lat，均可选）。
"""
from __future__ import annotations

from typing import Any, Mapping, Optional

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.adapters import SessionShim, UploadedFile, wrap_uploads
from app.compat import abort
from app.db import db
from app.deps import csrf_guard, get_current_user, get_db, require_login, require_roles
from app.models import Project, User
from app.responses import field_errors, ok
from app.services import location_service
from app.services.project_service import (
    ProjectService,
    TaxonomyService,
    ValidationError,
    serialize_project,
    serialize_taxonomy,
)
from app.services.query_builder import (
    DEFAULT_PER_PAGE,
    QueryPermissionError,
    QueryValidationError,
)

router = APIRouter()

TEXT_FIELDS = (
    "title",
    "summary",
    "region_id",
    "category_id",
    "level",
    "visibility",
    "content",
    "history",
    "inheritance",
    "protection",
    "protection_unit",
    "source_url",
    "publish",
)


def _int_param(raw: Optional[str], name: str, default: Optional[int] = None) -> Optional[int]:
    if raw is None or str(raw).strip() == "":
        return default
    text = str(raw).strip()
    if not text.isdigit():
        abort(400, f"参数 {name} 必须为整数")
    return int(text)


def _tags_param(values: Optional[list[str]]) -> list[str]:
    tokens: list[str] = []
    for value in values or []:
        for part in str(value).replace("，", ",").split(","):
            part = part.strip()
            if part:
                tokens.append(part)
    return tokens


@router.get("/api/projects")
def list_projects(
    request: Request,
    dbs: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    params = request.query_params
    scope = (params.get("scope") or "public").strip().lower()
    if scope in {"mine", "all"} and (current_user is None or not current_user.is_authenticated):
        abort(401, "未登录或会话已过期，请先登录")
    tags = _tags_param(params.getlist("tag") or params.getlist("tags"))
    try:
        pagination = ProjectService.list_projects(
            user=current_user,
            scope=scope,
            q=params.get("q"),
            region=params.get("region"),
            category=params.get("category"),
            tags=tags,
            tag_mode=params.get("tag_mode", "all"),
            level=params.get("level"),
            status=params.get("status"),
            sort=params.get("sort"),
            order=params.get("order"),
            page=_int_param(params.get("page"), "page", 1) or 1,
            per_page=_int_param(params.get("per_page"), "per_page", DEFAULT_PER_PAGE)
            or DEFAULT_PER_PAGE,
        )
    except QueryPermissionError as exc:
        abort(403, str(exc))
    except QueryValidationError as exc:
        abort(400, str(exc))

    return ok(
        {
            "items": [serialize_project(project) for project in pagination.items],
            "total": pagination.total,
            "page": pagination.page,
            "per_page": pagination.per_page,
        }
    )


@router.get("/api/projects/{project_id}")
def project_detail(
    project_id: int,
    request: Request,
    current_user: Optional[User] = Depends(get_current_user),
):
    project = ProjectService.view_detail(
        project_id,
        user=current_user,
        flask_session=SessionShim(request.session),
    )
    payload = ProjectService.detail_payload(project, current_user)
    payload["location"] = location_service.location_payload(project)
    return ok(payload)


def _apply_location_after(project: Project, data: Mapping[str, Any]) -> None:
    """位置字段为后置写入（服务层 validate_payload 不感知新字段）。"""
    try:
        if location_service.apply_location(project, data):
            db.session.commit()
    except ValueError as exc:
        raise ValidationError({"location": str(exc)}) from exc


def _project_payload(
    title: Optional[str],
    summary: Optional[str],
    region_id: Optional[str],
    category_id: Optional[str],
    level: Optional[str],
    visibility: Optional[str],
    content: Optional[str],
    history: Optional[str],
    inheritance: Optional[str],
    protection: Optional[str],
    protection_unit: Optional[str],
    source_url: Optional[str],
    publish: Optional[str],
    location_address: Optional[str],
    location_lng: Optional[str],
    location_lat: Optional[str],
    tags: list[str],
) -> dict[str, Any]:
    return {
        "title": title,
        "summary": summary,
        "region_id": region_id,
        "category_id": category_id,
        "level": level,
        "visibility": visibility,
        "content": content,
        "history": history,
        "inheritance": inheritance,
        "protection": protection,
        "protection_unit": protection_unit,
        "source_url": source_url,
        "publish": publish,
        "location_address": location_address,
        "location_lng": location_lng,
        "location_lat": location_lat,
        "tags": tags,
    }


@router.post("/api/projects/new", dependencies=[Depends(csrf_guard)])
def create_project(
    title: Optional[str] = Form(None),
    summary: Optional[str] = Form(None),
    region_id: Optional[str] = Form(None),
    category_id: Optional[str] = Form(None),
    level: Optional[str] = Form(None),
    visibility: Optional[str] = Form(None),
    content: Optional[str] = Form(None),
    history: Optional[str] = Form(None),
    inheritance: Optional[str] = Form(None),
    protection: Optional[str] = Form(None),
    protection_unit: Optional[str] = Form(None),
    source_url: Optional[str] = Form(None),
    publish: Optional[str] = Form(None),
    location_address: Optional[str] = Form(None),
    location_lng: Optional[str] = Form(None),
    location_lat: Optional[str] = Form(None),
    tags: list[str] = Form(default=[]),
    cover: Optional[UploadFile] = File(None),
    attachments: list[UploadFile] = File(default=[]),
    user: User = Depends(require_roles("manager", "admin", "sysadmin")),
):
    data = _project_payload(
        title, summary, region_id, category_id, level, visibility, content, history,
        inheritance, protection, protection_unit, source_url, publish,
        location_address, location_lng, location_lat, tags,
    )
    try:
        project = ProjectService.create_project(
            user, data, cover=UploadedFile(cover), attachments=wrap_uploads(attachments)
        )
        _apply_location_after(project, data)
    except ValidationError as exc:
        return field_errors(exc.errors)
    return ok({"project": serialize_project(project)})


@router.post("/api/projects/{project_id}/edit", dependencies=[Depends(csrf_guard)])
def edit_project(
    project_id: int,
    title: Optional[str] = Form(None),
    summary: Optional[str] = Form(None),
    region_id: Optional[str] = Form(None),
    category_id: Optional[str] = Form(None),
    level: Optional[str] = Form(None),
    visibility: Optional[str] = Form(None),
    content: Optional[str] = Form(None),
    history: Optional[str] = Form(None),
    inheritance: Optional[str] = Form(None),
    protection: Optional[str] = Form(None),
    protection_unit: Optional[str] = Form(None),
    source_url: Optional[str] = Form(None),
    publish: Optional[str] = Form(None),
    location_address: Optional[str] = Form(None),
    location_lng: Optional[str] = Form(None),
    location_lat: Optional[str] = Form(None),
    tags: list[str] = Form(default=[]),
    cover: Optional[UploadFile] = File(None),
    attachments: list[UploadFile] = File(default=[]),
    user: User = Depends(require_roles("manager", "admin", "sysadmin")),
):
    data = _project_payload(
        title, summary, region_id, category_id, level, visibility, content, history,
        inheritance, protection, protection_unit, source_url, publish,
        location_address, location_lng, location_lat, tags,
    )
    try:
        project = ProjectService.update_project(
            user,
            project_id,
            data,
            cover=UploadedFile(cover),
            attachments=wrap_uploads(attachments),
        )
        _apply_location_after(project, data)
    except ValidationError as exc:
        return field_errors(exc.errors)
    return ok({"project": serialize_project(project)})


class StatusIn(BaseModel):
    action: Optional[str] = None
    comment: Optional[str] = None


@router.post("/api/projects/{project_id}/status", dependencies=[Depends(csrf_guard)])
def change_project_status(project_id: int, body: StatusIn, user: User = Depends(require_login)):
    try:
        project = ProjectService.change_status(
            user, project_id, str(body.action or ""), body.comment
        )
    except ValidationError as exc:
        return field_errors(exc.errors)
    return ok({"project": serialize_project(project)})


@router.get("/api/taxonomy")
def taxonomy_dict():
    return ok(serialize_taxonomy())


@router.get("/api/admin/taxonomy")
def admin_taxonomy_dict(user: User = Depends(require_roles("admin", "sysadmin"))):
    return ok(serialize_taxonomy())


@router.post("/api/admin/taxonomy", dependencies=[Depends(csrf_guard)])
def update_taxonomy(body: dict, user: User = Depends(require_roles("admin", "sysadmin"))):
    try:
        message = TaxonomyService.apply(body or {})
    except ValidationError as exc:
        return field_errors(exc.errors)
    return ok({"message": message})


@router.get("/media/{filepath:path}")
def serve_media(filepath: str, current_user: Optional[User] = Depends(get_current_user)):
    asset = ProjectService.resolve_media(filepath, user=current_user)
    path = ProjectService.upload_root() / asset.path
    response = FileResponse(str(path), media_type=asset.mime or "application/octet-stream")
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response