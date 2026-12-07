# -*- coding: utf-8 -*-
"""FastAPI 版接口回归测试（pytest + TestClient，全流程使用临时数据库）。

覆盖：健康检查 / CSRF / 登录态 / 项目列表与详情 / 权限拦截 /
      新增「项目位置」字段（含非法坐标）/ 新增「留言-点赞-追评」模块。
"""
from __future__ import annotations

import io

from PIL import Image


def _png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), (64, 158, 255)).save(buffer, format="PNG")
    return buffer.getvalue()


def _first_project_id(client) -> int:
    response = client.get("/api/projects", params={"page": 1, "per_page": 1})
    assert response.status_code == 200, response.text
    return response.json()["data"]["items"][0]["id"]


# ---------------------------------------------------------------- 基础设施
def test_healthz(guest_client):
    response = guest_client.get("/api/healthz")
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "ok"


def test_csrf_required_for_writes(guest_client):
    response = guest_client.post("/api/projects/1/comments", json={"content": "无 token"})
    assert response.status_code == 400
    assert "CSRF" in response.json()["message"]


def test_csrf_endpoint(guest_client):
    token = guest_client.get("/api/csrf").json()["data"]["csrf_token"]
    assert len(token) >= 20


# ---------------------------------------------------------------- 账户与权限
def test_login_and_me(admin_client):
    data = admin_client.get("/api/me").json()["data"]
    assert data["user"]["username"] == "sysadmin"
    assert data["ai_remaining"] >= 0


def test_admin_guard(user_client):
    response = user_client.get("/api/admin/users")
    assert response.status_code == 403
    assert "admin" in response.json()["message"]


def test_guest_scope_mine_requires_login(guest_client):
    response = guest_client.get("/api/projects", params={"scope": "mine"})
    assert response.status_code == 401


# ---------------------------------------------------------------- 项目与字典
def test_project_list_and_detail(guest_client):
    listed = guest_client.get("/api/projects", params={"page": 1, "per_page": 5})
    body = listed.json()["data"]
    assert listed.status_code == 200
    assert body["total"] >= 2
    assert {"id", "title", "region", "category", "cover"} <= set(body["items"][0])

    project_id = body["items"][0]["id"]
    detail = guest_client.get(f"/api/projects/{project_id}").json()["data"]
    assert {"project", "detail", "tags", "media", "review_records", "permissions", "location"} <= set(detail)
    # 未标注位置的项目回落到默认坐标（北京天安门广场），保证演示时每页都有地图
    assert detail["location"]["is_default"] is True
    assert detail["location"]["lng"] == 116.39742
    assert detail["location"]["lat"] == 39.909


def test_taxonomy(guest_client):
    data = guest_client.get("/api/taxonomy").json()["data"]
    assert data["regions"] and data["categories"]


# ---------------------------------------------------------------- 新增：项目位置
def test_location_create_and_validate(admin_client, seeded):
    form = {
        "title": "【测试】位置字段项目",
        "summary": "验证位置为非必填字段",
        "region_id": str(seeded["region_id"]),
        "category_id": str(seeded["category_id"]),
        "level": "国家级",
        "visibility": "public",
        "publish": "false",
        "content": "<p>正文</p>",
        "location_address": "贵州省黔东南州雷山县",
        "location_lng": "108.07",
        "location_lat": "26.38",
    }
    files = [("cover", ("cover.png", _png_bytes(), "image/png"))]
    response = admin_client.post("/api/projects/new", data=form, files=files)
    assert response.status_code == 200, response.text
    project = response.json()["data"]["project"]
    assert project["location_lng"] == 108.07

    detail = admin_client.get(f"/api/projects/{project['id']}").json()["data"]
    assert detail["location"]["has_coords"] is True
    assert detail["location"]["address"] == "贵州省黔东南州雷山县"

    # 清空位置 → 详情回落到默认坐标（天安门），并标记 is_default
    cleared = dict(form, location_address="", location_lng="", location_lat="")
    assert admin_client.post(f"/api/projects/{project['id']}/edit", data=cleared).status_code == 200
    fallback = admin_client.get(f"/api/projects/{project['id']}").json()["data"]["location"]
    assert fallback["is_default"] is True
    assert (fallback["lng"], fallback["lat"]) == (116.39742, 39.909)

    # 非法坐标 → 400 且带字段级错误
    bad = dict(form, location_lng="999")
    invalid = admin_client.post(f"/api/projects/{project['id']}/edit", data=bad)
    assert invalid.status_code == 400
    assert "经度" in invalid.json()["data"]["errors"]["location"]


