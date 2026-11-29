import json
import re
import sys
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
    )
}


def main(url, out_path):
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.encoding = resp.apparent_encoding or resp.encoding
    soup = BeautifulSoup(resp.text, "html.parser")
    images = []
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src") or img.get("data-original")
        if not src:
            continue
        images.append(
            {
                "src": urljoin(url, src),
                "alt": (img.get("alt") or "").strip(),
                "title": (img.get("title") or "").strip(),
                "parent_text": img.parent.get_text(" ", strip=True)[:120] if img.parent else "",
            }
        )
    links = []
    for a in soup.find_all("a", href=True):
        text = a.get_text(" ", strip=True)
        if any(k in text for k in ("非遗", "非物质文化遗产", "文化")):
            links.append({"text": text[:80], "href": urljoin(url, a["href"])})
    data = {
        "url": url,
        "status": resp.status_code,
        "final_url": resp.url,
        "title": soup.title.get_text(strip=True) if soup.title else "",
        "images": images[:80],
        "links": links[:60],
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"{url} status={resp.status_code} images={len(images)} links={len(links)}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])