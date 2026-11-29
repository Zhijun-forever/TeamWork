import collections
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTO = ROOT / "prototype-element"
BATCH_ORDER = {"2006(第一批)": 50, "2008(第二批)": 40, "2011(第三批)": 30, "2014(第四批)": 20, "2021(第五批)": 10}
TEXT_LICENSE = "文字资料来自中国非物质文化遗产网（文化和旅游部主管），仅用于教学、研究与原型演示；引用请注明来源。"


def load(path):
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
    text = re.sub(r"\s+\n", "\n", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()


def base(name):
    return re.split(r"[（(]", name or "", 1)[0].strip()


def main():
    current = load(PROTO / "data" / "resources.json")["resources"]
    projects = load(ROOT / "data-pipeline" / "normalized" / "projects.json")
    inheritors = load(ROOT / "data-pipeline" / "normalized" / "inheritors.json")
    ih_projects = load(ROOT / "data-pipeline" / "ih_projects.json")
    ih_reps = load(ROOT / "data-pipeline" / "ih_representatives.json")

    selected_project_ids = {r["entity_id"] for r in current if r["type"] == "project"}
    selected_inheritor_ids = {r["entity_id"] for r in current if r["type"] == "inheritor"}
    current_categories = collections.defaultdict(set)
    for r in current:
        if r["type"] == "project":
            current_categories[r["province"]].add(r["category"])

    ih_by_title = {}
    for x in ih_projects:
        title = (x.get("title") or "").strip()
        if title and title not in ih_by_title:
            ih_by_title[title] = x
    ih_reps_by_name = collections.defaultdict(list)
    for x in ih_reps:
        name = (x.get("title") or "").strip()
        if name:
            ih_reps_by_name[name].append(x)
    project_by_id = {p["id"]: p for p in projects}

    def project_group(p):
        return p.get("province") if p.get("province") != "未知" else "中央直属"

    def score_project(p):
        s = BATCH_ORDER.get(p.get("batch"), 0)
        if p.get("type") == "新增项目":
            s += 8
        s += min(len(p.get("inheritors", [])), 8) * 2
        ih = ih_by_title.get(p["name"]) or {}
        s += min(len(clean_text(ih.get("content"))) / 250.0, 10)
        if base(p["name"]) in {"剪纸", "刺绣", "木雕", "石雕", "竹编", "年画", "皮影", "泥塑", "面花"}:
            s -= 20
        return s

    by_province = collections.defaultdict(list)
    for p in projects:
        if p["id"] in selected_project_ids:
            continue
        by_province[project_group(p)].append(p)

    extra_projects = []
    for prov, rows in by_province.items():
        ranked = sorted(rows, key=score_project, reverse=True)
        picked = []
        used_cats = set(current_categories.get(prov, set()))
        for p in ranked:
            if p["category"] in used_cats and len(used_cats) < 10:
                continue
            picked.append(p)
            used_cats.add(p["category"])
            if len(picked) >= 5:
                break
        for p in ranked:
            if p in picked:
                continue
            picked.append(p)
            if len(picked) >= 5:
                break
        extra_projects.extend(picked)

    for p in extra_projects:
        ih = ih_by_title.get(p["name"]) or {}
        desc = clean_text(ih.get("content"))
        if not desc:
            desc = (f"{p['name']}是{p.get('province', '')}{p.get('region', '')}的国家级非物质文化遗产代表性项目，"
                    f"属于{p.get('category', '')}门类，于{p.get('batch', '')}公布，"
                    f"保护单位为{p.get('protection_unit', '') or '未标注'}。")
        prov = project_group(p)
        extra_projects_resource = {
            "id": f"project-extra-{p['id']}", "type": "project", "entity_id": p["id"],
            "title": p["name"], "province": prov, "category": p.get("category", ""),
            "batch": p.get("batch", ""), "project_type": p.get("type", ""),
            "region": p.get("region", ""), "gender": "", "ethnicity": "", "work_unit": "",
            "protection_unit": p.get("protection_unit", ""),
            "summary": desc[:140], "description": desc,
            "cover": "", "cover_id": "", "cover_caption": "", "cover_source_url": "",
            "image_role": "none", "media_ids": [], "image_count": 0,
            "tags": [prov, p.get("category", ""), p.get("batch", ""), "国家级"],
            "source": {
                "name": "中国非物质文化遗产网·中国非物质文化遗产数字博物馆",
                "publisher": "中华人民共和国文化和旅游部",
                "url": f"https://www.ihchina.cn/project_details/{ih.get('id')}.html" if ih.get("id") else "https://www.ihchina.cn/project.html",
                "retrieved_at": "2026-11-27",
            },
            "license": TEXT_LICENSE, "retrieved_at": "2026-11-27",
        }
        p["_resource"] = extra_projects_resource

    selected_project_ids_all = selected_project_ids | {p["id"] for p in extra_projects}
    by_province_reps = collections.defaultdict(list)
    for person in inheritors:
        if person["id"] in selected_inheritor_ids:
            continue
        by_province_reps[project_group(person)].append(person)

    extra_inheritors = []
    for prov, rows in by_province_reps.items():
        def rep_score(person):
            linked = [x for x in person.get("projects", []) if x in selected_project_ids_all]
            score = 50 if linked else 0
            ih = (ih_reps_by_name.get(person["name"]) or [{}])[0]
            score += min(len(clean_text(ih.get("content"))) / 100.0, 30)
            if len(person["name"]) >= 3:
                score += 3
            return score
        extra_inheritors.extend(sorted(rows, key=rep_score, reverse=True)[:2])

    for person in extra_inheritors:
        cands = ih_reps_by_name.get(person["name"], [])
        cands.sort(key=lambda x: len(clean_text(x.get("content"))), reverse=True)
        ih = cands[0] if cands else {}
        desc = clean_text(ih.get("content"))
        if not desc:
            desc = (f"{person['name']}，{person.get('gender', '')}，{person.get('ethnicity', '')}，"
                    f"工作单位或申报地区为{person.get('work_unit', '')}，是国家级非物质文化遗产代表性传承人。")
        prov = project_group(person)
        first_project = project_by_id.get((person.get("projects") or [""])[0], {})
        extra_inheritors_resource = {
            "id": f"inheritor-extra-{person['id']}", "type": "inheritor", "entity_id": person["id"],
            "title": person["name"], "province": prov, "category": first_project.get("category", ""),
            "batch": "", "project_type": "", "region": "", "gender": person.get("gender", ""),
            "ethnicity": person.get("ethnicity", ""), "work_unit": person.get("work_unit", ""),
            "summary": desc[:140], "description": desc,
            "cover": "", "cover_id": "", "cover_caption": "", "cover_source_url": "",
            "image_role": "none", "media_ids": [], "image_count": 0,
            "tags": [prov, person.get("ethnicity", ""), "传承人"],
            "source": {
                "name": "中国非物质文化遗产网·中国非物质文化遗产数字博物馆",
                "publisher": "中华人民共和国文化和旅游部",
                "url": f"https://www.ihchina.cn/ccr_detail/{ih.get('id')}.html" if ih.get("id") else "https://www.ihchina.cn/representative.html",
                "retrieved_at": "2026-11-27",
            },
            "license": TEXT_LICENSE, "retrieved_at": "2026-11-27",
        }
        person["_resource"] = extra_inheritors_resource

    resources = [p["_resource"] for p in extra_projects] + [p["_resource"] for p in extra_inheritors]
    json.dump({"resources": resources}, open(ROOT / "data-pipeline" / "extra_text.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("extra projects", len(extra_projects), "extra inheritors", len(extra_inheritors))


if __name__ == "__main__":
    main()