# ---------------------------------------------------------------- 新增：留言 / 点赞 / 追评
def test_comment_requires_login(guest_client):
    project_id = _first_project_id(guest_client)
    token = guest_client.get("/api/csrf").json()["data"]["csrf_token"]
    response = guest_client.post(
        f"/api/projects/{project_id}/comments",
        json={"content": "游客留言"},
        headers={"X-CSRFToken": token},
    )
    assert response.status_code == 401


def test_comment_length_limits(admin_client):
    project_id = _first_project_id(admin_client)
    empty = admin_client.post(f"/api/projects/{project_id}/comments", json={"content": "   "})
    assert empty.status_code == 400
    too_long = admin_client.post(f"/api/projects/{project_id}/comments", json={"content": "字" * 201})
    assert too_long.status_code == 400


def test_comment_like_reply_flow(admin_client, user_client, guest_client):
    project_id = _first_project_id(admin_client)

    first = admin_client.post(f"/api/projects/{project_id}/comments", json={"content": "第一条留言"}).json()["data"]["comment"]
    second = admin_client.post(f"/api/projects/{project_id}/comments", json={"content": "第二条留言"}).json()["data"]["comment"]

    # 第二条获赞后应排到首位（按点赞数排序）
    liked = user_client.post(f"/api/comments/{second['id']}/like").json()["data"]
    assert liked["liked"] is True and liked["like_count"] == 1

    listing = guest_client.get(f"/api/projects/{project_id}/comments", params={"page": 1, "per_page": 3})
    body = listing.json()["data"]
    assert listing.status_code == 200
    assert body["per_page"] == 3
    assert [item["id"] for item in body["items"]][0] == second["id"]
    assert body["items"][0]["like_count"] == 1
    assert body["items"][0]["liked"] is False  # 游客未点赞

    # 取消点赞
    unliked = user_client.post(f"/api/comments/{second['id']}/like").json()["data"]
    assert unliked["liked"] is False and unliked["like_count"] == 0

    # 追评：按发表先后排列，挂在留言下
    for text in ("追评一", "追评二"):
        assert admin_client.post(f"/api/comments/{first['id']}/replies", json={"content": text}).status_code == 200

    body = guest_client.get(f"/api/projects/{project_id}/comments").json()["data"]
    target = next(item for item in body["items"] if item["id"] == first["id"])
    assert [reply["content"] for reply in target["replies"]] == ["追评一", "追评二"]
    assert target["author"]["name"]


def test_comment_utf8_chinese_roundtrip(admin_client):
    project_id = _first_project_id(admin_client)
    text = "苗绣纹样里的蝴蝶妈妈 🌸 与 Unicode 测试"
    created = admin_client.post(f"/api/projects/{project_id}/comments", json={"content": text})
    assert created.status_code == 200
    assert created.json()["data"]["comment"]["content"] == text


def test_ai_domain_questions_not_rejected(admin_client):
    """非遗类问题（含覆盖外地区）一律放行：有匹配则答，无匹配如实告知未收录，均不拒答。"""
    for q in ("北京有哪些非遗项目", "河南有哪些非遗项目", "陕西有哪些非遗项目"):
        r = admin_client.post("/api/ai/chat", json={"question": q})
        assert r.status_code == 200, r.text
        assert r.json()["data"]["mode"] != "reject", (q, r.json()["data"])


def test_ai_off_domain_rejected(admin_client):
    """域外问题（与非遗无关）才拒答。"""
    r = admin_client.post("/api/ai/chat", json={"question": "推荐一部科幻电影"})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["mode"] == "reject"


def test_ai_specific_title_not_rejected(admin_client):
    """问库内项目标题（具体词）不应被拒答门误拒。"""
    item = admin_client.get("/api/projects", params={"page": 1, "per_page": 1}).json()["data"]["items"][0]
    r = admin_client.post("/api/ai/chat", json={"question": item["title"]})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["mode"] in ("keyword", "rag", "retrieval")


def test_ai_keyword_region_and_category(admin_client):
    """地区+门类组合提问：召回必须同时满足两者（AND），不得召回外省同门类项目。"""
    lib = admin_client.get("/api/projects", params={
        "region": "贵州省", "category": "传统技艺", "per_page": 50}).json()["data"]["items"]
    titles = {i["title"] for i in lib}
    r = admin_client.post("/api/ai/chat", json={"question": "贵州有哪些传统技艺类项目"})
    assert r.status_code == 200, r.text
    d = r.json()["data"]
    assert d["mode"] != "reject"
    src = {s["title"] for s in d["sources"]}
    assert src and src <= titles, (src, titles)