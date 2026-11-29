import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTO = ROOT / "prototype-element"
resources = json.load(open(PROTO / "data" / "resources.json", encoding="utf-8"))["resources"]
manifest = json.load(open(PROTO / "data" / "media-manifest.json", encoding="utf-8"))["media"]
stats = json.load(open(PROTO / "data" / "stats.json", encoding="utf-8"))
norm_projects = json.load(open(PROTO / "data" / "normalized" / "projects.json", encoding="utf-8"))
norm_inheritors = json.load(open(PROTO / "data" / "normalized" / "inheritors.json", encoding="utf-8"))

media_ids = {m["id"] for m in manifest}
missing_files = []
for m in manifest:
    p = PROTO / m["file"]
    if not p.exists() or p.stat().st_size < 500:
        missing_files.append(m["file"])

missing_refs = []
for r in resources:
    for mid in r.get("media_ids", []):
        if mid not in media_ids:
            missing_refs.append((r["id"], mid))
    if r.get("cover") and not (PROTO / r["cover"]).exists():
        missing_files.append(r["cover"])

dup_res = [k for k, v in collections.Counter(r["id"] for r in resources).items() if v > 1]
dup_media = [k for k, v in collections.Counter(m["id"] for m in manifest).items() if v > 1]

prov = collections.defaultdict(lambda: {"resources": 0, "images": set(), "region_photo": 0, "projects": 0, "inheritors": 0})
for r in resources:
    p = prov[r["province"]]
    p["resources"] += 1
    for mid in r.get("media_ids", []):
        p["images"].add(mid)
    if r["type"] == "region-photo":
        p["region_photo"] += 1
    if r["type"] == "project":
        p["projects"] += 1
    if r["type"] == "inheritor":
        p["inheritors"] += 1

report = {
    "resources": len(resources),
    "media": len(manifest),
    "projects_total": len(norm_projects),
    "inheritors_total": len(norm_inheritors),
    "stats": {k: stats[k] for k in ["projects", "inheritors", "regions", "resources", "images"]},
    "missing_files": missing_files[:20],
    "missing_media_refs": missing_refs[:20],
    "duplicate_resource_ids": dup_res,
    "duplicate_media_ids": dup_media,
    "provinces": {
        k: {
            "resources": v["resources"],
            "unique_images": len(v["images"]),
            "region_photos": v["region_photo"],
            "project_resources": v["projects"],
            "inheritor_resources": v["inheritors"],
        }
        for k, v in sorted(prov.items(), key=lambda kv: kv[0])
    },
}
with open(ROOT / "data-pipeline" / "build" / "validation.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=1)
print("ok")