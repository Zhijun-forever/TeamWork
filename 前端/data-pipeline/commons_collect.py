import hashlib
import io
import json
import re
import time
from pathlib import Path

import requests
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
PROTO = ROOT / "prototype-element"
OUT = PROTO / "assets" / "media" / "commons"
OUT.mkdir(parents=True, exist_ok=True)
PROXY = "http://127.0.0.1:7897"
PROXIES = {"http": PROXY, "https": PROXY}
API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "FeiyiPrototype/1.0 (educational; local prototype)"}

PROVINCE_EN = {
    "北京市": "Beijing", "天津市": "Tianjin", "河北省": "Hebei", "山西省": "Shanxi",
    "内蒙古自治区": "Inner Mongolia", "辽宁省": "Liaoning", "吉林省": "Jilin",
    "黑龙江省": "Heilongjiang", "上海市": "Shanghai", "江苏省": "Jiangsu",
    "浙江省": "Zhejiang", "安徽省": "Anhui", "福建省": "Fujian", "江西省": "Jiangxi",
    "山东省": "Shandong", "河南省": "Henan", "湖北省": "Hubei", "湖南省": "Hunan",
    "广东省": "Guangdong", "广西壮族自治区": "Guangxi", "海南省": "Hainan",
    "重庆市": "Chongqing", "四川省": "Sichuan", "贵州省": "Guizhou", "云南省": "Yunnan",
    "西藏自治区": "Tibet", "陕西省": "Shaanxi", "甘肃省": "Gansu", "青海省": "Qinghai",
    "宁夏回族自治区": "Ningxia", "新疆维吾尔自治区": "Xinjiang",
    "香港特别行政区": "Hong Kong", "澳门特别行政区": "Macau", "台湾省": "Taiwan",
}
PROVINCE_ZH = {
    "北京市": "北京", "天津市": "天津", "河北省": "河北", "山西省": "山西",
    "内蒙古自治区": "内蒙古", "辽宁省": "辽宁", "吉林省": "吉林", "黑龙江省": "黑龙江",
    "上海市": "上海", "江苏省": "江苏", "浙江省": "浙江", "安徽省": "安徽",
    "福建省": "福建", "江西省": "江西", "山东省": "山东", "河南省": "河南",
    "湖北省": "湖北", "湖南省": "湖南", "广东省": "广东", "广西壮族自治区": "广西",
    "海南省": "海南", "重庆市": "重庆", "四川省": "四川", "贵州省": "贵州",
    "云南省": "云南", "西藏自治区": "西藏", "陕西省": "陕西", "甘肃省": "甘肃",
    "青海省": "青海", "宁夏回族自治区": "宁夏", "新疆维吾尔自治区": "新疆",
    "香港特别行政区": "香港", "澳门特别行政区": "澳门", "台湾省": "台湾",
}
SPECIAL_QUERIES = {
    "安徽省": [
        ("黄梅戏 filetype:bitmap", ["黄梅戏", "Huangmei"]),
        ("徽剧 filetype:bitmap", ["徽剧", "Hui opera"]),
        ("Anhui culture filetype:bitmap", ["Anhui", "安徽"]),
    ],
    "香港特别行政区": [
        ("Hong Kong Tin Hau festival filetype:bitmap", ["Tin Hau", "天后"]),
        ("Hong Kong intangible cultural heritage filetype:bitmap", ["Hong Kong", "香港"]),
        ("Hong Kong dragon dance filetype:bitmap", ["Hong Kong", "dragon dance", "舞龍"]),
    ],
    "北京市": [
        ("Beijing opera filetype:bitmap", ["Beijing opera", "Peking opera", "京剧"]),
        ("Beijing temple fair filetype:bitmap", ["Beijing", "temple fair", "庙会"]),
        ("Beijing hutong culture filetype:bitmap", ["Beijing", "hutong", "胡同"]),
    ],
    "澳门特别行政区": [
        ("Macau culture filetype:bitmap", ["Macau", "澳門", "澳门"]),
        ("Macau tea culture filetype:bitmap", ["Macau", "tea", "茶"]),
        ("Macau dragon dance filetype:bitmap", ["Macau", "dragon", "舞龍"]),
    ],
    "上海市": [
        ("Shanghai opera filetype:bitmap", ["Shanghai", "沪剧", "opera"]),
        ("Shanghai festival filetype:bitmap", ["Shanghai", "festival", "上海"]),
    ],
    "广西壮族自治区": [
        ("Guangxi festival filetype:bitmap", ["Guangxi", "广西"]),
        ("Guangxi Zhuang culture filetype:bitmap", ["Guangxi", "Zhuang", "壮族"]),
    ],
    "河南省": [
        ("Henan opera filetype:bitmap", ["Henan", "Yu opera", "豫剧"]),
        ("Henan festival filetype:bitmap", ["Henan", "河南"]),
    ],
    "海南省": [
        ("Hainan Li brocade filetype:bitmap", ["Hainan", "Li ", "黎族"]),
        ("Hainan Li ethnic culture filetype:bitmap", ["Hainan", "Li ethnic", "黎族"]),
    ],
    "黑龙江省": [
        ("Heilongjiang culture filetype:bitmap", ["Heilongjiang", "黑龙江"]),
        ("Harbin ice festival filetype:bitmap", ["Harbin", "ice festival", "冰雪"]),
    ],
    "宁夏回族自治区": [
        ("Ningxia culture filetype:bitmap", ["Ningxia", "宁夏"]),
        ("Ningxia festival filetype:bitmap", ["Ningxia", "宁夏"]),
    ],
    "浙江省": [
        ("Zhejiang opera filetype:bitmap", ["Zhejiang", "浙江", "opera"]),
        ("Zhejiang craft filetype:bitmap", ["Zhejiang", "浙江", "craft"]),
    ],
    "云南省": [
        ("Yunnan festival filetype:bitmap", ["Yunnan", "云南"]),
        ("Yunnan ethnic dance filetype:bitmap", ["Yunnan", "云南", "dance"]),
    ],
    "四川省": [
        ("Sichuan opera filetype:bitmap", ["Sichuan", "四川", "opera"]),
        ("Sichuan festival filetype:bitmap", ["Sichuan", "四川"]),
    ],
    "贵州省": [
        ("Guizhou festival filetype:bitmap", ["Guizhou", "贵州"]),
        ("Guizhou ethnic culture filetype:bitmap", ["Guizhou", "贵州", "ethnic"]),
    ],
    "广东省": [
        ("Guangdong opera filetype:bitmap", ["Guangdong", "广东", "opera"]),
        ("Guangdong dragon dance filetype:bitmap", ["Guangdong", "广东", "dragon"]),
    ],
    "江苏省": [
        ("Jiangsu opera filetype:bitmap", ["Jiangsu", "江苏", "opera"]),
        ("Jiangsu craft filetype:bitmap", ["Jiangsu", "江苏", "craft"]),
    ],
    "山东省": [
        ("Shandong opera filetype:bitmap", ["Shandong", "山东", "opera"]),
        ("Shandong festival filetype:bitmap", ["Shandong", "山东"]),
    ],
    "福建省": [
        ("Fujian festival filetype:bitmap", ["Fujian", "福建"]),
        ("Fujian opera filetype:bitmap", ["Fujian", "福建", "opera"]),
    ],
    "湖南省": [
        ("Hunan opera filetype:bitmap", ["Hunan", "湖南", "opera"]),
        ("Hunan embroidery filetype:bitmap", ["Hunan", "湖南", "embroidery"]),
    ],
    "湖北省": [
        ("Hubei opera filetype:bitmap", ["Hubei", "湖北", "opera"]),
        ("Hubei festival filetype:bitmap", ["Hubei", "湖北"]),
    ],
}
LOW_IMAGE = {"安徽省", "香港特别行政区", "北京市", "澳门特别行政区", "上海市",
             "广西壮族自治区", "河南省", "海南省", "黑龙江省", "宁夏回族自治区"}
