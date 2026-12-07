# [负责人：周世航 | M5 AI/RAG 模块路由层 | 依据《系统接口清单》V2.0 API-26~29]
"""AI 问答与知识库模块路由层（app/ai.py）

分层约定（团队 README）：本文件只做路由 —— 参数校验、限流、落日志、统一信封；
RAG 业务逻辑（切块、检索、Prompt、降级、建索引）在 services/rag_service.py；
日志查询与系统信息在 services/ops_service.py（备份亦在该层，供热备/CLI 调用）。

接口职责（蓝图已挂 /api 前缀，路由内写相对路径）
------------------------------------------------
- API-26  GET  /ai/quota          查询今日剩余次数（登录用户，含管理员，BR-09）
- API-27  POST /ai/chat           AI 问答（RAG 主链路 + 三级降级 + 拒答）
- API-28  POST /admin/ai/rebuild  重建知识库索引（仅 sysadmin，同步、幂等、失败保旧索引）
- API-29  GET  /admin/ai/logs     问答日志（admin/sysadmin，时间倒序分页）

降级阶梯（V2.0 §4.24 硬规则：降级仍 200、仍扣次数）——实现在 rag_service.answer_question
------------------------------------------------------------------------------------
- 嵌入服务不可用        → mode="keyword"   （SQL LIKE 检索项目标题/摘要/详情）
- 模型超时/429/不可用   → mode="retrieval" （直接返回 Top3 检索片段）
- 问题超出非遗范围      → mode="reject"    （拒答话术，sources 为空）
- 意外异常（如写库失败）→ HTTP 503 SERVICE_UNAVAILABLE
"""

from __future__ import annotations

import json
import time

from flask import Blueprint, current_app, jsonify, request
from flask_login import current_user

from app import db
from app.models import ChatLog
from app.permissions import admin_required, login_required, sysadmin_required
from app.services import ops_service, rag_service

ai_bp = Blueprint("ai", __name__)


# ---------------------------------------------------------------------------
# 响应助手（V2.0 统一信封）
# ---------------------------------------------------------------------------

def _ok(data):
    """成功信封：HTTP 一律 200。"""
    return jsonify(code="OK", message="success", data=data)


def _err(status: int, code: str, message: str, data=None):
    """失败信封：data 默认 null；429 例外携带 {"remaining": 0}。"""
    return jsonify(code=code, message=message, data=data), status


# ---------------------------------------------------------------------------
# API-26：查询今日剩余次数
# ---------------------------------------------------------------------------

@ai_bp.get("/ai/quota")
@login_required
def quota():
    """data = {remaining, limit}；按 ChatLog 当日计数（东八区自然日，BR-09 全员受限）。"""
    return _ok({
        "remaining": ChatLog.remaining_today(current_user.id),
        "limit": ChatLog.DAILY_LIMIT,
    })


# ---------------------------------------------------------------------------
# API-27：AI 问答
# ---------------------------------------------------------------------------

@ai_bp.post("/ai/chat")
@login_required
def chat():
    """问答主入口：限流 → rag_service 降级阶梯 → 落日志（= 扣次数）→ 信封返回。"""
    body = request.get_json(silent=True) or {}
    question = body.get("question")
    if not isinstance(question, str) or not question.strip():
        return _err(400, "BAD_REQUEST", "问题不能为空")
    question = question.strip()
    if len(question) > 500:  # ChatLog.question 列 String(500)
        return _err(400, "BAD_REQUEST", "问题不能超过 500 字")

    uid = current_user.id
    if ChatLog.remaining_today(uid) <= 0:
        return _err(429, "TOO_MANY_REQUESTS",
                    "今日提问次数已用完（15 次/天），请明天再试", {"remaining": 0})

    try:
        t0 = time.perf_counter()
        mode, answer, sources, ids = rag_service.answer_question(question)
        latency_ms = int((time.perf_counter() - t0) * 1000)

        # 落日志 = 扣次数：rag/retrieval/keyword/reject 一律计数（V2.0 §4.24）
        db.session.add(ChatLog(
            user_id=uid, question=question, answer=answer,
            retrieved_ids=json.dumps(ids), mode=mode,
            latency_ms=latency_ms, tokens=len(answer) // 2,  # 中文粗略估算，足够运营参考
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception("[AI] 问答流程意外失败")
        return _err(503, "SERVICE_UNAVAILABLE", "AI 服务暂不可用，请稍后重试")

    return _ok({
        "answer": answer, "mode": mode, "sources": sources,
        "remaining": ChatLog.remaining_today(uid), "latency_ms": latency_ms,
    })


# ---------------------------------------------------------------------------
# API-28：重建知识库索引（仅 sysadmin；同步、幂等、失败保旧索引）
# ---------------------------------------------------------------------------

@ai_bp.post("/admin/ai/rebuild")
@sysadmin_required
def rebuild():
    """薄路由：业务在 rag_service.rebuild_index（单事务、失败回滚保旧索引后上抛）。"""
    try:
        indexed_projects, total_chunks = rag_service.rebuild_index(current_user.id)
    except Exception:
        return _err(500, "INTERNAL_ERROR", "知识库重建失败，已保留旧索引")
    return _ok({"projects": indexed_projects, "chunks": total_chunks})


# ---------------------------------------------------------------------------
# API-29：问答日志（admin/sysadmin）——查询实现已迁 ops_service.list_chat_logs
# ---------------------------------------------------------------------------

@ai_bp.get("/admin/ai/logs")
@admin_required
def logs():
    """薄路由：查询与序列化在 ops_service.list_chat_logs（V2.0 §4.26）。"""
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 12, type=int)
    return _ok(ops_service.list_chat_logs(page, per_page))


# ---------------------------------------------------------------------------
# 健康检查辅助（供 main_bp 的 /api/healthz 调用，API-32）
# ---------------------------------------------------------------------------

# 实现已迁 ops_service.ai_status（系统信息归运维服务层）；此处保留同名导出，
# main_bp 与既有测试仍可从 app.ai 导入，无需改动。
ai_status = ops_service.ai_status
