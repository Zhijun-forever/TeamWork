# -*- coding: utf-8 -*-
"""项目位置服务（app/services/location_service.py）

位置为**非必填**字段：location_address（地点描述/发祥地）、location_lng/lat（坐标）。
- 三个字段全空 → 视为未标注，前端不显示地图分区；
- 有地址无坐标 → 允许（前端只显示文字，或由后台"地址定位"补坐标）；
- 有坐标必须成对且在合法范围内。
"""
from __future__ import annotations

from typing import Any, Mapping, Optional

from app.compat import abort
from app.models import Project

MAX_ADDRESS_LEN = 200


def _clean(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _coord(value: Any, field: str, low: float, high: float) -> Optional[float]:
    text = _clean(value)
    if text is None:
        return None
    try:
        number = float(text)
    except (TypeError, ValueError):
        raise ValueError(f"{field} 必须为数字")
    if not (low <= number <= high):
        raise ValueError(f"{field} 超出合法范围（{low} ~ {high}）")
    return number


def parse_location(data: Mapping[str, Any]) -> dict:
    """从表单/JSON 中解析位置字段；不合法时抛 ValueError（路由转 400）。"""
    address = _clean(data.get("location_address"))
    if address and len(address) > MAX_ADDRESS_LEN:
        raise ValueError(f"地点描述不能超过 {MAX_ADDRESS_LEN} 字")
    lng = _coord(data.get("location_lng"), "经度", -180.0, 180.0)
    lat = _coord(data.get("location_lat"), "纬度", -90.0, 90.0)
    if (lng is None) != (lat is None):
        raise ValueError("经度与纬度必须同时提供")
    return {"location_address": address, "location_lng": lng, "location_lat": lat}


def apply_location(project: Project, data: Mapping[str, Any]) -> bool:
    """把位置字段写入项目对象；返回是否有变化（调用方负责 commit）。"""
    parsed = parse_location(data)
    changed = False
    for key, value in parsed.items():
        if getattr(project, key) != value:
            setattr(project, key, value)
            changed = True
    return changed


def default_location() -> dict:
    """演示兜底坐标：北京天安门广场（.env 可覆盖）。"""
    from app.config import settings

    return {
        "address": settings.get("DEFAULT_LOCATION_ADDRESS", "北京天安门广场"),
        "lng": float(settings.get("DEFAULT_LOCATION_LNG", 116.39742)),
        "lat": float(settings.get("DEFAULT_LOCATION_LAT", 39.909)),
        "has_coords": False,
        "is_default": True,
    }


def location_payload(project: Project) -> Optional[dict]:
    """详情接口的 location 字段。

    未标注位置的项目不再返回 None，而是回落到「默认坐标」（北京天安门广场），
    保证演示时每个项目都能看到地图；此时 is_default=True，前端标注"默认位置"。
    """
    if project is None:
        return None

    address = project.location_address
    lng, lat = project.location_lng, project.location_lat
    if lng is None or lat is None:
        payload = default_location()
        payload["address"] = address or payload["address"]
        return payload

    return {
        "address": address,
        "lng": lng,
        "lat": lat,
        "has_coords": True,
        "is_default": False,
    }


def require_coords(project: Project) -> tuple[float, float]:
    """取坐标，缺失时抛 400（供 geocode 关联校验使用）。"""
    if project.location_lng is None or project.location_lat is None:
        abort(400, "该项目尚未标注坐标")
    return float(project.location_lng), float(project.location_lat)