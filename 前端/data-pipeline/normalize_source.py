import collections
import csv
import json
import re
import sys

NODE_RE = re.compile(r"^\(:([^\s{(]+)\s*\{(.*)\}\)$")
REL_RE = re.compile(
    r"^\(:([^\s{(]+)\s*\{(.*?)\}\)-\[:([^\]]+)\]->\(:([^\s{(]+)\s*\{(.*?)\}\)$"
)
PROP_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*): (.*?)(?=, [A-Za-z_][A-Za-z0-9_]*: |$)")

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
SPECIAL = {
    "故宫博物院": "北京市",
    "重庆市曲艺团": "重庆市",
    "新疆生产建设兵团": "新疆维吾尔自治区",
}


def parse_props(raw):
    props = {}
    for key, value in PROP_RE.findall(raw):
        props[key] = value.strip()
    return props


def load_lines(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if rows and rows[0] == ["n"]:
        rows = rows[1:]
    return [row[0] for row in rows if row]


def province_of(region):
    if not region:
        return "未知"
    if region in SPECIAL:
        return SPECIAL[region]
    for prov, aliases in PROVINCES:
        if any(region.startswith(a) for a in aliases):
            return prov
    return "未知"


def main(nodes_path, rels_path, out_dir):
    nodes = []
    for line in load_lines(nodes_path):
        m = NODE_RE.match(line)
        if m:
            nodes.append({"label": m.group(1), "props": parse_props(m.group(2))})

    rels = []
    for line in load_lines(rels_path):
        m = REL_RE.match(line)
        if m:
            rels.append(
                {
                    "from_label": m.group(1),
                    "from": parse_props(m.group(2)),
                    "rel": m.group(3),
                    "to_label": m.group(4),
                    "to": parse_props(m.group(5)),
                }
            )

    project_by_id = {}
    projects = []
    for n in nodes:
        if n["label"] != "非遗项目":
            continue
        p = dict(n["props"])
        p["province"] = province_of(p.get("region"))
        p["category"] = p.get("category", "")
        p["batch"] = p.get("batch", "")
        p["type"] = p.get("type", "")
        p.setdefault("protection_unit", "")
        projects.append(p)
        project_by_id[p.get("id")] = p

    inheritor_by_id = {}
    inheritors = []
    for n in nodes:
        if n["label"] != "传承人":
            continue
        r = dict(n["props"])
        r["province"] = province_of(r.get("work_unit"))
        r["projects"] = []
        inheritors.append(r)
        inheritor_by_id[r.get("id")] = r

    category_counts = collections.Counter()
    batch_counts = collections.Counter()
    region_counts = collections.Counter()
    region_province = {}
    relation_rows = []
    for r in rels:
        rel = r["rel"]
        if rel == "属于":
            category_counts[r["to"].get("name")] += 1
        elif rel == "公布于":
            batch_counts[r["to"].get("name")] += 1
        elif rel == "位于":
            name = r["to"].get("name")
            region_counts[name] += 1
            region_province[name] = province_of(name)
        if rel == "传承":
            pid = r["to"].get("id")
            iid = r["from"].get("id")
            if iid in inheritor_by_id and pid:
                inheritor_by_id[iid]["projects"].append(pid)
            if pid in project_by_id and iid:
                project_by_id[pid].setdefault("inheritors", []).append(iid)
        relation_rows.append(
            {
                "from_label": r["from_label"],
                "from_id": r["from"].get("id") or r["from"].get("name"),
                "rel": rel,
                "to_label": r["to_label"],
                "to_id": r["to"].get("id") or r["to"].get("name"),
            }
        )

    regions = [
        {"name": name, "province": region_province.get(name, "未知"), "project_count": count}
        for name, count in region_counts.most_common()
    ]
    categories = [
        {"name": name, "project_count": count} for name, count in category_counts.most_common()
    ]
    batches = [{"name": name, "project_count": count} for name, count in batch_counts.most_common()]

    province_stats = collections.Counter(p["province"] for p in projects)
    unknown = [p for p in projects if p["province"] == "未知"]
    unknown_inheritors = [r for r in inheritors if r["province"] == "未知"]

    out = {
        "projects": projects,
        "inheritors": inheritors,
        "regions": regions,
        "categories": categories,
        "batches": batches,
        "relations": relation_rows,
        "province_stats": dict(province_stats.most_common()),
        "unknown_projects": unknown[:50],
        "unknown_inheritors": unknown_inheritors[:50],
    }
    for name, data in out.items():
        with open(f"{out_dir}/{name}.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    print(
        f"projects={len(projects)} inheritors={len(inheritors)} regions={len(regions)} "
        f"categories={len(categories)} batches={len(batches)} unknown_projects={len(unknown)} "
        f"unknown_inheritors={len(unknown_inheritors)}"
    )


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])