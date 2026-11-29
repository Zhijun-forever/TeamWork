import collections
import hashlib
import html
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NORM = ROOT / "data-pipeline" / "normalized"
BUILD = ROOT / "data-pipeline" / "build"
BUILD.mkdir(exist_ok=True)

PROVINCES = [
    ("北京市", ["北京市", "北京"]),
    ("天津市", ["天津市", "天津"]),
    ("河北省", ["河北省", "河北"]),
    ("山西省", ["山西省", "山西"]),
    ("内蒙古自治区", ["内蒙古自治区", "内蒙古"]),
    ("辽宁省", ["辽宁省", "辽宁"]),
    ("吉林省", ["吉林省", "吉林"]),
    ("黑龙江省", ["黑龙江省", "黑龙江"]),
    ("上海市", ["上海市", "上海"]),
    ("江苏省", ["江苏省", "江苏"]),
    ("浙江省", ["浙江省", "浙江"]),
    ("安徽省", ["安徽省", "安徽"]),
    ("福建省", ["福建省", "福建"]),
    ("江西省", ["江西省", "江西"]),
    ("山东省", ["山东省", "山东"]),
    ("河南省", ["河南省", "河南"]),
    ("湖北省", ["湖北省", "湖北"]),
    ("湖南省", ["湖南省", "湖南"]),
    ("广东省", ["广东省", "广东"]),
    ("广西壮族自治区", ["广西壮族自治区", "广西"]),
    ("海南省", ["海南省", "海南"]),
    ("重庆市", ["重庆市", "重庆"]),
    ("四川省", ["四川省", "四川"]),
    ("贵州省", ["贵州省", "贵州"]),
    ("云南省", ["云南省", "云南"]),
    ("西藏自治区", ["西藏自治区", "西藏"]),
    ("陕西省", ["陕西省", "陕西"]),
    ("甘肃省", ["甘肃省", "甘肃"]),
    ("青海省", ["青海省", "青海"]),
    ("宁夏回族自治区", ["宁夏回族自治区", "宁夏"]),
    ("新疆维吾尔自治区", ["新疆维吾尔自治区", "新疆"]),
    ("香港特别行政区", ["香港特别行政区", "香港"]),
    ("澳门特别行政区", ["澳门特别行政区", "澳门"]),
    ("台湾省", ["台湾省", "台湾"]),
]
PROVINCE_ALIASES = {p: a for p, a in PROVINCES}
ALIAS_TO_PROVINCE = {}
for p, aliases in PROVINCES:
    for a in aliases:
        ALIAS_TO_PROVINCE[a] = p
# Longer aliases first so 内蒙古自治区 matches before 内蒙古.
ALIAS_ORDER = sorted(ALIAS_TO_PROVINCE, key=len, reverse=True)

GENERIC = {
    "春节", "元宵节", "清明节", "端午节", "中秋节", "重阳节", "七夕节", "二十四节气",
    "庙会", "灯会", "社火", "祭祖", "民间文学", "传说", "故事", "歌谣", "史诗", "谚语", "谜语",
    "民歌", "山歌", "小调", "号子", "渔歌", "牧歌", "舞蹈", "戏曲", "曲艺", "武术", "杂技",
    "剪纸", "刺绣", "木雕", "石雕", "竹编", "年画", "皮影", "泥塑", "面花", "灯舞", "龙舞",
    "狮舞", "鼓舞", "秧歌", "高跷", "抬阁", "锣鼓", "吹打", "织锦", "印染", "陶瓷", "制茶",
    "酿酒", "制伞", "制扇", "风筝", "书法", "篆刻", "玉雕", "牙雕", "木偶", "魔术", "马戏",
    "医药", "针灸", "正骨", "炮制", "烹饪", "美食", "茶艺", "服饰", "民居", "营造", "造船",
    "造纸", "印刷", "装帧", "乐器", "家具", "漆器", "金属", "玻璃", "纺织", "编织", "雕刻",
    "绘画", "音乐", "戏剧", "美术", "技艺", "民俗", "体育", "游艺",
}
DISTINCTIVE = {
    "昆曲", "京剧", "粤剧", "藏戏", "南音", "川剧", "湘剧", "赣剧", "评剧", "越剧", "黄梅戏",
    "蜀绣", "湘绣", "苏绣", "京绣", "瓯绣", "粤绣", "羌绣", "苗绣", "侗绣", "水族马尾绣",
    "热贡艺术", "安顺地戏", "白族绕三灵", "苗族锦鸡舞", "西安鼓乐", "花儿", "皮影戏",
    "木偶戏", "二人转", "山东快书", "绍兴莲花落", "莲花落", "长子鼓书", "乌力格尔",
    "好来宝", "赫哲族伊玛堪", "侗族大歌", "布依族八音坐唱", "扬州弹词", "梅花大鼓",
    "木板大鼓", "木鱼歌", "珠算", "古琴艺术", "水密隔舱福船制造技艺", "黎族传统纺染织绣技艺",
    "景德镇手工制瓷技艺", "南京云锦木机妆花手工织造技艺", "龙泉青瓷烧制技艺",
    "苗族古歌", "格萨尔", "玛纳斯", "江格尔", "唐卡", "藏医药浴法", "二十四节气",
}
CULTURE_HINTS = {
    "西藏自治区": ["藏戏", "格萨尔", "唐卡", "藏族", "藏医药", "雪顿"],
    "澳门特别行政区": ["南音", "粤剧", "鱼行醉龙", "澳门"],
    "台湾省": ["歌仔戏", "布袋戏", "妈祖", "台湾"],
}

