import hashlib
import io
import json
import sys
import time
from pathlib import Path

import requests
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
PROTO = ROOT / "prototype-element"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
    ),
    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
}

MAX_SIDE = 1000
QUALITY = 82


def process_image(raw):
    with Image.open(io.BytesIO(raw)) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            rgba = im.convert("RGBA")
            bg = Image.new("RGB", rgba.size, (255, 255, 255))
            bg.paste(rgba, mask=rgba.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        w, h = im.size
        if max(w, h) > MAX_SIDE:
            ratio = MAX_SIDE / float(max(w, h))
            im = im.resize((max(1, int(w * ratio)), max(1, int(h * ratio))), Image.Resampling.LANCZOS)
            w, h = im.size
        out = io.BytesIO()
        im.save(out, format="JPEG", quality=QUALITY, optimize=True, progressive=True)
        return out.getvalue(), w, h


def main(queue_path, status_path):
    queue = json.load(open(queue_path, encoding="utf-8"))
    session = requests.Session()
    session.headers.update(HEADERS)
    status = []
    ok = 0
    for i, item in enumerate(queue, 1):
        target = PROTO / item["file"]
        target.parent.mkdir(parents=True, exist_ok=True)
        record = {"media_id": item["media_id"], "file": item["file"], "url": item["url"]}
        if target.exists() and target.stat().st_size > 1000:
            try:
                with Image.open(target) as im:
                    record.update({"ok": True, "width": im.width, "height": im.height, "bytes": target.stat().st_size, "cached": True})
                status.append(record)
                ok += 1
                continue
            except Exception:
                pass
        try:
            resp = session.get(
                item["url"],
                timeout=45,
                headers={"Referer": item.get("referer") or "https://www.ihchina.cn/"},
            )
            resp.raise_for_status()
            raw = resp.content
            if len(raw) < 1000:
                raise ValueError("response too small")
            record["sha256"] = hashlib.sha256(raw).hexdigest()
            out, w, h = process_image(raw)
            target.write_bytes(out)
            record.update({"ok": True, "width": w, "height": h, "bytes": len(out)})
            ok += 1
        except Exception as exc:
            record.update({"ok": False, "error": str(exc)[:300]})
        status.append(record)
        if i % 20 == 0:
            print(f"{i}/{len(queue)} ok={ok}", file=sys.stderr)
        time.sleep(0.15)
    with open(status_path, "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, indent=1)
    print(f"downloaded {ok}/{len(queue)}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])