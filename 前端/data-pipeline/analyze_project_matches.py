import collections
import json
import re

projects = json.load(open("data-pipeline/normalized/projects.json", encoding="utf-8"))
galleries = json.load(open("data-pipeline/gallery_details.json", encoding="utf-8"))

by_name = collections.defaultdict(list)
for p in projects:
    name = p.get("name", "")
    base = re.split(r"[（(]", name)[0].strip()
    if len(base) >= 2:
        by_name[base].append(p)

prov_counts = collections.Counter()
prov_examples = collections.defaultdict(list)
proj_counts = collections.Counter()
proj_examples = collections.defaultdict(list)

for g in galleries:
    title = g.get("title", "")
    for img in g.get("images", []):
        text = f"{title} {img.get('caption', '')}"
        for base, plist in by_name.items():
            if base not in text:
                continue
            # Skip very generic single-category names unless the caption is specific enough.
            if len(base) <= 2 and base in {"剪纸", "刺绣", "木雕", "石雕", "竹编", "年画", "皮影", "泥塑", "面花", "灯会", "庙会"}:
                continue
            for p in plist:
                prov = p.get("province", "未知")
                prov_counts[prov] += 1
                if len(prov_examples[prov]) < 5:
                    prov_examples[prov].append(
                        {"project": p["name"], "gallery": title, "caption": img.get("caption", ""), "src": img.get("src", "")}
                    )
                proj_counts[p["name"]] += 1
                if len(proj_examples[p["name"]]) < 3:
                    proj_examples[p["name"]].append(
                        {"gallery": title, "caption": img.get("caption", ""), "src": img.get("src", "")}
                    )

report = {
    "province_counts": dict(prov_counts.most_common()),
    "province_examples": prov_examples,
    "project_counts": proj_counts.most_common(300),
    "project_examples": {k: proj_examples[k] for k in list(proj_counts)[:300]},
}
json.dump(report, open("data-pipeline/project_image_matches.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("provinces with matches", len(prov_counts), "projects", len(proj_counts))