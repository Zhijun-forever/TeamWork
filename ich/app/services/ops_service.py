# [负责人：周世航 | M5 运维服务层 | 依据团队 README 分工：备份、日志、系统信息]
"""运维服务层（app/services/ops_service.py）

职责（与 app/ai.py 路由层分离，风格对齐 project_service.py：模块级函数 + 中文注释）
--------------------------------------------------------------------------------
- 日志：list_chat_logs —— API-29 问答日志分页查询（时间倒序，V2.0 统一分页结构）
- 系统信息：ai_status（healthz 组件状态，API-32）/ system_info（运维页概览，只读无网络）
- 备份：backup_database —— SQLite 在线热备份（sqlite3.backup API，WAL 安全），
  自动滚动保留最近 N 份。V2.0 清单未单列备份接口，本函数供 admin.py 路由或
  CLI/计划任务调用；切 MySQL 后应改用 mysqldump（课程演示用 SQLite，足够）。

本层不返回 HTTP 响应；参数非法抛 ValueError，由路由层转 400/500。
任何返回值不含密钥明文（system_info 只报告 key 是否齐全）。
"""

from __future__ import annotations

import os
import sqlite3
import sys
from importlib.metadata import version

from app.compat import current_app

from app import db
from app.models import ChatLog, KnowledgeChunk, Project, now_cn

# 备份滚动保留份数（instance/backups/ 下最多留最近 10 份，防止磁盘涨满）
BACKUP_KEEP = 10


# ---------------------------------------------------------------------------
# 日志（API-29 服务层）
# ---------------------------------------------------------------------------

def list_chat_logs(page: int = 1, per_page: int = 12) -> dict:
    """Paginated<ChatLogItem>：{items, total, page, per_page}，时间倒序（created_at desc, id desc）。

    item 契约（V2.0 §4.26）：{id, user(用户名串), question, mode, created_at}；
    时间格式 YYYY-MM-DD HH:MM:SS（东八区墙钟，models.now_cn 已保证时区）。
    """
    page = max(page, 1)
    per_page = min(max(per_page, 1), 50)
    pg = (
        ChatLog.query.order_by(ChatLog.created_at.desc(), ChatLog.id.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    return {
        "items": [
            {"id": log.id,
             "user": log.user.username if log.user else None,
             "question": log.question, "mode": log.mode,
             "created_at": log.created_at.strftime("%Y-%m-%d %H:%M:%S") if log.created_at else None}
            for log in pg.items
        ],
        "total": pg.total, "page": pg.page, "per_page": pg.per_page,
    }


# ---------------------------------------------------------------------------
# 系统信息（healthz / 运维页）
# ---------------------------------------------------------------------------

def ai_status() -> str:
    """AI 组件状态：两个 key 齐全 → "ok"，否则 "error"。

    只做配置检查、不发网络请求——healthz 必须快且不消耗外部配额。
    """
    cfg = current_app.config
    return "ok" if cfg.get("DASHSCOPE_API_KEY") and cfg.get("SILICONFLOW_API_KEY") else "error"


def system_info() -> dict:
    """运维页概览（只读、无网络请求、不含任何密钥明文）。

    供 admin 运维页 / healthz 扩展使用：版本、数据库方言、规模计数、AI 组件状态。
    """
    return {
        "python": sys.version.split()[0],
        "flask": version("flask"),
        "database": db.engine.dialect.name,
        "projects": Project.query.filter(Project.is_deleted.is_(False)).count(),
        "chunks": KnowledgeChunk.query.count(),
        "chat_today": ChatLog.query.filter(
            ChatLog.created_at >= now_cn().replace(hour=0, minute=0, second=0, microsecond=0)
        ).count(),  # 东八区自然日（与 BR-09 限流同口径）
        "ai": ai_status(),
        "time": now_cn().strftime("%Y-%m-%d %H:%M:%S"),
    }


# ---------------------------------------------------------------------------
# 备份（SQLite 在线热备份）
# ---------------------------------------------------------------------------

def backup_database(dest_dir: str | None = None, keep: int = BACKUP_KEEP) -> str:
    """热备份当前 SQLite 库到 instance/backups/app-YYYYmmdd-HHMMSS.db，返回备份路径。

    - 用 sqlite3.backup API：WAL 模式下也能拿到一致快照，无需停服、不锁写。
    - 滚动保留最近 keep 份（按文件名时间序），超出删最旧。
    - 仅支持 SQLite；DATABASE_URL 切 MySQL 后抛 RuntimeError（应改用 mysqldump）。
    """
    uri = current_app.config["SQLALCHEMY_DATABASE_URI"]
    if not uri.startswith("sqlite:///"):
        raise RuntimeError("在线备份仅支持 SQLite；MySQL 请使用 mysqldump")
    src_path = uri[len("sqlite:///"):]
    if not os.path.exists(src_path):
        raise RuntimeError(f"数据库文件不存在：{src_path}")

    dest_dir = dest_dir or os.path.join(current_app.instance_path, "backups")
    os.makedirs(dest_dir, exist_ok=True)
    dest_path = os.path.join(dest_dir, f"app-{now_cn():%Y%m%d-%H%M%S}.db")

    src = sqlite3.connect(src_path)
    dst = sqlite3.connect(dest_path)
    try:
        with dst:
            src.backup(dst)  # 一致快照（含 WAL 中已提交内容）
    finally:
        dst.close()
        src.close()

    # 滚动清理：只留最近 keep 份（文件名即时间戳，字典序 = 时间序）
    if keep > 0:
        backups = sorted(f for f in os.listdir(dest_dir)
                         if f.startswith("app-") and f.endswith(".db"))
        for old in backups[:-keep]:
            os.remove(os.path.join(dest_dir, old))

    current_app.logger.info("[OPS] 数据库备份完成：%s", dest_path)
    return dest_path
