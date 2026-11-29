#!/usr/bin/env python3
"""
按 V1.1 的 14 张表生成 curated 种子数据。

输出（覆盖）：
  database/seed/projects.json    # 120 个项目 + 详情 + 标签 + 项目媒体
  database/seed/categories.json
  database/seed/regions.json
  database/seed/stats.json
  frontend/mock/{同名文件}.json

不输出资源库、传承人表、media_file、notification：
  - 资源库/传承人/通知不在 V1.1 数据库范围内，先不做；
  - 项目图片写入 media_asset，字段只有 path/mime/size/is_cover；
  - 项目详情文字放在 project_detail.content/history/inheritance/protection；
  - 图片作者/许可不进入数据库，只在源数据清单里保留，正式上线前另行处理。
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE_PROJECTS = ROOT / "data-pipeline" / "normalized" / "projects.json"
SOURCE_INHERITORS = ROOT / "data-pipeline" / "normalized" / "inheritors.json"
SOURCE_CATEGORIES = ROOT / "data-pipeline" / "normalized" / "categories.json"
SOURCE_RESOURCES = ROOT / "prototype-element" / "data" / "resources.json"
SOURCE_MANIFEST = ROOT / "prototype-element" / "data" / "media-manifest.json"
OUTPUT_DIRS = [ROOT / "database" / "seed", ROOT / "frontend" / "mock"]
MEDIA_ROOT = ROOT / "media"


def load(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def norm(value: str) -> str:
    return re.sub(r"[（）()\s·、，,。.\-—_/]", "", value or "")


def base_title(value: str) -> str:
    return norm(re.split(r"[（(]", value or "")[0])


def clean_text(value) -> str:
    text = str(value or "")
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.I)
    text = re.sub(r"</p>", " ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
        handle.write("\n")


def project_score(project, resource) -> float:
    score = 0
    if resource and resource.get("cover"):
        score += 40
    score += min(25, len((resource or {}).get("description") or "") // 120)
    score += 5 if project.get("protection_unit") else 0
    score += 5 if project.get("batch") else 0
    score += 5 if project.get("category") else 0
    score += 5 if project.get("region") else 0
    score += min(10, len((resource or {}).get("media_ids") or []) * 3)
    score += min(5, len((resource or {}).get("summary") or "") // 80)
    return score


def select_projects(projects, resource_by_entity, target):
    deduped = {}
    for project in projects:
        key = base_title(project["name"])
        if not key:
            continue
        if key not in deduped or project_score(project, resource_by_entity.get(project["id"])) > project_score(
            deduped[key], resource_by_entity.get(deduped[key]["id"])
        ):
            deduped[key] = project
    candidates = sorted(
        deduped.values(),
        key=lambda item: project_score(item, resource_by_entity.get(item["id"])),
        reverse=True,
    )
    selected = []
    chosen = set()
    category_count = Counter()
    province_count = Counter()

    def add(project):
        if not project or project["id"] in chosen:
            return False
        if category_count[project["category"]] >= 30 or province_count[project["province"]] >= 10:
            return False
        selected.append(project)
        chosen.add(project["id"])
        category_count[project["category"]] += 1
        province_count[project["province"]] += 1
        return True

    for project in candidates:
        if len(selected) >= target:
            break
        if (resource_by_entity.get(project["id"]) or {}).get("cover"):
            add(project)
    for category in sorted({project["category"] for project in candidates}):
        for project in candidates:
            if project["category"] == category:
                add(project)
                break
    for province in sorted({project["province"] for project in candidates}):
        for project in candidates:
            if project["province"] == province:
                add(project)
                break
    for project in candidates:
        if len(selected) >= target:
            break
        add(project)
    return selected


def media_for(resource, manifest_by_id):
    cover_id = resource.get("cover_id")
    candidate_ids = []
    if cover_id:
        candidate_ids.append(cover_id)
    candidate_ids.extend(resource.get("media_ids") or [])
    rows = []
    seen = set()
    for media_id in candidate_ids:
        item = manifest_by_id.get(media_id)
        if not item or media_id in seen:
            continue
        path = item.get("file") or ""
        if not path.startswith("assets/media/project/"):
            continue
        if not (MEDIA_ROOT / path[len("assets/media/"):]).exists():
            continue
        seen.add(media_id)
        rows.append(
            {
                "path": path,
                "mime": "image/jpeg",
                "size": item.get("bytes") or 0,
                "is_cover": media_id == cover_id,
            }
        )
    if rows and not any(row["is_cover"] for row in rows):
        rows[0]["is_cover"] = True
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--projects", type=int, default=120)
    args = parser.parse_args()

    projects = load(SOURCE_PROJECTS)
    inheritors = load(SOURCE_INHERITORS)
    categories = load(SOURCE_CATEGORIES)
    resources = load(SOURCE_RESOURCES)["resources"]
    manifest = load(SOURCE_MANIFEST)["media"]
    resource_by_entity = {item.get("entity_id"): item for item in resources if item.get("type") == "project"}
    manifest_by_id = {item["id"]: item for item in manifest}
    inheritor_names = {item["id"]: item.get("name") or "" for item in inheritors}

    selected = select_projects(projects, resource_by_entity, args.projects)
    project_rows = []
    category_counts = Counter()
    province_counts = Counter()
    region_counts = Counter()

    for project in selected:
        resource = resource_by_entity.get(project["id"]) or {}
        media = media_for(resource, manifest_by_id)
        cover = next((item["path"] for item in media if item["is_cover"]), "")
        names = [inheritor_names.get(code, "") for code in (project.get("inheritors") or [])]
        names = [name for name in names if name]
        summary = clean_text(
            resource.get("summary")
            or f"{project.get('region', '')} · {project.get('category', '')} · {project.get('batch', '')}"
        )
        content = clean_text(resource.get("description") or summary)
        tags = sorted(
            {
                project.get("category"),
                project.get("type"),
                re.sub(r"\(.*\)", "", project.get("batch") or "").strip(),
            }
            - {""}
        )
        project_rows.append(
            {
                "source_id": project["id"],
                "name": project["name"],
                "category": project["category"],
                "region": project["region"],
                "province": project["province"],
                "batch": project.get("batch") or "",
                "type": project.get("type") or "",
                "protection_unit": project.get("protection_unit") or "",
                "summary": summary,
                "content": content,
                "history": "",
                "inheritance": "、".join(names),
                "protection": "",
                "source_url": (resource.get("source") or {}).get("url") or "https://www.ihchina.cn/",
                "tags": tags,
                "media": media,
                "cover": cover,
            }
        )
        category_counts[project["category"]] += 1
        province_counts[project["province"]] += 1
        region_counts[project["region"]] += 1

    categories_out = [
        {"name": item["name"], "project_count": category_counts[item["name"]]}
        for item in categories
        if category_counts[item["name"]] > 0
    ]
    province_by_region = {item["region"]: item["province"] for item in project_rows}
    regions_out = [
        {"name": name, "province": province_by_region.get(name, ""), "project_count": count}
        for name, count in sorted(region_counts.items(), key=lambda pair: -pair[1])
    ]
    stats = {
        "generated_at": dt.date.today().isoformat(),
        "projects": len(project_rows),
        "categories": len(categories_out),
        "regions": len(province_counts),
        "views": 32000,
        "category_stats": categories_out,
        "provinces": [
            {"name": name, "project_count": count}
            for name, count in sorted(province_counts.items(), key=lambda pair: -pair[1])
        ],
    }
    payloads = {
        "projects.json": project_rows,
        "categories.json": categories_out,
        "regions.json": regions_out,
        "stats.json": stats,
    }
    for output_dir in OUTPUT_DIRS:
        for name, payload in payloads.items():
            write_json(output_dir / name, payload)

    print(
        json.dumps(
            {
                "projects": len(project_rows),
                "categories": len(categories_out),
                "provinces": len(province_counts),
                "media": sum(len(item["media"]) for item in project_rows),
            },
            ensure_ascii=False,
            indent=1,
        )
    )
    print("outputs:")
    for output_dir in OUTPUT_DIRS:
        print(f"  {output_dir}")


if __name__ == "__main__":
    main()