# [负责人：周世航 | M5 运维服务层离线单测 | 不发外部网络请求、不消耗真实 key]
"""ops_service 单元测试：备份一致性 / 滚动清理 / 非 SQLite 拒绝 / 日志分页契约 / 系统信息。

备份测试用 tmp_path 下的文件型 SQLite（内存库没有可备份的磁盘文件）。
"""
import os
import re
import sqlite3

import pytest

from app import create_app, db
from app.models import ChatLog, User, Role
from app.services import ops_service


@pytest.fixture()
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'ops.db'}",
        "WTF_CSRF_ENABLED": False,
        "DASHSCOPE_API_KEY": "test-key",
        "SILICONFLOW_API_KEY": "test-key",
    })
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _make_user():
    u = User(username="opsadmin", password_hash="x", role=Role.SYSADMIN.value)
    db.session.add(u)
    db.session.commit()
    return u


def test_backup_creates_consistent_copy(app, tmp_path):
    u = _make_user()
    dest = ops_service.backup_database(dest_dir=str(tmp_path / "backups"))
    assert os.path.exists(dest) and os.path.getsize(dest) > 0
    # 备份库可独立打开，且数据与源库一致（一致快照，而非空壳）
    con = sqlite3.connect(dest)
    try:
        n = con.execute("SELECT COUNT(*) FROM user").fetchone()[0]
        name = con.execute("SELECT username FROM user WHERE id=?", (u.id,)).fetchone()[0]
    finally:
        con.close()
    assert n == 1 and name == "opsadmin"


def test_backup_prunes_old(app, tmp_path):
    _make_user()
    dest_dir = tmp_path / "backups"
    dest_dir.mkdir()
    # 预置 12 份“历史备份”（文件名时间戳递增），再备份一次 → 只留最近 10 份
    for i in range(1, 13):
        (dest_dir / f"app-202601{i:02d}-000000.db").write_bytes(b"old")
    ops_service.backup_database(dest_dir=str(dest_dir), keep=10)
    files = sorted(f.name for f in dest_dir.iterdir())
    assert len(files) == 10
    assert "app-20260101-000000.db" not in files   # 最旧两份被清理
    assert "app-20260102-000000.db" not in files
    assert files[-1].startswith("app-2026")        # 最新一份是本次备份（东八区今天）


def test_backup_rejects_non_sqlite(app):
    app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://ich:pw@127.0.0.1/ich"
    with pytest.raises(RuntimeError):
        ops_service.backup_database()


def test_list_chat_logs_contract(app):
    u = _make_user()
    for mode in ("rag", "reject", "keyword"):
        db.session.add(ChatLog(user_id=u.id, question=f"问-{mode}", answer="答", mode=mode))
    db.session.commit()

    res = ops_service.list_chat_logs(page=1, per_page=2)
    assert res["total"] == 3 and res["page"] == 1 and res["per_page"] == 2
    assert len(res["items"]) == 2
    item = res["items"][0]
    assert set(item) == {"id", "user", "question", "mode", "created_at"}
    assert item["user"] == "opsadmin"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", item["created_at"])
    # 时间倒序：最后写入的 keyword 排最前
    assert res["items"][0]["mode"] == "keyword"
    # 越界参数被钳制（page>=1，1<=per_page<=50）
    assert ops_service.list_chat_logs(page=0, per_page=999)["per_page"] == 50


def test_ai_status_and_system_info(app):
    assert ops_service.ai_status() == "ok"
    info = ops_service.system_info()
    assert info["ai"] == "ok"
    assert info["database"] == "sqlite"
    assert {"python", "flask", "projects", "chunks", "chat_today", "time"} <= set(info)
    # 不泄露密钥明文
    assert "test-key" not in str(info)
    app.config.pop("DASHSCOPE_API_KEY")
    assert ops_service.ai_status() == "error"