ALLOWED_LICENSE = ("cc", "public domain", "pd")
BAD_TOKENS = ("map", "logo", "flag", "seal", "stamp", "coin", "diagram", "chart",
              "poster", "book", "gazette", "document", "manuscript", "newspaper",
              "pdf", "djvu", "scan", "cover", "page", "text", "screenshot")
GOOD_TOKENS = ("festival", "opera", "dance", "craft", "intangible", "heritage",
               "traditional", "folk", "performance", "costume", "embroidery", "music")


def clean(value):
    text = re.sub(r"<[^>]+>", " ", str(value or ""))
    return re.sub(r"\s+", " ", text).strip()


def search(query, limit=20):
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": query, "gsrnamespace": 6, "gsrlimit": limit,
        "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1000,
    }
    resp = requests.get(API, params=params, headers=HEADERS, proxies=PROXIES, timeout=45)
    resp.raise_for_status()
    pages = (resp.json().get("query", {}) or {}).get("pages", {}) or {}
    out = []
    for page in pages.values():
        ii = (page.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {}) or {}
        out.append({
            "title": page.get("title", ""),
            "thumb": ii.get("thumburl", "") or ii.get("url", ""),
            "page": ii.get("descriptionurl", ""),
            "width": ii.get("width") or 0,
            "height": ii.get("height") or 0,
            "mime": ii.get("mime", ""),
            "license": clean(meta.get("LicenseShortName", {}).get("value", "")),
            "license_url": clean(meta.get("LicenseUrl", {}).get("value", "")),
            "artist": clean(meta.get("Artist", {}).get("value", "")),
            "description": clean(meta.get("ImageDescription", {}).get("value", ""))[:300],
            "date": clean(meta.get("DateTimeOriginal", {}).get("value", ""))[:40],
        })
    return out


