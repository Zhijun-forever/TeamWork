import collections
import html
import json
import re
import sys
import time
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

CREDIBLE = re.compile(
    r"(\.gov\.cn$|ihchina\.cn$|mct\.gov\.cn$|people\.com\.cn$|xinhuanet\.com$|news\.cn$|"
    r"cctv\.com$|cnr\.cn$|chinadaily\.com\.cn$|gmw\.cn$|qstheory\.cn$|"
    r"zjol\.com\.cn$|southcn\.com$|yunnan\.cn$|scol\.com\.cn$|qianlong\.com$|"
    r"hubeidaily\.net$|hunantoday\.cn$|ahnews\.com\.cn$|jxnews\.com\.cn$|"
    r"henandaily\.cn$|dahe\.cn$|sxdaily\.com$|nmgnews\.com\.cn$|"
    r"lnnews\.com\.cn$|jlntv\.cn$|dbw\.cn$|hjnews\.com\.cn$|"
    r"cqnews\.net$|scdaily\.cn$|gog\.cn$|yn\.gov\.cn$|xz\.gov\.cn$|"
    r"shaanxi\.gov\.cn$|gansu\.gov\.cn$|qh\.gov\.cn$|nx\.gov\.cn$|xj\.gov\.cn$)"
)


def query(term):
    url = "https://cn.bing.com/images/search"
    resp = requests.get(
        url, params={"q": term, "form": "HDRSC2", "first": 1, "count": 35}, headers=HEADERS, timeout=30
    )
    soup = BeautifulSoup(resp.text, "html.parser")
    items = []
    for a in soup.select("a.iusc"):
        raw = a.get("m")
        if not raw:
            continue
        try:
            meta = json.loads(html.unescape(raw))
        except Exception:
            continue
        purl = meta.get("purl", "")
        items.append(
            {
                "title": meta.get("t", ""),
                "page": purl,
                "image": meta.get("murl", ""),
                "domain": urlparse(purl).netloc,
                "w": meta.get("mw"),
                "h": meta.get("mh"),
            }
        )
    return items


def main(terms_path, out_path):
    terms = [line.strip() for line in open(terms_path, encoding="utf-8") if line.strip()]
    report = {}
    for term in terms:
        try:
            items = query(term)
        except Exception as exc:
            report[term] = {"error": str(exc)}
            continue
        credible = [x for x in items if CREDIBLE.search(x["domain"] or "")]
        report[term] = {
            "total": len(items),
            "credible": len(credible),
            "domains": collections.Counter(x["domain"] for x in items).most_common(12),
            "items": credible[:8],
        }
        time.sleep(1.2)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])