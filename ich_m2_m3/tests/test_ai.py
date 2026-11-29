# [负责人：周世航 | M5 AI 模块离线单测 | monkeypatch 外部服务，不消耗真实 key/配额]
"""app/ai.py 单元测试（V2.0 API-26~29）。

覆盖：信封/限流/鉴权、rag 正常链路、retrieval/keyword/reject 三级降级（仍 200 仍扣次）、
重建幂等与失败保旧索引、日志分页与权限、ai_status 健康辅助。
登录方式与 test_m2_m3_projects.py 一致：session 注入 _user_id，独立于 auth 蓝图。
"""

import re
from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

from app import create_app, db
from app.models import ChatLog, KnowledgeChunk, Project, ProjectDetail, Region, Category, User


@pytest.fixture()
def app(tmp_path: Path):
    test_app = create_app({
        "TESTING": True,
        "WTF_CSRF_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "SECRET_KEY": "test-secret-key",
        "DASHSCOPE_API_KEY": "test-dashscope-key",
        "SILICONFLOW_API_KEY": "test-siliconflow-key",
    })
    with test_app.app_context():
        db.create_all()
        users = [
            User(username="sysadmin", password_hash=generate_password_hash("123456"), role="sysadmin"),
            User(username="admin01", password_hash=generate_password_hash("123456"), role="admin"),
            User(username="manager01", password_hash=generate_password_hash("123456"), role="manager"),
            User(username="user01", password_hash=generate_password_hash("123456"), role="user"),
        ]
        db.session.add_all(users)
        prov = Region(name="贵州省", level="province")
        db.session.add(prov)
        db.session.flush()
        cat = Category(name="传统美术")
        db.session.add(cat)
        db.session.flush()
        manager = User.query.filter_by(username="manager01").first()

        def mkproj(title, summary, status="published", visibility="public"):
            p = Project(title=title, summary=summary, region_id=prov.id, category_id=cat.id,
                        owner_id=manager.id, status=status, visibility=visibility)
            db.session.add(p)
            db.session.flush()
            db.session.add(ProjectDetail(project_id=p.id, content=f"{title}的技艺流程与传承情况。"))
            return p

        mkproj("苗族刺绣", "苗族刺绣是贵州雷山县的传统美术，国家级非遗。")
        mkproj("侗族大歌", "侗族大歌是贵州黎平县的传统音乐。")
        mkproj("草稿项目", "尚未发布。", status="draft")
        mkproj("内部项目", "内部资料。", visibility="internal")
        db.session.commit()
    yield test_app
    with test_app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def _login_as(client, app, username):
    with app.app_context():
        uid = str(User.query.filter_by(username=username).first().id)
    with client.session_transaction() as sess:
        sess["_user_id"] = uid
        sess["_fresh"] = True


def _seed_chunk(app, project_title, vec):
    with app.app_context():
        p = Project.query.filter_by(title=project_title).first()
        c = KnowledgeChunk(project_id=p.id, chunk_no=1, content=f"{p.title}知识块", model="test")
        c.set_embedding(vec)
        db.session.add(c)
        db.session.commit()
        return p.id, c.id


def _fake_embed(vec):
    return lambda texts: [list(vec) for _ in texts]


# ---------------------------------------------------------------- API-26 quota
def test_quota_ok(client, app):
    _login_as(client, app, "user01")
    r = client.get("/api/ai/quota")
    assert r.status_code == 200
    body = r.get_json()
    assert body["code"] == "OK"
    assert body["data"] == {"remaining": 15, "limit": 15}


def test_quota_anon_401(client):
    r = client.get("/api/ai/quota")
    assert r.status_code == 401
    assert r.get_json()["code"] == "UNAUTHORIZED"


# ---------------------------------------------------------------- API-27 chat
def test_chat_empty_400(client, app):
    _login_as(client, app, "user01")
    r = client.post("/api/ai/chat", json={"question": "   "})
    assert r.status_code == 400
    assert r.get_json()["code"] == "BAD_REQUEST"


