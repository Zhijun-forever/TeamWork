import json
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT / "data-pipeline" / "tmp"
OUT = ROOT / "prototype-element" / "assets" / "media" / "supplement"
OUT.mkdir(parents=True, exist_ok=True)

SOURCE_PAGE = "https://whhlyt.nx.gov.cn/xxfb/wlyw/202611/t20261106_5393035.html"
ITEMS = [
    ("nx01", TMP / "nx_W020261106589780124805.png", "宁夏17项非遗代表性项目亮相第九届中国非遗博览会（一）"),
    ("nx02", TMP / "nx_W020261106589783199045.png", "宁夏17项非遗代表性项目亮相第九届中国非遗博览会（二）"),
    ("nx03", TMP / "nx_W020261106589784379226.png", "宁夏17项非遗代表性项目亮相第九届中国非遗博览会（三）"),
]

result = []
for name, src, caption in ITEMS:
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)
        im = im.convert("RGB")
        w, h = im.size
        if max(w, h) > 1000:
            ratio = 1000 / float(max(w, h))
            im = im.resize((max(1, int(w * ratio)), max(1, int(h * ratio))), Image.Resampling.LANCZOS)
            w, h = im.size
        dst = OUT / f"{name}.jpg"
        im.save(dst, format="JPEG", quality=82, optimize=True, progressive=True)
        result.append(
            {
                "id": f"sx{name[2:]}",
                "file": f"assets/media/supplement/{name}.jpg",
                "url": "https://whhlyt.nx.gov.cn/xxfb/wlyw/202611/" + {
                    "nx01": "W020261106589780124805.png",
                    "nx02": "W020261106589783199045.png",
                    "nx03": "W020261106589784379226.png",
                }[name],
                "page": SOURCE_PAGE,
                "province": "宁夏回族自治区",
                "caption": caption,
                "source_name": "宁夏回族自治区文化和旅游厅",
                "publisher": "宁夏回族自治区文化和旅游厅",
                "date": "2026-11-06",
                "width": w,
                "height": h,
                "bytes": dst.stat().st_size,
            }
        )

(ROOT / "data-pipeline" / "supplements.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8"
)
print("ok", [(x["id"], x["width"], x["height"], x["bytes"]) for x in result])