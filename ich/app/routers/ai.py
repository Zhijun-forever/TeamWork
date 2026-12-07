# -*- coding: utf-8 -*-
"""AI 问答路由（app/routers/ai.py）——API-26~29。

薄路由：参数校验、限流、落日志（= 扣次数）、统一信封；
RAG 业务（切块/检索/Prompt/降级/建索引）仍在 services/rag_service.py。
降级阶梯硬规则不变：降级仍 200、仍扣次数。
"""
from __future__ import annotations

import json
import time
from typing import Optional

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.compat import current_app
from app.db import db
from app.deps import csrf_guard, get_db, require_login, require_roles
from app.models import ChatLog, User
from app.responses import fail, ok
from app.services import ops_service, rag_service

router = APIRouter()


class ChatIn(BaseModel):
    question: Optional[str] = None


@router.get("/api/ai/quota")
def quota(user: User = Depends(require_login)):
    return ok(
        {
            "remaining": ChatLog.remaining_today(user.id),
            "limit": ChatLog.DAILY_LIMIT,
        }
    )


@router.post("/api/ai/chat", dependencies=[Depends(csrf_guard)])
def chat(body: ChatIn, user: User = Depends(require_login), dbs: Session = Depends(get_db)):
    question = body.question
    if not isinstance(question, str) or not question.strip():
        return fail(400, "问题不能为空", code="BAD_REQUEST")
    question = question.strip()
    if len(question) > 500:
        return fail(400, "问题不能超过 500 字", code="BAD_REQUEST")

    uid = user.id
    if ChatLog.remaining_today(uid) <= 0:
        return fail(
            429,
            "今日提问次数已用完（15 次/天），请明天再试",
            data={"remaining": 0},
            code="TOO_MANY_REQUESTS",
        )

    try:
        t0 = time.perf_counter()
        mode, answer, sources, ids = rag_service.answer_question(question)
        latency_ms = int((time.perf_counter() - t0) * 1000)

        dbs.add(
            ChatLog(
                user_id=uid,
                question=question,
                answer=answer,
                retrieved_ids=json.dumps(ids),
                mode=mode,
                latency_ms=latency_ms,
                tokens=len(answer) // 2,
            )
        )
        dbs.commit()
    except Exception:
        dbs.rollback()
        current_app.logger.exception("[AI] 问答流程意外失败")
        return fail(503, "AI 服务暂不可用，请稍后重试", code="SERVICE_UNAVAILABLE")

    return ok(
        {
            "answer": answer,
            "mode": mode,
            "sources": sources,
            "remaining": ChatLog.remaining_today(uid),
            "latency_ms": latency_ms,
        }
    )


@router.post("/api/admin/ai/rebuild", dependencies=[Depends(csrf_guard)])
def rebuild(user: User = Depends(require_roles("sysadmin"))):
    try:
        indexed_projects, total_chunks = rag_service.rebuild_index(user.id)
    except Exception:
        return fail(500, "知识库重建失败，已保留旧索引", code="INTERNAL_ERROR")
    return ok({"projects": indexed_projects, "chunks": total_chunks})


@router.get("/api/admin/ai/logs")
def logs(request: Request, user: User = Depends(require_roles("admin", "sysadmin"))):
    try:
        page = int(request.query_params.get("page", 1) or 1)
    except ValueError:
        page = 1
    try:
        per_page = int(request.query_params.get("per_page", 12) or 12)
    except ValueError:
        per_page = 12
    return ok(ops_service.list_chat_logs(page, per_page))