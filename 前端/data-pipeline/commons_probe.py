import json
import re
import sys

import requests

PROXY = "http://127.0.0.1:7897"
PROXIES = {"http": PROXY, "https": PROXY}
API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "FeiyiPrototype/1.0 (educational; contact: local)"}


def clean(value):
    text = re.sub(r"<[^>]+>", " ", str(value or ""))
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def search(query, limit=10):
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1000,
    }
    resp = requests.get(API, params=params, headers=HEADERS, proxies=PROXIES, timeout=40)
    resp.raise_for_status()
    data = resp.json()
    out = []
    for page in (data.get("query", {}).get("pages", {}) or {}).values():
        ii = (page.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {}) or {}
        out.append(
            {
                "title": page.get("title", ""),
                "thumb": ii.get("thumburl", ""),
                "url": ii.get("url", ""),
                "page": ii.get("descriptionurl", ""),
                "width": ii.get("width"),
                "height": ii.get("height"),
                "mime": ii.get("mime", ""),
                "license": clean(meta.get("LicenseShortName", {}).get("value", "")),
                "license_url": clean(meta.get("LicenseUrl", {}).get("value", "")),
                "artist": clean(meta.get("Artist", {}).get("value", "")),
                "description": clean(meta.get("ImageDescription", {}).get("value", ""))[:240],
                "date": clean(meta.get("DateTimeOriginal", {}).get("value", ""))[:40],
            }
        )
    return out


def main(queries_path, out_path):
    queries = [x.strip() for x in open(queries_path, encoding="utf-8") if x.strip()]
    out = {}
    for q in queries:
        try:
            out[q] = search(q)
        except Exception as exc:
            out[q] = [{"error": str(exc)}]
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])