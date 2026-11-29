import json
import sys
import time

import requests
from bs4 import BeautifulSoup

BASE = "https://www.ihchina.cn"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
    )
}


def parse_list(html):
    soup = BeautifulSoup(html, "html.parser")
    items = []
    for item in soup.select(".wf-item"):
        a = item.find("a", href=True)
        if not a:
            continue
        href = a["href"]
        img = item.find("img")
        title_el = item.select_one(".h16")
        date_el = item.select_one(".date")
        title = ""
        if title_el:
            title = title_el.get("title") or title_el.get_text(" ", strip=True)
        items.append(
            {
                "detail": href,
                "cover": img.get("src", "") if img else "",
                "title": title.replace("\n", " ").strip(),
                "date": date_el.get_text(strip=True) if date_el else "",
            }
        )
    return items


def main(out_path, max_pages=150):
    session = requests.Session()
    session.headers.update(HEADERS)
    seen = set()
    galleries = []
    for page in range(1, max_pages + 1):
        url = f"{BASE}/tuji_list.html?p={page}"
        try:
            resp = session.get(url, timeout=30)
            resp.raise_for_status()
        except Exception as exc:
            print(f"page {page} failed: {exc}", file=sys.stderr)
            break
        items = parse_list(resp.text)
        fresh = [x for x in items if x["detail"] not in seen]
        if not fresh:
            print(f"stop at page {page}, no fresh items", file=sys.stderr)
            break
        for x in fresh:
            seen.add(x["detail"])
            galleries.append(x)
        print(f"page {page}: +{len(fresh)} total={len(galleries)}", file=sys.stderr)
        time.sleep(0.35)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(galleries, f, ensure_ascii=False, indent=1)
    print(f"wrote {len(galleries)} galleries", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 150)