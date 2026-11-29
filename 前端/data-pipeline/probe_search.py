import json
import sys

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
    soup = BeautifulSoup(resp.text, "html.parser")
    items = []
    for block in soup.select(".list-item"):
        a = block.select_one(".h16 a[href]")
        if not a:
            continue
        date = block.select_one(".rq")
        summary = block.select_one(".t2, .txt, .desc, .summary")
        items.append(
            {
                "title": a.get_text(" ", strip=True),
                "url": a.get("href"),
                "date": date.get_text(strip=True) if date else "",
                "summary": summary.get_text(" ", strip=True)[:300] if summary else "",
                "html": str(block)[:1200],
            }
        )
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"status": resp.status_code, "count": len(items), "items": items}, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])