def test_chat_anon_401(client):
    r = client.post("/api/ai/chat", json={"question": "苗族刺绣"})
    assert r.status_code == 401


def test_chat_rag_normal(client, app, monkeypatch):
    pid, cid = _seed_chunk(app, "苗族刺绣", [1.0, 0.0])
    monkeypatch.setattr("app.services.rag_service.embed_texts", _fake_embed([1.0, 0.0]))
    monkeypatch.setattr("app.services.rag_service.chat_llm", lambda s, u: "苗族刺绣的代表项目包括……[1]")
    _login_as(client, app, "user01")
    r = client.post("/api/ai/chat", json={"question": "苗族刺绣有哪些代表项目？"})
    assert r.status_code == 200
    data = r.get_json()["data"]
    assert data["mode"] == "rag"
    assert data["remaining"] == 14 and data["latency_ms"] >= 0
    src = data["sources"][0]
    assert src["project_id"] == pid and isinstance(src["project_id"], int)
    assert src["url"] == f"/projects/{pid}" and src["chunk_id"] == cid and src["score"] == 1.0
    with app.app_context():
        log = ChatLog.query.one()
        assert log.mode == "rag" and log.user_id is not None


def test_chat_llm_fail_degrades_retrieval(client, app, monkeypatch):
    _seed_chunk(app, "苗族刺绣", [1.0, 0.0])
    monkeypatch.setattr("app.services.rag_service.embed_texts", _fake_embed([1.0, 0.0]))
    def boom(s, u): raise RuntimeError("model timeout")
    monkeypatch.setattr("app.services.rag_service.chat_llm", boom)
    _login_as(client, app, "user01")
    r = client.post("/api/ai/chat", json={"question": "苗族刺绣有哪些代表项目？"})
    assert r.status_code == 200                      # 降级仍 200
    data = r.get_json()["data"]
    assert data["mode"] == "retrieval" and data["remaining"] == 14   # 仍扣次数
    assert data["sources"]


def test_chat_embed_fail_degrades_keyword(client, app, monkeypatch):
    def boom(texts): raise RuntimeError("embed down")
    monkeypatch.setattr("app.services.rag_service.embed_texts", boom)
    _login_as(client, app, "user01")
    r = client.post("/api/ai/chat", json={"question": "苗族刺绣"})
    assert r.status_code == 200
    data = r.get_json()["data"]
    assert data["mode"] == "keyword" and data["remaining"] == 14
    assert data["sources"][0]["chunk_id"] is None


def test_chat_out_of_scope_reject(client, app, monkeypatch):
    _seed_chunk(app, "苗族刺绣", [0.0, 1.0])          # 与问题向量正交 → 余弦 0
    monkeypatch.setattr("app.services.rag_service.embed_texts", _fake_embed([1.0, 0.0]))
    _login_as(client, app, "user01")
    r = client.post("/api/ai/chat", json={"question": "今天股票行情怎么样"})
    assert r.status_code == 200
    data = r.get_json()["data"]
    assert data["mode"] == "reject" and data["sources"] == []
    assert data["remaining"] == 14                    # 拒答也扣次数


def test_chat_daily_limit_429(client, app):
    _login_as(client, app, "user01")
    with app.app_context():
        uid = User.query.filter_by(username="user01").first().id
        for i in range(15):
            db.session.add(ChatLog(user_id=uid, question=f"问题{i}", mode="rag"))
        db.session.commit()
    r = client.post("/api/ai/chat", json={"question": "苗族刺绣"})
    assert r.status_code == 429
    body = r.get_json()
    assert body["code"] == "TOO_MANY_REQUESTS" and body["data"] == {"remaining": 0}


