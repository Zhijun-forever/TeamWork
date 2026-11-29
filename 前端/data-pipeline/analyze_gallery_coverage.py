import collections
import csv
import json
import re
import sys

PROVINCES = {
    "北京市": ["北京"],
    "天津市": ["天津"],
    "河北省": ["河北"],
    "山西省": ["山西"],
    "内蒙古自治区": ["内蒙古"],
    "辽宁省": ["辽宁"],
    "吉林省": ["吉林"],
    "黑龙江省": ["黑龙江"],
    "上海市": ["上海"],
    "江苏省": ["江苏"],
    "浙江省": ["浙江"],
    "安徽省": ["安徽"],
    "福建省": ["福建"],
    "江西省": ["江西"],
    "山东省": ["山东"],
    "河南省": ["河南"],
    "湖北省": ["湖北"],
    "湖南省": ["湖南"],
    "广东省": ["广东"],
    "广西壮族自治区": ["广西"],
    "海南省": ["海南"],
    "重庆市": ["重庆"],
    "四川省": ["四川"],
    "贵州省": ["贵州"],
    "云南省": ["云南"],
    "西藏自治区": ["西藏"],
    "陕西省": ["陕西"],
    "甘肃省": ["甘肃"],
    "青海省": ["青海"],
    "宁夏回族自治区": ["宁夏"],
    "新疆维吾尔自治区": ["新疆"],
    "香港特别行政区": ["香港"],
    "澳门特别行政区": ["澳门"],
    "台湾省": ["台湾"],
}


def load_projects(nodes_path):
    names = set()
    with open(nodes_path, encoding="utf-8-sig", newline="") as f:
        for row in csv.reader(f):
            if not row:
                continue
            line = row[0]
            m = re.search(r"\(:非遗项目 \{(.*)\}\)", line)
            if not m:
                continue
            nm = re.search(r"name: (.*?)(?=, [a-z_]+: )", m.group(1))
            if nm:
                name = nm.group(1).strip()
                base = re.split(r"[（(]", name)[0].strip()
                if len(base) >= 2:
                    names.add(base)
    return names


def main(gallery_path, nodes_path, out_path):
    galleries = json.load(open(gallery_path, encoding="utf-8"))
    projects = load_projects(nodes_path)
    prov_counts = collections.Counter()
    prov_examples = collections.defaultdict(list)
    project_counts = collections.Counter()
    project_examples = collections.defaultdict(list)
    total_images = 0
    for g in galleries:
        title = g.get("title", "")
        for img in g.get("images", []):
            text = f"{title} {img.get('caption', '')}"
            total_images += 1
            for prov, aliases in PROVINCES.items():
                if any(a in text for a in aliases):
                    prov_counts[prov] += 1
                    if len(prov_examples[prov]) < 3:
                        prov_examples[prov].append(
                            {"gallery": title, "caption": img.get("caption", ""), "src": img.get("src", "")}
                        )
            for name in projects:
                if name in text:
                    project_counts[name] += 1
                    if len(project_examples[name]) < 2:
                        project_examples[name].append(
                            {"gallery": title, "caption": img.get("caption", ""), "src": img.get("src", "")}
                        )
    report = {
        "total_galleries": len(galleries),
        "total_images": total_images,
        "provinces": [
            {
                "province": p,
                "images": prov_counts.get(p, 0),
                "galleries": len({x["gallery"] for x in prov_examples.get(p, [])}),
                "examples": prov_examples.get(p, []),
            }
            for p in PROVINCES
        ],
        "project_matches": [
            {"name": k, "images": v, "examples": project_examples[k]}
            for k, v in project_counts.most_common(200)
        ],
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(f"images={total_images} provinces={sum(1 for p in PROVINCES if prov_counts[p])} projects={len(project_counts)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])