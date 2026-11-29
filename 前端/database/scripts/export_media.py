#!/usr/bin/env python3
"""把 curated 项目引用的图片复制到后端静态目录。"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECTS = ROOT / "database" / "seed" / "projects.json"
SOURCE = ROOT / "media"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", default=str(ROOT / "database" / "media" / "files"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    projects = json.loads(PROJECTS.read_text(encoding="utf-8"))
    target = Path(args.target).resolve()
    copied = 0
    missing = []
    total = 0
    seen = set()

    for project in projects:
        for media in project.get("media") or []:
            relative = media.get("path") or ""
            if not relative.startswith("assets/media/") or relative in seen:
                continue
            seen.add(relative)
            source = SOURCE / relative[len("assets/media/"):]
            destination = target / relative[len("assets/media/"):]
            if not source.exists():
                missing.append(str(source))
                continue
            total += source.stat().st_size
            copied += 1
            if not args.dry_run:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)

    print(f"projects: {len(projects)}")
    print(f"copied:   {copied}")
    print(f"size:     {total / 1024 / 1024:.1f} MB")
    print(f"target:   {target}")
    if missing:
        print(f"missing:  {len(missing)}")
        for item in missing[:10]:
            print(f"  - {item}")


if __name__ == "__main__":
    main()