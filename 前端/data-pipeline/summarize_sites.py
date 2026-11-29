import json
import sys

out = []
for path in sys.argv[1:]:
    d = json.load(open(path, encoding="utf-8"))
    out.append(f"## {path}")
    out.append(f"URL: {d.get('url')}  TITLE: {d.get('title')}")
    out.append("LINKS:")
    for x in d.get("links", [])[:15]:
        out.append(f"  - {x['text']} -> {x['href']}")
    out.append("IMAGES:")
    for x in d.get("images", [])[:40]:
        out.append(
            f"  - alt={x.get('alt','')[:40]} | title={x.get('title','')[:40]} | "
            f"parent={x.get('parent_text','')[:70]} | src={x.get('src','')[:140]}"
        )
    out.append("")
open("data-pipeline/tmp/sites_summary.txt", "w", encoding="utf-8").write("\n".join(out))
print("ok")