# ---------------------------------------------------------------- API-28 rebuild
def test_rebuild_public_only_and_idempotent(client, app, monkeypatch):
    monkeypatch.setattr("app.services.rag_service.embed_texts", _fake_embed([0.5, 0.5]))
    _login_as(client, app, "sysadmin")
    r = client.post("/api/admin/ai/rebuild")
    assert r.status_code == 200
    data = r.get_json()["data"]
    assert data["projects"] == 2                      # 草稿/内部项目不索引（BR-07）
    assert data["chunks"] >= 2
    with app.app_context():
        assert KnowledgeChunk.query.count() == data["chunks"]
        titles = {c.project.title for c in KnowledgeChunk.query.all()}
        assert titles == {"苗族刺绣", "侗族大歌"}
    r2 = client.post("/api/admin/ai/rebuild")         # 幂等：先删后插
    assert r2.get_json()["data"] == data
    with app.app_context():
        assert KnowledgeChunk.query.count() == data["chunks"]


def test_rebuild_failure_keeps_old_index(client, app, monkeypatch):
    monkeypatch.setattr("app.services.rag_service.embed_texts", _fake_embed([0.5, 0.5]))
    _login_as(client, app, "sysadmin")
    assert client.post("/api/admin/ai/rebuild").status_code == 200
    with app.app_context():
        before = KnowledgeChunk.query.count()
    def boom(texts): raise RuntimeError("embed down")
    monkeypatch.setattr("app.services.rag_service.embed_texts", boom)
    r = client.post("/api/admin/ai/rebuild")
    assert r.status_code == 500
    assert r.get_json()["code"] == "INTERNAL_ERROR"
    with app.app_context():
        assert KnowledgeChunk.query.count() == before  # 旧索引保留


def test_rebuild_permissions(client, app):
    _login_as(client, app, "manager01")
    assert client.post("/api/admin/ai/rebuild").status_code == 403
    client.delete_cookie("session")
    assert client.post("/api/admin/ai/rebuild").status_code == 401


# ---------------------------------------------------------------- API-29 logs
def test_logs_admin_and_format(client, app, monkeypatch):
    _seed_chunk(app, "苗族刺绣", [1.0, 0.0])
    monkeypatch.setattr("app.services.rag_service.embed_texts", _fake_embed([1.0, 0.0]))
    monkeypatch.setattr("app.services.rag_service.chat_llm", lambda s, u: "答案[1]")
    _login_as(client, app, "user01")
    client.post("/api/ai/chat", json={"question": "苗族刺绣有哪些代表项目？"})
    _login_as(client, app, "admin01")
    r = client.get("/api/admin/ai/logs")
    assert r.status_code == 200
    data = r.get_json()["data"]
    assert data["total"] == 1
    item = data["items"][0]
    assert item["user"] == "user01" and item["mode"] == "rag"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", item["created_at"])
    _login_as(client, app, "manager01")
    assert client.get("/api/admin/ai/logs").status_code == 403


# ---------------------------------------------------------------- healthz 辅助
def test_ai_status(app):
    from app.ai import ai_status
    with app.app_context():
        assert ai_status() == "ok"
        app.config.pop("DASHSCOPE_API_KEY")
        assert ai_status() == "error"


# ---------------------------------------------------------------- 端点可配置
def test_qwen_base_url_default(app):
    assert app.config["QWEN_BASE_URL"] == "https://token-plan.maas.qianwenaiapi.com/compatible-mode/v1"


def test_chat_llm_uses_configured_base_url(app, monkeypatch):
    from app.services import rag_service
    captured = {}

    class FakeResp:
        def raise_for_status(self): pass
        def json(self): return {"choices": [{"message": {"content": "ok"}}]}

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured["json"] = kwargs.get("json")
        return FakeResp()

    monkeypatch.setattr(rag_service.requests, "post", fake_post)
    with app.app_context():
        app.config["QWEN_BASE_URL"] = "https://example.test/compatible-mode/v1/"  # 尾斜杠应被容忍
        out = rag_service.chat_llm("s", "u")
    assert out == "ok"
    assert captured["url"] == "https://example.test/compatible-mode/v1/chat/completions"
    assert captured["json"]["model"] == app.config["QWEN_MODEL"]
