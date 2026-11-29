import json
import math
import sys
import time

import requests

BASE = "https://www.ihchina.cn"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
    )
}


def fetch_all(session, path, limit=100):
    first = session.get(f"{BASE}{path}", params={"limit": limit, "p": 1}, timeout=30).json()
    total = int(first.get("count") or first.get("total") or 0)
    pages = max(1, math.ceil(total / limit))
    rows = list(first.get("list") or [])
    print(f"{path}: total={total} pages={pages}", file=sys.stderr)
    for p in range(2, pages + 1):
        resp = session.get(f"{BASE}{path}", params={"limit": limit, "p": p}, timeout=30)
        data = resp.json()
        rows.extend(data.get("list") or [])
        if p % 10 == 0:
            print(f"  {path} page {p}/{pages} rows={len(rows)}", file=sys.stderr)
        time.sleep(0.25)
    return rows


def main(out_dir):
    session = requests.Session()
    session.headers.update(HEADERS)
    projects = fetch_all(session, "/getProject.html")
    reps = fetch_all(session, "/art/representative.html")
    with open(f"{out_dir}/ih_projects.json", "w", encoding="utf-8") as f:
        json.dump(projects, f, ensure_ascii=False)
    with open(f"{out_dir}/ih_representatives.json", "w", encoding="utf-8") as f:
        json.dump(reps, f, ensure_ascii=False)
    print(f"projects={len(projects)} reps={len(reps)}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1])