import hashlib
import io
import json
import re
from pathlib import Path

import requests
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
PROTO = ROOT / "prototype-element"
OUT = PROTO / "assets" / "media" / "gallery"
OUT.mkdir(parents=True, exist_ok=True)
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120"}

PROVINCES = [
    ("北京市", ["北京市", "北京"]), ("天津市", ["天津市", "天津"]), ("河北省", ["河北省", "河北"]),
    ("山西省", ["山西省", "山西"]), ("内蒙古自治区", ["内蒙古自治区", "内蒙古"]),
    ("辽宁省", ["辽宁省", "辽宁"]), ("吉林省", ["吉林省", "吉林"]),
    ("黑龙江省", ["黑龙江省", "黑龙江"]), ("上海市", ["上海市", "上海"]),
    ("江苏省", ["江苏省", "江苏"]), ("浙江省", ["浙江省", "浙江"]), ("安徽省", ["安徽省", "安徽"]),
    ("福建省", ["福建省", "福建"]), ("江西省", ["江西省", "江西"]), ("山东省", ["山东省", "山东"]),
    ("河南省", ["河南省", "河南"]), ("湖北省", ["湖北省", "湖北"]), ("湖南省", ["湖南省", "湖南"]),
    ("广东省", ["广东省", "广东"]), ("广西壮族自治区", ["广西壮族自治区", "广西"]),
    ("海南省", ["海南省", "海南"]), ("重庆市", ["重庆市", "重庆"]), ("四川省", ["四川省", "四川"]),
    ("贵州省", ["贵州省", "贵州"]), ("云南省", ["云南省", "云南"]), ("西藏自治区", ["西藏自治区", "西藏"]),
    ("陕西省", ["陕西省", "陕西"]), ("甘肃省", ["甘肃省", "甘肃"]), ("青海省", ["青海省", "青海"]),
    ("宁夏回族自治区", ["宁夏回族自治区", "宁夏"]), ("新疆维吾尔自治区", ["新疆维吾尔自治区", "新疆"]),
    ("香港特别行政区", ["香港特别行政区", "香港"]), ("澳门特别行政区", ["澳门特别行政区", "澳门"]),
]


def find_province(text):
    for prov, aliases in PROVINCES:
        if any(a in text for a in aliases):
            return prov
    return "全国"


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
    galleries = json.load(open(ROOT / "data-pipeline" / "gallery_details.json", encoding="utf-8"))
    manifest = json.load(open(PROTO / "data" / "media-manifest.json", encoding="utf-8"))["media"]
    existing_path = ROOT / "data-pipeline" / "extra_gallery.json"
    existing = json.load(open(existing_path, encoding="utf-8")) if existing_path.exists() else {"media": [], "resources": []}
    used = set()
    for m in manifest:
        url = m.get("url", "")
        if "/Uploads/" in url:
            used.add(url.split("/Uploads/", 1)[1])
    candidates = []
    for g in galleries:
        ims = []
        for im in g.get("images", []):
            src = im.get("src", "")
            if "/Uploads/" not in src or not im.get("caption"):
                continue
            key = src.split("/Uploads/", 1)[1]
            if key in used:
                continue
            ims.append(im)
        # one strong image per gallery first
        ims.sort(key=lambda x: len(x.get("caption", "")), reverse=True)
        candidates.extend(ims[:6])
    # dedupe by src, then take up to 100
    seen = set()
    picked_src = []
    for im in candidates:
        if im["src"] in seen:
            continue
        seen.add(im["src"])
        picked_src.append(im)
        if len(picked_src) >= 60:
            break
    print("candidates", len(candidates), "picked", len(picked_src))

    media = list(existing.get("media", []))
    resources = list(existing.get("resources", []))
    seen_sha = set()
    for m in media:
        if m.get("sha256"):
            seen_sha.add(m["sha256"])
    for im in picked_src:
        url = "https://www.ihchina.cn" + im["src"]
        try:
            resp = requests.get(
                url,
                headers={**HEADERS, "Referer": im.get("gallery_url") or "https://www.ihchina.cn/tuji_list.html"},
                timeout=45,
            )
            resp.raise_for_status()
            out_bytes, w, h = process(resp.content)
        except Exception as exc:
            print("fail", url, exc)
            continue
        sha = hashlib.sha256(out_bytes).hexdigest()
        if sha in seen_sha:
            continue
        seen_sha.add(sha)
        mid = f"gx{len(media) + 1:03d}"
        fname = f"assets/media/gallery/{mid}.jpg"
        (PROTO / fname).write_bytes(out_bytes)
        caption = im["caption"].strip()
        gtitle = (im.get("gallery_title") or "").strip()
        gurl = im.get("gallery_url") or ""
        province = find_province(caption + " " + gtitle)
        media.append({
            "id": mid, "file": fname, "url": url, "caption": caption,
            "gallery_title": gtitle, "gallery_url": gurl, "gallery_date": im.get("gallery_date", ""),
            "source_name": "中国非物质文化遗产网·中国非物质文化遗产数字博物馆",
            "publisher": "中华人民共和国文化和旅游部", "license": (
                "图片版权归原作者及原网站所有；本项目仅用于教学、研究与原型演示，不用于商业用途。"
                "引用请保留来源页面、图片说明与原站署名。"
            ), "width": w, "height": h, "bytes": len(out_bytes), "sha256": sha,
        })
        resources.append({
            "id": f"gallery-extra-{mid}", "type": "gallery", "entity_id": gurl or gtitle,
            "title": (gtitle + " · " + caption[:36]).strip(" ·"),
            "province": province, "category": "", "batch": "", "project_type": "", "region": "",
            "gender": "", "ethnicity": "", "work_unit": "",
            "summary": caption, "description": caption + "\n" + gtitle,
            "cover": fname, "cover_id": mid, "cover_caption": caption, "cover_source_url": gurl,
            "image_role": "gallery", "media_ids": [mid], "image_count": 1,
            "tags": [province, "图集", gtitle], "source": {
                "name": "中国非物质文化遗产网·中国非物质文化遗产数字博物馆",
                "publisher": "中华人民共和国文化和旅游部", "url": gurl,
                "retrieved_at": "2026-11-27",
            },
            "license": "文字与图片版权归原作者及原网站所有；仅用于教学、研究与原型演示。",
            "retrieved_at": "2026-11-27",
        })
    json.dump({"media": media, "resources": resources},
              open(ROOT / "data-pipeline" / "extra_gallery.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("downloaded", len(media))


if __name__ == "__main__":
    main()