CACHE_PATH = ROOT / "data-pipeline" / "commons_cache.json"
CACHE = json.load(open(CACHE_PATH, encoding="utf-8")) if CACHE_PATH.exists() else {}


def search_cached(query, limit=20):
    if query in CACHE:
        return CACHE[query]
    last = None
    for delay in (0, 8, 20, 40):
        if delay:
            time.sleep(delay)
        try:
            items = search(query, limit=limit)
            CACHE[query] = items
            json.dump(CACHE, open(CACHE_PATH, "w", encoding="utf-8"), ensure_ascii=False)
            return items
        except Exception as exc:
            last = exc
            if "429" not in str(exc):
                break
    print(f"search fail {query}: {last}")
    CACHE[query] = []
    return []


def valid(item, tokens, require_token=True):
    title = item.get("title", "").lower()
    desc = item.get("description", "").lower()
    text = title + " " + desc
    if item.get("mime") not in ("image/jpeg", "image/png"):
        return False
    if item.get("width", 0) < 700 or item.get("height", 0) < 450:
        return False
    ratio = item["width"] / float(item["height"])
    if ratio < 0.65 or ratio > 2.4:
        return False
    lic = item.get("license", "").lower()
    if not any(x in lic for x in ALLOWED_LICENSE):
        return False
    if any(bad in title for bad in BAD_TOKENS):
        return False
    if require_token and tokens and not any(t.lower() in text for t in tokens):
        return False
    return True


def score(item, tokens):
    text = (item.get("title", "") + " " + item.get("description", "")).lower()
    s = 0
    for t in tokens:
        if t.lower() in text:
            s += 5 if len(t) >= 3 else 3
    for t in GOOD_TOKENS:
        if t in text:
            s += 1
    ratio = item["width"] / float(item["height"])
    if 1.1 <= ratio <= 2.0:
        s += 1
    return s


def process(raw):
    with Image.open(io.BytesIO(raw)) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        w, h = im.size
        if max(w, h) > 1000:
            r = 1000 / float(max(w, h))
            im = im.resize((max(1, int(w * r)), max(1, int(h * r))), Image.Resampling.LANCZOS)
            w, h = im.size
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=82, optimize=True, progressive=True)
        return buf.getvalue(), w, h


