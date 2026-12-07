# -*- coding: utf-8 -*-
"""腾讯地图代理（app/routers/map.py）——项目位置模块的服务端支持。

- GET /api/map/geocode?address=…   地址 → 经纬度（后台表单"地址定位"用）
- GET /api/map/reverse?lng=&lat=   经纬度 → 地址（后台地图选点后回填）
key 只从 .env 读取；前端展示用 key 经 /api/config 下发（腾讯前端 key 本就是公开凭据）。
"""
from __future__ import annotations

from typing import Optional

import requests
from fastapi import APIRouter, Depends

from app.compat import abort
from app.config import settings
from app.deps import require_login
from app.models import User
from app.responses import ok

router = APIRouter()

GEOCODER_URL = "https://apis.map.qq.com/ws/geocoder/v1/"
TIMEOUT = 8


def _call(params: dict) -> dict:
    key = settings.get("TENCENT_MAP_KEY")
    if not key:
        abort(503, "服务端未配置腾讯地图 key（TENCENT_MAP_KEY）")
    try:
        resp = requests.get(GEOCODER_URL, params={**params, "key": key}, timeout=TIMEOUT)
        resp.raise_for_status()
        payload = resp.json()
    except (requests.RequestException, ValueError):
        abort(503, "腾讯地图服务暂时不可用，请稍后重试")
    if payload.get("status") != 0:
        abort(404, payload.get("message") or "未找到匹配的位置")
    return payload.get("result") or {}


@router.get("/api/map/geocode")
def geocode(address: str, user: User = Depends(require_login)):
    address = (address or "").strip()
    if not address:
        abort(400, "请输入地址")
    if len(address) > 200:
        abort(400, "地址不能超过 200 字")

    result = _call({"address": address})
    location = result.get("location") or {}
    components = result.get("address_components") or {}
    if location.get("lat") is None or location.get("lng") is None:
        abort(404, "未找到该地址的坐标")
    return ok(
        {
            "address": address,
            "lng": float(location["lng"]),
            "lat": float(location["lat"]),
            "province": components.get("province"),
            "city": components.get("city"),
            "district": components.get("district"),
        }
    )


@router.get("/api/map/reverse")
def reverse(
    lng: float,
    lat: float,
    user: User = Depends(require_login),
):
    if not (-180 <= lng <= 180) or not (-90 <= lat <= 90):
        abort(400, "经纬度超出合法范围")
    result = _call({"location": f"{lat},{lng}"})
    components = result.get("address_components") or {}
    location = result.get("location") or {}
    address = result.get("address") or ""
    return ok(
        {
            "address": address,
            "lng": float(location.get("lng", lng)),
            "lat": float(location.get("lat", lat)),
            "province": components.get("province"),
            "city": components.get("city"),
            "district": components.get("district"),
        }
    )