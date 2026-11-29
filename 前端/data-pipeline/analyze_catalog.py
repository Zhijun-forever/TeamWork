import collections
import json
import re

projects = json.load(open("data-pipeline/ih_projects.json", encoding="utf-8"))
reps = json.load(open("data-pipeline/ih_representatives.json", encoding="utf-8"))


def nonempty(v):
    return v is not None and str(v).strip() not in ("", "N;", "N", "None")


print("projects", len(projects), "unique titles", len({p.get("title") for p in projects}))
print("projects with img_group", sum(1 for p in projects if nonempty(p.get("img_group"))))
print("projects with img_video", sum(1 for p in projects if nonempty(p.get("img_video"))))
print("projects content with img", sum(1 for p in projects if "<img" in (p.get("content") or "")))
print("projects with content", sum(1 for p in projects if (p.get("content") or "").strip()))
print("project img samples")
for p in projects:
    if nonempty(p.get("img_group")):
        print(" ", p.get("id"), p.get("title"), p.get("img_group"), p.get("img_video"))
        break

print("reps", len(reps), "unique titles", len({r.get("title") for r in reps}))
print("reps with img_group", sum(1 for r in reps if nonempty(r.get("img_group"))))
print("reps with img_video", sum(1 for r in reps if nonempty(r.get("img_video"))))
print("reps content with img", sum(1 for r in reps if "<img" in (r.get("content") or "")))
print("reps with content", sum(1 for r in reps if (r.get("content") or "").strip()))
print("rep img samples")
for r in reps:
    if nonempty(r.get("img_group")):
        print(" ", r.get("id"), r.get("title"), r.get("img_group"), r.get("img_video"))
        break

print("project categories", collections.Counter(p.get("cate") for p in projects).most_common(15))
print("project provinces top", collections.Counter(p.get("province") for p in projects).most_common(10))
print("rep nations top", collections.Counter(r.get("nation") for r in reps).most_common(10))