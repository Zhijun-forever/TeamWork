import json
import re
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


def clean(text):
    return re.sub(r"\s+", " ", (text or "").replace("　", " ")).strip()


def parse_detail(html):
    soup = BeautifulSoup(html, "html.parser")
    title = ""
    for sel in (".h24", "h1", ".article-title", ".title", ".cont-title"):
        el = soup.select_one(sel)
        if el and clean(el.get_text()):
            title = clean(el.get_text())
            break
    if not title:
        t = soup.find("title")
        title = clean(t.get_text()).split(" - ")[0] if t else ""
    date = ""
    m = re.search(r"创建时间：\s*<span[^>]*>([^<]+)</span>", html)
    if m:
        date = clean(m.group(1))
    intro = ""
    for sel in (".article-cont", ".article-intro", ".desc"):
        el = soup.select_one(sel)
        if el:
            intro = clean(el.get_text(" "))[:800]
            if intro:
                break
    images = []
    for item in soup.select(".slick-mod.image .slick-item"):
        img = item.find("img")
        if not img or not img.get("src"):
            continue
        cap = item.select_one(".p")
        images.append(
            {
                "src": img["src"],
                "caption": clean(cap.get_text(" ")) if cap else "",
            }
        )
    if not images:
        for img in soup.select(".article-cont img, .article-mod2 img"):
            src = img.get("src", "")
            if "/Uploads/Picture/" in src:
                images.append({"src": src, "caption": clean(img.get("alt", ""))})
    seen = set()
    uniq = []
    for img in images:
        if img["src"] in seen:
            continue
        seen.add(img["src"])
        uniq.append(img)
    return {"title": title, "date": date, "intro": intro, "images": uniq}


def main(list_path, out_path):
    galleries = json.load(open(list_path, encoding="utf-8"))
    session = requests.Session()
    session.headers.update(HEADERS)
    out = []
    for i, g in enumerate(galleries, 1):
        url = BASE + g["detail"]
        try:
            resp = session.get(url, timeout=30)
            resp.raise_for_status()
        except Exception as exc:
            print(f"fail {url}: {exc}", file=sys.stderr)
            continue
        detail = parse_detail(resp.text)
        detail["url"] = url
        detail["list_title"] = g.get("title", "")
        detail["list_date"] = g.get("date", "")
        detail["cover"] = g.get("cover", "")
        out.append(detail)
        print(f"{i}/{len(galleries)} {detail['title'][:30]} images={len(detail['images'])}", file=sys.stderr)
        time.sleep(0.4)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])