BATCH_ORDER = {"2006(第一批)": 50, "2008(第二批)": 40, "2011(第三批)": 30, "2014(第四批)": 20, "2021(第五批)": 10}

CRAFT_SUFFIXES = [
    "手工制瓷技艺", "陶瓷烧制技艺", "烧制技艺", "制作技艺", "织造技艺", "锻制技艺",
    "营造技艺", "髹饰技艺", "酿制技艺", "炮制技艺", "印刷技艺", "装帧技艺",
    "建筑技艺", "刺绣工艺", "编织工艺", "挑花刺绣工艺", "纺染织绣技艺",
    "木版年画", "皮影戏", "木偶戏", "民间故事", "民间文学", "传统音乐", "传统舞蹈",
    "传统戏剧", "传统美术", "传统技艺", "传统医药", "民俗", "曲艺",
]


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def clean_text(value):
    if not value:
        return ""
    text = str(value)
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", text)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</p\s*>", "\n", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = text.replace("　", " ").replace("\xa0", " ")
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()


def base_name(name):
    return re.split(r"[（(]", name or "", 1)[0].strip()


def find_provinces(text):
    found = []
    for alias in ALIAS_ORDER:
        if alias in text:
            prov = ALIAS_TO_PROVINCE[alias]
            if prov not in found:
                found.append(prov)
    return found


def project_aliases(name):
    full = (name or "").strip()
    aliases = set()
    if full:
        aliases.add(full)
    base = base_name(full)
    if base:
        aliases.add(base)
    for m in re.findall(r"[（(]([^）)]+)[）)]", full):
        m = m.strip()
        if m:
            aliases.add(m)
    for part in list(aliases):
        for suffix in CRAFT_SUFFIXES:
            if part.endswith(suffix) and len(part) > len(suffix) + 2:
                aliases.add(part[: -len(suffix)].strip(" 、，,·"))
    return {a for a in aliases if len(a) >= 2 and a not in GENERIC}


def score_project_match(project, text, text_provinces):
    full = project.get("name", "")
    if full and full in text:
        return 3.0
    base = base_name(full)
    aliases = project.get("aliases") or project_aliases(full)
    best = 0.0
    for alias in aliases:
        if alias not in text:
            continue
        if alias == base:
            if len(alias) >= 4:
                score = 2.2
            elif project.get("province") in text_provinces:
                score = 2.0
            elif alias in DISTINCTIVE:
                score = 1.8
            else:
                score = 0.0
        else:
            if len(alias) >= 3:
                score = 2.1
            elif project.get("province") in text_provinces:
                score = 1.9
            elif alias in DISTINCTIVE:
                score = 1.7
            else:
                score = 0.0
        best = max(best, score)
    return best


def media_src_ok(src):
    return bool(src) and "/Uploads/Picture/" in src


