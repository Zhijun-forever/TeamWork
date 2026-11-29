import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTO = ROOT / "prototype-element"
KEEP = {
    "安徽省": [("Anqing Zaifen Huangmei", 3), ("白门楼", 2), ("Xidi and Hongcun", 1), ("Huizhou Merchants", 1)],
    "香港特别行政区": [("Tin Hau", 3), ("Folk Culture in Hong Kong", 1), ("Hong Kong Island Building", 1)],
    "澳门特别行政区": [("Macau Tea Culture House", 2), ("DrunkenDragon", 1), ("MacauWorldHeritageForum", 1)],
    "上海市": [("Peking Opera", 1), ("Shaoxing opera", 2), ("Shanghai Symphony", 1), ("Performance in Shanghai", 1)],
    "黑龙江省": [("Harbin", 3), ("黒竜江省女子音楽隊", 1)],
    "四川省": [("Sichuan Opera", 2)],
    "广东省": [("Cantonese Opera", 1), ("Guangdong Opera", 1)],
    "湖北省": [("文昭关", 2)],
}

data = json.load(open(ROOT / "data-pipeline" / "commons.json", encoding="utf-8"))
resources = data["resources"]
counts = collections.Counter()
keep_resources = []
for r in resources:
    prov = r["province"]
    title = r["title"]
    rules = KEEP.get(prov)
    if rules:
        for key, cap in rules:
            if key.lower() in title.lower():
                if counts[(prov, key)] < cap:
                    keep_resources.append(r)
                    counts[(prov, key)] += 1
                break
    else:
        if counts[(prov, "__all")] < 2:
            keep_resources.append(r)
            counts[(prov, "__all")] += 1

keep_ids = {r["cover_id"] for r in keep_resources}
keep_media = [m for m in data["media"] if m["id"] in keep_ids]
for m in data["media"]:
    if m["id"] not in keep_ids:
        p = PROTO / m["file"]
        if p.exists():
            p.unlink()

data["resources"] = keep_resources
data["media"] = keep_media
json.dump(data, open(ROOT / "data-pipeline" / "commons.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("kept", len(keep_media), "images /", len(keep_resources), "resources")
print(collections.Counter(r["province"] for r in keep_resources).most_common())