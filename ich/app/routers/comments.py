# -*- coding: utf-8 -*-
"""项目留言模块（app/routers/comments.py）——新增功能。

规则（按需求）：
- 游客（未登录）不可发表；任意已登录角色均可发表；
- 内容 1–200 字（UTF-8），首尾空白裁剪；
- 评论按点赞数排序（同赞数按时间倒序）；默认每页 3 条（前端"默认显示前三条"）；
- 追评挂在该评论下方，按发表先后（时间正序）排列；
- 点赞为切换式，用户维度唯一（comment_like 唯一约束），计数冗余在 comment.like_count。
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.compat import abort
from app.db import db
from app.deps import csrf_guard, get_current_user, get_db, require_login
from app.models import Comment, CommentLike, CommentReply, Project, User, now_cn
from app.permissions import can_view_project
from app.responses import ok
from app.serializers import serialize_comment_author
from app.services.project_service import fmt_time

router = APIRouter()

DEFAULT_PER_PAGE = 3
MAX_PER_PAGE = 50
MAX_CONTENT_LEN = 200


def _clean_content(raw: Optional[str]) -> str:
    content = (raw or "").strip()
    if not content:
        abort(400, "留言内容不能为空")
    if len(content) > MAX_CONTENT_LEN:
        abort(400, f"留言内容不能超过 {MAX_CONTENT_LEN} 字")
    return content


def _get_project(project_id: int) -> Project:
    project = db.session.get(Project, project_id)
    if project is None or project.is_deleted:
        abort(404, "项目不存在")
    return project


def _get_comment(comment_id: int) -> Comment:
    comment = db.session.get(Comment, comment_id)
    if comment is None or comment.is_deleted:
        abort(404, "留言不存在")
    return comment


def _liked_ids(user: Optional[User], comment_ids: list[int]) -> set[int]:
    if user is None or not comment_ids:
        return set()
    rows = (
        CommentLike.query.filter(
            CommentLike.user_id == user.id, CommentLike.comment_id.in_(comment_ids)
        )
        .with_entities(CommentLike.comment_id)
        .all()
    )
    return {row[0] for row in rows}


def serialize_reply(reply: CommentReply) -> dict:
    return {
        "id": reply.id,
        "content": reply.content,
        "created_at": fmt_time(reply.created_at),
        "author": serialize_comment_author(reply.user),
    }


def serialize_comment(comment: Comment, liked: bool) -> dict:
    replies = sorted(
        [r for r in comment.replies if r is not None],
        key=lambda r: (r.created_at or now_cn(), r.id),
    )
    return {
        "id": comment.id,
        "content": comment.content,
        "like_count": comment.like_count,
        "liked": liked,
        "created_at": fmt_time(comment.created_at),
        "author": serialize_comment_author(comment.user),
        "replies": [serialize_reply(r) for r in replies],
    }


@router.get("/api/projects/{project_id}/comments")
def list_comments(
    project_id: int,
    request: Request,
    current_user: Optional[User] = Depends(get_current_user),
):
    project = _get_project(project_id)
    if not can_view_project(current_user, project):
        abort(404, "项目不存在")

    def _int(name: str, default: int) -> int:
        try:
            return int(request.query_params.get(name, default) or default)
        except ValueError:
            return default

    page = max(_int("page", 1), 1)
    per_page = min(max(_int("per_page", DEFAULT_PER_PAGE), 1), MAX_PER_PAGE)

    query = Comment.query.filter(
        Comment.project_id == project_id, Comment.is_deleted.is_(False)
    )
    total = query.count()
    items = (
        query.order_by(Comment.like_count.desc(), Comment.created_at.desc(), Comment.id.desc())
        .limit(per_page)
        .offset((page - 1) * per_page)
        .all()
    )
    liked = _liked_ids(current_user, [c.id for c in items])
    return ok(
        {
            "items": [serialize_comment(c, c.id in liked) for c in items],
            "total": total,
            "page": page,
            "per_page": per_page,
            "has_more": page * per_page < total,
        }
    )


class CommentIn(BaseModel):
    content: Optional[str] = None


@router.post("/api/projects/{project_id}/comments", dependencies=[Depends(csrf_guard)])
def create_comment(
    project_id: int,
    body: CommentIn,
    user: User = Depends(require_login),
):
    project = _get_project(project_id)
    if not can_view_project(user, project):
        abort(404, "项目不存在")
    content = _clean_content(body.content)

    comment = Comment(project_id=project.id, user_id=user.id, content=content, like_count=0)
    db.session.add(comment)
    db.session.commit()
    return ok({"comment": serialize_comment(comment, False)})


@router.post("/api/comments/{comment_id}/like", dependencies=[Depends(csrf_guard)])
def toggle_like(
    comment_id: int,
    user: User = Depends(require_login),
):
    comment = _get_comment(comment_id)
    existing = CommentLike.query.filter_by(comment_id=comment.id, user_id=user.id).first()

    if existing is None:
        db.session.add(CommentLike(comment_id=comment.id, user_id=user.id))
        comment.like_count = (comment.like_count or 0) + 1
        liked = True
    else:
        db.session.delete(existing)
        comment.like_count = max((comment.like_count or 0) - 1, 0)
        liked = False
    db.session.commit()
    return ok({"liked": liked, "like_count": comment.like_count})


class ReplyIn(BaseModel):
    content: Optional[str] = None


@router.post("/api/comments/{comment_id}/replies", dependencies=[Depends(csrf_guard)])
def create_reply(
    comment_id: int,
    body: ReplyIn,
    user: User = Depends(require_login),
):
    comment = _get_comment(comment_id)
    content = _clean_content(body.content)

    reply = CommentReply(comment_id=comment.id, user_id=user.id, content=content)
    db.session.add(reply)
    db.session.commit()
    return ok({"reply": serialize_reply(reply)})