def main():
    projects = load_json(NORM / "projects.json")
    for p in projects:
        p["aliases"] = project_aliases(p.get("name", ""))
    inheritors = load_json(NORM / "inheritors.json")
    regions = load_json(NORM / "regions.json")
    categories = load_json(NORM / "categories.json")
    ih_projects = load_json(ROOT / "data-pipeline" / "ih_projects.json")
    ih_reps = load_json(ROOT / "data-pipeline" / "ih_representatives.json")
    galleries = load_json(ROOT / "data-pipeline" / "gallery_details.json")

    # Official project catalog by exact title.
    ih_by_title = collections.defaultdict(list)
    for p in ih_projects:
        title = (p.get("title") or "").strip()
        if title:
            ih_by_title[title].append(p)
    for p in projects:
        cands = ih_by_title.get(p["name"]) or []
        # Prefer records with content and matching province.
        cands.sort(key=lambda x: (bool((x.get("content") or "").strip()), p.get("province", "") in (x.get("province") or "")), reverse=True)
        p["ih"] = cands[0] if cands else None

    # Official inheritor catalog by name.
    ih_reps_by_name = collections.defaultdict(list)
    for r in ih_reps:
        name = (r.get("title") or "").strip()
        if name:
            ih_reps_by_name[name].append(r)
    project_by_id = {p["id"]: p for p in projects}
    for person in inheritors:
        cands = ih_reps_by_name.get(person["name"], [])
        link_names = {project_by_id[x]["name"] for x in person.get("projects", []) if x in project_by_id}
        link_bases = {base_name(n) for n in link_names}
        cands.sort(
            key=lambda r: (
                (r.get("project") or "") in link_names or base_name(r.get("project") or "") in link_bases,
                person.get("province", "") in (r.get("province") or ""),
                bool((r.get("content") or "").strip()),
                len(r.get("content") or ""),
            ),
            reverse=True,
        )
        person["ih"] = cands[0] if cands else None

    # Build image index.
    images = []
    for g in galleries:
        gallery_title = g.get("title") or g.get("list_title") or ""
        gallery_url = g.get("url") or ""
        for im in g.get("images", []):
            src = im.get("src") or ""
            if not media_src_ok(src):
                continue
            caption = (im.get("caption") or "").strip()
            text = f"{gallery_title} {caption}"
            text_provinces = find_provinces(text)
            project_matches = []
            for p in projects:
                score = score_project_match(p, text, text_provinces)
                if score:
                    project_matches.append({"id": p["id"], "name": p["name"], "province": p["province"], "score": score})
            project_matches.sort(key=lambda x: x["score"], reverse=True)
            culture_provinces = [
                prov for prov, hints in CULTURE_HINTS.items() if any(h in text for h in hints)
            ]
            images.append(
                {
                    "src": src,
                    "caption": caption,
                    "gallery_title": gallery_title,
                    "gallery_url": gallery_url,
                    "gallery_date": g.get("date") or g.get("list_date") or "",
                    "provinces": text_provinces,
                    "project_matches": project_matches,
                    "culture_provinces": culture_provinces,
                }
            )
    # Deduplicate by src, merging captions / matches.
    by_src = {}
    for im in images:
        if im["src"] not in by_src:
            by_src[im["src"]] = im
        else:
            cur = by_src[im["src"]]
            if len(im["caption"]) > len(cur["caption"]):
                cur["caption"] = im["caption"]
            for prov in im["provinces"]:
                if prov not in cur["provinces"]:
                    cur["provinces"].append(prov)
            for prov in im["culture_provinces"]:
                if prov not in cur["culture_provinces"]:
                    cur["culture_provinces"].append(prov)
            for m in im["project_matches"]:
                if not any(x["id"] == m["id"] for x in cur["project_matches"]):
                    cur["project_matches"].append(m)
    images = list(by_src.values())
    all_gallery_images = images
    for im in images:
        im["project_matches"].sort(key=lambda x: x["score"], reverse=True)

    # Project -> image candidates.
    project_images = collections.defaultdict(list)
    for im in images:
        for m in im["project_matches"]:
            if m["score"] >= 1.8:
                project_images[m["id"]].append((m["score"], im))
    for pid in project_images:
        project_images[pid].sort(
            key=lambda x: (x[0], bool(x[1]["caption"]), len(x[1]["caption"])), reverse=True
        )
        project_images[pid] = [x[1] for x in project_images[pid][:4]]

    # Province -> image pool.
    province_images = collections.defaultdict(list)
    for im in images:
        for prov in im["provinces"]:
            province_images[prov].append((3.0, im))
        for prov in im["culture_provinces"]:
            province_images[prov].append((1.2, im))
        for m in im["project_matches"]:
            if m["score"] >= 2.0:
                province_images[m["province"]].append((m["score"], im))
    for prov in province_images:
        seen = set()
        ranked = []
        for score, im in sorted(province_images[prov], key=lambda x: (x[0], bool(x[1]["caption"]), len(x[1]["caption"])), reverse=True):
            if im["src"] in seen:
                continue
            seen.add(im["src"])
            ranked.append({"score": score, "image": im})
        province_images[prov] = ranked

    # Group projects by province (central institutions -> 中央直属).
    by_province = collections.defaultdict(list)
    for p in projects:
        prov = p.get("province") if p.get("province") != "未知" else "中央直属"
        p["group"] = prov
        by_province[prov].append(p)

    # Project scoring for selection.
    def project_score(p):
        score = 0.0
        if project_images.get(p["id"]):
            score += 100
        if p.get("type") == "新增项目":
            score += 8
        score += BATCH_ORDER.get(p.get("batch"), 0)
        score += min(len(p.get("inheritors", [])), 8) * 2
        content = clean_text((p.get("ih") or {}).get("content"))
        score += min(len(content) / 250.0, 10)
        name = p.get("name", "")
        if base_name(name) in GENERIC:
            score -= 30
        score -= max(0, len(name) - 16) * 0.5
        # Prefer the first record for a name (新增) over later extension records.
        if p.get("type") == "扩展项目":
            score -= 6
        return score

    selected_projects = {}
    for group, plist in by_province.items():
        ranked = sorted(plist, key=project_score, reverse=True)
        target = 10
        selected = []
        used_categories = set()
        for p in ranked:
            cat = p.get("category") or "未分类"
            if cat in used_categories:
                continue
            selected.append(p)
            used_categories.add(cat)
            if len(selected) >= target:
                break
        if len(selected) < target:
            for p in ranked:
                if p in selected:
                    continue
                selected.append(p)
                if len(selected) >= target:
                    break
        selected_projects[group] = selected

    selected_project_ids = {p["id"] for plist in selected_projects.values() for p in plist}

    # Inheritor selection.
    inheritors_by_province = collections.defaultdict(list)
    for person in inheritors:
        prov = person.get("province") if person.get("province") != "未知" else "中央直属"
        person["group"] = prov
        inheritors_by_province[prov].append(person)

    def inheritor_score(person):
        score = 0.0
        linked = [x for x in person.get("projects", []) if x in selected_project_ids]
        if linked:
            score += 50
        ih = person.get("ih")
        if ih:
            content = clean_text(ih.get("content"))
            score += min(len(content) / 100.0, 30)
            if len(content) > 150:
                score += 5
        if len(person.get("name", "")) >= 3:
            score += 3
        score -= int(person.get("id", "99-9999").split("-")[-1] or 0) / 10000.0
        return score

    selected_inheritors = {}
    for group, plist in inheritors_by_province.items():
        if not plist:
            continue
        ranked = sorted(plist, key=inheritor_score, reverse=True)
        project_count = len(by_province.get(group, []))
        if group == "中央直属" or project_count >= 30:
            count = 3
        elif project_count >= 10:
            count = 2
        else:
            count = 1
        selected_inheritors[group] = ranked[:count]

    # Build selected image set and resource drafts.
    media_by_src = {}
    used_as_cover = collections.Counter()

    def ensure_media(im, kind_hint):
        src = im["src"]
        if src not in media_by_src:
            digest = hashlib.sha1(src.encode("utf-8")).hexdigest()[:10]
            media_by_src[src] = {
                "id": f"m{len(media_by_src) + 1:04d}",
                "src": "https://www.ihchina.cn" + src if src.startswith("/") else src,
                "local_src": src,
                "gallery_title": im.get("gallery_title", ""),
                "gallery_url": im.get("gallery_url", ""),
                "gallery_date": im.get("gallery_date", ""),
                "caption": im.get("caption", ""),
                "kind_hint": kind_hint,
                "sha1": digest,
                "provinces": im.get("provinces", []),
                "culture_provinces": im.get("culture_provinces", []),
            }
        return media_by_src[src]

    drafts = []

    # Project resources.
    for group, plist in selected_projects.items():
        prov_images = province_images.get(group, [])
        for p in plist:
            candidates = project_images.get(p["id"], [])
            chosen = None
            role = "none"
            for im in candidates:
                if used_as_cover[im["src"]] < 4:
                    chosen = im
                    role = "exact"
                    break
            if chosen is None and prov_images:
                for entry in prov_images:
                    im = entry["image"]
                    if used_as_cover[im["src"]] < 4:
                        chosen = im
                        role = "region-context"
                        break
            if chosen is None:
                for prov in CULTURE_HINTS:
                    if group == prov:
                        for entry in province_images.get(prov, []):
                            im = entry["image"]
                            if used_as_cover[im["src"]] < 4:
                                chosen = im
                                role = "related-culture"
                                break
            if chosen:
                used_as_cover[chosen["src"]] += 1
            media = ensure_media(chosen, f"project-{p['id']}") if chosen else None
            images = [media] if media else []
            # Add up to two additional exact-match images for the detail gallery.
            for im in candidates:
                if chosen is not None and im["src"] == chosen["src"]:
                    continue
                if used_as_cover[im["src"]] >= 5:
                    continue
                if any(x["local_src"] == im["src"] for x in images):
                    continue
                used_as_cover[im["src"]] += 1
                images.append(ensure_media(im, f"project-{p['id']}"))
                if len(images) >= 3:
                    break
            ih = p.get("ih") or {}
            content = clean_text(ih.get("content"))
            if not content:
                content = (
                    f"{p['name']}是{p.get('province', '')}{p.get('region', '')}的国家级非物质文化遗产代表性项目，"
                    f"属于{p.get('category', '')}门类，于{p.get('batch', '')}公布，"
                    f"保护单位为{p.get('protection_unit', '') or '未标注'}。"
                )
            drafts.append(
                {
                    "id": f"project-{p['id']}",
                    "type": "project",
                    "entity_id": p["id"],
                    "title": p["name"],
                    "province": group,
                    "category": p.get("category", ""),
                    "batch": p.get("batch", ""),
                    "project_type": p.get("type", ""),
                    "region": p.get("region", ""),
                    "protection_unit": p.get("protection_unit", ""),
                    "summary": content[:140],
                    "description": content,
                    "media": media,
                    "images": images,
                    "image_role": role,
                    "source": {
                        "name": "中国非物质文化遗产网·中国非物质文化遗产数字博物馆",
                        "publisher": "中华人民共和国文化和旅游部",
                        "url": f"https://www.ihchina.cn/project_details/{ih.get('id')}.html" if ih.get("id") else "https://www.ihchina.cn/project.html",
                        "retrieved_at": "2026-11-26",
                    },
                }
            )

    # Inheritor resources.
    for group, plist in selected_inheritors.items():
        # Use the cover of the first selected project in this group as context.
        group_projects = selected_projects.get(group, [])
        context_media = None
        for d in drafts:
            if d["type"] == "project" and d["province"] == group and d["media"]:
                context_media = d["media"]
                break
        for person in plist:
            ih = person.get("ih") or {}
            bio = clean_text(ih.get("content"))
            if not bio:
                bio = (
                    f"{person['name']}，{person.get('gender', '')}，{person.get('ethnicity', '')}，"
                    f"工作单位或申报地区为{person.get('work_unit', '')}，是国家级非物质文化遗产代表性传承人。"
                )
            drafts.append(
                {
                    "id": f"inheritor-{person['id']}",
                    "type": "inheritor",
                    "entity_id": person["id"],
                    "title": person["name"],
                    "province": group,
                    "category": (project_by_id.get((person.get("projects") or [""])[0], {}) or {}).get("category", ""),
                    "gender": person.get("gender", ""),
                    "ethnicity": person.get("ethnicity", ""),
                    "work_unit": person.get("work_unit", ""),
                    "summary": bio[:140],
                    "description": bio,
                    "media": context_media,
                    "images": [context_media] if context_media else [],
                    "image_role": "related-project" if context_media else "none",
                    "source": {
                        "name": "中国非物质文化遗产网·中国非物质文化遗产数字博物馆",
                        "publisher": "中华人民共和国文化和旅游部",
                        "url": f"https://www.ihchina.cn/ccr_detail/{ih.get('id')}.html" if ih.get("id") else "https://www.ihchina.cn/representative.html",
                        "retrieved_at": "2026-11-26",
                    },
                }
            )

    # Region photo + summary resources.
    for group in list(by_province.keys()) + ["台湾省"]:
        if group not in by_province and group != "台湾省":
            continue
        plist = by_province.get(group, [])
        ilist = inheritors_by_province.get(group, [])
        category_count = len({p.get("category") for p in plist})
        new_count = sum(1 for p in plist if p.get("type") == "新增项目")
        ext_count = sum(1 for p in plist if p.get("type") == "扩展项目")
        summary = (
            f"{group}在本数据集中共有 {len(plist)} 个国家级非物质文化遗产代表性项目、"
            f"{len(ilist)} 位国家级代表性传承人，覆盖 {category_count} 个门类；"
            f"其中新增项目 {new_count} 个、扩展项目 {ext_count} 个。"
        )
        if group == "台湾省":
            summary = "本数据集未收录台湾地区的国家级非物质文化遗产代表性项目，仅保留地区节点，便于后续补充。"
        drafts.append(
            {
                "id": f"region-{group}",
                "type": "region-summary",
                "entity_id": group,
                "title": f"{group} · 非遗概览",
                "province": group,
                "category": "",
                "summary": summary,
                "description": summary,
                "media": None,
                "images": [],
                "image_role": "none",
                "source": {
                    "name": "平台据《国家级非物质文化遗产代表性项目名录》整理",
                    "publisher": "数据整理",
                    "url": "https://www.ihchina.cn/project.html",
                    "retrieved_at": "2026-11-26",
                },
            }
        )
        if group == "台湾省":
            continue
        # 1-2 region photos, preferring explicit province captions and unused images.
        picked = 0
        for entry in province_images.get(group, []):
            im = entry["image"]
            if used_as_cover[im["src"]] >= 4:
                continue
            # Prefer explicit province mentions for the first photo.
            if picked == 0 and im["provinces"] and group not in im["provinces"] and group not in im["culture_provinces"]:
                continue
            used_as_cover[im["src"]] += 1
            media = ensure_media(im, f"region-{group}")
            role = "region" if group in im["provinces"] else ("related-culture" if group in im["culture_provinces"] else "region-context")
            drafts.append(
                {
                    "id": f"region-photo-{group}-{picked + 1}",
                    "type": "region-photo",
                    "entity_id": group,
                    "title": f"{group} · {im.get('gallery_title', '非遗影像')}",
                    "province": group,
                    "category": "",
                    "summary": im.get("caption", "") or im.get("gallery_title", ""),
                    "description": im.get("caption", "") or im.get("gallery_title", ""),
                    "media": media,
                    "images": [media] if media else [],
                    "image_role": role,
                    "source": {
                        "name": "中国非物质文化遗产网·中国非物质文化遗产数字博物馆",
                        "publisher": "中华人民共和国文化和旅游部",
                        "url": im.get("gallery_url") or "https://www.ihchina.cn/tuji_list.html",
                        "retrieved_at": "2026-11-26",
                    },
                }
            )
            picked += 1
            if picked >= 5:
                break
        if picked == 0:
            fallback_im = None
            if province_images.get(group):
                fallback_im = province_images[group][0]["image"]
            if fallback_im is not None:
                used_as_cover[fallback_im["src"]] += 1
                media = ensure_media(fallback_im, f"region-{group}")
                role = "region" if group in fallback_im["provinces"] else ("related-culture" if group in fallback_im["culture_provinces"] else "region-context")
                drafts.append(
                    {
                        "id": f"region-photo-{group}-1",
                        "type": "region-photo",
                        "entity_id": group,
                        "title": f"{group} · {fallback_im.get('gallery_title', '非遗影像')}",
                        "province": group,
                        "category": "",
                        "summary": fallback_im.get("caption", "") or fallback_im.get("gallery_title", ""),
                        "description": fallback_im.get("caption", "") or fallback_im.get("gallery_title", ""),
                        "media": media,
                        "images": [media] if media else [],
                        "image_role": role,
                        "source": {
                            "name": "中国非物质文化遗产网·中国非物质文化遗产数字博物馆",
                            "publisher": "中华人民共和国文化和旅游部",
                            "url": fallback_im.get("gallery_url") or "https://www.ihchina.cn/tuji_list.html",
                            "retrieved_at": "2026-11-26",
                        },
                    }
                )
            else:
                # Reuse a project image from this group so every region has a visual.
                for d in drafts:
                    if d.get("province") == group and d.get("media"):
                        drafts.append(
                            {
                                "id": f"region-photo-{group}-1",
                                "type": "region-photo",
                                "entity_id": group,
                                "title": f"{group} · 相关项目影像",
                                "province": group,
                                "category": "",
                                "summary": "相关项目影像，非地区专属照片。",
                                "description": "相关项目影像，非地区专属照片。",
                                "media": d["media"],
                                "images": [d["media"]],
                                "image_role": "related-project",
                                "source": d.get("source", {}),
                            }
                        )
                        break

    # National / thematic gallery resources: use the remaining captioned images.
    gallery_groups = collections.defaultdict(list)
    for im in all_gallery_images:
        key = im.get("gallery_url") or im.get("gallery_title") or ""
        if key:
            gallery_groups[key].append(im)
    gallery_index = 0
    for key, gallery_ims in gallery_groups.items():
        ranked = sorted(
            gallery_ims,
            key=lambda x: (
                used_as_cover[x["src"]] == 0,
                bool(x.get("caption")),
                len(x.get("caption", "")),
                bool(x.get("provinces")),
            ),
            reverse=True,
        )
        picked = 0
        for im in ranked:
            if not im.get("caption"):
                continue
            if picked >= 5:
                break
            used_as_cover[im["src"]] += 1
            media = ensure_media(im, f"gallery-{gallery_index:02d}")
            province = (im.get("provinces") or ["全国"])[0]
            caption = im.get("caption", "").strip()
            gallery_title = im.get("gallery_title", "") or "非遗图集"
            drafts.append(
                {
                    "id": f"gallery-{gallery_index:02d}-{picked + 1:02d}",
                    "type": "gallery",
                    "entity_id": im.get("gallery_url") or gallery_title,
                    "title": f"{gallery_title} · {caption[:36]}",
                    "province": province,
                    "category": "",
                    "summary": caption,
                    "description": caption + "\n" + gallery_title,
                    "media": media,
                    "images": [media] if media else [],
                    "image_role": "gallery",
                    "source": {
                        "name": "中国非物质文化遗产网·中国非物质文化遗产数字博物馆",
                        "publisher": "中华人民共和国文化和旅游部",
                        "url": im.get("gallery_url") or "https://www.ihchina.cn/tuji_list.html",
                        "retrieved_at": "2026-11-26",
                    },
                }
            )
            picked += 1
        gallery_index += 1

    # Assign stable media ids and download queue.
    media_list = list(media_by_src.values())
    for idx, m in enumerate(media_list, 1):
        m["id"] = f"m{idx:04d}"
        m["file"] = f"assets/media/{m['kind_hint'].split('-')[0]}/{m['id']}.jpg"

    # Remap media references in drafts to the final ids.
    src_to_media = {m["local_src"]: m for m in media_list}
    for d in drafts:
        m = d.get("media")
        if m and m.get("local_src") in src_to_media:
            d["media"] = src_to_media[m["local_src"]]
        if d.get("images"):
            d["images"] = [src_to_media.get(x.get("local_src"), x) for x in d["images"]]

    # Write outputs.
    selection = {
        "generated_at": "2026-11-26",
        "selected_projects": {k: [p["id"] for p in v] for k, v in selected_projects.items()},
        "selected_inheritors": {k: [p["id"] for p in v] for k, v in selected_inheritors.items()},
        "drafts": drafts,
        "media": media_list,
    }
    with open(BUILD / "selection.json", "w", encoding="utf-8") as f:
        json.dump(selection, f, ensure_ascii=False, indent=1)

    queue = [
        {
            "media_id": m["id"],
            "url": m["src"],
            "file": m["file"],
            "referer": m.get("gallery_url") or "https://www.ihchina.cn/",
            "sha1": m["sha1"],
        }
        for m in media_list
    ]
    with open(BUILD / "download_queue.json", "w", encoding="utf-8") as f:
        json.dump(queue, f, ensure_ascii=False, indent=1)

    # Report.
    lines = []
    lines.append(f"groups={len(selected_projects)} projects={sum(len(x) for x in selected_projects.values())}")
    lines.append(f"inheritors={sum(len(x) for x in selected_inheritors.values())}")
    lines.append(f"resources={len(drafts)} media={len(media_list)}")
    for group in sorted(selected_projects, key=lambda g: -len(by_province.get(g, []))):
        plist = selected_projects[group]
        lines.append(
            f"{group}\tprojects={len(by_province.get(group, []))}\tselected={len(plist)}\t"
            f"inheritors={len(by_province.get(group, []))}\timages={len(province_images.get(group, []))}\t"
            f"names={','.join(p['name'] for p in plist)}"
        )
    (BUILD / "selection_report.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:5]))


if __name__ == "__main__":
    main()