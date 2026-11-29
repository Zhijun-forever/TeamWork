import html
import json
import sys
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
    ),
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


def fetch(query, count=35):
    url = "https://cn.bing.com/images/search"
    params = {"q": query, "form": "HDRSC2", "first": 1, "count": count}
    resp = requests.get(url, params=params, headers=HEADERS, timeout=30)
    soup = BeautifulSoup(resp.text, "html.parser")
    out = []
    for a in soup.select("a.iusc"):
        raw = a.get("m")
        if not raw:
            continue
        try:
            meta = json.loads(html.unescape(raw))
        except Exception:
            continue
        purl = meta.get("purl", "")
        murl = meta.get("murl", "")
        out.append(
            {
                "title": meta.get("t", ""),
                "page": purl,
                "image": murl,
                "domain": urlparse(purl).netloc,
                "w": meta.get("mw"),
                "h": meta.get("mh"),
            }
        )
    return resp.status_code, out


if __name__ == "__main__":
    query = sys.argv[1]
    out_path = sys.argv[2]
    status, items = fetch(query)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"query": query, "status": status, "items": items}, f, ensure_ascii=False, indent=1)
    print(len(items), file=sys.stderr)