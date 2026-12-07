# -*- coding: utf-8 -*-
"""pytest 全局配置：测试数据落临时 SQLite，绝不碰 instance/app.db。

必须在导入 app 之前设置环境变量——config.py 在导入时即读取配置。
"""
from __future__ import annotations

import contextlib
import os
import shutil
import tempfile
from pathlib import Path

import pytest

TMP_ROOT = Path(tempfile.mkdtemp(prefix="ich_test_"))
os.environ["SECRET_KEY"] = "pytest-secret-key-for-tests-only"
os.environ["SESSION_COOKIE_SECURE"] = "0"
os.environ["DATABASE_URL"] = f"sqlite:///{(TMP_ROOT / 'test.db').as_posix()}"
os.environ["UPLOAD_FOLDER"] = str(TMP_ROOT / "uploads")


@pytest.fixture(scope="session", autouse=True)
def _cleanup_tmp():
    yield
    shutil.rmtree(TMP_ROOT, ignore_errors=True)


@pytest.fixture(scope="session")
def app_module():
    import app as module

    return module


@pytest.fixture(scope="session")
def seeded(app_module, _cleanup_tmp):
    """最小数据集：sysadmin / user01 / 一个省级地区 / 一个门类 / 两个已发布项目。"""
    from app.db import db
    from app.models import Category, Project, ProjectDetail, Region, User

    # lifespan 由 TestClient 进入时触发；这里只建表 + 造最小数据
    with contextlib.nullcontext():
        db.create_all()

        admin = User.query.filter_by(username="sysadmin").first()
        if admin is None:
            admin = User(username="sysadmin", role="sysadmin", real_name="系统管理员")
            admin.set_password("123456")
            db.session.add(admin)

        voter = User.query.filter_by(username="user01").first()
        if voter is None:
            voter = User(username="user01", role="user", real_name="普通用户")
            voter.set_password("123456")
            db.session.add(voter)

        region = Region.query.filter_by(name="贵州省").first()
        if region is None:
            region = Region(name="贵州省", code="520000", level="province", sort_order=1)
            db.session.add(region)
            db.session.flush()

        category = Category.query.filter_by(name="传统技艺").first()
        if category is None:
            category = Category(name="传统技艺", sort_order=1)
            db.session.add(category)
            db.session.flush()

        db.session.commit()

        if Project.query.count() == 0:
            for index, title in enumerate(("苗族刺绣", "侗族大歌")):
                project = Project(
                    title=title,
                    summary=f"{title} 测试项目摘要",
                    region_id=region.id,
                    category_id=category.id,
                    level="国家级",
                    status="published",
                    visibility="public",
                    owner_id=admin.id,
                    views=index,
                )
                db.session.add(project)
                db.session.flush()
                db.session.add(
                    ProjectDetail(
                        project_id=project.id, content="测试正文", history="", protection=""
                    )
                )
            db.session.commit()

    return {
        "admin_id": admin.id,
        "user_id": voter.id,
        "region_id": region.id,
        "category_id": category.id,
    }


def csrf_token(client) -> str:
    response = client.get("/api/csrf")
    assert response.status_code == 200, response.text
    return response.json()["data"]["csrf_token"]


def login(client, username: str = "sysadmin", password: str = "123456"):
    token = csrf_token(client)
    response = client.post(
        "/api/auth/login",
        json={"username": username, "password": password},
        headers={"X-CSRFToken": token},
    )
    assert response.status_code == 200, response.text
    client.headers["X-CSRFToken"] = token
    return client


@pytest.fixture(scope="session")
def make_client(app_module, seeded):
    """按需创建独立会话（各自 cookie jar），测试结束统一关闭。"""
    from fastapi.testclient import TestClient

    created = []

    def _make():
        client = TestClient(app_module.app)
        client.__enter__()
        created.append(client)
        return client

    yield _make

    for client in created:
        client.__exit__(None, None, None)


@pytest.fixture(scope="session")
def guest_client(make_client):
    return make_client()


@pytest.fixture(scope="session")
def admin_client(make_client):
    return login(make_client(), "sysadmin")


@pytest.fixture(scope="session")
def user_client(make_client):
    return login(make_client(), "user01")