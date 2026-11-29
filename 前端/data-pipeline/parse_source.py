import collections
import csv
import json
import re
import sys

NODE_RE = re.compile(r"^\(:([^\s{(]+)\s*\{(.*)\}\)$")
REL_RE = re.compile(
    r"^\(:([^\s{(]+)\s*\{(.*?)\}\)-\[:([^\]]+)\]->\(:([^\s{(]+)\s*\{(.*?)\}\)$"
)
PROP_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*): (.*?)(?=, [A-Za-z_][A-Za-z0-9_]*: |$)")


def parse_props(raw):
    props = {}
    for key, value in PROP_RE.findall(raw):
        props[key] = value.strip()
    return props


def load_lines(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if rows and rows[0] == ["n"]:
        rows = rows[1:]
    return [row[0] for row in rows if row]


def main(nodes_path, rels_path, out_path):
    nodes = []
    for line in load_lines(nodes_path):
        m = NODE_RE.match(line)
        if m:
            nodes.append({"label": m.group(1), "props": parse_props(m.group(2))})
        else:
            nodes.append({"label": "__unparsed__", "raw": line[:300]})

    rels = []
    for line in load_lines(rels_path):
        m = REL_RE.match(line)
        if m:
            rels.append(
                {
                    "from_label": m.group(1),
                    "from": parse_props(m.group(2)),
                    "rel": m.group(3),
                    "to_label": m.group(4),
                    "to": parse_props(m.group(5)),
                }
            )
        else:
            rels.append({"rel": "__unparsed__", "raw": line[:300]})

    label_counts = collections.Counter(n["label"] for n in nodes)
    rel_counts = collections.Counter(r.get("rel") for r in rels)
    pair_counts = collections.Counter(
        (r.get("from_label"), r.get("rel"), r.get("to_label")) for r in rels
    )
    prop_keys = collections.defaultdict(collections.Counter)
    for n in nodes:
        if "props" in n:
            for k in n["props"]:
                prop_keys[n["label"]][k] += 1

    samples = {}
    for label in label_counts:
        samples[label] = [n for n in nodes if n["label"] == label][:3]

    def top(label, field, limit=40):
        c = collections.Counter(
            n["props"].get(field) for n in nodes if n["label"] == label
        )
        return c.most_common(limit)

    stats = {
        "node_count": len(nodes),
        "rel_count": len(rels),
        "label_counts": label_counts.most_common(),
        "rel_counts": rel_counts.most_common(),
        "pair_counts": [[list(k), v] for k, v in pair_counts.most_common()],
        "prop_keys": {k: v.most_common() for k, v in prop_keys.items()},
        "samples": samples,
        "unparsed_nodes": [n for n in nodes if n["label"] == "__unparsed__"][:5],
        "unparsed_rels": [r for r in rels if r.get("rel") == "__unparsed__"][:5],
    }
    for label in label_counts:
        if label == "__unparsed__":
            continue
        for field in ("type", "category", "gender", "ethnicity", "batch"):
            values = top(label, field)
            if values and values[0][0] is not None:
                stats[f"{label}.{field}"] = values
        regions = top(label, "region", 60)
        if regions and regions[0][0] is not None:
            stats[f"{label}.region"] = regions

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])