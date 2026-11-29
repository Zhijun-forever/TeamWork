import collections
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTO = ROOT / "prototype-element"
DATA = PROTO / "data"
NORM = DATA / "normalized"
BUILD = ROOT / "data-pipeline" / "build"

IMAGE_LICENSE = (
    "图片版权归原作者及原网站所有；本项目仅用于教学、研究与原型演示，不用于商业用途。"
    "引用请保留来源页面、图片说明与原站署名。"
)
TEXT_LICENSE = (
    "文字资料来自中国非物质文化遗产网（文化和旅游部主管），仅用于教学、研究与原型演示；"
    "引用请注明来源。"
)
SUMMARY_LICENSE = "平台据公开名录数据整理，仅用于教学、研究与原型演示。"

SOURCE_NAMES = {
    "project": "中国非物质文化遗产网·中国非物质文化遗产数字博物馆",
    "inheritor": "中国非物质文化遗产网·中国非物质文化遗产数字博物馆",
    "region": "中国非物质文化遗产网·中国非物质文化遗产数字博物馆",
    "summary": "平台据《国家级非物质文化遗产代表性项目名录》整理",
}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def tidy_text(value):
    text = str(value or "")
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", text)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</p\s*>", "\n", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = text.replace("　", " ").replace("\xa0", " ")
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    NORM.mkdir(parents=True, exist_ok=True)

    selection = load(BUILD / "selection.json")
    status = {x["media_id"]: x for x in load(BUILD / "download_status.json")}
    drafts = selection["drafts"]
    raw_media = selection["media"]

    media = {}
    for m in raw_media:
        st = status.get(m["id"])
        if not st or not st.get("ok"):
            continue
        media[m["id"]] = {
            "id": m["id"],
            "file": m["file"],
            "url": m["src"],
            "caption": m.get("caption", ""),
            "gallery_title": m.get("gallery_title", ""),
            "gallery_url": m.get("gallery_url", ""),
            "gallery_date": m.get("gallery_date", ""),
            "source_name": "中国非物质文化遗产网·中国非物质文化遗产数字博物馆",
            "publisher": "中华人民共和国文化和旅游部",
            "license": IMAGE_LICENSE,
            "width": st.get("width"),
            "height": st.get("height"),
            "bytes": st.get("bytes"),
            "sha256": st.get("sha256"),
        }

    resources = []
    for d in drafts:
        images = [x for x in d.get("images", []) if x.get("id") in media]
        cover = images[0] if images else None
        if cover is None and d.get("media") and d["media"].get("id") in media:
            cover = media[d["media"]["id"]]
            images = [cover]
        role = d.get("image_role", "none")
        if cover is None:
            role = "none"
        desc = tidy_text(d.get("description", ""))
        summary = tidy_text(d.get("summary", ""))
        if desc and d.get("type") in ("project", "inheritor"):
            summary = desc[:140]
        if not summary:
            summary = desc[:140]
        res = {
            "id": d["id"],
            "type": d["type"],
            "entity_id": d.get("entity_id", ""),
            "title": d.get("title", ""),
            "province": d.get("province", ""),
            "category": d.get("category", ""),
            "batch": d.get("batch", ""),
            "project_type": d.get("project_type", ""),
            "region": d.get("region", ""),
            "gender": d.get("gender", ""),
            "ethnicity": d.get("ethnicity", ""),
            "work_unit": d.get("work_unit", ""),
            "summary": summary,
            "description": desc,
            "cover": cover["file"] if cover else "",
            "cover_id": cover["id"] if cover else "",
            "cover_caption": cover.get("caption", "") if cover else "",
            "cover_source_url": cover.get("gallery_url", "") if cover else "",
            "image_role": role,
            "media_ids": [x["id"] for x in images],
            "image_count": len(images),
            "tags": [t for t in [d.get("province", ""), d.get("category", ""), d.get("batch", ""), "国家级"] if t],
            "source": d.get("source", {}),
            "license": SUMMARY_LICENSE if d["type"] == "region-summary" else TEXT_LICENSE,
            "retrieved_at": "2026-11-26",
        }
        resources.append(res)

    # Curated provincial supplements from official culture/tourism sites.
    supp_path = ROOT / "data-pipeline" / "supplements.json"
    if supp_path.exists():
        for s in load(supp_path):
            media[s["id"]] = {
                "id": s["id"],
                "file": s["file"],
                "url": s["url"],
                "caption": s["caption"],
                "gallery_title": s.get("title", ""),
                "gallery_url": s["page"],
                "gallery_date": s.get("date", ""),
                "source_name": s.get("source_name", ""),
                "publisher": s.get("publisher", ""),
                "license": IMAGE_LICENSE,
                "width": s.get("width"),
                "height": s.get("height"),
                "bytes": s.get("bytes"),
                "sha256": "",
            }
            resources.append(
                {
                    "id": f"region-photo-{s['province']}-supp-{s['id']}",
                    "type": "region-photo",
                    "entity_id": s["province"],
                    "title": f"{s['province']} · {s.get('title', '地区影像')}",
                    "province": s["province"],
                    "category": "",
                    "batch": "",
                    "project_type": "",
                    "region": "",
                    "gender": "",
                    "ethnicity": "",
                    "work_unit": "",
                    "summary": s["caption"],
                    "description": s["caption"],
                    "cover": s["file"],
                    "cover_id": s["id"],
                    "cover_caption": s["caption"],
                    "cover_source_url": s["page"],
                    "image_role": "region",
                    "media_ids": [s["id"]],
                    "image_count": 1,
                    "tags": [s["province"], "地区影像", "官方来源"],
                    "source": {
                        "name": s.get("source_name", ""),
                        "publisher": s.get("publisher", ""),
                        "url": s["page"],
                        "retrieved_at": "2026-11-26",
                    },
                    "license": IMAGE_LICENSE,
                    "retrieved_at": "2026-11-26",
                }
            )

    # Additional gallery images, text-only records, and Wikimedia Commons images.
    def merge_media(entries):
        for m in entries:
            if m.get("id"):
                media[m["id"]] = m

    commons_media_count = 0
    extra_gallery_path = ROOT / "data-pipeline" / "extra_gallery.json"
    if extra_gallery_path.exists():
        eg = load(extra_gallery_path)
        merge_media(eg.get("media", []))
        resources.extend(eg.get("resources", []))

    extra_text_path = ROOT / "data-pipeline" / "extra_text.json"
    if extra_text_path.exists():
        et = load(extra_text_path)
        resources.extend(et.get("resources", []))

    commons_path = ROOT / "data-pipeline" / "commons.json"
    if commons_path.exists():
        cj = load(commons_path)
        commons_media_count = len(cj.get("media", []))
        merge_media(cj.get("media", []))
        resources.extend(cj.get("resources", []))
        attachments = cj.get("attachments", {})
        for r in resources:
            if r["type"] != "project" or r.get("entity_id") not in attachments:
                continue
            if r.get("image_count", 0) > 0:
                continue
            mids = [mid for mid in attachments[r["entity_id"]] if mid in media][:2]
            if not mids:
                continue
            first = media[mids[0]]
            r["cover"] = first["file"]
            r["cover_id"] = mids[0]
            r["cover_caption"] = first.get("caption", "")
            r["cover_source_url"] = first.get("url", "")
            r["cover_source_name"] = "Wikimedia Commons"
            r["cover_license"] = first.get("license", "")
            r["cover_author"] = first.get("author", "")
            r["media_ids"] = mids
            r["image_count"] = len(mids)
            r["image_role"] = "commons"

    # Avoid reusing an exact project photo as another project's context image,
    # and allow each region-context image on at most one project card.
    exact_ids = {
        r.get("cover_id")
        for r in resources
        if r["type"] == "project" and r.get("image_role") == "exact" and r.get("cover_id")
    }
    seen_context = set()
    for r in resources:
        if r["type"] != "project" or r.get("image_role") not in ("region-context", "related-culture"):
            continue
        cid = r.get("cover_id")
        if not cid:
            continue
        if cid in exact_ids or cid in seen_context:
            r.update(
                {
                    "cover": "",
                    "cover_id": "",
                    "cover_caption": "",
                    "cover_source_url": "",
                    "media_ids": [],
                    "image_count": 0,
                    "image_role": "none",
                }
            )
        else:
            seen_context.add(cid)

    # Global cover uniqueness: projects keep their covers; region photos and
    # inheritors may only use images that are not already shown on another card.
    def clear_cover(r):
        r.update(
            {
                "cover": "",
                "cover_id": "",
                "cover_caption": "",
                "cover_source_url": "",
                "cover_source_name": "",
                "cover_license": "",
                "media_ids": [],
                "image_count": 0,
                "image_role": "none",
            }
        )

    used_covers = set()
    extra_by_province = collections.defaultdict(list)
    for r in resources:
        if r["type"] == "project" and r.get("cover_id"):
            used_covers.add(r["cover_id"])
            for mid in r.get("media_ids", [])[1:]:
                if mid in media and mid not in used_covers:
                    extra_by_province[r["province"]].append(mid)

    for r in resources:
        if r["type"] == "region-photo" and r.get("cover_id"):
            if r["cover_id"] in used_covers:
                clear_cover(r)
            else:
                used_covers.add(r["cover_id"])

    for r in resources:
        if r["type"] == "gallery" and r.get("cover_id"):
            used_covers.add(r["cover_id"])

    for r in resources:
        if r["type"] != "inheritor":
            continue
        cid = r.get("cover_id")
        if cid and cid not in used_covers:
            used_covers.add(cid)
            continue
        replacement = None
        for mid in extra_by_province.get(r["province"], []):
            if mid not in used_covers:
                replacement = mid
                break
        if replacement:
            m = media[replacement]
            r.update(
                {
                    "cover": m["file"],
                    "cover_id": replacement,
                    "cover_caption": m.get("caption", ""),
                    "cover_source_url": m.get("url", ""),
                    "cover_source_name": m.get("source_name", ""),
                    "cover_license": m.get("license", ""),
                    "media_ids": [replacement],
                    "image_count": 1,
                    "image_role": "related-project",
                }
            )
            used_covers.add(replacement)
        else:
            clear_cover(r)

    # Final pass: no cover image may appear on two cards.
    priority = {"project": 0, "gallery": 1, "region-photo": 2, "inheritor": 3}
    seen_covers = set()
    for r in sorted(resources, key=lambda x: priority.get(x["type"], 9)):
        cid = r.get("cover_id")
        if not cid:
            continue
        if cid in seen_covers:
            clear_cover(r)
        else:
            seen_covers.add(cid)

    # Stats.
    projects = load(ROOT / "data-pipeline" / "normalized" / "projects.json")
    inheritors = load(ROOT / "data-pipeline" / "normalized" / "inheritors.json")
    categories = load(ROOT / "data-pipeline" / "normalized" / "categories.json")
    batches = load(ROOT / "data-pipeline" / "normalized" / "batches.json")

    project_by_id = {p["id"]: p for p in projects}
    province_stats = collections.defaultdict(
        lambda: {"projects": 0, "inheritors": 0, "categories": set(), "new": 0, "extended": 0, "resources": 0, "images": set()}
    )
    for p in projects:
        prov = p.get("province") if p.get("province") != "未知" else "中央直属"
        ps = province_stats[prov]
        ps["projects"] += 1
        ps["categories"].add(p.get("category", ""))
        if p.get("type") == "新增项目":
            ps["new"] += 1
        elif p.get("type") == "扩展项目":
            ps["extended"] += 1
    for person in inheritors:
        prov = person.get("province") if person.get("province") != "未知" else "中央直属"
        province_stats[prov]["inheritors"] += 1
    for r in resources:
        ps = province_stats.setdefault(
            r["province"], {"projects": 0, "inheritors": 0, "categories": set(), "new": 0, "extended": 0, "resources": 0, "images": set()}
        )
        ps["resources"] += 1
        for mid in r.get("media_ids", []):
            ps["images"].add(mid)

    province_rows = []
    for prov, ps in province_stats.items():
        province_rows.append(
            {
                "name": prov,
                "project_count": ps["projects"],
                "inheritor_count": ps["inheritors"],
                "category_count": len([c for c in ps["categories"] if c]),
                "new_count": ps["new"],
                "extended_count": ps["extended"],
                "resource_count": ps["resources"],
                "image_count": len(ps["images"]),
            }
        )
    province_rows.sort(key=lambda x: (-x["project_count"], x["name"]))

    stats = {
        "generated_at": "2026-11-26",
        "projects": len(projects),
        "inheritors": len(inheritors),
        "regions": len([x for x in province_rows if x["name"] not in ("台湾省", "中央直属", "全国")]),
        "groups": len(province_rows),
        "categories": len(categories),
        "batches": len(batches),
        "resources": len(resources),
        "images": len(media),
        "project_resources": sum(1 for x in resources if x["type"] == "project"),
        "inheritor_resources": sum(1 for x in resources if x["type"] == "inheritor"),
        "region_resources": sum(1 for x in resources if x["type"].startswith("region")),
        "gallery_resources": sum(1 for x in resources if x["type"] == "gallery"),
        "commons_images": commons_media_count,
        "provinces": province_rows,
        "category_stats": categories,
        "batch_stats": batches,
    }

    # Frontend-friendly normalized data (strip enrichment fields).
    slim_projects = []
    for p in projects:
        slim_projects.append(
            {
                "id": p["id"],
                "name": p["name"],
                "category": p.get("category", ""),
                "batch": p.get("batch", ""),
                "type": p.get("type", ""),
                "region": p.get("region", ""),
                "province": p.get("province", ""),
                "protection_unit": p.get("protection_unit", ""),
                "inheritor_ids": p.get("inheritors", []),
            }
        )
    slim_inheritors = []
    for x in inheritors:
        slim_inheritors.append(
            {
                "id": x["id"],
                "name": x["name"],
                "gender": x.get("gender", ""),
                "ethnicity": x.get("ethnicity", ""),
                "work_unit": x.get("work_unit", ""),
                "province": x.get("province", ""),
                "project_ids": x.get("projects", []),
            }
        )

    with open(NORM / "projects.json", "w", encoding="utf-8") as f:
        json.dump(slim_projects, f, ensure_ascii=False, indent=1)
    with open(NORM / "inheritors.json", "w", encoding="utf-8") as f:
        json.dump(slim_inheritors, f, ensure_ascii=False, indent=1)
    shutil.copyfile(ROOT / "data-pipeline" / "normalized" / "regions.json", NORM / "regions.json")
    shutil.copyfile(ROOT / "data-pipeline" / "normalized" / "categories.json", NORM / "categories.json")
    shutil.copyfile(ROOT / "data-pipeline" / "normalized" / "batches.json", NORM / "batches.json")

    with open(DATA / "resources.json", "w", encoding="utf-8") as f:
        json.dump({"generated_at": stats["generated_at"], "stats": stats, "resources": resources}, f, ensure_ascii=False, indent=1)
    with open(DATA / "media-manifest.json", "w", encoding="utf-8") as f:
        json.dump({"generated_at": stats["generated_at"], "count": len(media), "media": list(media.values())}, f, ensure_ascii=False, indent=1)
    with open(DATA / "stats.json", "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)

    # Compact JS snapshot for offline file:// use.
    projects_media = {}
    for r in resources:
        if r["type"] == "project":
            projects_media[r["entity_id"]] = r
    inheritors_media = {}
    for r in resources:
        if r["type"] == "inheritor":
            inheritors_media[r["entity_id"]] = r
    provinces_media = {}
    for r in resources:
        if r["type"] == "region-photo":
            provinces_media.setdefault(r["province"], []).append(r)
    region_summaries = {}
    for r in resources:
        if r["type"] == "region-summary":
            region_summaries[r["province"]] = r

    js = {
        "generatedAt": stats["generated_at"],
        "stats": stats,
        "projects": projects_media,
        "inheritors": inheritors_media,
        "provinceMedia": provinces_media,
        "regionSummaries": region_summaries,
        "resources": resources,
        "media": {k: v for k, v in media.items()},
    }
    js_text = "/* 自动生成，请勿手改。数据来源与许可见 data/README.md。 */\nwindow.FEIYI_MEDIA = " + json.dumps(
        js, ensure_ascii=False, separators=(",", ":")
    ) + ";\n"
    (PROTO / "assets" / "js" / "media-data.js").write_text(js_text, encoding="utf-8")

    readme = f"""# 非遗资源包

生成日期：2026-11-26

## 文件

- `resources.json`：资源条目（项目、传承人、地区影像、全国图集、地区概览），共 {stats['resources']} 条。
- `media-manifest.json`：图片清单，共 {stats['images']} 张，含原始 URL、图集说明、来源页面、尺寸与许可说明。
- `stats.json`：平台统计快照（{stats['projects']} 个项目、{stats['inheritors']} 位传承人、{stats['regions']} 个省级地区）。
- `normalized/`：按实体拆分的规范化数据，字段与数据库设计对齐，可作为后续 SQLite/MySQL 导入源。
- `../assets/media/`：本地图片，按 `project/`、`region/` 分目录，统一压缩为最长边 1000px 的 JPEG。
- `../assets/js/media-data.js`：供离线页面直接读取的 `window.FEIYI_MEDIA` 快照。

## 来源与使用

- 项目、传承人、地区资料：中国非物质文化遗产网·中国非物质文化遗产数字博物馆（文化和旅游部主管），项目详情页 / 传承人详情页 / 图集页。
- 图片：同上，均保留原始图集标题、图片说明与来源页面。
- Wikimedia Commons：部分地区/项目影像，许可为 CC BY / CC BY-SA / CC0 / Public Domain；清单保留作者、许可与文件页链接。
- 地区概览：平台据公开名录数据整理。

图片与文字版权归原作者及原网站所有。本资源包仅用于教学、研究与原型演示，不用于商业用途；引用请保留来源页面与图片说明。

## 数据口径

- 源 CSV 实际解析：项目 1557 条、传承人 3057 条、地区节点 1853 条、项目-地区“位于”关系 3559 条。
- 与口述的 3059 位传承人、3610 个子项相比，源文件少 2 位传承人；子项口径可能包含其他关联类型，资源包按文件实际内容生成，未做人为补齐。
- 14 个项目申报单位为中央直属机构，单独归入“中央直属”分组；台湾地区在源数据中无国家级项目，仅保留概览说明。
- 每个省级地区选取 10–15 个项目、2–5 位传承人，并补充 3–5 条地区影像与概览；另设“全国”图集资源与 Wikimedia Commons 地区影像。
- 图片说明中标明“地区语境”“相关项目影像”的条目并非该项目/该地区的直接照片，前端展示时已保留该说明。
"""
    (DATA / "README.md").write_text(readme, encoding="utf-8")

    print(json.dumps({k: stats[k] for k in ["resources", "images", "projects", "inheritors", "regions"]}, ensure_ascii=False))
    print("ok")


if __name__ == "__main__":
    main()