def main():
    current = json.load(open(PROTO / "data" / "resources.json", encoding="utf-8"))["resources"]
    project_resources = [r for r in current if r["type"] == "project"]
    province_images = {}
    for r in current:
        province_images.setdefault(r["province"], set())
        for mid in r.get("media_ids", []):
            province_images[r["province"]].add(mid)
    no_image = {}
    for r in project_resources:
        if r.get("image_count", 0) == 0:
            no_image.setdefault(r["province"], []).append(r)

    priority = set(LOW_IMAGE)
    key = {"浙江省", "云南省", "四川省", "贵州省", "广东省", "江苏省", "山东省", "福建省", "湖南省", "湖北省"}
    targets = []
    for prov in priority | key:
        if prov not in province_images:
            continue
        en = PROVINCE_EN[prov]
        zh = PROVINCE_ZH[prov]
        base_tokens = [en, zh]
        queries = list(SPECIAL_QUERIES.get(prov, []))
        if prov in priority:
            queries.append((f"{en} culture filetype:bitmap", base_tokens))
            max_n = 5
        else:
            queries = queries[:1]
            max_n = 2
        for query, tokens in queries:
            targets.append({"kind": "province", "province": prov, "query": query, "tokens": tokens, "max": max_n})
    for prov in priority:
        rows = no_image.get(prov, [])
        for r in rows[:4]:
            name = r["title"]
            base = re.split(r"[（(]", name)[0]
            tokens = [name, base]
            targets.append({"kind": "project", "project_id": r["entity_id"], "province": prov,
                            "title": name, "query": f"{base} filetype:bitmap", "tokens": tokens, "max": 1})

    used_titles = set()
    selected = []
    for idx, target in enumerate(targets):
        try:
            items = search_cached(target["query"])
        except Exception as exc:
            print(f"search fail {target['query']}: {exc}")
            continue
        ranked = [x for x in items if valid(x, target["tokens"])]
        ranked.sort(key=lambda x: score(x, target["tokens"]), reverse=True)
        picked = 0
        for item in ranked:
            if item["title"] in used_titles:
                continue
            used_titles.add(item["title"])
            selected.append((target, item))
            picked += 1
            if picked >= target["max"]:
                break
        time.sleep(1.6)
    print(f"targets={len(targets)} selected={len(selected)}")

    media = []
    resources = []
    attachments = {}
    seen_sha = set()
    for n, (target, item) in enumerate(selected, 1):
        mid = "c" + hashlib.sha1(item["page"].encode("utf-8")).hexdigest()[:8]
        fname = f"assets/media/commons/{mid}.jpg"
        target_path = PROTO / fname
        if target_path.exists():
            with Image.open(target_path) as ex:
                w, h = ex.size
            out_bytes = target_path.read_bytes()
        else:
            try:
                resp = None
                for delay in (0, 4):
                    if delay:
                        time.sleep(delay)
                    resp = requests.get(item["thumb"], headers=HEADERS, proxies=PROXIES, timeout=45)
                    if resp.status_code == 429:
                        continue
                    resp.raise_for_status()
                    break
                if resp is None or resp.status_code == 429:
                    raise RuntimeError("429")
                out_bytes, w, h = process(resp.content)
            except Exception as exc:
                print(f"download fail {item['title']}: {exc}")
                time.sleep(1.0)
                continue
            target_path.write_bytes(out_bytes)
        sha = hashlib.sha256(out_bytes).hexdigest()
        if sha in seen_sha:
            continue
        seen_sha.add(sha)
        media.append({
            "id": mid, "file": fname, "url": item["page"], "caption": item["description"] or item["title"],
            "gallery_title": "Wikimedia Commons", "gallery_url": item["page"], "gallery_date": item["date"],
            "source_name": "Wikimedia Commons", "publisher": "Wikimedia Commons contributors",
            "author": item["artist"], "license": item["license"], "license_url": item["license_url"],
            "width": w, "height": h, "bytes": len(out_bytes), "sha256": sha,
        })
        if target["kind"] == "project":
            attachments.setdefault(target["project_id"], []).append(mid)
            json.dump({"media": media, "resources": resources, "attachments": attachments},
                      open(ROOT / "data-pipeline" / "commons.json", "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
            continue
        prov = target["province"]
        resources.append({
            "id": f"commons-{prov}-{mid}", "type": "region-photo", "entity_id": prov,
            "title": f"{prov} · Commons 影像：{item['title'].replace('File:', '')[:48]}",
            "province": prov, "category": "", "batch": "", "project_type": "", "region": "",
            "gender": "", "ethnicity": "", "work_unit": "",
            "summary": item["description"] or item["title"], "description": item["description"] or item["title"],
            "cover": fname, "cover_id": mid, "cover_caption": item["description"] or item["title"],
            "cover_source_url": item["page"], "image_role": "region", "media_ids": [mid],
            "image_count": 1, "tags": [prov, "Wikimedia Commons", "图片"],
            "source": {"name": "Wikimedia Commons", "publisher": "Wikimedia Commons contributors",
                       "url": item["page"], "retrieved_at": "2026-11-27"},
            "license": f"{item['license']}；作者：{item['artist'] or '未署名'}；使用时保留署名与许可链接。",
            "retrieved_at": "2026-11-27",
        })
        json.dump({"media": media, "resources": resources, "attachments": attachments},
                  open(ROOT / "data-pipeline" / "commons.json", "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        time.sleep(0.8)
    json.dump({"media": media, "resources": resources, "attachments": attachments},
              open(ROOT / "data-pipeline" / "commons.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"downloaded={len(media)} resources={len(resources)} attachments={sum(len(v) for v in attachments.values())}")


if __name__ == "__main__":
    main()